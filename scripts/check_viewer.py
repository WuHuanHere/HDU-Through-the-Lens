"""Optional offline Chromium checks for the model/field viewers and film desk.

Run from the extracted root with Playwright and a browser supporting H.264.
No application permissions or local web server needed. Do not copy the
private field comparisons off the working machine.
"""

import argparse
import json
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import unquote, urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path.cwd().resolve()
OUT = ROOT / "output"


@contextmanager
def offline(browser, name, anchor="", *, phone=False, timeout=24000):
    errors = []
    w, h = (390, 844) if phone else (1320, 915)
    p = browser.new_page(
        viewport={"width": w, "height": h},
        locale="zh-CN",
        offline=True,
        is_mobile=phone,
        has_touch=phone,
    )
    p.set_default_timeout(timeout)
    p.on("pageerror", lambda e: errors.append(str(e)))

    def request(r):
        u = urlsplit(r.url)
        if u.scheme == "file":
            src = Path(unquote(u.path))
            if not src.is_file() or not src.resolve().is_relative_to(ROOT):
                errors.append(("missing local asset", src.name))
        elif u.scheme not in ("blob", "data"):
            errors.append(("external request", u.scheme))

    p.on("request", request)
    print("OPEN", name, anchor, w, flush=True)
    try:
        p.goto((OUT / name).as_uri() + anchor, wait_until="domcontentloaded")
        yield p
        assert not errors, errors[:4]
        print("PASS", name, anchor, w, flush=True)
    except Exception:
        print("ERRORS", errors[:4], flush=True)
        raise
    finally:
        p.close()


def layout(page, tag, photos=False):
    size = page.viewport_size
    for w in (1320, 850, 740, 390, 360, 320):
        page.set_viewport_size({"width": w, "height": 850})
        actual = page.evaluate("document.documentElement.scrollWidth")
        assert actual == w, (tag, w, actual)
        if not photos and options.shots and w in (1320, 390):
            page.screenshot(path=options.shots / f"{tag}-{w}.png")
    page.set_viewport_size(size)


def field(browser, private=False):
    name = "field" if private else "arbor"
    with offline(browser, f"HDU-{name}-xiasha73.html", "#C") as p:

        def images():
            return p.evaluate("""async ()=>{
              const results=[];
              for (const id of [1,2]) {
                const im=document.querySelector('#image'+id);
                await im.decode();
                if(!im.naturalWidth || im.src!==document.querySelector('#orig'+id).href)
                    throw Error("bad image "+id);
                results.push(im.getAttribute('src'));
              }
              return results;
            }""")

        initial = ["photo", "bare"] if private else ["bare", "cloud"]
        assert [p.locator("#" + k).input_value() for k in ("left", "right")] == initial
        assert p.locator("#tabs a").count() == 6
        assert (
            p.evaluate("""async()=>{for (const im of document.images) await im.decode();
                return document.images.length;}""")
            == 6
        )
        layout(p, name, private)
        seen = set()
        for letter in "ABCDEFA":
            p.locator(f'#tabs a[href="#{letter}"]').click()
            p.wait_for_selector(f'#plan [data-loc="{letter}"].active')
            assert p.locator("#index").inner_text().startswith(letter)
            choices = p.locator("#left option").evaluate_all("xs=>xs.map(o=>o.value)")
            expected = {"bare", "cloud", "dapple"}
            if private and letter != "F":
                expected.add("photo")
            assert set(choices) == expected
            for x in choices:
                p.locator("#left").select_option(x)
                assert p.locator("#right").input_value() != x
                src = images()
                assert src[0] != src[1]
                seen.update(src)
            p.locator("#wipe").click()
            assert p.locator("#range").is_visible()
            p.locator("#range").fill("23")
            p.locator("#switch").click()
            assert p.locator("#range").input_value() == "77"
            assert src[::-1] == images()
            p.locator("#pictures").scroll_into_view_if_needed()
            box = p.locator("#pictures").bounding_box()
            p.mouse.click(
                box["x"] + 0.41 * box["width"], box["y"] + 0.51 * box["height"]
            )
            assert abs(int(p.locator("#range").input_value()) - 41) <= 1
            p.locator("#reset").click()
            assert p.locator("#range").input_value() == "50"
            if letter == "C":
                layout(p, name + "-wipe", private)
            p.locator("#pair").click()
        assert len(seen) == (23 if private else 18)
        p.keyboard.press("ArrowLeft")
        p.wait_for_selector('#plan [data-loc="F"].active')
        p.keyboard.press("ArrowRight")
        p.wait_for_selector('#plan [data-loc="A"].active')
        p.locator('[data-loc="D"]').dispatch_event("click")
        p.wait_for_selector('#plan [data-loc="D"].active')
        images()
        print("SIX CAMERAS", len(seen), "IMAGES")
    with offline(browser, f"HDU-{name}-xiasha73.html", "#invalid", phone=True) as p:
        assert p.locator("#range").is_visible()
        assert p.locator("#index").inner_text().startswith("C")
        p.locator('#tabs a[href="#B"]').tap()
        p.wait_for_selector('#plan [data-loc="B"].active')
        p.locator("#pictures").tap()
        assert abs(int(p.locator("#range").input_value()) - 50) <= 1


