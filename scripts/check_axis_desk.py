"""Read the local 76 desk in an offline, unprivileged browser.

Optional Playwright test. Frame assertions check the decoded time, the two
maps, the native timeline number and the destination in the model. Nothing is
uploaded. Inspect the local field book only on the machine with the references.
"""

import argparse
import json
import math
from pathlib import Path
from urllib.parse import unquote, urlsplit

from check_viewer import ROOT, offline
from playwright.sync_api import sync_playwright

DESK = "HDU-axis-xiasha76.html"
WALK = "HDU-walk-xiasha76.html"
BOOK = "HDU-review-xiasha76.html"
PRINTS = "HDU-seasons-xiasha76.html"
GATE = 57237
CUTS = (57152, 57153, 57213, GATE, 57280, 57344, 57345)
SIZES = (1480, 1320, 1180, 960, 940, 876, 743, 662, 650, 430, 390, 360, 320)


def links(p):
    """Every local link can be resolved relative to this page, with no server."""
    hrefs = p.locator("a[href]").evaluate_all("list=>list.map(e=>e.href)")
    assert hrefs
    for href in set(hrefs):
        u = urlsplit(href)
        if u.scheme == "https":
            continue
        assert u.scheme == "file" and not u.netloc, href
        dest = Path(unquote(u.path)).resolve(strict=True)
        assert dest.is_relative_to(ROOT), dest
        if u.fragment and dest.as_uri() == p.url.split("#")[0]:
            assert p.evaluate("k=>!!document.getElementById(k)", u.fragment), href
    return len(set(hrefs))


def paint_twice(p):
    p.evaluate(
        "()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))"
    )


def check_layout(p, tag, shots):
    original = p.viewport_size
    for width in SIZES:
        p.set_viewport_size({"width": width, "height": 858})
        paint_twice(p)
        dims = p.evaluate("""()=>{
          const box=id=>document.getElementById(id).getBoundingClientRect();
          const names=Array.from(document.querySelectorAll('#names text'),t=>t.textContent);
          const controls=['play','back','forward','repeat','rate','mute','full'];
          const rects=controls.map(box);
          const within=rects.every((r,i)=>r.left>=0 && r.right<=innerWidth &&
            (!i || rects[i-1].right <= r.left+1));
          const tabs=Array.from(document.querySelectorAll('#tabs button'),
            b => b.getBoundingClientRect());
          const keys=Array.from(document.querySelectorAll('#tabs button'),b=>b.dataset.source);
          const config=JSON.parse(document.getElementById('data').textContent).players;
          const wanted=[...(config.master ? ['master']:[]),...(config.span ? ['span']:[]),'film','shade',
            ...(config.detail ? ['detail']:[]),'seasons','context','compare'];
          const linked=Object.keys(config).length===wanted.length &&
            keys.length===wanted.length && keys.every((k,i)=>k===wanted[i] && !!config[k]);
          const lined=linked && tabs.every((r,i)=>r.left>=0 && r.right<=innerWidth &&
            r.top===tabs[0].top && (!i || tabs[i-1].right <= r.left+1));
          // On phones the 4K action and frame input sit below the shot selector.
          const tools=['chapters','sameFrame','frameForm'].map(box).filter(r=>r.width);
          const clearance=Math.min(...tools.slice(1).map((b,i)=>{
            const a=tools[i];
            return Math.max(b.left-a.right,b.top-a.bottom);
          }));
          return [document.documentElement.scrollWidth,box('monitor').width/box('monitor').height,
            names,within && lined,box('map').width,box('map').height,
            clearance,box('timebar').top-box('monitor').bottom];
        }""")
        assert (
            dims[0] == width
            and abs(dims[1] - (32 if tag == "compare" else 16) / 9) < 0.001
        ), (tag, width, dims)
        assert (
            {"三省问天", "图书馆"} <= set(dims[2]) and dims[3] and min(dims[4:6]) > 105
        ), (tag, width, dims)
        assert dims[6] >= -1 and dims[7] >= -1, (tag, width, dims)
        if shots and width in (1320, 390):
            p.screenshot(path=shots / f"desk-{tag}-{width}.png")
    p.set_viewport_size(original)
    paint_twice(p)


