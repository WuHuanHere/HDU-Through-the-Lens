"""Verify the native-frame inspector using offline files and decoded timestamps."""

from urllib.parse import unquote, urlsplit

from check_viewer import ROOT, offline

# Independent presentation observer. A seek target alone does not prove that
# the compositor has reached it. Do not attach the observer to the HD player.
OBSERVER = """()=>{
  new MutationObserver(() => {
    const v=document.querySelector('#scopeScreen video');
    if (!v || v.watched) return;
    v.watched=true;
    const onframe=(_,info)=>{
      if(!v.isConnected) return;
      v.observed = Math.round(info.mediaTime*24);
      v.requestVideoFrameCallback(onframe);
    };
    v.requestVideoFrameCallback(onframe);
  }).observe(document.querySelector('#scopeScreen'),{childList:true});
}"""


def display(page, n, png):
    expected = [n, png]
    try:
        page.wait_for_function(
            """([n,png]) => {
              const $=id=>document.getElementById(id);
              const pane=$('scopeScreen'), item=pane.firstElementChild;
              if (!$('scope').open || !$('scopeError').hidden || pane.ariaBusy!=='false' ||
                  pane.dataset.frame!=n || $('scan').valueAsNumber!==n ||
                  $('scopeFrame').textContent!=='F'+n || !item ||
                  $('scopeSwitch').getAttribute('aria-pressed')!==String(png) ||
                  !$('monitor').paused || !item.getBoundingClientRect().width) return false;
              if (png) return item.tagName==='IMG' && item.naturalWidth===3840 &&
                item.naturalHeight===2160 && item.src.endsWith('/'+n+'.png') &&
                $('scopeFile').href === item.src;
              return item.tagName==='VIDEO' && item.paused && item.muted &&
                !item.seeking && item.videoWidth===3840 && item.videoHeight===2160 &&
                item.observed === n-Number($('scan').min) &&
                $('scopeFile').href.split('#')[0]===item.currentSrc;
            }""",
            arg=expected,
            timeout=15000,
        )
    except Exception:
        print(
            "NATIVE EXPECTED",
            expected,
            page.evaluate("""()=>{
              const v=document.querySelector('#scopeScreen video');
              return [document.getElementById('scope').innerText, v?.currentTime,
                v?.readyState,v?.observed,v?.videoWidth,document.getElementById('scan').value]
            }"""),
            flush=True,
        )
        raise
    href = page.locator("#scopeFile").get_attribute("href")
    url = urlsplit(href)
    assert not url.scheme and not url.netloc and url.path
    path = (ROOT / "output" / unquote(url.path)).resolve(strict=True)
    assert path.is_file() and path.is_relative_to(ROOT)
    assert path.suffix == (".png" if png else ".mp4")


def check_width(p):
    dims = p.evaluate("""()=>{
        const d=document.getElementById('scope');
        return [innerWidth, document.documentElement.scrollWidth,
          d.clientWidth,d.scrollWidth, d.clientHeight,d.scrollHeight];
    }""")
    assert dims[0] == dims[1] and dims[2] >= dims[3] and dims[4] + 1 >= dims[5], dims