def dual(p):
    # Observe compositor presentation, independently of the app's time display.
    p.evaluate("""()=>{
      const v=document.querySelector('#duo');
      const track=(t,meta)=>{window.observed=Math.round(meta.mediaTime*24);
          v.requestVideoFrameCallback(track);};
      v.requestVideoFrameCallback(track);
    }""")
    p.wait_for_function("()=>dual.readyState>=2 && !dual.seeking")
    assert p.evaluate("[dual.duration,dual.videoWidth,dual.videoHeight]") == [
        4,
        3840,
        1080,
    ]
    assert p.evaluate("film.paused && dual.paused && !byId('duoError').offsetWidth")

    def at(i):
        try:
            p.wait_for_function(
                """i=>dual.paused && !dual.seeking && dual.readyState>=2 &&
                Math.floor(24*dual.currentTime)===i && +seek.value===i && window.observed===i &&
                byId('frame').textContent.startsWith(String(i+57417))""",
                arg=i,
            )
        except Exception:
            print(
                "SEEK",
                i,
                p.evaluate(
                    "[dual.paused,dual.seeking,dual.currentTime,frame,window.observed,seek.value]"
                ),
            )
            raise

    p.locator("#next").click()
    at(1)
    p.locator("#back").click()
    at(0)
    p.locator("#seek").fill("95")
    at(95)
    p.locator("#seek").fill("47")
    at(47)
    p.locator("#back").click()
    at(46)
    p.keyboard.press("ArrowRight")
    at(47)
    p.keyboard.press("ArrowLeft")
    at(46)
    p.locator("#seek").fill("47")
    at(47)
    assert p.locator("#stage").is_visible()
    assert p.locator("#duoView").get_attribute("href").endswith("#duo-57464")
    assert p.evaluate("canvas.width") == 3840
    layout(p, "pair")

    # Compare actual pixels without granting file:// access to the page.
    def mode(kind):
        p.locator(f'[data-layout="{kind}"]').click()
        assert p.evaluate("canvas.width") == (3840 if kind == "pair" else 1920)
        return p.locator("#stage").screenshot()

    old = mode("old")
    new = mode("new")
    assert old != new
    wipe = mode("wipe")
    assert wipe not in (old, new)
    for value, expected in (("0", new), ("100", old)):
        p.locator("#cutLine").fill(value)
        assert p.locator("#stage").screenshot() == expected
    p.locator("#cutLine").fill("41")
    layout(p, "wipe")
    p.locator("#rate").select_option(".5")
    p.locator("#again").click()
    assert p.evaluate("dual.loop && dual.playbackRate===.5")
    p.locator("#seek").fill("90")
    at(90)
    p.locator("#play").click()
    p.wait_for_function(
        "()=>!dual.paused && frame>0 && frame<40 && dual.currentTime<1.7"
    )
    p.locator("#play").click()
    assert p.evaluate("dual.paused && film.paused")
    p.locator("#again").click()
    p.locator("#rate").select_option("1")
    p.locator("#seek").fill("84")
    at(84)
    p.locator("#play").click()
    p.wait_for_function("()=>dual.ended && frame===95 && dual.paused")
    p.locator("#play").click()
    p.wait_for_function("()=>!dual.paused && frame>0 && frame<40")
    p.locator("#start").click()
    p.wait_for_function(
        "()=>dual.paused && byId('desk').hidden && !byId('programme').hidden"
    )
    print("PAIR 96 FRAMES · SEEK, SPLIT, LOOP, RATE, END OK")


