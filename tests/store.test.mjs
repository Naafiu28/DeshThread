// The bag's arithmetic, the catalogue, and every link and picture on every page.
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { dirname, join, normalize } from "node:path";
import { fileURLToPath } from "node:url";
import { beforeEach, test } from "node:test";
import { add, bag, clean, empty, fee, orders, phone, place, products, setQty, totals } from "../assets/js/bag.js";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const pages = [...readdirSync(ROOT).filter((f) => f.endsWith(".html")), ...readdirSync(join(ROOT, "p")).map((f) => `p/${f}`)];
beforeEach(() => empty());

test("adding the same size twice makes one line", () => {
  add("dt-2", "L");
  add("dt-2", "L");
  add("dt-2", "M");
  assert.deepEqual(bag().map((l) => [l.key, l.qty]), [["dt-2__L", 2], ["dt-2__M", 1]]);
  setQty("dt-2__L", 0);
  assert.equal(bag().length, 1);
});

test("a saved bag that was edited by hand cannot break the store", () => {
  const rubbish = [null, 7, { id: "nope", size: "M", qty: 1 }, { id: "dt-2", size: "XXXL", qty: 1 }, { id: "dt-2", size: "M", qty: -3 }, { id: "dt-2", size: "M", qty: "abc" }, { id: "dt-2", size: "M", qty: 999, price: 1 }];
  assert.deepEqual(clean(rubbish), [{ key: "dt-2__M", id: "dt-2", size: "M", qty: 10 }]);
  assert.deepEqual(clean("text"), []);
});

test("delivery is ৳70 in Dhaka, ৳130 elsewhere, and free from ৳2,500", () => {
  assert.deepEqual([fee(2499, "Dhaka"), fee(2499, "Sylhet"), fee(2500, "Sylhet")], [70, 130, 0]);
  add("dt-5", "M"); // ৳690
  assert.equal(totals(bag()).ship, null, "no price before a district is chosen");
  assert.equal(totals(bag(), "Khulna").total, 690 + 130);
  add("dt-2", "M"); // ৳2,150
  assert.deepEqual(totals(bag(), "Khulna"), { count: 2, subtotal: 2840, saved: 260 + 540, ship: 0, total: 2840 });
});

test("mobile numbers", () => {
  assert.deepEqual(["01712345678", "+880 1712-345678", "8801712345678", "০১৭১২৩৪৫৬৭৮", "01212345678", "0171234567", "hello"].map(phone), ["01712345678", "01712345678", "01712345678", "01712345678", null, null, null]);
});

test("placing an order keeps its prices and empties the bag", () => {
  add("dt-11", "One size", 3);
  const order = place({ name: "Tania", phone: "01712345678", district: "Dhaka", address: "Road 5", pay: "bKash" });
  assert.deepEqual([order.subtotal, order.ship, order.total], [1350, 70, 1420]);
  assert.match(order.code, /^DT-[0-9A-Z]{7}$/);
  assert.equal(bag().length, 0);
  assert.equal(orders()[0].code, order.code);
  assert.throws(() => place({ district: "Dhaka" }), /empty/);
});

test("every product has a fair saving, sizes, and a full set of photographs", () => {
  assert.equal(products.length, 12);
  for (const p of products) {
    assert.ok(p.was > p.price && p.sizes.length, p.id);
    for (const shot of ["front", "angle", "back", "detail", ...Array.from({ length: 24 }, (_, i) => `spin-${String(i).padStart(2, "0")}`)]) assert.ok(existsSync(join(ROOT, `assets/products/${p.id}/${shot}.webp`)), `${p.id}/${shot}`);
  }
});

test("every product has its own share picture", () => {
  const pictures = products.map((p) => createHash("sha256").update(readFileSync(join(ROOT, `assets/products/${p.id}/share.jpg`))).digest("hex"));
  assert.equal(new Set(pictures).size, products.length);
});

test("every link and picture on every page leads somewhere", () => {
  assert.equal(pages.length, 20);
  for (const page of pages) {
    const html = readFileSync(join(ROOT, page), "utf8").replace(/<script>.*?<\/script>/gs, "");
    const ids = [...html.matchAll(/\sid="([^"]+)"/g)].map((m) => m[1]);
    assert.equal(new Set(ids).size, ids.length, `${page} repeats an id`);
    assert.equal((html.match(/<h1[\s>]/g) ?? []).length, 1, `${page} needs one h1`);
    for (const [, url] of html.matchAll(/\s(?:href|src|data-zoom)="([^"]+)"/g)) {
      if (/^(https?:|data:|#)/.test(url)) continue;
      const file = normalize(join(ROOT, dirname(page), url.split(/[?#]/)[0]));
      assert.ok(existsSync(file), `${page} points at ${url}`);
    }
  }
});
