"""Exercise an actual local model in offline Chromium with optional Playwright.

The software renderer also works on hosts without the original GPU. Keeps at
most one page alive at a time. The disabled-WebGL case checks the fallback.
Use --shots in a private scratch directory to inspect selected views by eye.
"""

import argparse
import base64
import hashlib
import json
import math
import time
from pathlib import Path

from check_viewer import OUT, offline
from playwright.sync_api import Error as BrowserError
from playwright.sync_api import sync_playwright
from walk_edition import EDITION, V

WALK = OUT / f"HDU-walk-{V}.html"
PRESETS = {73: 40, 74: 49, 76: 83}[EDITION]
EAST = (1101, 24653, [1101, 1770, 2950, 5460, 9820, 13000, 20000])
WEST = (26001, 47716, [26001, 36300, 39800, 46410, 47716])


def loaded(page):
    page.wait_for_function("()=>ui('splash').hidden || ui('progress').hidden")
    assert page.locator("#splash").is_hidden(), page.locator("#info").inner_text()
    assert page.evaluate("""()=>renderer.loaded && renderer.stat.triangles>0 &&
        renderer.model.length===data.counts.groups &&
        data.surfaces.layers.length===9 && data.film.frames.length===2304 &&
        data.contact.schema===2 && renderer.receiving &&
        !document.querySelector('.packet,.grain,#survey,#deck,#relief,#sunMap,[id^="lit-"]') &&
        !renderer.gl.getError()""")
    assert page.evaluate("data.places.length") == PRESETS
    if EDITION == 76:
        assert page.locator("#places optgroup").count() == 11
        assert page.locator("#places optgroup option").count() == PRESETS
        assert page.evaluate("""()=>{
            const byName = key=>data.places.find(v=>v.key===key);
            const east=byName('OneShade'),west=byName('UnderSouth');
            return east.label.startsWith('信仁楼') && east.camera[0]>0 &&
              west.label==='信义楼 · 南廊' && west.camera[0]<0 &&
              data.places.every(v=>{
                const option=fields.querySelector('option[value="'+v.key+'"]');
                return option.text===v.label && option.parentElement.label===v.region;
              });
        }""")
    assert page.evaluate("data.name") == V + "-explore"


def within(page, selectors):
    """Visible controls remain in bounds and separate on touch and desktop."""
    view = page.viewport_size
    items = page.evaluate(
        """s=>Array.from(document.querySelectorAll(s),el=>{
        const {left,top,right,bottom}=el.getBoundingClientRect();
        return [el.id||el.dataset.mode,left,top,right,bottom];
    }).filter(([,x,y,u,v])=>x<u && y<v)""",
        selectors,
    )
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
    assert items
    for i, (key, x, y, r, b) in enumerate(items):
        assert min(x, y, view["width"] - r, view["height"] - b) >= -1, (items[i], view)
        for other, a, c, u, v in items[:i]:
            overlap = min(min(r, u) - max(x, a), min(b, v) - max(y, c))
            assert overlap <= 1, (key, other, view, overlap)


def layout(page):
    if page.evaluate("!!active.native"):
        within(page, "#cue, #campus, #credit")
        within(page, "#cue > *")
        width, height = page.evaluate("""()=>{
            const r=campus.getBoundingClientRect();
            return [r.width,r.height];
        }""")
        assert width > 180 and abs(width - height * 16 / 9) < 0.2, (width, height)
    else:
        within(page, "#header,#utilities,#guide,#actions,#compass,#atlasOpen,#pad")
        within(page, "#chrome button, #chrome select, #scrub,#position,#pad")


def stationary(page):
    page.wait_for_function("""()=>!paintRequest && !playing && !pressed.size &&
        !touch.size && !stick.some(Boolean) && renderer.stat.triangles>0""")
    assert not page.evaluate("renderer.gl.getError()")


def save(page, results, name):
    stationary(page)
    state = page.evaluate(
        "()=>({mode,eye:active.eye,frame:active.native,...renderer.stat})"
    )
    assert state["triangles"] > 0 and min(state["width"], state["height"]) > 80
    results["views"][name] = state
    if options.shots:
        page.screenshot(path=options.shots / (results["case"] + "-" + name + ".png"))
    print(name, state["mode"], state["triangles"], flush=True)