def screening(browser, private=False):
    name = "HDU-Through-the-Lens" + ("-private" if private else "") + ".html"
    with offline(browser, name, "#film-D13") as p:
        p.wait_for_function(
            "()=>film.readyState>=2&&!film.seeking&&film.currentTime===48"
        )
        assert p.evaluate("film.paused && film.duration===96 && film.videoWidth===1920")
        assert p.locator("#now").input_value() == "D13"
        assert (
            p.locator("#route").get_attribute("href") == "HDU-review-xiasha74.html#D13"
        )
        assert p.locator("#direct").get_attribute("href").startswith("xiasha74-sky/")
        assert p.locator("#filmView").get_attribute("href").endswith("#frame-57153")
        assert p.locator("#route").get_attribute("href").endswith("#D13")
        desk = p.locator(".deck a").evaluate_all(
            "els=>els.map(a=>a.getAttribute('href'))"
        )
        assert (
            desk
            == [
                "HDU-inspect-xiasha74.html",
                "HDU-field-xiasha73.html#C",
                "HDU-inspect-xiasha73-draft.html",
                "HDU-inspect-xiasha72.html",
                "compare-65-68/xiasha74.html",
                "compare-65-68/xiasha72.html",
                "HDU-pixels-xiasha74-original-campus.html",
                "HDU-pixels-xiasha72-original-motion.html",
            ]
            * private
        )
        layout(p, "screening", private)
        p.locator("#links").evaluate("el=>el.scrollIntoView({block:'start'})")
        p.evaluate(
            "async()=>{for(const im of document.images){im.loading='eager';await im.decode()}}"
        )
        layout(p, "links", private)
        p.evaluate("scrollTo(0,0)")
        p.locator("#quality").select_option(index=1)
        p.wait_for_function("""()=>film.videoWidth===3840 && film.readyState>=2 &&
            !film.seeking && film.currentTime===48 && film.paused""")
        assert p.locator("#direct").get_attribute("href").endswith("3840.mp4")
        assert (
            p.locator("#route").get_attribute("href") == "HDU-review-xiasha72.html#D13"
        )
        p.locator("#quality").select_option(index=2)
        p.wait_for_function(
            "()=>film.videoWidth===1920 && !film.seeking && film.currentTime===48 && film.readyState>=2"
        )
        assert "xiasha72-sky/" in p.evaluate("film.currentSrc")
        p.locator("#quality").select_option(index=0)
        p.wait_for_function(
            """()=>film.videoWidth===1920 && !film.seeking && film.currentTime===48
            && film.readyState>=2 && film.currentSrc.includes('xiasha74-sky/')"""
        )
        assert (
            p.locator("#route").get_attribute("href") == "HDU-review-xiasha74.html#D13"
        )
        assert p.locator("#now option").count() == 21
        for i in range(1, 22):
            shot = f"D{i:02}"
            t = int(p.locator(f'#now option[value="{shot}"]').get_attribute("data-sec"))
            p.locator("#now").select_option(shot)
            p.wait_for_function(
                """t=>!film.paused && !film.seeking && film.readyState>=2 &&
                film.currentTime>=t && film.currentTime<t+1.5""",
                arg=t,
            )
            p.evaluate("film.pause()")
            assert p.locator("#route").get_attribute("href").endswith("#" + shot)
        p.locator('[data-time="59"]').click()
        p.wait_for_function(
            "()=>!film.paused && film.currentTime>59 && film.currentTime<61"
        )
        p.locator("#change").click()
        p.wait_for_selector("#desk")
        dual(p)
        for f in (56001, 57417, 57512, 57693, 57825, 58304):
            p.evaluate("f=>{location.hash='film-F'+f}", f)
            p.wait_for_function(
                """f=>film.paused && !film.seeking && film.readyState>=2 &&
                    Math.floor(film.currentTime*24)===f-56001 &&
                    byId('filmView').hash==='#frame-'+f""",
                arg=f,
            )
            assert p.locator("#filmFrame").inner_text() == f"第 {f} 帧"
            assert p.locator("#matchDuo").is_visible() == (57417 <= f <= 57512)
            assert p.locator("#previousFrame").is_disabled() == (f == 56001)
            assert p.locator("#nextFrame").is_disabled() == (f == 58304)
        p.evaluate("""()=>{
          const observe=(t,meta)=>{window.shown=Math.round(meta.mediaTime*24)+56001;
            film.requestVideoFrameCallback(observe)};
          film.requestVideoFrameCallback(observe);
          location.hash="film-F57416";
        }""")
        p.wait_for_function("()=>window.shown===57416 && !film.seeking")
        for delta, f, code in [
            (1, 57417, "00:59:00"),
            (-1, 57416, "00:58:23"),
            (1, 57417, "00:59:00"),
            (1, 57418, "00:59:01"),
        ]:
            p.locator("#nextFrame" if delta == 1 else "#previousFrame").click()
            p.wait_for_function(
                """f=>window.shown===f && !film.seeking && film.paused &&
                byId("filmView").hash==="#frame-"+f""",
                arg=f,
            )
            assert p.locator("#timecode").inner_text() == code
        p.locator("#matchDuo").click()
        p.wait_for_function("""()=>window.observed===1 && !dual.seeking && dual.paused &&
            !byId("desk").hidden && byId("matchFilm").hash==="#film-F57418" """)
        p.locator("#next").click()
        p.wait_for_function("()=>window.observed===2 && !dual.seeking")
        p.locator("#matchFilm").click()
        p.wait_for_function("""()=>window.shown===57419 && film.paused && !film.seeking &&
            !byId("programme").hidden && byId("timecode").textContent==="00:59:02" """)
        for f in (57417, 57464, 57512):
            p.evaluate("f=>{location.hash='duo-'+f}", f)
            p.wait_for_function(
                """f=>dual.paused && !dual.seeking && dual.readyState>=2 &&
                  window.observed===f-57417 && byId('duoView').hash==='#duo-'+f &&
                  !byId('desk').hidden && frame===f-57417""",
                arg=f,
            )
        assert p.locator(".error:visible").count() == 0
    with offline(browser, name, "#duo-57464", phone=True) as p:
        p.wait_for_function("()=>dual.readyState>=2 && !dual.seeking")
        assert p.evaluate("canvas.width===1920 && layout==='wipe'")
        assert p.evaluate("frame===47 && Math.floor(24*dual.currentTime)===47")
        p.locator("#next").tap()
        p.wait_for_function("()=>!dual.seeking && frame===48 && dual.currentTime>0")
        p.locator("#start").tap()
        p.wait_for_selector("#programme")
        assert p.evaluate("film.paused && dual.paused")


