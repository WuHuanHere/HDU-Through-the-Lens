"""Exercise the questionnaire offline. All test answers are synthetic and discarded."""

import argparse
import json
import tempfile
from pathlib import Path

from check_axis_desk import links, paint_twice
from check_viewer import ROOT, offline
from playwright.sync_api import sync_playwright

PAGE = "../docs/LANDMARKS-76.html"


def ready(page, index):
    page.wait_for_function("""() => {
      const p = document.querySelector('#photo');
      return !p.hidden && p.complete && p.naturalWidth > 0 && !document.querySelector('#pass').disabled;
    }""")
    assert page.locator("#counter").inner_text().startswith(f"第 {index} 张")
    assert page.locator("#fail").is_hidden()
    assert page.locator("#results").is_hidden()
    assert page.locator("#grid").inner_text() == ""
    assert page.locator("#meter .current").count() == 1
    assert page.locator("#back").is_disabled() == (index == 1)
    photo = page.locator("#photo")
    assert photo.get_attribute("alt") == f"校园反向取景，第 {index} 张"
    return Path(photo.get_attribute("src")).stem


def layout(page, shots, name):
    original = page.viewport_size
    for width in [320, 390, 740, 860, 861, 1024, 1440]:
        page.set_viewport_size({"width": width, "height": original["height"]})
        paint_twice(page)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (
            width
        )
        if shots and width == original["width"]:
            page.screenshot(path=shots / f"{name}-{width}.png")
    page.set_viewport_size(original)
    if shots and original["width"] != 390:
        paint_twice(page)
        page.screenshot(path=shots / f"{name}-{original['width']}.png")


def answers(page, all_unknown):
    order = []
    for i in range(1, 15):
        key = ready(page, i)
        assert key not in order
        order.append(key)
        field, submit = page.locator("#guess"), page.locator("#next")
        assert submit.is_disabled()
        if all_unknown or i == 3:
            page.locator("#pass").click()
            continue
        if i == 1:
            field.fill("    ")
            assert submit.is_disabled()
            field.fill("修改前")
            field.press("Enter")
            ready(page, 2)
            page.locator("#back").click()
            assert ready(page, 1) == key
            assert field.input_value() == "修改前"
        field.fill(f"   模拟<{i}>   ")
        assert submit.is_enabled()
        submit.click()
    page.locator("#results").wait_for()
    assert page.locator("#grid article").count() == 14
    assert page.locator("#trial").is_hidden()
    assert links(page) >= 28
    return order


def save(page, order, run):
    with tempfile.TemporaryDirectory() as destination:
        with page.expect_download() as download:
            page.locator("#save").click()
        file = download.value
        assert file.suggested_filename.endswith(".json")
        path = Path(destination) / "check.json"
        file.save_as(path)
        record = json.loads(path.read_text())
        assert record["edition"] == 76 and record["runInThisTab"] == run
        assert [x["view"] for x in record["entries"]] == order
        for i, entry in enumerate(record["entries"], 1):
            if run == 2 or i == 3:
                assert entry["answer"] == "" and entry["assessment"] == "未认出"
            else:
                assert entry["answer"] == f"模拟<{i}>"
                assert entry["assessment"] == ("看错了" if i == 1 else "不确定")
        file.delete()


def check(browser, phone, shots):
    with offline(browser, PAGE, phone=phone) as page:
        ready(page, 1)
        layout(page, shots, "trial")
        order = answers(page, all_unknown=False)
        assert page.locator("#save").is_disabled()
        assert page.locator("article").nth(2).locator("button").count() == 0
        first = page.locator("article").first
        assert "模拟<1>" in first.locator(".answer").inner_text()
        first.locator("button").first.click()
        first.locator("button").last.click()
        assert first.locator("button[aria-pressed=true]").inner_text() == "看错了"
        for tile in page.locator("article").all()[1:]:
            if tile.locator("button").count():
                tile.locator("button").nth(1).click()
        assert "不确定 12" in page.locator("#summary").inner_text()
        assert page.locator("#save").is_enabled()
        page.evaluate("window.scrollTo(0,0)")
        layout(page, shots, "results")
        save(page, order, 1)
        page.once("dialog", lambda d: d.dismiss())
        page.locator("#reset").click()
        assert page.locator("#save").is_enabled()
        page.once("dialog", lambda d: d.accept())
        page.locator("#reset").click()
        new = answers(page, all_unknown=True)
        assert sorted(order) == sorted(new)
        assert "未认出 14" in page.locator("#summary").inner_text()
        save(page, new, 2)
        page.reload()
        ready(page, 1)
        assert page.locator("#guess").input_value() == ""
        assert not page.evaluate("localStorage.length || sessionStorage.length")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser")
    parser.add_argument("--shots", type=Path)
    args = parser.parse_args()
    if args.shots:
        args.shots.mkdir(exist_ok=True, parents=True)
    # Confirm each linked camera actually has a destination in the portable book.
    book = (ROOT / "output/HDU-review-xiasha76.html").read_bytes()
    html = (ROOT / "docs/LANDMARKS-76.html").read_text()
    rows = json.loads(
        html.split('id="places" type="application/json">')[1].split("</script>")[0]
    )
    for row in rows:
        assert f'id="cam-{row[4]}"'.encode() in book, row[4]
    del book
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
                check(browser, phone, args.shots)
        finally:
            browser.close()
    print(
        "PASS desktop and mobile, 14 views, self-assessment, restart and temporary downloads"
    )


if __name__ == "__main__":
    main()