def when_still(p, source, n):
    try:
        p.wait_for_function(
            """([mode,n])=>{
          const v=document.querySelector('#monitor');
          const s=JSON.parse(document.getElementById('data').textContent).players[mode];
          const e=id=>document.getElementById(id);
          return v.readyState>=2 && !v.seeking && v.paused &&
            v.currentSrc===new URL(s.src,location.href).href &&
            Math.floor(v.currentTime*24+.00001)+s.a===n &&
            (window.shown ? window.shown.src===v.currentSrc && window.shown.number+s.a===n : true) &&
            e('frame').value==n && e('timebar').value==n &&
            e('hold').hidden && e('shadeRow').hidden===!['film','shade'].includes(mode) &&
            e('into').hash==='#frame-'+n && e('message').hidden &&
            document.querySelector('#tabs [aria-pressed=true]').dataset.source===mode;
        }""",
            arg=[source, n],
            timeout=12000,
        )
    except Exception:
        print(
            "EXPECTED",
            source,
            n,
            p.evaluate("""()=>{
          const v=document.querySelector('#monitor');
          return [location.hash,v.currentSrc,v.currentTime,v.paused,v.readyState,v.seeking,
          window.shown,document.querySelector('#message').textContent,
          document.querySelector('#frame').value,document.querySelector('#into').hash]
        }"""),
            flush=True,
        )
        raise
    states = p.evaluate(
        """n=>{
        const $=id=>document.getElementById(id);
        const info=JSON.parse($('data').textContent);
        const s=info.shots.find(q=>n>=q.a && n<=q.b);
        const t=$('ship').transform.baseVal.getItem(0).matrix;
        const a=$('ship').transform.baseVal.getItem(1).angle;
        const out=[t.e,-t.f,a,Number($('height').textContent),Number($('speed').textContent)];
        const actual=info.path[n-info.first], lo=info.path[Math.max(n-1,s.a)-info.first],
              hi=info.path[Math.min(n+1,s.b)-info.first];
        const expected=[actual[1],actual[2],actual[4],actual[3],24*(hi[5]-lo[5])/(hi[0]-lo[0])];
        const duet=$('screen').classList.contains('duet');
        if (duet) {
          const b=$('past').transform.baseVal.getItem(0).matrix;
          out.push(b.e,-b.f);
          expected.push(...info.previous[n-info.players.compare.a].slice(1,3));
        }
        return [out,expected,s.name===$('name').textContent,
          $('shotLink').hash==='#'+s.code,$('chapters').value==s.a,
          $('labels').hidden!==duet,
          $('into').getAttribute('href'),$('shotLink').getAttribute('href')];
    }""",
        n,
    )
    actual, expected, *flags, walk, book = states
    assert (
        all(flags)
        and walk == WALK + "#frame-" + str(n)
        and book.startswith(BOOK + "#D")
    )
    assert len(actual) == len(expected) == (7 if source == "compare" else 5)
    assert all(
        math.isclose(a, b, abs_tol=0.0501 if i in (3, 4) else 0.0002)
        for i, (a, b) in enumerate(zip(actual, expected, strict=True))
    ), (n, actual, expected)


def monitor(p):
    p.evaluate("""()=>{
      const v=document.querySelector('#monitor');
      if (!v.requestVideoFrameCallback) throw new Error("Need requestVideoFrameCallback");
      const observe=(_,data)=>{
        window.shown={number:Math.round(data.mediaTime*24),src:v.currentSrc};
        v.requestVideoFrameCallback(observe);
      };
      v.requestVideoFrameCallback(observe);
    }""")


