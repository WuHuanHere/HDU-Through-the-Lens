"""Companion to the 76 shot book. The timeline and web view share one flight."""

import json
from pathlib import Path

import axis_edit
from campus_edit import FIRST, TOTAL
from produce_sky import digest
from roam_film import optical_table, signature

META = Path("data/metadata")
WALK = Path("output/HDU-walk-xiasha76.html")


def load(name):
    return json.loads((META / ("xiasha76-" + name + ".json")).read_text())


def configure(items, calendar, images, *, draft):
    record = load("axis")
    increments = load("axis-delta")
    assert record["scene_sha256"] == items["FINGERPRINT"]
    assert calendar["revision"] == record["revision"] == items["VERSION"] == "xiasha76"
    assert (calendar["first"], calendar["last"]) == (57153, 57344)
    gate = record["gate_frame"]
    assert gate == 57237 and record["frames"][str(gate)]["camera"] == axis_edit.CAMERA
    caps = sum(increments["added_crown_instances"].values())
    grove = sum(record["phenology"]["trees"].values())
    assert caps == 22 and grove == 85
    items.update(
        JOURNEY="掠过问鼎广场的水面，在三省问天的柱间穿过盛夏。飞抵图书馆，读书园已经落了雪。",
        PASSAGE="问鼎广场至图书馆",
        TRANSIT=(
            f"从第 48 秒到第 56 秒，沿校园中轴向北飞行 {record['length_m']:.1f} 米。"
            "春花从左侧掠过，贴近浅水后抬头，在第 51.5 秒穿过石柱。"
            "读书园从绿色转向金黄，镜头顺着图书馆的弧墙升起。"
        ),
        CROWN=(
            f"读书园多了 {caps} 棵按树枝形状覆雪的树。雪落在枝条上侧，树冠之间仍能望见楼体。"
            f"沿中轴新增 {increments['extra_flakes']:,} 片飘雪。连同其他区域，"
            f"共 {calendar['flakes']:,} 片，{calendar['tree_caps']} 棵树有枝头积雪。"
        ),
        SCOPE=(
            f"中轴旁 {grove} 棵树分批开花、变色和落叶。树种与积雪范围含推断。"
            "下方两张沿街细节由独立机位拍摄，展示同一校园在这一时刻的路肩与树枝。"
        ),
    )
    if draft:
        return
    inspection = load("web")
    assert inspection["edition"] == "xiasha76" and inspection["frame"] == 57464
    assert not WALK.is_symlink() and WALK.stat().st_size == inspection["page_bytes"]
    assert digest(WALK) == inspection["page_sha256"]
    assert digest(Path("scenes/xiasha76-explore.blend")) == inspection["scene_sha256"]
    assert digest(META / "xiasha76-positions.json") == inspection["paths_sha256"]
    assert inspection["flight"]["frames"] == TOTAL
    assert inspection["flight"]["view_signature"] == signature(optical_table(axis_edit))

    def walk(title, key):
        if isinstance(key, int):
            assert FIRST <= key < FIRST + TOTAL
            key = f"frame-{key}"
        else:
            assert key in inspection["presets"]
        return (
            f'<a href="{WALK.name}#{key}" target="_blank" rel="noopener">{title} ↗</a>'
        )

    def links(*targets):
        return '<div class="actions">' + "".join(walk(*p) for p in targets) + "</div>"

    jump = (
        f'<a id="axisFrame" href="{WALK.name}#frame-{FIRST}" target="_blank" '
        'rel="noopener">从本帧进入白天模型 ↗</a>'
        + """<script>
document.addEventListener('DOMContentLoaded', () => {
  const id = k => document.getElementById(k);
  const film = id('film'), jump = id('axisFrame'), input = id('index');
  // Changing a.hash expands the href attribute to a machine-specific file URL.
  const page = jump.getAttribute('href').split('#')[0];
  const fps = Number(id('seek').dataset.fps);
  function link(time, shown=false) {
    const n = shown ? Math.round(time*fps) : Math.floor(time*fps+.00001);
    const anchor = '#frame-'+Math.min(Number(input.max),Number(input.min)+Math.max(0,n));
    if (jump.hash !== anchor) jump.setAttribute('href', page+anchor);
  }
  function sync() {
    if (!id('playback').classList.contains('open')) {
      const selected = id('tabs').querySelector('button[aria-pressed=true]');
      link(selected ? Number(selected.dataset.start) : 0);
    } else if (!film.seeking) link(film.currentTime);
  }
  new MutationObserver(sync).observe(id('tabs'), {
    subtree:true, attributes:true, attributeFilter:['aria-pressed']
  });
  for (const event of ['seeked','timeupdate','pause']) film.addEventListener(event,sync);
  if (film.requestVideoFrameCallback) {
    const display = (_,metadata) => {
      if (!film.seeking && !film.paused) link(metadata.mediaTime,true);
      film.requestVideoFrameCallback(display);
    };
    film.requestVideoFrameCallback(display);
  }
  jump.addEventListener('click', () => { film.pause(); sync(); });
  sync();
});
</script>"""
    )
    assert items["PLAY"].count("</form>") == 1
    items["PLAY"] = items["PLAY"].replace("</form>", jump + "</form>")
    items["TOUR"] = walk("从南门步行", "ArrivalWalk")
    items["LINKS"] = (
        '<a href="HDU-axis-xiasha76.html">四季放映页 ↗</a>' + items["LINKS"]
    )
    items["STUDY"] = (
        f"<p>白天模型有 {len(inspection['presets'])} 个起点。拖动转头，按 WASD 移动，"
        "按 F 切换飞行。人物与光照固定在第 57464 帧。查看季节变化请打开漫游工程。</p>"
    ) + links(
        ("图书馆台阶", "StepsWalk"),
        ("林下桌席", "StudySeat"),
        ("藤廊", "VineInside"),
        ("东教学区", "EastGate"),
    )
    items["SNOW"] = (
        '<div class="showcase"><figure>'
        f'<img loading="lazy" width="1024" height="576" src="{images[gate]}" '
        'alt="石柱掠出画面，图书馆圆窗出现在前方">'
        "<figcaption>正片第 57237 帧　/　从柱间望向图书馆</figcaption></figure>"
        "<div><h3>在柱间停住镜头</h3><p>在白天的简化模型里转身，可以看到刚刚越过的铜环和浅水池。"
        "按 F 切换步行或飞行，复制视角可回到第 76 版 Blender 漫游工程。</p>"
        + links(("柱前", 57213), ("柱间", gate), ("读书园", 57280))
        + '<a href="HDU-axis-xiasha76.html#film-F57237">回到这一帧 ↗</a></div></div>'
    )
    items["MARKS"] = links(("从越肩机位看跑道", 57727))
    items["LAKE"] = links(("走到白天的月雅湖边", "Lake"))
