"""Check Wind at Xiasha playback from local disk without serving any files.

The test reads presented H.264 timestamps, not only the requested slider value.
It uses the two delivered films, including the edit boundaries, and the WAVs.
"""

import argparse
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

from check_viewer import ROOT, offline
from playwright.sync_api import sync_playwright

PAGE = "HDU-wind-xiasha76.html"
OBSERVER = """() => {
  const v=document.querySelector('#film');
  v.addEventListener('emptied',()=>{ v.observed=null; });
  const watch=(_,m)=>{
    v.observed=[v.currentSrc, Math.round(m.mediaTime*24)];
    v.requestVideoFrameCallback(watch);
  };
  v.requestVideoFrameCallback(watch);
}"""
READY = """([version,i,observed])=>{
  const el = s => document.getElementById(s);
  const v=el("film"), tab=JSON.parse(el("data").textContent);
  const chosen=version==="wind", first=chosen?"new":"old";
  const item=tab.cuts.filter(c=>c[first]<=i).at(-1);
  const camera=(chosen?item.camera:item.stage).split(" ")[0];
  const frame=chosen?item.first+i-item.new:i+56001;
  const src=new URL(tab.paths[version],location.href).href;
  const clock=[Math.floor(i/1440),Math.floor(i/24)%60,i%24]
    .map(n=>String(n).padStart(2,"0")).join(":");
  return v.readyState>=2 && v.paused && !v.seeking && v.currentSrc===src &&
    (!observed || (v.observed?.[0]===src && v.observed?.[1]===i)) &&
    v.videoWidth===1920 && v.videoHeight===1080 && Math.abs(v.duration-96)<.001 &&
    Math.abs(v.currentTime*24-i)<.1 && el("seek").valueAsNumber===i &&
    el(version).ariaPressed==="true" && el("direct").href===src && el("fault").hidden &&
    el("credit").getAttribute("href")===tab.credits[version] &&
    el("clock").textContent===clock && el("clock").hash==="#"+version+"-"+(i+1) &&
    el("camera").textContent===camera+"  /  F"+frame && el("name").textContent===item.title &&
    el("previous").disabled===(item===tab.cuts[0]) &&
    el("next").disabled===(item===tab.cuts.at(-1)) &&
    (getComputedStyle(document.querySelector(".timeline svg")).display!=="none")===chosen;
}"""


def wait(p, version, i, displayed=True):
    try:
        p.wait_for_function(READY, arg=[version, i, displayed], timeout=15000)
    except Exception:
        info = p.evaluate("""() => {
          const v=document.querySelector("#film");
          return [v.readyState,v.paused,v.seeking,v.duration,v.currentTime*24,
              v.observed?.[1],document.querySelector("#camera").textContent,
              document.querySelector("#clock").textContent,
              document.querySelector("#seek").valueAsNumber,v.error?.message];
        }""")
        print("MISMATCH", version, i, info, flush=True)
        raise


def links(p):
    urls = p.locator("a[href]").evaluate_all("els=>els.map(a=>a.href)")
    assert len(set(urls)) >= 14
    for url in set(urls):
        item = urlsplit(url)
        assert item.scheme == "file" and not item.netloc
        path = Path(unquote(item.path))
        assert path.is_file() and not path.is_symlink()
        assert path.resolve(strict=True).is_relative_to(ROOT)
        if item.fragment:
            assert p.evaluate(
                "k=>!!document.getElementById(k)", item.fragment
            ) or re.fullmatch(r"(wind|old)-[1-9][0-9]{0,3}", item.fragment)


def layout(p, shots, phone):
    initial = p.viewport_size
    for w in (
        [390, 320, 360, 480, 530]
        if phone
        else [1440, 1320, 1100, 961, 960, 800, 701, 700, 481]
    ):
        p.set_viewport_size({"width": w, "height": 850})
        info = p.evaluate("""async()=>{
          await document.fonts.ready;
          const overlaps=[];
          for (const sel of ['.switch','.tools','#chapters','.download','.tape','.stems','.titles']) {
            for (const group of document.querySelectorAll(sel)) {
              const all=[...group.children].map(e=>e.getBoundingClientRect()).filter(r=>r.width);
              for (const a of all) for (const b of all) {
                if (a!==b && a.left<b.right-1 && a.right>b.left+1 &&
                   a.top<b.bottom-1 && a.bottom>b.top+1) overlaps.push(sel);
              }
            }
          }
          const v=document.querySelector('video').getBoundingClientRect();
          return [document.documentElement.scrollWidth,innerWidth,overlaps,
            v.height>140 && v.width>=innerWidth*.61];
        }""")
        assert info == [w, w, [], True], info
        if shots and w in (390, 1320):
            p.screenshot(path=shots / f"wind-{w}.png", full_page=True)
    p.set_viewport_size(initial)


