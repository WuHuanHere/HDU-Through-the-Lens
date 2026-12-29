(() => {
  "use strict";
  const el = id => document.getElementById(id);
  const data = JSON.parse(el("data").textContent);
  const { fps, total, chapters, actions } = data;
  const video = el("film"), seek = el("seek"), list = el("shots");
  const stems = [el("mix"), el("music"), el("fx")];
  const pad = i => String(i).padStart(2, "0");
  const clock = f => [Math.floor(f / fps / 60), Math.floor(f / fps) % 60, f % fps].map(pad).join(":");
  const clamp = f => Math.max(0, Math.min(total - 1, Math.round(f)));
  const now = () => clamp(Math.floor(video.currentTime * fps + .0001));
  const sections = [
    ["序章 · 清晨入校", "钢琴起音，门塔迎面升起。校徽移向画面中央，视线落到红色桁架下。"],
    ["主歌 · 水面与砖墙", "沿红砖立面掠过，水声先于浅渠抵达。视线跟随倒影转向三省问天，再降进教学区。"],
    ["间奏 · 读书园", "放慢到步行的速度。翻页声靠近，焦点从同窗的肩头移到图书馆的题字。"],
    ["第一段副歌 · 穿过四季", "从春花飞向初雪。宿舍窗格接上藤廊的柱列，每半秒穿过一跨。"],
    ["第二段副歌 · 起跑", "从弯道贴地切入，蹬地、越肩、冲线连成一镜。湖水声提前进入直道。"],
    ["尾声 · 夜归", "鼓声退去，回到入夜的问鼎广场。镜头从南门后退，留下红色长虹和最后的余音。"]
  ];
  let current = -1, selected = -1, pending = null;
  seek.max = total - 1;

  function button(parent, cls, label, index) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = cls;
    b.setAttribute("aria-label", label + "，" + clock(index));
    b.addEventListener("click", () => go(index));
    parent.append(b);
    return b;
  }

  const shots = chapters.map(x => {
    const b = button(list, "shot", x.label, x.start);
    const img = document.createElement("img");
    img.alt = "";
    img.src = x.image;
    const caption = document.createElement("span");
    const title = document.createElement("b"), small = document.createElement("small");
    title.textContent = x.label;
    small.textContent = clock(x.start) + "  ·  " + x.key;
    caption.append(title, small);
    b.append(img, caption);
    const tick = document.createElement("i");
    tick.style.left = (100 * x.start / total) + "%";
    el("ticks").append(tick);
    return b;
  });
  const jumps = actions.map(x => {
    const b = button(el("actions"), "action", x.name, x.index);
    b.dataset.frame = String(x.index + 1);
    const time = document.createElement("time");
    time.textContent = (x.index / fps).toFixed(2) + " s";
    b.append(x.name, time);
    return b;
  });
  function reveal(b) {
    if (list.matches(":hover") && !video.paused) return;
    const area = list.getBoundingClientRect(), rect = b.getBoundingClientRect();
    if (list.scrollWidth > list.clientWidth + 1) {
      if (rect.left < area.left || rect.right > area.right)
        list.scrollLeft += rect.left - area.left;
    } else if (rect.top < area.top || rect.bottom > area.bottom) {
      list.scrollTop += rect.top - area.top - (area.height - rect.height) / 2;
    }
  }
  function display(f) {
    if (current === f) return;
    current = f;
    const i = chapters.findIndex(s => f >= s.start && f < s.stop);
    const shot = chapters[i];
    if (selected !== i) {
      selected = i;
      shots.forEach((b, j) => b.setAttribute("aria-current", String(i === j)));
      el("prev").disabled = !i;
      el("next").disabled = i === chapters.length - 1;
      el("chapter").textContent = shot.label;
      el("counter").textContent = pad(i + 1) + " / " + chapters.length;
      reveal(shots[i]);
    }
    el("position").textContent = "剪辑 " + (f + 1) + "　/　" + shot.key + " · F" + (shot.stage[0] + f - shot.start);
    el("clock").textContent = clock(f);
    el("clock").hash = "#frame-" + (f + 1);
    seek.value = f;
    seek.setAttribute("aria-valuetext", shot.label + "，第 " + (f + 1) + " 帧");
    el("tape").style.setProperty("--pos", (f * 100 / (total - 1)) + "%");
    const phrase = sections[Math.floor(f / (fps * 16))];
    if (el("phrase").textContent !== phrase[0]) {
      el("phrase").textContent = phrase[0];
      el("description").textContent = phrase[1];
    }
    const event = actions.find(x => x.index === f);
    jumps.forEach((b, j) => b.setAttribute("aria-pressed", String(actions[j] === event)));
    const mark = event || shot;
    const delta = mark.attack?.delta_ms;
    const label = event ? event.name : "本镜起点";
    const text = delta == null ? "尾音舒展，这一剪附近未检测到明显起音。" :
      label + "附近的音乐起音" + (delta < 0 ? "提前 " : "稍后 ") + Math.abs(delta).toFixed(2) + " ms";
    if (el("attack").textContent !== text) el("attack").textContent = text;
  }
  function go(f) {
    video.pause();
    stems.forEach(s => s.pause());
    pending = clamp(f);
    display(pending);
    if (video.readyState >= 1) {
      // Chromium rounds seeks to whole microseconds. Seek two video ticks
      // inside the frame so a rounded-down PTS cannot show its predecessor.
      video.currentTime = pending === 0 ? 0 : pending / fps + 2 / 24000;
      pending = null;
    }
  }
  function hash() {
    const match = /^#frame-([1-9][0-9]{0,3})$/.exec(location.hash);
    const shot = chapters.find(x => "#" + x.key === location.hash);
    if (match) go(Number(match[1]) - 1);
    else if (shot) go(shot.start);
    else if (current < 0) display(0);
  }
  video.addEventListener("loadedmetadata", () => {
    el("fault").hidden = true;
    if (pending !== null) go(pending);
  });
  video.addEventListener("error", () => { el("fault").hidden = false; });
  if (video.error) el("fault").hidden = false;
  const update = () => {
    if (!video.seeking && pending === null) display(now());
  };
  ["seeked", "pause", "ended"].forEach(name => video.addEventListener(name, update));
  if (video.requestVideoFrameCallback) {
    const paint = (_, info) => {
      if (!video.seeking && !video.paused && pending === null)
        display(clamp(info.mediaTime * fps));
      video.requestVideoFrameCallback(paint);
    };
    video.requestVideoFrameCallback(paint);
  } else video.addEventListener("timeupdate", update);
  const players = [video, ...stems];
  players.forEach(item => item.addEventListener("play", () => {
    if (!item.paused) players.forEach(other => { if (item !== other) other.pause(); });
  }));
  el("align").onclick = () => {
    video.pause();
    const index = pending ?? now();
    stems.forEach(s => {
      s.pause();
      s.currentTime = index / fps;
    });
  };
  seek.oninput = () => go(seek.valueAsNumber);
  el("prev").onclick = () => go(chapters[Math.max(0, selected - 1)].start);
  el("next").onclick = () => go(chapters[Math.min(chapters.length - 1, selected + 1)].start);
  window.addEventListener("keydown", e => {
    if (e.altKey || e.ctrlKey || e.metaKey || ["AUDIO", "INPUT", "TEXTAREA", "SELECT"].includes(e.target.tagName)) return;
    if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
      e.preventDefault();
      go(current + (e.key === "ArrowRight" ? 1 : -1));
    }
  });
  window.addEventListener("hashchange", hash);
  hash();
})();