def landmarks(page, results):
    """Exercise each direct entry from the actual menu and save contact prints."""
    page.set_viewport_size({"width": 960, "height": 540})
    page.locator("#unlock").click()
    stationary(page)
    views = page.evaluate("data.places")
    assert len({item["key"] for item in views}) == PRESETS
    for item in views:
        key = item["key"]
        page.locator("#places").select_option(key)
        save(page, results, key)
        state = results["views"][key]
        assert state["mode"] in ("fly", "walk") and not state["frame"]
        assert state["eye"][:2] == item["camera"][:2]
        assert abs(state["eye"][2] - item["camera"][2]) < 0.91
        assert page.locator("#station").text_content() == item["label"]
        if key == "Lake":
            assert state["reflected"] > 0


def goto_hash(page, key, test):
    page.evaluate("key=>location.hash=key", key)
    page.wait_for_function("()=>" + test)
    stationary(page)


def film(page, results, phone):
    """Exercise cut boundaries, banked views, round trips, and invalid cues."""
    assert page.evaluate("active.native===56001 && active.eye[1]<data.floor.y")
    save(page, results, "opening")
    layout(page)
    page.locator("#cueMap").click()
    assert page.locator("#point").input_value() == "56001"
    page.locator("#dismiss").click()
    start = page.evaluate("active.eye.slice()")
    if phone:
        page.locator("#unlock").tap()
    else:
        page.keyboard.press("Space")
    stationary(page)
    assert page.evaluate("active.native===0 && !active.bank && mode==='fly'")
    assert page.evaluate("active.eye") == start
    if not phone:
        page.keyboard.down("e")
        page.wait_for_function("z=>active.eye[2]>z", arg=start[2])
        page.keyboard.up("e")
        stationary(page)
        assert page.evaluate("active.eye.slice(0,2)") == start[:2]
    page.locator("#help").click()
    page.locator("#returnToCue").click()
    page.wait_for_function("()=>active.native===56001 && !hand.open")
    assert page.evaluate("active.eye") == start

    focus = [("frame", 57727), ("duo", 57464), ("frame", 58304)]
    if EDITION == 76:
        focus.extend(("frame", n) for n in (57152, 57153, 57237, 57280, 57344, 57345))
    if not phone:
        focus += [("duo", 57417), ("duo", 57512), ("frame", 57882)]
    for key, n in focus:
        goto_hash(page, f"{key}-{n}", f"active.native==={n}")
        layout(page)
        pose, expected = page.evaluate(
            """n=>[
            [...active.eye,active.yaw,active.pitch,active.bank,10.125/Math.tan(active.fov*Math.PI/360)],
            data.film.frames[n-data.film.first]]""",
            n,
        )
        assert math.dist(pose, expected) < 1e-9
        if EDITION == 76 and 57153 <= n <= 57344:
            assert abs(pose[6] - 22) < 1e-8 and 222 <= pose[1] <= 451.75
            if n == 57237:
                assert 317 < pose[1] < 323 and 2 < pose[0] < 6
        origin = "#film-F" if key == "frame" else "#duo-"
        desk = (
            "HDU-axis-xiasha76.html" if EDITION == 76 else "HDU-Through-the-Lens.html"
        )
        assert page.locator("#backToFilm").get_attribute("href") == (
            f"{desk}{origin}{n}"
        )
        save(page, results, key + str(n))
    x, y = page.evaluate("[innerWidth/2,innerHeight/2]")
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x + 32, y + 6)
    page.mouse.up()
    page.wait_for_function("()=>!active.native && !active.bank")
    stationary(page)
    for key in ["duo-57513", "frame-58305", "frame-56000", "frame--1", "__proto__"]:
        goto_hash(page, key, "fields.value==='ArrivalWalk'&&!active.native")
        assert page.locator("#fromShot").is_hidden()
    print("FILM, FRAMING AND RETURN LINKS OK", flush=True)


