"""Test the offline screening page against presented video frames in Chromium.

Run from a restored project with --profile daybreak, Playwright and an H.264
browser. Requires no production data, server or network access.
"""

import argparse
from pathlib import Path
from urllib.parse import unquote, urlsplit

from check_viewer import ROOT, offline
from check_wind_desk76 import OBSERVER, exclusive
from playwright.sync_api import sync_playwright

PAGE = "HDU-daybreak-xiasha76.html"
READY = """([i, presented])=>{
  const byId = id => document.getElementById(id), v=byId("film");
  const s=JSON.parse(byId("data").textContent).chapters.find(x=>x.start<=i&&i<x.stop);
  const fmt = [Math.floor(i/1440),Math.floor(i/24)%60,i%24].map(v=>String(v).padStart(2, "0")).join(":");
  const active=document.querySelectorAll('.shot[aria-current="true"]');
  return v.readyState>=2 && !v.seeking && v.paused && v.videoWidth===1920 && v.videoHeight===1080 &&
    Math.abs(v.duration-96)<.001 && Math.abs(v.currentTime*24-i)<.1 &&
    (!presented || v.observed?.[1]===i) && byId("seek").valueAsNumber===i &&
    byId("clock").hash==="#frame-"+(i+1) && byId("clock").textContent===fmt &&
    byId("position").textContent==="剪辑 "+(i+1)+"　/　"+s.key+" · F"+(s.stage[0]+i-s.start) &&
    byId("chapter").textContent===s.label && active.length===1 && active[0].innerText.includes(s.label) &&
    byId('prev').disabled===(s.start===0) && byId('next').disabled===(s.stop===2304) &&
    byId("fault").hidden;
}"""


def ready(p, i, presented=True):
    try:
        p.wait_for_function(READY, arg=[i, presented], timeout=9500)
    except Exception:
        print(
            "EXPECTED",
            i,
            p.evaluate("""() => {
            const v=document.querySelector("video");
            return [v.readyState, v.error?.message,v.currentTime*24,v.observed?.[1],
                    document.querySelector('#position').textContent, document.querySelector('#clock').hash,
                    document.querySelector('#chapter').textContent];
        }"""),
            flush=True,
        )
        raise


def layout(p, phone, images):
    size = p.viewport_size
    p.evaluate("() => Promise.all([...document.images].map(i=>i.decode()))")
    assert p.locator(".shot img").count() == 22
    for w in (
        [390, 320, 360, 480, 530]
        if phone
        else [1440, 1320, 1100, 1060, 950, 931, 930, 891, 890, 700, 591]
    ):
        p.set_viewport_size({"width": w, "height": 905})
        assert p.evaluate("""async () => {
            await document.fonts.ready;
            const root=document.documentElement;
            const video=document.querySelector("video").getBoundingClientRect();
            return root.scrollWidth<=innerWidth && video.width>=innerWidth*.60 &&
              [...document.images].every(i=>i.naturalWidth===192 && i.naturalHeight===108) &&
              Math.abs(video.width/video.height-16/9)<.01;
        }"""), w
        if images and w in (390, 1320):
            p.screenshot(path=images / f"daybreak-{w}.png", full_page=True)
    p.set_viewport_size(size)


def inspect(browser, phone, images):
    with offline(browser, PAGE, phone=phone, timeout=25000) as p:
        ready(p, 0, False)
        p.evaluate(OBSERVER)
        layout(p, phone, images)
        data = p.locator("#data").evaluate("e=>JSON.parse(e.textContent)")
        assert (data["total"], data["fps"]) == (2304, 24)
        assert len(data["chapters"]) == 22
        for url in p.locator("a[href]").evaluate_all("a=>a.map(b=>b.href)"):
            item = urlsplit(url)
            f = Path(unquote(item.path))
            assert (
                item.scheme == "file"
                and f.is_file()
                and f.resolve().is_relative_to(ROOT)
            ), url
        for j, item in enumerate(data["chapters"][1:], 1):
            p.locator(".shot").nth(j).click()
            ready(p, item["start"])
            p.keyboard.press("ArrowLeft")
            ready(p, item["start"] - 1)
            p.keyboard.press("ArrowRight")
            ready(p, item["start"])
        for i in (1237, 1699, 1729):
            button = p.locator(f'[data-frame="{i + 1}"]')
            button.click()
            ready(p, i)
            assert button.get_attribute("aria-pressed") == "true"
        p.locator("#align").click()
        p.wait_for_function("""() => [...document.querySelectorAll("audio")].every(v=>
            v.paused && !v.seeking && Math.abs(v.currentTime*24-1729)<.01)""")
        p.locator("#prev").click()
        ready(p, 1489)
        p.locator("#next").click()
        ready(p, 1591)
        p.locator("#seek").focus()
        p.keyboard.press("End")
        ready(p, 2303)
        p.keyboard.press("Home")
        ready(p, 0)
        for name in ("film", "music", "fx", "mix", "film"):
            exclusive(p, name)
        p.wait_for_function("() => document.querySelector('#seek').valueAsNumber >= 3")
        print(
            "PASS 21 cuts both sides, 3 cues, keyboard, solo and alignment", flush=True
        )
    with offline(browser, PAGE, "#frame-1238", phone=phone) as p:
        ready(p, 1237, False)
        p.evaluate(OBSERVER)
        p.evaluate("location.hash='H15'")
        ready(p, 1405)


if __name__ == "__main__":
    assert __debug__
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--browser", type=Path)
    cli.add_argument("--shots", type=Path)
    args = cli.parse_args()
    if args.shots:
        args.shots.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=True,
            executable_path=args.browser,
            args=[
                "--disable-gpu",
                "--disable-background-networking",
                "--disable-dev-shm-usage",
            ],
        )
        try:
            for phone in (False, True):
                inspect(browser, phone, args.shots)
        finally:
            browser.close()