def exclusive(p, name):
    p.evaluate("id=>document.getElementById(id).play()", name)
    p.wait_for_function(
        """id=>[...document.querySelectorAll('video,audio')].every(v=>
          v.id===id ? v.currentTime>0 && !v.paused && v.readyState>=2 &&
          Math.abs(v.duration-96)<.001 : v.paused)""",
        arg=name,
    )


def check(browser, shots, phone):
    with offline(browser, PAGE, timeout=30000, phone=phone) as p:
        wait(p, "wind", 0, False)
        links(p)
        p.evaluate(OBSERVER)
        layout(p, shots, phone)
        data = p.locator("#data").evaluate("e=>JSON.parse(e.textContent)")
        assert len(data["toOld"]) == len(data["toWind"]) == 2304
        assert len(data["cuts"]) == 21 and len(data["chapters"]) == 10
        assert data["toOld"][1728] == 1722 and data["toWind"][1722] == 1728
        assert p.locator("#rms").get_attribute("d").count("M") == 480
        for k, frame in enumerate(data["chapters"][1:], start=1):
            chapter = p.locator(".chapter").nth(k)
            chapter.click()
            wait(p, "wind", frame)
            assert chapter.get_attribute("aria-current") == "true"
        p.locator("#old").click()
        wait(p, "old", 2160)
        links(p)
        p.locator("#previous").click()
        wait(p, "old", 2064)
        p.locator("#next").click()
        wait(p, "old", 2160)
        p.locator(".cue").last.click()
        wait(p, "wind", 1728)
        assert p.locator("#camera").inner_text().strip().endswith("F57723")
        p.keyboard.press("ArrowLeft")
        wait(p, "wind", 1727)
        p.keyboard.press("ArrowRight")
        wait(p, "wind", 1728)
        p.keyboard.press("b")
        wait(p, "old", 1722)
        p.locator("#wind").click()
        wait(p, "wind", 1728)
        for k, frame in enumerate((1236, 1698)):
            p.locator(".cue").nth(k).click()
            wait(p, "wind", frame)
        # Repeated clicks on a link with an unchanged hash must seek again.
        p.keyboard.press("ArrowRight")
        wait(p, "wind", 1699)
        p.locator(".cue").nth(1).click()
        wait(p, "wind", 1698)
        p.evaluate("location.hash='#old-1416'")
        wait(p, "old", 1415)
        p.locator("#wind").click()
        wait(p, "wind", 1391)
        p.locator("#seek").focus()
        p.keyboard.press("ArrowRight")
        wait(p, "wind", 1392)
        p.keyboard.press("End")
        wait(p, "wind", 2303)
        p.keyboard.press("Home")
        wait(p, "wind", 0)
        if not phone:
            for cut in data["cuts"][1:]:
                p.locator("#next").click()
                wait(p, "wind", cut["new"])
            for i in (494, 891, 1021, 1551):
                p.evaluate("f=>location.hash='#wind-'+(f+1)", i)
                wait(p, "wind", i)
                p.locator("#old").click()
                j = data["toOld"][i]
                wait(p, "old", j)
                p.locator("#wind").click()
                wait(p, "wind", data["toWind"][j])
        for name in ("film", "music", "fx", "film"):
            exclusive(p, name)
        p.locator("#old").click()
        p.wait_for_function("""()=>{
          const v=document.querySelector('#film');
          return v.currentSrc.endsWith('campus-master.mp4') && !v.paused &&
             !v.seeking && v.readyState>=2 && v.currentTime>0;
        }""")
        p.evaluate("document.querySelector('video').pause()")
        print("BOTH FILMS, PICTURE TIMESTAMPS AND ISOLATED TRACKS", flush=True)
    with offline(browser, PAGE, "#old-1723", phone=phone) as p:
        wait(p, "old", 1722, False)
        p.evaluate(OBSERVER)
        p.locator("#wind").click()
        wait(p, "wind", 1728)


if __name__ == "__main__":
    assert __debug__
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--browser", type=Path)
    cli.add_argument("--shots", type=Path)
    args = cli.parse_args()
    if args.shots:
        args.shots.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        b = pw.chromium.launch(
            headless=True,
            executable_path=args.browser,
            args=[
                "--disable-gpu",
                "--disable-background-networking",
                "--disable-dev-shm-usage",
            ],
        )
        try:
            for mobile in (False, True):
                check(b, args.shots, mobile)
        finally:
            b.close()