def blocking(page):
    # Cross a real shoreline and a wall using the collider, including a large
    # proposed displacement. Search the model raster, not hand-picked pixels.
    result = page.evaluate("""()=>{
        const orig=active.eye,prev=blocked,out=[];
        const {x,y,w,h,res}=data.floor;
        for(const code of [254,255]){
            let found=false;
            for(let j=20;j<h-20&&!found;j+=3){
                for(let i=12;i<w-10;i++){
                    const off=i+j*w;
                    if(terrain[off]!==code || terrain[off-1]>210 || terrain[off-2]!==terrain[off-1])continue;
                    const px=x+(i-1.5)/res,py=y+(j+.5)/res;
                    if(onDeck(px,py)||onDeck(px+.5,py))continue;
                    active.eye=[px,py,terrain[off-1]*.01+1.61];blocked=0;
                    walk(2.4,0);
                    out.push([code,blocked,active.eye[0]-px,active.eye[1]-py,
                        floorAt(active.eye[0],active.eye[1]),groundStep(active.eye,0,0)]);
                    found=true;break;
                }
            }
        }
        active.eye=orig;blocked=prev;
        ui('notice').hidden=true;
        return out;
    }""")
    assert len(result) == 2
    for expected, blocked, dx, dy, floor, here in result:
        assert expected == blocked and 0.27 < dx <= 0.31 and not dy
        assert floor < 253 and not here
    print("WATER AND WALL", result, flush=True)


def move(page, phone):
    eye = page.evaluate("active.eye.slice()")
    moved = "e=>Math.hypot(active.eye[0]-e[0],active.eye[1]-e[1])>.015"
    if phone:
        pad = page.locator("#pad").bounding_box()
        x, y = pad["x"] + 0.5 * pad["width"], pad["y"] + 0.24 * pad["height"]
        touch = page.context.new_cdp_session(page)

        def dispatch(kind, points):
            touch.send(
                "Input.dispatchTouchEvent",
                {
                    "type": "touch" + kind,
                    "touchPoints": [
                        {"id": i, "x": u, "y": v} for i, (u, v) in enumerate(points)
                    ],
                },
            )

        dispatch("Start", [(x, y)])
        page.wait_for_function(moved, arg=eye)
        dispatch("End", [])
        stationary(page)
        fov = page.evaluate("active.fov")
        dispatch("Start", [(180, 345), (225, 345)])
        dispatch("Move", [(144, 345), (255, 345)])
        dispatch("End", [])
        page.wait_for_function("angle=>active.fov<angle", arg=fov)
        touch.detach()
    else:
        page.keyboard.down("w")
        page.wait_for_function(moved, arg=eye)
        page.keyboard.up("w")
    stationary(page)
    assert page.evaluate("mode==='walk'&&!locationName")
    page.locator("#compass").click()
    assert page.evaluate(
        "Math.abs(Math.sin(active.yaw*Math.PI/180))<1e-6 && Math.abs(active.pitch)<1e-6"
    )
    if phone:
        page.locator("#rise").tap()
    else:
        page.keyboard.press("f")
        assert page.evaluate("mode==='fly'")
        page.locator("#rise").click()
    page.wait_for_function("z=>active.eye[2]>z && mode==='fly'", arg=eye[2])
    z = page.evaluate("active.eye[2]")
    page.locator("#lower").click()
    page.wait_for_function("z=>active.eye[2]<z", arg=z)
    stationary(page)


