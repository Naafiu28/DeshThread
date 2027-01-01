// Turn a product round with a finger, mouse or the arrow keys. 24 frames, 15 degrees apart.
const FRAMES = 24;
const ROOT = document.documentElement.dataset.root || "";
// Load opposite sides first, then fill the gaps, so dragging works before everything has arrived.
const ORDER = [0, 12, 6, 18, 3, 9, 15, 21, 1, 2, 4, 5, 7, 8, 10, 11, 13, 14, 16, 17, 19, 20, 22, 23];
const calm = matchMedia("(prefers-reduced-motion: reduce)");
const cache = new Map();

function frames(id) {
  if (!cache.has(id)) cache.set(id, { list: Array(FRAMES).fill(null), promise: null });
  return cache.get(id);
}

export function load(id) {
  const set = frames(id);
  set.promise ??= (async () => {
    for (const n of ORDER) {
      const img = new Image();
      img.src = `${ROOT}assets/products/${id}/spin-${String(n).padStart(2, "0")}.webp`;
      try { await img.decode(); set.list[n] = img; } catch { /* a missing frame is skipped, its neighbour is shown */ }
    }
  })();
  return set.promise;
}

function side(deg) {
  if (deg < 23 || deg > 337) return "front";
  if (deg < 158) return "right side";
  if (deg <= 202) return "back";
  return "left side";
}

export class Spin {
  constructor(el) {
    this.el = el;
    this.id = el.dataset.spin;
    this.img = el.querySelector("img");
    this.canvas = Object.assign(document.createElement("canvas"), { width: 480, height: 600 });
    this.ctx = this.canvas.getContext("2d");
    el.append(this.canvas);
    this.angle = 0;
    this.speed = 0;
    this.raf = 0;
    el.tabIndex = 0;
    el.setAttribute("role", "slider");
    el.setAttribute("aria-valuemin", "0");
    el.setAttribute("aria-valuemax", "345");
    this.label();
    el.addEventListener("pointerdown", (e) => this.down(e));
    el.addEventListener("pointermove", (e) => this.move(e));
    for (const t of ["pointerup", "pointercancel", "lostpointercapture"]) el.addEventListener(t, () => this.up());
    el.addEventListener("keydown", (e) => this.key(e));
    el.addEventListener("dragstart", (e) => e.preventDefault());
    el.addEventListener("pointerenter", () => load(this.id), { once: true });
  }

  label(name = this.img.alt.replace(/, front$/, "")) {
    this.name = name;
    this.el.setAttribute("aria-label", `Turn the ${name}`);
    this.say();
  }

  say() {
    const deg = ((Math.round(this.angle / 15) * 15) % 360 + 360) % 360;
    this.el.setAttribute("aria-valuenow", String(deg % 360));
    this.el.setAttribute("aria-valuetext", side(deg));
  }

  draw() {
    const { list } = frames(this.id);
    const want = ((Math.round(this.angle / 15) % FRAMES) + FRAMES) % FRAMES;
    let pick = null;
    for (let d = 0; d <= FRAMES / 2 && !pick; d++) pick = list[(want + d) % FRAMES] || list[(want - d + FRAMES) % FRAMES];
    if (pick && pick !== this.shown) {
      this.ctx.clearRect(0, 0, 480, 600);
      this.ctx.drawImage(pick, 0, 0, 480, 600);
      this.shown = pick;
    }
    // At rest facing front, show the sharper still instead of the spin frame.
    this.el.classList.toggle("turned", Boolean(this.shown) && (want !== 0 || this.dragging || this.raf !== 0));
    this.say();
  }

  down(e) {
    if (e.button) return;
    load(this.id);
    this.stop();
    this.dragging = true;
    this.x = e.clientX;
    this.t = e.timeStamp;
    this.el.setPointerCapture(e.pointerId);
    this.el.dispatchEvent(new CustomEvent("turned", { bubbles: true }));
  }

  move(e) {
    if (!this.dragging) return;
    const dx = e.clientX - this.x;
    const dt = Math.max(1, e.timeStamp - this.t);
    const per = 300 / this.el.clientWidth; // one swipe across is most of a full turn
    this.angle += dx * per;
    this.speed = (dx * per) / dt;
    this.x = e.clientX;
    this.t = e.timeStamp;
    this.draw();
  }

  up() {
    if (!this.dragging) return;
    this.dragging = false;
    if (calm.matches || Math.abs(this.speed) < 0.05) { this.draw(); return; }
    let last = performance.now();
    const glide = (now) => {
      const dt = Math.min(40, now - last);
      last = now;
      this.angle += this.speed * dt;
      this.speed *= Math.exp(-dt / 260);
      this.raf = Math.abs(this.speed) > 0.02 ? requestAnimationFrame(glide) : 0;
      this.draw();
    };
    this.raf = requestAnimationFrame(glide);
  }

  key(e) {
    const step = { ArrowLeft: -15, ArrowDown: -15, ArrowRight: 15, ArrowUp: 15, PageUp: 45, PageDown: -45 }[e.key];
    if (step === undefined && e.key !== "Home" && e.key !== "End") return;
    e.preventDefault();
    load(this.id).then(() => this.draw());
    this.stop();
    this.angle = e.key === "Home" ? 0 : e.key === "End" ? 180 : this.angle + step;
    this.draw();
    this.el.dispatchEvent(new CustomEvent("turned", { bubbles: true }));
  }

  stop() {
    cancelAnimationFrame(this.raf);
    this.raf = 0;
    this.speed = 0;
  }

  /** One full turn that slows to a stop facing front. */
  async turn(ms = 1700) {
    if (calm.matches) return;
    const id = this.id;
    await load(id);
    if (this.id !== id || this.dragging || this.angle % 360) return;
    const start = performance.now();
    const tick = (now) => {
      const k = Math.min(1, (now - start) / ms);
      this.angle = 360 * (1 - (1 - k) ** 3);
      this.raf = k < 1 ? requestAnimationFrame(tick) : 0;
      if (k === 1) this.angle = 0;
      this.draw();
    };
    this.raf = requestAnimationFrame(tick);
  }

  async show(id, name) {
    this.stop();
    this.id = id;
    this.angle = 0;
    this.shown = null;
    this.el.classList.remove("turned");
    this.img.src = `${ROOT}assets/products/${id}/front.webp`;
    this.img.alt = `${name}, front`;
    this.label(name);
    this.ctx.clearRect(0, 0, 480, 600);
    try { await this.img.decode(); } catch { /* keep going; the spin frames still load */ }
  }
}
