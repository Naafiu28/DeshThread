import { add, bag, delivery, find, fee, orders, phone, place, products, setQty, taka, totals } from "./bag.js";
import { Spin, load } from "./spin.js";

const ROOT = document.documentElement.dataset.root || "";
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const saver = navigator.connection?.saveData === true;

/** Small element builder. Text always goes in as text, never as HTML. */
function h(tag, props = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k in el && k !== "list") el[k] = v;
    else el.setAttribute(k, v);
  }
  el.append(...kids.flat().filter((k) => k !== null && k !== undefined && k !== false));
  return el;
}
const productUrl = (p) => `${ROOT}p/${p.slug}.html`;
const thumb = (id) => h("img", { src: `${ROOT}assets/products/${id}/spin-00.webp`, width: 480, height: 600, alt: "" });

/* old links from the first version of the site */
const old = location.hash.match(/^#\/(shop|lookbook|about|product)(?:\/([\w-]+))?(?:\?cat=(.+))?/);
if (old) {
  const cats = { Panjabi: "panjabi", "Winter Wear": "winter", Streetwear: "street", "Women & Ethnic": "women", Footwear: "shoes", Accessories: "accessories" };
  const cat = cats[decodeURIComponent(old[3] ?? "")];
  const to = { shop: `shop.html${cat ? `?category=${cat}` : ""}`, lookbook: "lookbook.html", about: "story.html", product: find(old[2]) ? `p/${find(old[2]).slug}.html` : "shop.html" }[old[1]];
  location.replace(ROOT + to);
}

/* ---------- theme ---------- */
const themeBtn = $("[data-theme-toggle]");
function theme(next) {
  if (next) {
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem("deshthread_theme_v2", next); } catch { /* not remembered in private windows */ }
  }
  const dark = document.documentElement.dataset.theme === "dark";
  themeBtn.setAttribute("aria-label", dark ? "Switch to white theme" : "Switch to black theme");
  $('meta[name="theme-color"]').content = dark ? "#000000" : "#ffffff";
}
theme();
themeBtn.addEventListener("click", () => theme(document.documentElement.dataset.theme === "dark" ? "light" : "dark"));

/* ---------- dialogs: every close button, the Esc key and the backdrop all close ---------- */
const open = (id) => { const d = document.getElementById(id); if (d && !d.open) d.showModal(); };
document.addEventListener("click", (e) => {
  const opener = e.target.closest("[data-open]");
  if (opener) { opener.closest("dialog")?.close(); open(opener.dataset.open); return; }
  const closer = e.target.closest("[data-close]");
  if (closer) { closer.closest("dialog").close(); return; }
  if (e.target instanceof HTMLDialogElement) {
    const r = e.target.getBoundingClientRect();
    const inside = e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom;
    if (!inside) e.target.close();
  }
});

/* ---------- toast ---------- */
const toastEl = $("[data-toast]");
let toastTimer;
function toast(text, action) {
  toastEl.replaceChildren(h("span", {}, text), action ? h("button", { type: "button", onclick: () => { toastEl.classList.remove("on"); action.run(); } }, action.label) : "");
  toastEl.classList.add("on");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toastEl.classList.remove("on"), 4200);
}

/* ---------- bag ---------- */
function lineRow(l, editable) {
  const p = find(l.id);
  return h("div", { className: "line" },
    thumb(l.id),
    h("div", {}, h("a", { href: productUrl(p) }, p.name), h("small", {}, `Size ${l.size}${editable ? "" : `, ${l.qty} pcs`}`)),
    h("b", {}, taka((l.price ?? p.price) * l.qty)),
    editable && h("div", { className: "step", role: "group", "aria-label": `Quantity of ${p.name}, size ${l.size}` },
      h("button", { type: "button", "aria-label": "One less", onclick: () => setQty(l.key, l.qty - 1) }, "\u2212"),
      h("output", {}, String(l.qty)),
      h("button", { type: "button", "aria-label": "One more", disabled: l.qty >= 10, onclick: () => setQty(l.key, l.qty + 1) }, "+")),
    editable && h("button", { type: "button", className: "link", "aria-label": `Remove ${p.name}, size ${l.size}`, onclick: () => setQty(l.key, 0) }, "Remove"));
}
const sumRow = (label, value, total) => h("p", { className: `sum${total ? " total" : ""}` }, h("span", {}, label), h("span", {}, value));