def atlas(page, results, phone):
    page.locator("#places").select_option("VineInside")
    stationary(page)
    if phone:
        page.locator("#atlasOpen").tap()
    else:
        page.keyboard.press("m")
    page.wait_for_selector("#atlas[open]")
    code = page.locator("#point").input_value()
    assert code.startswith(f"HDU{EDITION} ")
    coords = list(map(float, code.split()[1:]))
    pose = page.evaluate("""()=>[...active.eye,((active.yaw%360)+360)%360,active.pitch,
        Math.atan(Math.tan(active.fov*Math.PI/360) * Math.max(1,campus.clientWidth/campus.clientHeight))*360/Math.PI]""")
    assert len(coords) == 6 and math.dist(coords, pose) < 0.0013, (coords, pose)
    page.evaluate("""()=>Object.defineProperty(navigator,'clipboard',
        {configurable:true,value:undefined}) && true""")
    page.locator("#sendView").click()
    page.wait_for_function("""()=>ui('point').selectionStart===0 &&
        ui('point').selectionEnd===ui('point').value.length &&
        ui('copied').textContent.includes('选中')""")
    for zoom in ("whole", "main", "here"):
        page.locator(f"[data-zoom={zoom}]").click()
        assert page.evaluate("ui('atlas').scrollWidth<=ui('atlas').clientWidth+1")
        assert page.locator("#markers g").count() > 1
        assert page.locator("#me").get_attribute("visibility") == "visible"
    save(page, results, "atlas")
    page.locator("[data-zoom=main]").click()
    page.locator("g[data-place=WinterLibrary] circle.pad").click()
    page.wait_for_function("()=>!ui('atlas').open && fields.value==='WinterLibrary'")
    stationary(page)
    page.locator("#atlasOpen").click()
    page.locator("[data-zoom=here]").click()
    n = int(
        page.locator("[data-side=west] small").inner_text().split("第")[1].strip(" 帧")
    )
    page.locator("[data-side=west]").click()
    page.wait_for_function("n=>mode==='west'&&!playing && clock+route.start===n", arg=n)
    stationary(page)
    assert page.evaluate("""()=>Math.hypot(...active.eye.slice(0,2)
        .map((v,i)=>v-data.places.find(p=>p.key==='WinterLibrary').camera[i]))<200""")
    print("MAP AND BLENDER CODE OK", code, n, flush=True)


def guided(page, side, track):
    first, last, stops = track
    page.locator(f"[data-mode={side}]").click()
    stationary(page)
    assert page.evaluate("[route.start,route.start+route.end,direction,clock]") == [
        first,
        last,
        1,
        0,
    ]
    assert (
        page.locator("#stops option").evaluate_all("opts=>opts.map(o=>Number(o.value))")
        == stops
    )
    assert page.locator("#turnBack").is_disabled()
    layout(page)
    page.locator("#pace").select_option("6")
    page.locator("#play").click()
    page.wait_for_function("()=>playing&&clock>2")
    page.locator("#help").click()
    page.wait_for_function("()=>hand.open && !playing")
    page.locator("#close").click()
    page.wait_for_function("()=>!hand.open && playing")
    page.locator("#play").click()
    page.wait_for_function("()=>!playing")
    page.locator("#stops").select_option(str(stops[1]))
    stationary(page)
    assert page.evaluate("clock+route.start") == stops[1]
    before = page.evaluate("[...active.eye,active.yaw]")
    page.locator("#turnBack").click()
    assert page.evaluate("[...active.eye,active.yaw,direction]") == [
        *before[:3],
        before[3] + 180,
        -1,
    ]
    page.locator("#play").click()
    page.wait_for_function("f=>playing&&clock+route.start<f-1", arg=stops[1])
    page.locator("#play").click()
    page.locator("#scrub").focus()
    page.keyboard.press("Home")
    page.wait_for_function("()=>clock===0&&direction===1")
    page.keyboard.press("End")
    page.wait_for_function("()=>clock===route.end && !playing")
    assert page.locator("#play").inner_text() == "返程"
    page.locator("#play").click()
    page.wait_for_function("()=>direction===-1 && playing && clock<route.end")
    page.locator("#play").click()
    page.locator("#scrub").fill("1")
    page.locator("#play").click()
    page.wait_for_function("()=>!playing && clock===0 && direction===-1")
    page.locator("#play").click()
    page.wait_for_function("()=>playing && clock>0 && direction===1")
    page.locator("[data-mode=walk]").click()
    stationary(page)
    assert page.evaluate("mode==='walk' && !route && !playing")
    print("GUIDE AND REVERSE OK", side, first, last, flush=True)