def desk(browser, page, shots, *, mobile=False):
    with offline(browser, page, "#film-F57237", phone=mobile, timeout=40000) as p:
        when_still(p, "film", GATE)
        monitor(p)
        p.evaluate("()=>document.fonts.ready")
        p.evaluate(
            "async()=>{for (const el of document.images) {el.loading='eager';await el.decode()}}"
        )
        if page == DESK:
            print("LOCAL LINKS", links(p))
            assert p.locator("#monitor").evaluate(
                "v=>[v.videoWidth,v.videoHeight]"
            ) == [1920, 1080]
        assert p.locator("#chapters option").count() == 21
        if not mobile:
            check_layout(p, "film", shots)

        def cue(n, mode):
            p.locator("#frame").fill(str(n))
            p.locator("#frameForm button").click()
            when_still(p, mode, n)

        def tab(mode, n):
            p.locator(f'[data-source="{mode}"]').click()
            when_still(p, mode, n)

        p.locator("#forward").click()
        when_still(p, "film", GATE + 1)
        p.keyboard.press("ArrowLeft")
        when_still(p, "film", GATE)
        assert p.locator("#swapGrade").is_disabled()
        for n in (56809, 57463):
            p.locator(f'[data-shade="{n}"]').click()
            when_still(p, "shade", n)
            assert p.locator("#swapGrade").is_enabled()
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
            if shots:
                p.screenshot(path=shots / f"shade-{n}-{p.viewport_size['width']}.png")
            p.keyboard.press("a")
            when_still(p, "film", n)
            p.locator("#swapGrade").click()
            when_still(p, "shade", n)
            tab("film", n)
            tab("shade", n)
        if p.locator('[data-source="detail"]').count():
            tab("detail", 57463)
            assert p.locator("#detailRow").is_visible()
            if not mobile:
                cue(GATE, "detail")
                check_layout(p, "detail", shots)
            buttons = p.locator("#detailCues button")
            assert buttons.count() > 0
            for j in range(buttons.count()):
                item = buttons.nth(j)
                f = int(item.get_attribute("title").split("· F")[1])
                item.click()
                when_still(p, "detail", f)
                assert item.get_attribute("aria-current") == "true"
                assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
                assert p.locator("#shadeRow").is_hidden()
                p.keyboard.press("d")
                when_still(p, "shade", f)
                assert p.locator("#detailRow").is_visible()
                p.locator("#swapDetail").click()
                when_still(p, "detail", f)
            cue(56024, "detail")
            assert p.locator("#swapDetail").is_disabled()
            tab("shade", 56024)
            assert p.locator("#detailRow").is_hidden()
            if p.locator('[data-source="master"]').count():
                tab("master", 56024)
                assert p.locator("#detailCues button").count() == 6
                for f in (56480, 57723, GATE):
                    cue(f, "master")
                    assert p.locator("#swapDetail").is_enabled()
                    p.keyboard.press("d")
                    when_still(p, "shade", f)
                    p.locator("#swapDetail").click()
                    when_still(p, "master", f)
                if not mobile:
                    check_layout(p, "master", shots)
                if p.locator('[data-source="span"]').count():
                    tab("span", GATE)
                    assert p.locator("#rail i").count() == 7
                    assert p.locator("#monitor").evaluate(
                        "v=>[v.videoWidth,v.videoHeight,v.duration]"
                    ) == [3840, 2160, 41]
                    for f in (56985, 57113, 57437, 57580, 57723, 57968):
                        cue(f, "span")
                    assert p.locator("#forward").is_disabled()
                    cue(57969, "master")
                    tab("span", 56985)
                    assert p.locator("#back").is_disabled()
                    cue(GATE, "span")
                    if not mobile:
                        check_layout(p, "span", shots)
                    tab("master", GATE)
                tab("shade", GATE)
        cue(GATE, "shade")
        assert p.locator("#swapGrade").is_disabled()
        p.locator('[data-cue="57161"]').click()
        when_still(p, "seasons", 57161)
        cue(GATE, "seasons")
        assert p.locator("#rail i").count() == 15
        tab("context", GATE)
        for n in CUTS:
            cue(n, "context")
        cue(GATE, "context")
        tab("compare", GATE)
        if page == DESK:
            assert p.locator("#monitor").evaluate(
                "v=>[v.videoWidth,v.videoHeight]"
            ) == [3840, 1080]
        if not mobile:
            check_layout(p, "compare", shots)
        cue(57344, "compare")
        assert p.locator("#forward").is_disabled()
        cue(57153, "compare")
        assert p.locator("#back").is_disabled()
        p.locator("#plot").click()
        n = int(p.locator("#frame").input_value())
        assert 57245 <= n <= 57252, n
        when_still(p, "compare", n)
        for n in (57161, 57213, 57280, 57338):
            p.locator(f'[data-cue="{n}"]').click()
            when_still(p, "compare", n)
        p.locator("#chapters").select_option("57585")
        when_still(p, "film", 57585)
        p.locator('[data-cue="57213"]').click()
        when_still(p, "seasons", 57213)
        cue(57727, "film")
        p.locator("#rate").select_option(".5")
        p.locator("#mute").click()
        p.locator("#repeat").click()
        tab("seasons", 57153)
        assert p.evaluate("""()=>{
          const v=document.querySelector("video");
          return v.loop && v.playbackRate===.5 && v.muted;
        }""")
        p.locator("#play").click()
        p.wait_for_function("()=>Number(document.querySelector('#frame').value)>57160")
        p.locator("#play").click()
        p.wait_for_function("()=>document.querySelector('video').paused")
        paint_twice(p)
        n = int(p.locator("#frame").input_value())
        assert 57160 <= n <= 57344
        when_still(p, "seasons", n)
        # Pausing on fractional clock ticks used to leave the last decoded
        # frame one step ahead of the map and frame field on some displays.
        for speed in (".25", ".75", "1", "1.25", ".5"):
            cue(GATE - 5, "seasons")
            p.locator("#rate").select_option(speed)
            p.locator("#play").click()
            p.wait_for_function(
                "()=>Number(document.querySelector('#frame').value)>=57236"
            )
            p.locator("#play").click()
            p.wait_for_function("""()=>{
              const v=document.querySelector('video');
              return v.paused && !v.seeking && v.readyState>=2;
            }""")
            paint_twice(p)
            n = int(p.locator("#frame").input_value())
            assert GATE - 2 <= n <= 57344
            when_still(p, "seasons", n)
        p.locator("#rate").select_option("1")
        p.locator("#repeat").click()
        tab("film", n)
        # Changing several sources in the same event loop must not allow
        # a late loadedmetadata or seeked event to override the final one.
        p.evaluate("""()=>{
          for(const key of ['seasons','context','shade','film','compare','context'])
            document.querySelector('[data-source="'+key+'"]').click();
        }""")
        when_still(p, "context", n)
        for fragment, mode, n in (
            ("shade-D08", "shade", 56721),
            ("shade-F57463", "shade", 57463),
            ("film-D13", "film", 57153),
            ("compare-F57237", "compare", 57237),
            ("duo-57464", "film", 57464),
            ("film-F58304", "film", 58304),
            ("film-F56001", "film", 56001),
        ):
            p.evaluate("s=>location.hash=s", fragment)
            when_still(p, mode, n)
        if not mobile:
            chapters = p.locator("#chapters option").evaluate_all(
                "xs=>xs.map(x=>+x.value)"
            )
            for f in chapters:
                p.locator("#chapters").select_option(str(f))
                when_still(p, "film", f)
            p.locator("#full").click()
            p.wait_for_function(
                "()=>document.fullscreenElement===document.getElementById('monitor')"
            )
            p.evaluate("()=>document.exitFullscreen()")
        assert p.locator("#message").is_hidden()


