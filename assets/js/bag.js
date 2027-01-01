// The bag: prices, storage and arithmetic. No DOM in here, so the tests can run it in Node.
import data from "./data.js";

const KEY = "deshthread_cart_v2";
const ORDERS = "deshthread_orders_v1";
const MAX = 10;
export const { products, categories, delivery } = data;
export const find = (id) => products.find((p) => p.id === id);
export const taka = (n) => `৳${Number(n).toLocaleString("en-US")}`;

const memory = new Map(); // private windows can refuse localStorage
const read = (k) => { try { return JSON.parse(localStorage.getItem(k) ?? "null"); } catch { return memory.get(k) ?? null; } };
const write = (k, v) => { memory.set(k, v); try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* kept in memory */ } };

/** Drop anything that is not a real product, size or quantity. */
export function clean(lines) {
  const out = new Map();
  for (const l of Array.isArray(lines) ? lines : []) {
    const p = find(l?.id);
    const qty = Math.trunc(Number(l?.qty));
    if (!p || !p.sizes.includes(l.size) || !(qty > 0)) continue;
    const key = `${p.id}__${l.size}`;
    const had = out.get(key)?.qty ?? 0;
    out.set(key, { key, id: p.id, size: l.size, qty: Math.min(MAX, had + qty) });
  }
  return [...out.values()];
}

export const bag = () => clean(read(KEY));
const save = (lines) => { write(KEY, lines); globalThis.dispatchEvent?.(new Event("bag")); return lines; };

export function add(id, size, qty = 1) {
  return save(clean([...bag(), { id, size, qty }]));
}
export function setQty(key, qty) {
  return save(clean(bag().map((l) => (l.key === key ? { ...l, qty } : l)).filter((l) => l.qty > 0)));
}
export const empty = () => save([]);

export function fee(subtotal, district) {
  if (subtotal >= delivery.freeFrom) return 0;
  return district === "Dhaka" ? delivery.dhaka : delivery.outside;
}

export function totals(lines, district) {
  const count = lines.reduce((n, l) => n + l.qty, 0);
  const subtotal = lines.reduce((n, l) => n + find(l.id).price * l.qty, 0);
  const saved = lines.reduce((n, l) => n + (find(l.id).was - find(l.id).price) * l.qty, 0);
  const ship = !count ? 0 : district || subtotal >= delivery.freeFrom ? fee(subtotal, district) : null;
  return { count, subtotal, saved, ship, total: subtotal + (ship ?? 0) };
}

/** Accepts 01XXXXXXXXX, +8801XXXXXXXXX and Bangla digits. Returns the 11-digit form or null. */
export function phone(text) {
  const latin = String(text).replace(/[০-৯]/g, (d) => "০১২৩৪৫৬৭৮৯".indexOf(d)).replace(/[\s().-]/g, "");
  const m = latin.match(/^(?:\+?88)?(01[3-9]\d{8})$/);
  return m ? m[1] : null;
}

export const orders = () => { const o = read(ORDERS); return Array.isArray(o) ? o : []; };
export function place(details) {
  const lines = bag().map((l) => ({ ...l, name: find(l.id).name, price: find(l.id).price }));
  if (!lines.length) throw new Error("The bag is empty");
  const t = totals(lines, details.district);
  const code = `DT-${Date.now().toString(36).slice(-5).toUpperCase()}${Math.floor(Math.random() * 36 ** 2).toString(36).padStart(2, "0").toUpperCase()}`;
  const order = { code, at: new Date().toISOString(), ...details, lines, subtotal: t.subtotal, ship: t.ship, total: t.total };
  write(ORDERS, [order, ...orders()].slice(0, 50));
  empty();
  return order;
}