def places(browser):
    name = "../docs/places.html"
    for phone in (False, True):
        with offline(browser, name, phone=phone) as p:
            if not phone:
                layout(p, "views-start")
            p.locator("#choose").click()
            p.locator("#setB" if phone else "#setA").click()
            odd = "<img src=missing.png> 角度 & 校区"
            expected = []
            for i in range(12):
                p.wait_for_selector("#pass:enabled")
                assert p.locator("#count").inner_text().startswith(f"{i + 1:02d}")
                assert p.locator("#cards *").count() == 0
                assert (
                    p.locator("#photo").get_attribute("alt") == f"第 {i + 1} 处校园取景"
                )
                assert p.locator("#next").is_disabled()
                expected.append(p.locator("#photo").get_attribute("src"))
                if i == 0:
                    p.locator("#reply").fill("   ")
                    assert p.locator("#next").is_disabled()
                    p.locator("#reply").fill(odd)
                    p.locator("#reply").press("Enter")
                elif i == 1:
                    p.locator("#prev").click()
                    p.wait_for_selector("#pass:enabled")
                    assert p.locator("#reply").input_value() == odd
                    p.locator("#next").click()
                    p.wait_for_selector("#pass:enabled")
                    assert p.locator("#photo").get_attribute("src") == expected[1]
                    p.locator("#pass").click()
                elif i % 2:
                    p.locator("#pass").click()
                else:
                    if i == 2 and not phone:
                        layout(p, "views-image")
                    p.locator("#reply").fill(f"区域 {i}")
                    p.locator("#next").click()
            p.wait_for_selector("#cards li")
            assert len(set(expected)) == 12
            assert p.locator("#cards li").count() == 12
            assert p.locator("#cards img").count() == 12
            assert odd in p.locator(".given").first.inner_text()

            def decoded():
                return p.evaluate("""async()=>{
                    const photos=[...document.querySelectorAll("#cards img")];
                    for(const img of photos)await img.decode();
                    return photos.map(im=>im.getAttribute("src"));
                }""")

            assert decoded() == expected
            p.locator("#cards button").evaluate_all("btns=>btns.forEach(x=>x.click())")
            assert len(set(decoded() + expected)) == 24
            p.locator("#cards button").evaluate_all("btns=>btns.forEach(x=>x.click())")
            assert decoded() == expected
            for i in range(0, 12, 2):
                p.locator("#cards select").nth(i).select_option("1" if i < 6 else "2")
            assert "认出地点 3" in p.locator("#summary").inner_text()
            assert "只认出片区 3" in p.locator("#summary").inner_text()
            if not phone:
                layout(p, "views-check")
            with p.expect_download() as event:
                p.locator("#save").click()
            download = event.value
            doc = json.loads(download.path().read_text())
            assert doc["group"] == ("B" if phone else "A")
            assert doc["edition"] == "xiasha73" and len(doc["answers"]) == 12
            assert doc["answers"][0]["response"] == odd
            assert [x["image"] for x in doc["answers"]] == [
                Path(x).name for x in expected
            ]
            assert sum(x["assessment"] == "没认出" for x in doc["answers"]) == 6
            download.delete()
            p.once("dialog", lambda d: d.accept())
            p.locator("#repeat").click()
            p.wait_for_selector("#pass:enabled")
            assert p.locator("#reply").input_value() == ""
            assert p.locator("#photo").get_attribute("src") not in expected
            assert p.locator("#cards li").count() == 0
            p.reload()
            p.wait_for_selector("#start")
            assert p.locator("#photo").get_attribute("src") is None
            p.locator("#start").click()
            p.wait_for_selector("#pass:enabled")
            assert p.locator("#reply").input_value() == ""
            print("24 CAMERA ANGLES · SYNTHETIC RESPONSES ONLY")