def book(browser, *, private=False):
    name = "HDU-inspect-xiasha76.html" if private else BOOK
    with offline(browser, name, "#D13", timeout=40000) as p:
        link = p.locator("#axisFrame")
        prefix = WALK + "#frame-"
        assert link.get_attribute("href") == prefix + "57153"
        assert p.locator('section[id^="cam-"]').count() == 86
        assert p.locator(".fieldPair").count() == 21 * private
        assert p.locator("img.reference").count() == 86 * private
        assert p.locator("#levels tbody tr").count() == 21
        assert "问鼎广场" in p.locator("#shot13 h3").inner_text()
        assert p.locator("#shot13 .triptych figure").count() == 3
        assert "57213" in p.locator("#shot13 .triptych").inner_text()
        assert p.locator("#seasons .showcase").count() >= 2
        print("BOOK LINKS", links(p), flush=True)
        p.locator("#D15").click()
        p.wait_for_function(
            "()=>document.querySelector('#axisFrame').hash==='#frame-57417'"
        )
        p.locator("#D13").click()
        if private:
            row = p.locator("#shot13")
            row.locator("details summary").click()
            p.wait_for_function("""()=>['.photoTarget img','.filmTarget img'].every(q=>{
                const img=document.querySelector('#shot13 '+q);return img && img.naturalWidth;
            })""")
            assert row.locator(".fieldPair").get_attribute("data-frame") == "57213"
            assert "observations/12.jpg" in row.locator(
                ".photoTarget img"
            ).get_attribute("src")
        for n in (*CUTS, 57727, 58304, 56001):
            p.locator("#index").fill(str(n))
            p.locator("#seek [type=submit]").click()
            p.wait_for_function(
                """n=>{
              const v=document.getElementById('film');
              return v.readyState>=2 && !v.seeking && v.paused &&
                56001+Math.floor(v.currentTime*24+1e-6)===n &&
                document.getElementById('axisFrame').hash==='#frame-'+n;
            }""",
                arg=n,
            )
        data = p.locator("#paths").evaluate("el=>JSON.parse(el.textContent)")
        checked = json.loads(
            (ROOT / "data/metadata/xiasha76-positions.json").read_text()
        )
        assert data["flight"] == checked["flight"]
        assert data["walks"] == checked["walks"]