function drawBag() {
  const lines = bag();
  const t = totals(lines);
  $("[data-bag-count]").textContent = String(t.count);
  $(".bag-btn").setAttribute("aria-label", `Open bag, ${t.count} ${t.count === 1 ? "piece" : "pieces"}`);
  const body = $("[data-bag-lines]");
  const foot = $("[data-bag-foot]");
  const focus = document.activeElement?.getAttribute("aria-label");
  if (!lines.length) {
    body.replaceChildren(h("div", { className: "empty" }, h("h3", {}, "Nothing in here yet"), h("p", {}, "Tap a size under any piece to add it."), h("a", { className: "btn", href: `${ROOT}shop.html` }, "Shop all pieces")));
    foot.replaceChildren();
  } else {
    body.replaceChildren(...lines.map((l) => lineRow(l, true)));
    const left = delivery.freeFrom - t.subtotal;
    foot.replaceChildren(
      h("p", {}, left > 0 ? `Add ${taka(left)} more for free delivery.` : "Delivery is free on this order."),
      h("div", { className: "free" }, h("i", { style: `width:${Math.min(100, (t.subtotal / delivery.freeFrom) * 100)}%` })),
      sumRow("You save", taka(t.saved)),
      sumRow("Subtotal", taka(t.subtotal), true),
      h("a", { className: "btn wide", href: `${ROOT}checkout.html` }, "Check out"));
  }
  if (focus && $("#bag").open) $(`[aria-label="${CSS.escape(focus)}"]`, body)?.focus();
}
addEventListener("bag", drawBag);
addEventListener("storage", drawBag); // keep several tabs in step
addEventListener("pageshow", drawBag);
drawBag();

document.addEventListener("click", (e) => {
  const b = e.target.closest("[data-add]");
  if (!b) return;
  add(b.dataset.add, b.dataset.size);
  toast(`${find(b.dataset.add).name}, ${b.dataset.size}: in your bag`, { label: "Open bag", run: () => open("bag") });
});

/* ---------- search ---------- */
const match = (p, q) => q.toLowerCase().split(/\s+/).filter(Boolean).every((w) => `${p.name} ${p.bn} ${p.category} ${p.line} ${p.fabric}`.toLowerCase().includes(w));
const hits = $("[data-search-hits]");
$("#q").addEventListener("input", (e) => {
  const q = e.target.value.trim();
  const found = q ? products.filter((p) => match(p, q)).slice(0, 6) : [];
  hits.replaceChildren(...(found.length ? found.map((p) => h("a", { href: productUrl(p) }, thumb(p.id), h("span", {}, p.name), h("b", {}, taka(p.price)))) : q ? [h("p", {}, `No piece matches "${q}". Try panjabi, scarf or hoodie.`)] : []));
});

/* ---------- spin viewers ---------- */
const spins = new Map($$("[data-spin]").map((el) => [el, new Spin(el)]));
for (const [el, s] of spins) {
  if (!("auto" in el.dataset)) continue;
  el.addEventListener("turned", () => $("[data-spin-hint]")?.classList.add("gone"), { once: true });
  if (!saver) s.turn();
}
/* cards turn under the pointer */
if (matchMedia("(hover: hover)").matches) {
  for (const pic of $$(".card-pic")) {
    const id = pic.closest("[data-card]").dataset.card;
    const img = $("img", pic);
    const first = img.src;
    let ready = false;
    pic.addEventListener("pointerenter", () => load(id).then(() => { ready = true; }));
    pic.addEventListener("pointermove", (e) => {
      if (!ready) return;
      const r = pic.getBoundingClientRect();
      const n = Math.min(23, Math.max(0, Math.floor(((e.clientX - r.left) / r.width) * 24)));
      img.src = first.replace("spin-00", `spin-${String((n + 12) % 24).padStart(2, "0")}`);
    });
    pic.addEventListener("pointerleave", () => { img.src = first; });
  }
}