def library(browser, page="HDU-library-xiasha74.html", *, trial=False):
    """Check both high-resolution plates, comparison extremes and direct entry."""
    for phone in (False, True):
        with offline(browser, page, "#bad", phone=phone) as p:

            def loaded(key):
                p.wait_for_function(
                    """key=>el('choose').value===key && el('status').hidden &&
                    a.naturalWidth>0 && (!mode||b.naturalHeight===a.naturalHeight)""",
                    arg=key,
                )
                p.wait_for_function(
                    """()=>{const r=stage.getBoundingClientRect(),v=viewer.getBoundingClientRect();
                    return Math.abs(r.width/r.height-a.naturalWidth/a.naturalHeight)<.001 &&
                      r.height<=v.height+1 && r.width<=v.width+1}"""
                )
                assert p.locator("#rail a[aria-current]").count() == 1
                assert (
                    p.locator("#related")
                    .get_attribute("href")
                    .startswith("HDU-review-xiasha74.html#")
                )
                if key == "light" or "-" in key:
                    assert p.evaluate("Math.max(a.naturalHeight,a.naturalWidth)") == (
                        1080 if trial else 3840
                    )

            loaded("StudySouth-sun")
            layout(p, "library")
            p.locator("#prev").click()
            loaded("EastLine-sun")
            assert p.locator("#related").get_attribute("href").endswith("#D09")
            p.locator("#next").click()
            loaded("StudySouth-sun")
            for key in p.evaluate("picks"):
                p.locator("#choose").select_option(key)
                loaded(key)
            p.locator("#light").click()
            loaded("light")
            assert p.evaluate("mode===1 && !b.hidden && a.src!==b.src")
            assert p.evaluate(
                "a.src.includes('StudySouth-sun') && b.src.includes('StudySouth-blue')"
            )
            if not phone:
                layout(p, "light")
            r = p.locator("#stage").bounding_box()
            for point in (0.18, 0.83):
                p.mouse.move(r["x"] + r["width"] * 0.5, r["y"] + r["height"] * 0.5)
                p.mouse.down()
                p.mouse.move(r["x"] + r["width"] * point, r["y"] + r["height"] * 0.5)
                p.mouse.up()
                assert abs(int(p.locator("#slider").input_value()) - 100 * point) < 2
            for value, command in ((100, "End"), (0, "Home")):
                p.locator("#slider").press(command)
                assert (
                    p.evaluate("+slider.value") == value
                    and p.locator("#division").is_hidden()
                )
            p.locator("#history").click()
            loaded("Library25")
            if not phone:
                layout(p, "registered")
            for key in p.evaluate("views"):
                p.locator('#rail a[href="#' + key + '"]').click()
                loaded(key)
                assert p.evaluate(
                    "mode===2 && a.src.includes('xiasha73/') && b.src.includes('xiasha74/')"
                )
                assert (
                    p.locator("#related").get_attribute("href").endswith("#cam-" + key)
                )
            p.locator("#pictures").click()
            loaded("EastLine-sun")
            p.evaluate("location.hash='GlassEye-sun'")
            loaded("GlassEye-sun")
            p.reload()
            loaded("GlassEye-sun")
            assert p.evaluate("!mode && b.hidden && !b.getAttribute('src')")