def seasonal(browser, shots, *, page=PRINTS, mobile=False):
    """Native independent photos, not two copies of the same season."""
    with offline(
        browser, page, "#pool-spring-winter", phone=mobile, timeout=40000
    ) as p:

        def ready(selection):
            p.wait_for_function(
                """expected=>{
                const el=document.getElementById('scene');
                return el.dataset.loaded===expected && el.getAttribute('aria-busy')==='false';
            }""",
                arg=selection,
            )
            ids = selection.split("-")
            info = p.evaluate("""()=>{
                const data=JSON.parse(document.getElementById('model').textContent);
                const src=[...document.querySelectorAll('#scene img')].reverse();
                return [data.width,data.height,src.map(im=>[im.getAttribute('src'),im.naturalWidth,im.naturalHeight]),
                        document.documentElement.scrollWidth <= innerWidth+1];
            }""")
            assert info[3] and len(info[2]) == len(ids) - 1
            if page == PRINTS:
                assert info[:2] == [3840, 2160]
                for day, row in zip(ids[1:], info[2], strict=True):
                    assert row == [
                        f"xiasha76-axis/seasonal/{ids[0]}-{day}.png",
                        3840,
                        2160,
                    ]
            f = 57161 if ids[0] == "pool" else 57280
            assert p.locator("#walk").get_attribute("href") == f"{WALK}#frame-{f}"
            assert p.locator("#film").get_attribute("href") == f"{DESK}#seasons-F{f}"
            if page == PRINTS:
                links(p)

        ready("pool-spring-winter")
        p.locator("#scene").focus()
        p.keyboard.press("ArrowRight")
        assert p.locator("#split").input_value() == "55"
        p.locator("#reset").click()
        assert p.locator("#split").input_value() == "50"
        if not mobile:
            box = p.locator("#scene").bounding_box()
            p.mouse.move(box["x"] + box["width"] * 0.5, box["y"] + 50)
            p.mouse.down()
            p.mouse.move(box["x"] + box["width"] * 0.72, box["y"] + 50)
            p.mouse.up()
            assert 71 <= int(p.locator("#split").input_value()) <= 73
            p.locator("#reset").click()
        p.locator("#swap").click()
        ready("pool-winter-spring")
        p.locator("#right").select_option("summer")
        ready("pool-winter-summer")
        p.locator("#left").select_option("autumn")
        ready("pool-autumn-summer")
        if shots:
            p.screenshot(
                path=shots / f"seasons-pool-{p.viewport_size['width']}.png",
                full_page=True,
            )
        p.locator('[data-view="garden"]').click()
        ready("garden-autumn-summer")
        p.locator("#single").click()
        ready("garden-autumn")
        for day in ("spring", "summer", "autumn", "winter"):
            p.locator(f'[data-day="{day}"]').click()
            ready("garden-" + day)
        p.locator("#dual").click()
        ready("garden-winter-spring")
        p.locator("#right").select_option("autumn")
        ready("garden-winter-autumn")
        if shots:
            p.screenshot(
                path=shots / f"seasons-garden-{p.viewport_size['width']}.png",
                full_page=True,
            )
        for w in SIZES:
            p.set_viewport_size({"width": w, "height": 832})
            paint_twice(p)
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        p.evaluate("location.hash='garden-unknown-winter'")
        ready("pool-spring-winter")
        p.evaluate("location.hash='garden-summer'")
        ready("garden-summer")
        p.evaluate("""()=>{
            for(const el of document.querySelectorAll('[data-day]')) el.click()
        }""")
        ready("garden-winter")


