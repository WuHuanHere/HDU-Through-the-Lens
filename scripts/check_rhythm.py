"""Verify the music and motion controls against the actual 24 fps player offline."""

import argparse
import json
from pathlib import Path

from check_axis_desk import DESK, GATE, SIZES, monitor, paint_twice, when_still
from check_viewer import ROOT, offline
from playwright.sync_api import sync_playwright


def desk(browser, shots, mobile):
    data = json.loads((ROOT / "data/metadata/xiasha76-rhythm.json").read_bytes())
    with offline(browser, DESK, "#film-F57237", phone=mobile) as p:
        when_still(p, "film", GATE)
        monitor(p)
        assert not p.locator("#rhythm").evaluate("d=>d.open")
        assert p.locator("#rhythm summary").is_visible()
        p.locator("#rhythm summary").click()
        assert p.locator("#beatGrid").is_visible()
        assert p.locator("#cutTicks").get_attribute("d").count("M") == 21
        for name in ("mixBars", "edgeBars", "flowBars"):
            assert p.locator("#" + name).get_attribute("d").count("M") == 192

        def read(frame):
            index = (frame - 56001) // 12
            row = data["beats"][index]
            assert p.locator("#beatSelect").input_value() == str(index + 1)
            assert p.locator("#beatScene").inner_text().startswith(row["shot"])
            assert (
                p.locator("#meterPosition").inner_text() == f"第 {index + 1} / 192 拍"
            )
            assert p.locator("#beatCursor").get_attribute("x") == str(index * 6)
            assert p.locator("#priorBeat").is_disabled() == (index == 0)
            assert p.locator("#nextBeat").is_disabled() == (index == 191)
            assert (
                abs(
                    float(p.locator("#beatPower").inner_text().split()[0]) - row["dbfs"]
                )
                <= 0.051
            )
            assert str(row["frame"]) in p.locator("#beatSelect").get_attribute(
                "aria-valuetext"
            )

        read(GATE)
        original = p.viewport_size
        p.evaluate("()=>document.fonts.ready")
        for width in SIZES:
            p.set_viewport_size({"width": width, "height": 860})
            paint_twice(p)
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth"), width
            assert p.locator("#beatChart").bounding_box()["width"] > 250
        p.set_viewport_size(original)
        paint_twice(p)
        if shots:
            p.locator("#rhythm").screenshot(
                path=shots / f"chart-{original['width']}.png"
            )
        for n in [56793, 57237, 57337, 57409, 57429, 57693, 57825]:
            p.locator(f'[data-stop="{n}"]').click()
            when_still(p, "film", n)
            read(n)
        # 8-second excerpt: moving back one beat must switch to the feature.
        p.locator('[data-source="seasons"]').click()
        when_still(p, "seasons", 57153)
        p.locator("#nextBeat").click()
        when_still(p, "seasons", 57165)
        read(57165)
        p.locator("#priorBeat").click()
        when_still(p, "seasons", 57153)
        p.locator("#priorBeat").click()
        when_still(p, "film", 57141)
        read(57141)
        p.locator('[data-source="shade"]').click()
        when_still(p, "shade", 57141)
        slider = p.locator("#beatSelect")
        for key, n in (
            ("Home", 56001),
            ("ArrowRight", 56013),
            ("End", 58293),
            ("ArrowLeft", 58281),
        ):
            slider.press(key)
            when_still(p, "shade", n)
            read(n)
        w = slider.bounding_box()["width"]
        slider.click(position={"x": w * 0.25 + 1, "y": 20})
        when_still(p, "shade", 56577)
        read(56577)
        p.locator("#mute").click()
        p.locator("#play").click()
        p.wait_for_function("Number(document.querySelector('#beatSelect').value)>50")
        p.locator("#play").click()
        p.wait_for_function("document.querySelector('#monitor').paused")
        paint_twice(p)
        read(int(p.locator("#frame").input_value()))
        p.locator("#rhythm summary").press("Space")
        assert not p.locator("#rhythm").evaluate("d=>d.open")
        assert p.locator("#monitor").evaluate("e=>e.paused")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser")
    parser.add_argument("--shots", type=Path)
    args = parser.parse_args()
    if args.shots:
        args.shots.mkdir(exist_ok=True, parents=True)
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
            for mobile in (False, True):
                desk(browser, args.shots, mobile)
        finally:
            browser.close()
    print("PASS 192 beats, 21 cuts, clip boundaries, mobile and desktop")


if __name__ == "__main__":
    main()