def review(browser, private=False):
    """Verify that hidden-map and visible-map links follow the decoded film."""
    name = "inspect" if private else "review"
    url = "HDU-walk-xiasha74.html#"
    with offline(browser, f"HDU-{name}-xiasha74.html", "#D13", timeout=35000) as p:
        walk = p.locator("#walkFromFrame")
        assert walk.get_attribute("href") == url + "frame-57153"
        assert walk.get_attribute("target") == "_blank"
        assert "noopener" in walk.get_attribute("rel").split()
        assert p.locator("section[id^=cam-]").count() == 86
        assert p.locator(".fieldPair").count() == 21 * private
        assert p.locator("img.reference").count() == 86 * private
        assert p.locator("#levels tbody tr").count() == 21
        links = p.locator(".visits a").evaluate_all(
            "els=>els.map(a=>a.getAttribute('href'))"
        )
        assert set(links) == {
            url + key
            for key in (
                "StepsWalk",
                "StudySeat",
                "VineInside",
                "EastGate",
                "Lake",
                "frame-57727",
            )
        }
        p.locator("#D17").click()
        assert walk.get_attribute("href") == url + "frame-57585"
        p.evaluate("""()=>{
          const v=document.querySelector("#film");
          const seen=(_,f)=>{window.observed=56001+Math.round(f.mediaTime*24);
              v.requestVideoFrameCallback(seen)};
          v.requestVideoFrameCallback(seen);
          // Keep this offline test in one tab. The production click handler runs first.
          document.querySelector("#walkFromFrame").addEventListener("click",e=>{
            e.preventDefault();window.launch=e.currentTarget.hash;
          });
        }""")

        def at(frame):
            p.wait_for_function(
                """n=>{
              const v=document.querySelector("#film");
              return v.paused && !v.seeking && v.readyState>=2 && window.observed===n &&
                document.querySelector("#walkFromFrame").hash==="#frame-"+n &&
                (document.querySelector("#cameraSide").hidden ||
                 Number(document.querySelector("#liveNumber").textContent)===n);
            }""",
                arg=frame,
            )

        def seek(frame):
            p.locator("#index").fill(str(frame))
            p.locator("#seek [type=submit]").click()
            at(frame)

        assert p.locator("#cameraSide").is_hidden()
        seek(57727)
        p.locator("#prevFrame").click()
        at(57726)
        p.locator("#nextFrame").click()
        at(57727)
        p.locator("#traceToggle").click()
        assert p.locator("#cameraSide").is_visible()
        at(57727)
        seek(58304)
        assert p.locator("#liveLabel").inner_text().startswith("D21")
        seek(56001)
        assert p.locator("#liveLabel").inner_text().startswith("D01")
        seek(56916)
        layout(p, "review-walk", private)
        p.locator("#traceToggle").click()
        seek(57464)
        p.locator("#watch").click()
        p.wait_for_function("""()=>{
          const v=document.querySelector("#film");
          return !v.paused && window.observed>57420 && window.observed<57464 &&
             document.querySelector("#walkFromFrame").hash==="#frame-"+window.observed
        }""")
        walk.click()
        p.wait_for_function('document.querySelector("#film").paused && !!window.launch')
        assert p.evaluate("""()=>{
            const n=56001+Math.floor(document.querySelector("#film").currentTime*24+1e-6);
            return n>=57417 && n<=57512 && window.launch==="#frame-"+n;
        }""")


