(() => {
  "use strict";
  const byId = id => document.getElementById(id);
  const table = JSON.parse(byId("data").textContent);
  const film = byId("film"), seek = byId("seek");
  const rooms = [film, byId("music"), byId("fx")];
  const chapters = Array.from(document.querySelectorAll(".chapter"));
  const firstHint = byId("hint").textContent;
  const cuts = table.cuts;
  const last = table.toOld.length - 1;
  const clamp = f => Math.max(0, Math.min(last, Math.round(f)));
  const fps = 24;
  const pad = n => String(n).padStart(2, "0");
  const clock = f => [Math.floor(f / (60 * fps)), Math.floor(f / fps) % 60, f % fps].map(pad).join(":");
  const at = (list, f) => list.reduce((a, n, i) => f >= n ? i : a, 0);
  let version = "wind", current = 0, cut = 0, active = -1, pending = null, raf = 0;
  const isWind = () => version === "wind";
  const start = i => cuts[i][isWind() ? "new" : "old"];
  const fromWind = f => isWind() ? f : table.toOld[f];
  const toWind = f => isWind() ? f : table.toWind[f];
  const frameNow = () => clamp(Math.floor(film.currentTime * fps + 0.00001));
  const show = (index, force) => {
    if (current === index && !force) return;
    current = index;
    cut = at(cuts.map((_,i) => start(i)), index);
    const item = cuts[cut];
    const stage = isWind() ? item.first + index - item.new : index + 56001;
    const camera = (isWind() ? item.camera : item.stage).split(" ")[0];
    byId("clock").textContent = clock(index);
    byId("clock").setAttribute("href", "#" + version + "-" + (index + 1));
    byId("name").textContent = item.title;
    byId("camera").textContent = camera + "  /  F" + stage;
    byId("previous").disabled = cut === 0;
    byId("next").disabled = cut === cuts.length - 1;
    seek.value = index;
    seek.setAttribute("aria-valuetext", clock(index) + " " + item.title);
    const p = 100 * index / last;
    byId("played").style.clipPath = "inset(0 " + (100-p) + "% 0 0)";
    byId("needle").style.left = p + "%";
    const k = at(table.chapters, toWind(index));
    if (k !== active || force) {
      active = k;
      chapters.forEach((button,i) => {
        button.setAttribute("aria-current", String(i === k));
        const frame = fromWind(table.chapters[i]);
        button.querySelector("time").textContent = clock(frame).slice(0,5);
        button.title = clock(frame);
      });
      const box = byId("chapters");
      const cur = chapters[k].getBoundingClientRect(), bounds = box.getBoundingClientRect();
      if (box.scrollHeight > box.clientHeight + 1) {
        if (cur.bottom > bounds.bottom) box.scrollTop += cur.bottom - bounds.bottom;
        else if (cur.top < bounds.top) box.scrollTop -= bounds.top - cur.top;
      }
    }
  };
  const tick = () => {
    if (!film.seeking && !pending) show(frameNow());
    if (!film.paused && !film.ended) raf = requestAnimationFrame(tick);
  };
  const sync = () => { if (!pending && !film.seeking) show(frameNow()); };
  const apply = () => {
    if (!pending || film.readyState === 0) return;
    const {index, resume} = pending;
    pending = null;
    film.currentTime = index / fps;
    show(index, true);
    if (resume) film.play().catch(() => film.pause());
  };
  const seekFrame = (value, pause) => {
    if (pause) film.pause();
    const index = clamp(value);
    if (pending || !film.readyState) {
      pending = {index, resume: !pause && (pending?.resume || !film.paused)};
      show(index, true);
      apply();
      return;
    }
    film.currentTime = index / fps;
    show(index, true);
  };
  function choose(next, exact) {
    if (next === version && exact === undefined) return;
    const index = exact === undefined ? (isWind() ? table.toOld[current] : table.toWind[current]) : clamp(exact);
    if (next === version) { seekFrame(index, false); return; }
    const resume = pending ? pending.resume : !film.paused && !film.ended;
    pending = {index, resume};
    film.pause();
    version = next;
    active = -1;
    document.body.classList.toggle("original", !isWind());
    [byId("wind"),byId("old")].forEach(btn => btn.setAttribute("aria-pressed",String(btn.id === version)));
    byId("headline").textContent = isWind() ? "风起下沙" : "逐光";
    document.title = byId("headline").textContent + " · HDU Through the Lens";
    byId("fault").hidden = true;
    byId("hint").textContent = isWind()
      ? firstHint
      : "原剪使用另一首配乐。按 B 在相同的取景位置切换，已剪去的片尾会停在新版最后保留的画面。";
    byId("direct").setAttribute("href",table.paths[version]);
    byId("credit").setAttribute("href",table.credits[version]);
    film.src = table.paths[version];
    film.load();
    show(index, true);
  }
  byId("wind").onclick = () => choose("wind");
  byId("old").onclick = () => choose("old");
  byId("previous").onclick = () => seekFrame(start(Math.max(0, cut-1)), false);
  byId("next").onclick = () => seekFrame(start(Math.min(cuts.length-1, cut+1)), false);
  chapters.forEach((el,i) => el.onclick = () => {
    seekFrame(fromWind(table.chapters[i]), false);
    if (film.getBoundingClientRect().bottom <= 70) film.scrollIntoView({block:"nearest"});
  });
  seek.addEventListener("input", () => seekFrame(Number(seek.value), false));
  film.addEventListener("loadedmetadata",apply);
  film.addEventListener("play",() => { cancelAnimationFrame(raf); tick(); });
  film.addEventListener("pause",() => { cancelAnimationFrame(raf); sync(); });
  ["seeked","timeupdate","ended"].forEach(event => film.addEventListener(event,sync));
  film.addEventListener("error",() => { byId("fault").hidden = false; });
  rooms.forEach(playing => playing.addEventListener("play", () => {
    rooms.forEach(other => { if (other !== playing) other.pause(); });
    if (playing !== film && pending) pending.resume = false;
  }));
  document.addEventListener("keydown", e => {
    if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey || e.target.matches("audio")) return;
    if (e.code === "KeyB" && !e.repeat) {
      e.preventDefault();
      choose(isWind() ? "old" : "wind");
      return;
    }
    if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
      e.preventDefault();
      seekFrame(current + (e.key === "ArrowRight" ? 1 : -1), true);
    }
  }, true);
  const link = () => {
    const m = location.hash.match(/^#(wind|old)-([1-9][0-9]{0,3})$/);
    if (m) choose(m[1], Number(m[2])-1);
  };
  window.addEventListener("hashchange", link);
  document.querySelectorAll(".cue").forEach(a => a.addEventListener("click", e => {
    if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
    e.preventDefault();
    film.pause();
    if (pending) pending.resume = false;
    if (location.hash === a.hash) link();
    else location.hash = a.hash;
    film.scrollIntoView({block:"center"});
    film.focus({preventScroll:true});
  }));
  show(0, true);
  link();
})();