/* ---------- home hero ---------- */
const hero = $("[data-hero]");
if (hero) {
  const list = JSON.parse(hero.dataset.hero);
  const spin = spins.get($(".hero-spin"));
  const play = $("[data-hero-play]");
  const icons = { pause: play.innerHTML, play: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.5v13l10.5-6.500z"/></svg>' };
  let at = 0;
  let timer = 0;
  let playing = !calm && !saver;
  const price = (p) => [h("p", { className: "price big" }, h("strong", {}, taka(p.price)), " ", h("s", {}, h("span", { className: "sr" }, "Regular price "), taka(p.was)), " ", h("span", { className: "save" }, `Save ${taka(p.was - p.price)}`))];
  async function show(i, byHand) {
    at = (i + list.length) % list.length;
    const p = list[at];
    $$("[data-hero-pick]").forEach((b, n) => b.setAttribute("aria-pressed", String(n === at)));
    const link = $("[data-hero-link]");
    link.textContent = p.name;
    link.href = $("[data-hero-cta]").href = `${ROOT}p/${p.slug}.html`;
    $("[data-hero-line]").textContent = p.line;
    $("[data-hero-price]").replaceChildren(...price(p));
    await spin.show(p.id, p.name);
    spin.turn(1500);
    if (byHand) set(false);
  }
  function set(on) {
    playing = on;
    play.innerHTML = on ? icons.pause : icons.play;
    play.setAttribute("aria-label", on ? "Pause" : "Play");
    clearInterval(timer);
    if (on) timer = setInterval(() => { if (!document.hidden && !hero.matches(":focus-within")) show(at + 1); }, 6500);
  }
  play.addEventListener("click", () => { set(!playing); play.blur(); });
  $$("[data-hero-pick]").forEach((b, i) => b.addEventListener("click", () => show(i, true)));
  $(".hero-spin").addEventListener("turned", () => set(false));
  set(playing);
  if (!saver) spin.turn();
}

/* ---------- delivery quote ---------- */
$("[data-quote]")?.addEventListener("change", (e) => {
  const d = e.target.value;
  $("[data-quote-out]").textContent = d ? `${d}: ${taka(fee(0, d))}, ${d === "Dhaka" ? delivery.dhakaTime : delivery.outsideTime}. Free from ${taka(delivery.freeFrom)}.` : `Free on every order of ${taka(delivery.freeFrom)} or more.`;
});
$("[data-quote]")?.addEventListener("submit", (e) => e.preventDefault());

/* ---------- shop filters, kept in the address so they can be shared ---------- */
const filters = $("[data-filters]");
if (filters) {
  const holder = $(".shop-grid");
  const cards = new Map($$("[data-card]", holder).map((c) => [c.dataset.card, c]));
  const fromUrl = () => {
    const q = new URLSearchParams(location.search);
    for (const k of ["size", "sort", "q"]) filters.elements[k].value = q.get(k) ?? "";
    const r = $(`[name="category"][value="${CSS.escape(q.get("category") ?? "")}"]`, filters) ?? $('[name="category"]', filters);
    r.checked = true;
  };
  const apply = (push) => {
    const f = Object.fromEntries(new FormData(filters));
    let list = products.filter((p) => (!f.category || p.category === f.category) && (!f.size || p.sizes.includes(f.size)) && match(p, f.q ?? ""));
    const by = { low: (a, b) => a.price - b.price, high: (a, b) => b.price - a.price, saving: (a, b) => (b.was - b.price) / b.was - (a.was - a.price) / a.was }[f.sort];
    if (by) list = [...list].sort(by);
    for (const c of cards.values()) c.hidden = true;
    for (const p of list) { const c = cards.get(p.id); c.hidden = false; holder.append(c); }
    $("[data-empty]").hidden = list.length > 0;
    $("[data-shop-count]").textContent = `${list.length} ${list.length === 1 ? "piece" : "pieces"}`;
    $("[data-shop-title]").textContent = f.category ? $(`[value="${f.category}"] + span`, filters).textContent : "All pieces";
    if (push) {
      const q = new URLSearchParams(Object.entries(f).filter(([, v]) => v));
      history.replaceState(null, "", q.size ? `?${q}` : location.pathname);
    }
  };
  filters.addEventListener("input", () => apply(true));
  filters.addEventListener("submit", (e) => e.preventDefault());
  $("[data-clear]").addEventListener("click", () => { filters.reset(); apply(true); });
  addEventListener("popstate", () => { fromUrl(); apply(); });
  fromUrl();
  apply();
}

/* ---------- product page ---------- */
const buy = $("[data-buy]");
if (buy) {
  const id = $("[data-product]").dataset.product;
  const err = $("[data-size-error]");
  buy.noValidate = true;
  const submit = () => {
    const size = new FormData(buy).get("size");
    err.hidden = Boolean(size);
    if (!size) { $(".sizes").scrollIntoView({ block: "center", behavior: calm ? "auto" : "smooth" }); $(".sizes input").focus({ preventScroll: true }); return; }
    add(id, size);
    open("bag");
  };
  buy.addEventListener("submit", (e) => { e.preventDefault(); submit(); });
  buy.addEventListener("change", () => { err.hidden = true; });
  const bar = $("[data-buybar]");
  $("[data-buybar-add]").addEventListener("click", submit);
  new IntersectionObserver(([e]) => { bar.hidden = e.isIntersecting || e.boundingClientRect.top > 0; }).observe($(".btn.wide", buy));
  for (const b of $$("[data-zoom]")) b.addEventListener("click", () => { Object.assign($("#zoom img"), { src: b.dataset.zoom, alt: b.dataset.alt }); open("zoom"); });
}

/* ---------- checkout ---------- */
const checkout = $("[data-checkout]");
if (checkout) {
  const form = $("[data-checkout-form]");
  const draw = () => {
    const lines = bag();
    checkout.hidden = !lines.length;
    $("[data-checkout-empty]").hidden = Boolean(lines.length);
    const d = form.elements.district.value;
    const t = totals(lines, d);
    $("[data-summary]").replaceChildren(h("h2", {}, "Your order"), ...lines.map((l) => lineRow(l, true)), sumRow("Subtotal", taka(t.subtotal)), sumRow("Delivery", t.ship === null ? "Choose a district" : t.ship ? taka(t.ship) : "Free"), sumRow("Total", taka(t.total), true));
  };
  const rules = {
    name: (v) => v.trim().length >= 3 || "Enter the name the rider should ask for.",
    phone: (v) => Boolean(phone(v)) || "Enter an 11-digit mobile number that starts with 01.",
    district: (v) => Boolean(v) || "Choose your district.",
    address: (v) => v.trim().length >= 8 || "Add the house, road and area.",
  };
  const check = (k) => {
    const ok = rules[k](form.elements[k].value);
    const p = $(`[data-for="${k}"]`);
    p.id = `err-${k}`;
    p.textContent = ok === true ? "" : ok;
    form.elements[k].setAttribute("aria-invalid", String(ok !== true));
    form.elements[k].setAttribute("aria-describedby", p.id);
    return ok === true;
  };
  form.addEventListener("change", (e) => { if (e.target.name in rules) check(e.target.name); draw(); });
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const bad = Object.keys(rules).filter((k) => !check(k));
    if (bad.length) { form.elements[bad[0]].focus(); return; }
    const f = Object.fromEntries(new FormData(form));
    const o = place({ name: f.name.trim(), phone: phone(f.phone), district: f.district, address: f.address.trim(), pay: f.pay });
    location.href = `${ROOT}orders.html?new=${o.code}`;
  });
  addEventListener("bag", draw);
  addEventListener("pageshow", draw);
  draw();
}

/* ---------- orders ---------- */
const list = $("[data-orders]");
if (list) {
  const fresh = new URLSearchParams(location.search).get("new");
  const all = orders();
  list.replaceChildren(...(all.length ? all.map((o) => h("article", { className: "order" },
    h("h2", {}, o.code === fresh ? `Thank you, ${o.name}. Order ${o.code} is in.` : `Order ${o.code}`),
    h("p", {}, `${new Date(o.at).toLocaleString("en-GB", { dateStyle: "long", timeStyle: "short" })}. ${o.pay}. To ${o.address}, ${o.district}. Phone ${o.phone}.`),
    ...o.lines.filter((l) => find(l.id)).map((l) => lineRow(l, false)),
    sumRow("Delivery", o.ship ? taka(o.ship) : "Free"), sumRow("Total", taka(o.total), true),
    o.code === fresh ? h("p", { className: "note" }, "This is a demo, so nothing will be sent. The order is saved in this browser.") : null))
    : [h("div", { className: "empty" }, h("h2", {}, "No orders from this browser yet"), h("p", {}, "When you place one, it is listed here."), h("a", { className: "btn", href: `${ROOT}shop.html` }, "Shop all pieces"))]));
}