def history(browser, shots):
    """The local lake link opens at the actual start of F19, not clip 18 of 65."""
    with offline(browser, "compare-65-68/xiasha76.html", "#lake65") as p:

        def ready():
            p.wait_for_function("()=>videos.every(v=>v.readyState>=2&&!v.seeking)")
            assert not p.locator("#alert").inner_text()
            return p.evaluate(
                "videos.map((v,i)=>cuts[i].start+Math.floor(v.currentTime*24+.0001))"
            )

        assert ready() == [49265, 57825]
        assert p.evaluate("cuts.map(c=>c.version)") == [65, 76]
        assert "49265.png" in p.locator("#anchor a").first.get_attribute("href")
        assert p.locator("#pair option").count() == 17
        assert (
            "HDU-axis-xiasha76.html#compare-F57237"
            in p.locator("#history").inner_html()
        )
        assert links(p) >= 8
        if shots:
            p.screenshot(path=shots / "lake-65-76.png")
        p.locator("#forward").click()
        assert ready() == [49266, 57826]
        p.locator("#ver68").click()
        ready()
        assert p.evaluate("cuts.map(c=>c.version)") == [68, 76]
        assert p.locator("#pair option").count() == 22
        p.locator("#pair").select_option("13")
        assert ready()[1] == 57153 and p.locator("#ver65").is_disabled()
        assert "三省问天" in p.locator("#caption").inner_text()
        p.get_by_role("button", name="穿柱", exact=True).click()
        assert ready()[1] == GATE
        p.locator("#sound").select_option("1")
        assert p.evaluate("videos.map(v=>v.muted)") == [True, False]
        p.locator("#pair").select_option("17")
        p.get_by_role("button", name="越肩", exact=True).click()
        assert ready()[1] == 57727
        assert p.evaluate("videos.every(v=>v.paused)")


def run(page, args):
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
        print("CHROMIUM", browser.version, flush=True)
        try:
            if getattr(args, "history_only", False):
                history(browser, args.shots)
                return
            if page == DESK and not (args.book_only or args.seasons_only):
                from check_native_desk import scope

                scope(browser, page, args.shots)
                scope(browser, page, args.shots, mobile=True)
                if args.private:
                    scope(browser, page, args.shots, local=True)
            if getattr(args, "native_only", False):
                return
            if not (args.book_only or args.seasons_only):
                desk(browser, page, args.shots)
                desk(browser, page, args.shots, mobile=True)
            if page == DESK and not (args.desk_only or args.seasons_only):
                book(browser)
                if args.private:
                    book(browser, private=True)
            if args.seasons_only or (
                page == DESK
                and not (args.book_only or args.desk_only)
                and (ROOT / "output" / PRINTS).is_file()
            ):
                for phone in (False, True):
                    seasonal(browser, args.shots, mobile=phone)
        finally:
            browser.close()


def options():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", type=Path)
    parser.add_argument("--shots", type=Path)
    parser.add_argument("--private", action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--book-only", action="store_true")
    mode.add_argument("--desk-only", action="store_true")
    mode.add_argument("--seasons-only", action="store_true")
    mode.add_argument("--history-only", action="store_true")
    mode.add_argument("--native-only", action="store_true")
    return parser.parse_args()


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable Python assertions")
    run(DESK, options())
