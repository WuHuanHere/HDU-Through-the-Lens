"""Verify local launch navigation, labelled access to raw data and exact playback."""

import argparse
from pathlib import Path

from check_axis_desk import links, when_still
from check_native_desk import OBSERVER, display
from check_viewer import offline
from check_wind_desk76 import wait as wind_wait
from playwright.sync_api import sync_playwright

PAGE = "HDU-start-xiasha76.html"


def check(browser, folder, phone):
    with offline(browser, PAGE, phone=phone, timeout=35000) as p:
        assert links(p) >= 36
        assert (
            p.locator(".actions a").first.get_attribute("href")
            == "HDU-wind-xiasha76.html"
        )
        assert p.locator('a[href$="xiasha76-wind.blend"]').count() == 1
        assert p.locator('a[href$="xiasha76-cut-wind-frames.blend"]').count() == 1
        assert p.locator('a[href$="#span-F56985"]').count() == 1
        assert p.locator('a[href$="xiasha76-cut-4k.blend"]').count() == 1
        assert not p.locator("script").count()
        p.evaluate(
            "async()=>{await document.fonts.ready;for(const im of document.images)await im.decode()}"
        )
        assert (
            p.evaluate("Array.from(document.images,i=>i.naturalWidth)")
            == [1600] + [640] * 4
        )
        for w in (
            [320, 360, 390, 530] if phone else [1480, 1320, 1000, 860, 801, 800, 650]
        ):
            p.set_viewport_size({"width": w, "height": 850})
            result = p.evaluate("""()=> {
              const overlaps=[];
              for(const holder of document.querySelectorAll('nav,.links,.stillGrid,.actions')) {
                const list=Array.from(holder.querySelectorAll('a'),el=>el.getBoundingClientRect()).filter(r=>r.width);
                for (const a of list) for(const b of list) if(a!==b && a.left<b.right-1 &&
                  a.right>b.left+1 && a.top<b.bottom-1 && a.bottom>b.top+1) overlaps.push(a.x);
              }
              const title=document.querySelector('h1');
              return [document.documentElement.scrollWidth,innerWidth,overlaps,
                      title.offsetHeight<parseFloat(getComputedStyle(title).lineHeight)*1.2];
            }""")
            assert result == [w, w, [], True], result
            if folder and w in (390, 1320):
                p.screenshot(path=folder / f"start-{w}.png", full_page=True)
        target = 57723 if phone else 57464
        p.locator(f'.stillGrid [href$="F{target}"]').click()
        p.wait_for_url(f"**/HDU-axis-xiasha76.html?originals#master-F{target}")
        when_still(p, "master", target)
        p.evaluate(OBSERVER)
        p.locator("#sameFrame").click()
        display(p, target, True)
        p.keyboard.press("ArrowLeft")
        display(p, target - 1, True)
        p.locator("#scopeClose").click()
        when_still(p, "master", target)
        print("LOCAL ORIGINALS", target, target - 1, flush=True)
    with offline(browser, PAGE, phone=phone, timeout=35000) as p:
        if phone:
            p.locator('[href$="#wind-1729"]').click()
            wind_wait(p, "wind", 1728, False)
        else:
            p.locator(".actions a").first.click()
            wind_wait(p, "wind", 0, False)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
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
            for phone in (False, True):
                check(b, args.shots, phone)
        finally:
            b.close()