def check_pane(page):
    """Read the actual screenshot of the left pane, after presentation.

    World-space dFdy rounding formerly produced strong alternating rows.
    Sampling the canvas with readPixels after a swap can instead read an
    empty buffer, so decode the screenshot losslessly in the same browser.
    """
    screen = base64.b64encode(page.screenshot(type="png")).decode("ascii")
    brightness, variation = page.evaluate(
        """async png=>{
        const bytes=Uint8Array.from(atob(png),x=>x.charCodeAt(0));
        const picture=await createImageBitmap(new Blob([bytes],{type:'image/png'}));
        const x=Math.round(picture.width*.195),y=Math.round(picture.height*.38);
        const w=Math.round(picture.width*.11),h=Math.round(picture.height*.27);
        const ctx=new OffscreenCanvas(w,h).getContext('2d');
        ctx.drawImage(picture,-x,-y);
        picture.close();
        const data=ctx.getImageData(0,0,w,h).data;
        const rows=[];
        for(let j=0;j<h;j++){
            let sum=0;
            for(let i=0;i<w;i++)sum+=data[(j*w+i)*4+1];
            rows.push(sum/w);
        }
        const steps=rows.slice(1).map((v,k)=>Math.abs(v-rows[k]));
        const mean=arr=>arr.reduce((v,u)=>u+v,0)/arr.length;
        return [mean(rows),mean(steps)];
    }""",
        screen,
    )
    print("PANE GREEN LEVEL AND ROW DIFFERENCE", brightness, variation, flush=True)
    assert 20 < brightness < 155 and variation < 2.0
    return {"mean_green": brightness, "adjacent_rows": variation}


def front_steps(page, results):
    """Test the actual walking integrator in both directions, including the glass stop."""
    page.locator("#places").select_option("StepsWalk")
    save(page, results, "walk-start")
    assert page.evaluate("mode==='walk' && active.yaw===0")
    start = page.evaluate("active.eye")
    stats = page.evaluate("""()=>{
        const eye=active.eye, heights=new Set();
        let peak=0, n=0;
        for(;n<1000;n++){
            const prev=eye[2];
            if(groundStep(eye,0,1/60))break;
            peak=Math.max(peak,Math.abs(eye[2]-prev));
            heights.add(floorAt(eye[0],eye[1]));
        }
        schedule();
        return [n,heights.size,eye[1],eye[2],peak,groundStep(eye,0,1/60)];
    }""")
    assert 900 < stats[0] < 970 and stats[1] == 27, stats
    assert 536.94 < stats[2] < 537.48 and 5.96 < stats[3] < 6.03, stats
    assert 0 < stats[4] < 0.05 and stats[5] == 255, stats
    save(page, results, "walk-top")
    if results["case"] != "mobile":
        results["glass"] = check_pane(page)
    assert page.evaluate(
        """n=>{
        for(let i=0;i<n;i++)if(groundStep(active.eye,0,-1/60))return false;
        schedule();return true
    }""",
        stats[0],
    )
    stationary(page)
    assert math.dist(page.evaluate("active.eye"), start) < 0.002
    print("RETURN OVER BOTH FLIGHTS", stats, flush=True)


def explore(page, results, phone):
    blocking(page)
    if EDITION in (74, 76):
        front_steps(page, results)
    page.locator("#places").select_option("VineInside")
    stationary(page)
    if page.evaluate("mode==='fly'"):
        page.locator("[data-mode=walk]").click()
    save(page, results, "vine")
    layout(page)
    if phone:
        page.locator("#quiet").tap()
        page.locator("#restore").tap()
    else:
        page.keyboard.press("h")
        assert page.locator("#restore").is_visible()
        page.keyboard.press("Escape")
        if page.locator("#full").is_visible():
            page.locator("#full").click()
            page.wait_for_function("()=>!!document.fullscreenElement")
            page.locator("#full").click()
            page.wait_for_function("()=>!document.fullscreenElement")
    assert page.locator("#chrome").is_visible()
    move(page, phone)
    atlas(page, results, phone)
    guided(page, "east", EAST)
    guided(page, "west", WEST)
    for w, h in (
        [(320, 568), (390, 844), (740, 390)] if phone else [(980, 620), (1270, 720)]
    ):
        page.set_viewport_size({"width": w, "height": h})
        layout(page)
        page.locator("[data-mode=east]").click()
        layout(page)
        goto_hash(page, f"frame-{57417 + w % 90}", "!!active.native")
        layout(page)
        page.locator("#unlock").click()
        stationary(page)
    page.set_viewport_size(
        {"width": 390, "height": 844} if phone else {"width": 1144, "height": 705}
    )
    for key in (
        ["Lake", "Library"]
        if phone
        else ["Gateway", "WinterLibrary", "VineRows", "GReverse", "TrackBend", "Lake"]
    ):
        page.locator("#places").select_option(key)
        save(page, results, key)
        if key == "Lake":
            # Evaluate while the surface is visible. Later stops can be inland.
            assert page.evaluate("renderer.stat.mirror>0 && renderer.stat.reflected>0")
    page.locator("#help").click()
    page.locator("#quality").select_option("normal")
    page.locator("#centre").click()
    save(page, results, "normal")
    assert page.evaluate("renderer.mode==='normal' && fields.value==='ArrivalWalk'")