def pixels(browser):
    """Read the native field plus both verified atlases for every chapter."""
    for phone in [False, True]:
        with offline(
            browser, "HDU-pixels-xiasha74-original-campus.html", "#57693", phone=phone
        ) as p:
            p.emulate_media(reduced_motion="reduce")
            p.wait_for_function("()=>!!(src&&dst)&&!el('outline').hidden")
            assert p.evaluate(
                "[data.width,data.height,data.count,data.paired,shots.length]"
            ) == [1920, 1080, 528, 528, 21]
            assert p.locator("#number").inner_text() == "57693"
            layout(p, "pixels", phone)
            for i in [16, 14] if phone else range(21):
                p.locator("#pick").select_option(str(i))
                p.wait_for_function(
                    "i=>current===i&&!!(src&&dst)&&!el('outline').hidden", arg=i
                )
                assert p.evaluate(
                    "src.naturalWidth===1920 && dst.naturalHeight===1080 && shot().loop.count===shot().frames.length"
                )
                p.locator("#play").click()
                p.wait_for_function(
                    "()=>dialog.open&&tiles.length===2&&!el('transport').hidden"
                )
                assert p.evaluate(
                    "slot===0&&!following&&tiles.every(t=>t.naturalWidth===3456)"
                )
                p.locator("#back").click()
                assert p.evaluate("slot===shot().loop.count-1")
                if i == 16:
                    p.locator("#follow").click()
                    p.wait_for_function("()=>following&&tiles.length===2&&slot===47")
                    p.locator("#forward").click()
                    assert p.evaluate("slot===0&&following")
                    p.locator("#run").click()
                    p.wait_for_function("()=>slot>2")
                    p.locator("#run").click()
                    assert p.evaluate("handle===null")
                    p.locator("#fixed").click()
                    p.wait_for_function("()=>!following&&tiles.length===2")
                    layout(p, "shoulder", phone)
                target = p.evaluate("shot().loop.first+slot")
                p.locator("#reveal").click()
                p.wait_for_function(
                    "n=>!dialog.open&&!!(src&&dst)&&+el('number').textContent===n",
                    arg=target,
                )
                assert (
                    p.locator("#raw").get_attribute("href").endswith(f"/{target}.png")
                )
                assert "xiasha74-post-1920" in p.locator("#post").get_attribute("href")
                print("LOOP", i + 1, target, flush=True)