def scope(browser, page, shots, *, mobile=False, local=False):
    anchor = ("?originals" if local else "") + "#film-F57237"
    with offline(browser, page, anchor, phone=mobile, timeout=24000) as p:
        p.wait_for_function("document.getElementById('monitor').readyState>=2")
        takes = p.locator("[data-native]").evaluate_all(
            """nodes=>nodes.map(a=>[a.dataset.native,
              Number(a.parentElement.querySelector('button').dataset.original),
              a.dataset.stills.split(',').map(Number)])"""
        )
        if not takes:
            assert p.locator("#sameFrame").is_hidden()
            return
        assert any(k == "D13" for k, _, _ in takes)
        p.evaluate(OBSERVER)
        p.wait_for_function("!document.getElementById('sameFrame').hidden")
        p.keyboard.press("k")
        display(p, 57237, True)
        for w, h in (
            [(320, 755), (390, 844), (844, 390)]
            if mobile
            else [(1320, 915), (940, 730), (680, 700), (430, 735), (320, 690)]
        ):
            p.set_viewport_size({"width": w, "height": h})
            check_width(p)
            if shots and not local and w in (1320, 390):
                p.screenshot(path=shots / f"native-{w}.png")
        p.set_viewport_size(
            {"width": 390, "height": 844} if mobile else {"width": 1320, "height": 915}
        )
        p.locator("#scopeZoom").click()
        pane = p.locator("#scopeScreen")
        assert pane.evaluate("""e=>e.hasAttribute('data-pixel') && e.scrollLeft>0 &&
                     e.scrollTop>0 && e.scrollWidth>=3840/devicePixelRatio-1""")
        if not mobile:
            start = pane.evaluate("e=>e.scrollLeft")
            box = pane.bounding_box()
            x, y = (box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
            p.mouse.move(x, y)
            p.mouse.down()
            p.mouse.move(x - 54, y - 17, steps=4)
            p.mouse.up()
            assert abs(pane.evaluate("e=>e.scrollLeft") - start - 54) <= 1
        p.locator("#scopeSwitch").click()
        display(p, 57237, False)
        p.keyboard.press("ArrowRight")
        display(p, 57238, False)
        assert p.locator("#scopeSwitch").is_enabled() == local
        assert p.locator("#frame").input_value() == "57237"
        if local:
            p.locator("#scopeSwitch").click()
            display(p, 57238, True)
            p.keyboard.press("ArrowLeft")
            display(p, 57237, True)
        p.keyboard.press("Escape")
        p.wait_for_function("!document.querySelector('#scopeScreen>*')")
        assert p.locator("#scope").is_hidden()
        assert p.locator("#frame").input_value() == "57237"
        for tag, centre, pins in takes:
            select = p.locator(f'[data-original="{centre}"]')
            select.click()
            display(p, centre, True)
            assert p.locator("#scopeTitle").inner_text().startswith(tag)
            assert centre in pins
            # The cue can itself be the last pin (e.g. D14 and D15).
            # Visit it in sequence too before switching to the same video frame.
            if not mobile and not local:
                for n in pins:
                    p.locator(f'[data-pin="{n}"]').click()
                    display(p, n, True)
            p.locator("#scopeSwitch").click()
            display(p, centre if mobile or local else pins[-1], False)
            if not mobile and not local:
                for key, attr, button in (
                    ("Home", "min", "scopeBack"),
                    ("End", "max", "scopeNext"),
                ):
                    p.locator("#scan").press(key)
                    n = int(p.locator("#scan").get_attribute(attr))
                    display(p, n, False)
                    assert p.locator("#" + button).is_disabled()
                p.locator("#scan").evaluate("""input=>{
                   for (const i of [1,5,2,3,6,4]) {
                     input.value=Number(input.min)+i;
                     input.dispatchEvent(new Event('input'));
                   }
                }""")
                display(p, int(p.locator("#scan").get_attribute("min")) + 4, False)
            p.locator("#scopeClose").click()
            p.wait_for_function("!document.querySelector('#scopeScreen>*')")
            assert select.evaluate("e=>document.activeElement===e")
            print("VERIFIED", tag, centre, "local" if local else "portable", flush=True)
        p.locator("#sameFrame").click()
        display(p, 57237, True)
        p.locator("#scopeNext").click()
        display(p, 57238, local)
        p.locator("#scopeLocate").click()
        p.wait_for_function("""()=>{
          const v=document.getElementById('monitor');
          return !v.seeking && v.paused && v.readyState>=2 &&
            Math.floor(v.currentTime*24)+56001===57238 &&
            location.hash==='#film-F57238' && !document.getElementById('scope').open;
        }""")
        p.evaluate("location.hash='#film-F56001'")
        p.wait_for_function("document.getElementById('sameFrame').hidden")
        p.keyboard.press("k")
        assert p.locator("#scope").is_hidden()