def recovery(page):
    """On a context loss the reading surface stays available, then reloads."""
    goto_hash(page, "duo-57460", "active.native===57460")
    supported = page.evaluate("""()=>{
        window.lost=renderer.gl.getExtension('WEBGL_lose_context');
        if(!window.lost)return false;
        lost.loseContext();
        return true;
    }""")
    if not supported:
        print("SKIP unsupported WEBGL_lose_context")
        return False
    page.wait_for_function("()=>ui('progress').hidden && !ui('splash').hidden")
    assert "暂停" in page.locator("#info").inner_text()
    fallback = (
        "HDU-review-xiasha76.html#walk" if EDITION == 76 else "HDU-360-xiasha72.html"
    )
    assert page.locator("#splash a").first.get_attribute("href") == fallback
    with page.expect_event("domcontentloaded", timeout=120000):
        page.evaluate("()=>lost.restoreContext()")
    loaded(page)
    assert page.evaluate("active.native===57460")
    print("CONTEXT LOSS AND RELOAD OK", flush=True)
    return True


def check(browser, case, src):
    result = {"case": case, "chromium": browser.version, "views": {}}
    with src.open("rb") as f:
        result["sha256"] = hashlib.file_digest(f, "sha256").hexdigest()
    phone = case == "mobile"
    start = time.monotonic()
    with offline(browser, src, "#frame-56001", phone=phone, timeout=120000) as page:
        try:
            if case == "fallback":
                page.wait_for_function("()=>ui('progress').hidden")
                assert page.locator("#splash").is_visible()
                assert "WebGL 2" in page.locator("#info").inner_text()
                assert page.locator("#splash a").count() == 2
                if options.shots:
                    page.screenshot(path=options.shots / "fallback.png")
            else:
                loaded(page)
                page.set_default_timeout(45000)
                result["load_s"] = round(time.monotonic() - start, 2)
                result["quality"] = page.evaluate("renderer.mode")
                print("LOADED", result["load_s"], result["quality"], flush=True)
                if case == "porch":
                    assert EDITION in (74, 76)
                    page.locator("#unlock").click()
                    stationary(page)
                    front_steps(page, result)
                elif case == "landmarks":
                    landmarks(page, result)
                else:
                    film(page, result, phone)
                    explore(page, result, phone)
                    if not phone:
                        result["context_restored"] = recovery(page)
        except Exception:
            if not page.is_closed() and options.shots:
                try:
                    page.screenshot(
                        path=options.shots / f"{case}-error.png", timeout=6000
                    )
                except BrowserError as exc:
                    print("Diagnostic capture unavailable", str(exc)[:130])
            raise
    result["time_s"] = round(time.monotonic() - start, 2)
    if options.shots:
        (options.shots / (case + ".json")).write_text(json.dumps(result, indent=2))
    print("VERIFIED", case, result["sha256"], result["time_s"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "case", choices=["desktop", "mobile", "fallback", "landmarks", "porch", "all"]
    )
    parser.add_argument("--page", type=Path, default=WALK)
    parser.add_argument("--shots", type=Path)
    parser.add_argument("--browser", type=Path)
    options = parser.parse_args()
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    if options.shots:
        options.shots.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        for case in (
            ["fallback", "mobile", "desktop", "landmarks"]
            if options.case == "all"
            else [options.case]
        ):
            args = [
                "--disable-background-networking",
                "--disable-dev-shm-usage",
                "--js-flags=--max-old-space-size=368",
            ]
            args += (
                ["--disable-gpu", "--disable-webgl"]
                if case == "fallback"
                else ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
            )
            browser = pw.chromium.launch(
                executable_path=options.browser, headless=True, args=args
            )
            print("CHROMIUM", browser.version, flush=True)
            try:
                check(browser, case, options.page.resolve(strict=True))
            finally:
                browser.close()