def moves(browser):
    """Check the installed 65/68 comparison and the same-time 72/74 pairing."""
    with offline(browser, "compare-65-68/xiasha74.html", "#72-D11") as p:

        def ready():
            p.wait_for_function("()=>videos.every(v=>v.readyState>=2&&!v.seeking)")
            assert not p.locator("#alert").inner_text()
            return p.evaluate("videos.map(v=>Math.floor(v.currentTime*24+.0001))")

        times = ready()
        assert times[0] == times[1] and p.evaluate(
            "cuts[0].version===72&&cuts[1].version===74&&idx===11"
        )
        assert (
            p.locator("#book").get_attribute("href")
            == "../HDU-review-xiasha74.html#D11"
        )
        layout(p, "same-time")
        for i in range(22):
            p.locator("#pair").select_option(str(i))
            times = ready()
            assert times[0] == times[1]
            p.locator("#forward").click()
            assert ready() == [n + 1 for n in times]
        p.locator("#pair").select_option("17")
        p.get_by_role("button", name="蹬地", exact=True).click()
        assert ready() == [1692, 1692]
        p.locator("#ver68").click()
        assert ready()[1] == 1692
        assert p.locator("#label0").inner_text().startswith("D19")
        p.locator("#pair").select_option("13")
        assert p.locator("#ver65").is_disabled()
        p.get_by_role("button", name="冬", exact=True).click()
        assert ready()[1] == 57338 - 56001
        p.locator("#ver72").click()
        assert ready() == [57338 - 56001] * 2
        p.locator("#pair").select_option("18")
        p.locator("#ver65").click()
        assert ready() == [1264, 1824]
        assert p.locator("#pair option").count() == 17
        assert "49265.png" in p.locator("#anchor a").first.get_attribute("href")
        p.locator("#sound").select_option("1")
        assert p.evaluate("videos.map(v=>v.muted)") == [True, False]
        p.locator("#play").click()
        p.wait_for_function("()=>videos[1].currentTime*24>1830")
        p.locator("#play").click()
        frame = ready()[1]
        assert p.evaluate("videos.every(v=>v.paused)")
        p.locator("#ver72").click()
        assert ready() == [frame, frame]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "page",
        choices=[
            "field",
            "screening",
            "places",
            "library",
            "review",
            "all",
            "pixels",
            "moves",
        ],
    )
    ap.add_argument("--private", action="store_true")
    ap.add_argument("--browser", type=Path)
    ap.add_argument("--shots", type=Path)
    options = ap.parse_args()
    if not __debug__:
        raise SystemExit("Enable Python assertions")
    if options.shots:
        options.shots.mkdir(exist_ok=True, parents=True)
    with sync_playwright() as pw:
        b = pw.chromium.launch(
            headless=True,
            executable_path=options.browser,
            args=[
                "--disable-gpu",
                "--disable-background-networking",
                "--disable-dev-shm-usage",
            ],
        )
        print("CHROMIUM", b.version, flush=True)
        if options.page in ("library", "all"):
            library(b)
        if options.page in ("places", "all"):
            places(b)
        for label, check in (("pixels", pixels), ("moves", moves)):
            if options.page == label or (options.private and options.page == "all"):
                check(b)
        for private in [False, True] if options.private else [False]:
            for key, test in [
                ("field", field),
                ("screening", screening),
                ("review", review),
            ]:
                if options.page in ("all", key):
                    test(b, private)
        b.close()
