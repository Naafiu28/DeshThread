// Generates every page of the store from src/products.json. No dependencies: `node scripts/build.mjs`
import { readFileSync, writeFileSync, mkdirSync, readdirSync, rmSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const SITE = "https://naafiu28.github.io/DeshThread/";
const data = JSON.parse(readFileSync(join(ROOT, "src/products.json"), "utf8"));
const byId = Object.fromEntries(data.products.map((p) => [p.id, p]));
const catById = Object.fromEntries(data.categories.map((c) => [c.id, c]));

const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const taka = (n) => `৳${n.toLocaleString("en-US")}`;
const off = (p) => Math.round(((p.was - p.price) / p.was) * 100);
const bn = (s, cls = "") => `<span lang="bn"${cls ? ` class="${cls}"` : ""}>${s}</span>`;

const icon = {
  search: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/></svg>',
  bag: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 8h14l1 12.5H4z"/><path d="M8.5 10.500V7a3.500 3.500 0 0 1 7 0v3.500"/></svg>',
  menu: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3.500 7.500h17M3.500 16.500h17"/></svg>',
  close: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5.500 5.500 13 13m0-13-13 13"/></svg>',
  theme: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8.500"/><path d="M12 3.500a8.500 8.500 0 0 1 0 17z" fill="currentColor"/></svg>',
  prev: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m14.500 5.500-6.500 6.500 6.500 6.500"/></svg>',
  next: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m9.500 5.500 6.500 6.500-6.500 6.500"/></svg>',
  pause: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8.500 6v12M15.500 6v12"/></svg>',
  play: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.500v13l10.500-6.500z"/></svg>',
};

const nav = [["shop.html", "Shop"], ["lookbook.html", "Lookbook"], ["story.html", "How it's made"], ["delivery.html", "Delivery"]];

function page({ path, title, description, body, script = "", image = "assets/images/share.jpg", current = "", jsonld = null, robots = "" }) {
  const up = "../".repeat(path.split("/").length - 1);
  const url = SITE + (path === "index.html" ? "" : path);
  const links = (cls) => nav.map(([h, t]) => `<a href="${up}${h}"${h === current ? ' aria-current="page"' : ""}${cls ? ` class="${cls}"` : ""}>${t}</a>`).join("\n        ");
  const html = `<!doctype html>
<html lang="en" data-root="${up}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${esc(title)}</title>
  <meta name="description" content="${esc(description)}">
  <link rel="canonical" href="${url}">${robots ? `\n  <meta name="robots" content="${robots}">` : ""}
  <meta property="og:type" content="${jsonld ? "product" : "website"}">
  <meta property="og:title" content="${esc(title)}">
  <meta property="og:description" content="${esc(description)}">
  <meta property="og:url" content="${url}">
  <meta property="og:image" content="${SITE}${image}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="theme-color" content="#ffffff">
  <link rel="icon" href="${up}assets/images/favicon.svg" type="image/svg+xml">
  <link rel="apple-touch-icon" href="${up}assets/images/icon-180.png">
  <link rel="manifest" href="${up}manifest.webmanifest">
  <link rel="preload" href="${up}assets/fonts/anek-latin.woff2" as="font" type="font/woff2" crossorigin>
  <script>try{var t=localStorage.getItem("deshthread_theme_v2")||(matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light");document.documentElement.dataset.theme=t}catch(e){document.documentElement.dataset.theme="light"}</script>
  <link rel="stylesheet" href="${up}assets/css/site.css">${jsonld ? `\n  <script type="application/ld+json">${JSON.stringify(jsonld).replace(/</g, "\\u003c")}</script>` : ""}
</head>
<body>
  <a class="skip" href="#main">Skip to content</a>
  <header class="top">
    <div class="wrap top-row">
      <button class="round only-small" type="button" data-open="menu" aria-label="Open menu">${icon.menu}</button>
      <a class="brand" href="${up}index.html" aria-label="DeshThread home">DeshThread</a>
      <nav class="top-nav" aria-label="Main">
        ${links()}
      </nav>
      <div class="top-tools">
        <button class="round" type="button" data-open="search" aria-label="Search">${icon.search}</button>
        <button class="round" type="button" data-theme-toggle aria-label="Switch to black theme">${icon.theme}</button>
        <button class="bag-btn" type="button" data-open="bag">${icon.bag}<span>Bag</span> <b data-bag-count>0</b></button>
      </div>
    </div>
  </header>

  <main id="main">
${body}
  </main>

  <footer class="foot">
    <div class="gamcha" aria-hidden="true"></div>
    <div class="wrap foot-grid">
      <div>
        <p class="foot-brand">DeshThread ${bn("দেশথ্রেড")}</p>
        <p>Clothes drawn from Bangladeshi cloth: jamdani, gamcha and nakshi kantha.</p>
        <p class="note">This is a demo store. Orders are saved in your browser only; nothing is charged or shipped.</p>
      </div>
      <nav aria-label="Categories">
        <h2>Shop</h2>
        ${data.categories.map((c) => `<a href="${up}shop.html?category=${c.id}">${c.name}</a>`).join("\n        ")}
      </nav>
      <nav aria-label="Help">
        <h2>Help</h2>
        <a href="${up}delivery.html">Delivery and exchange</a>
        <a href="${up}orders.html">Your orders</a>
        <a href="${up}story.html">How it's made</a>
        <a href="https://github.com/Naafiu28/DeshThread">Source code</a>
      </nav>
    </div>
  </footer>

  <dialog class="sheet sheet-left" id="menu" aria-label="Menu">
    <div class="sheet-head"><h2>Menu</h2><button class="round" type="button" data-close aria-label="Close menu">${icon.close}</button></div>
    <nav class="menu-links" aria-label="Menu">
        <a href="${up}index.html">Home</a>
        ${links()}
        <a href="${up}orders.html">Your orders</a>
    </nav>
    <ul class="menu-cats">
      ${data.categories.map((c) => `<li><a href="${up}shop.html?category=${c.id}">${bn(c.bn)} ${c.name}</a></li>`).join("\n      ")}
    </ul>
  </dialog>

  <dialog class="sheet" id="bag" aria-label="Shopping bag">
    <div class="sheet-head"><h2>Your bag</h2><button class="round" type="button" data-close aria-label="Close bag">${icon.close}</button></div>
    <div class="sheet-body" data-bag-lines></div>
    <div class="sheet-foot" data-bag-foot></div>
  </dialog>

  <dialog class="search" id="search" aria-label="Search">
    <form action="${up}shop.html" role="search">
      <label for="q">Search the store</label>
      <div class="search-row"><input id="q" name="q" type="search" autocomplete="off" placeholder="panjabi, gamcha, hoodie"><button class="btn" type="submit">Search</button><button class="round" type="button" data-close aria-label="Close search">${icon.close}</button></div>
    </form>
    <div class="search-hits" data-search-hits aria-live="polite"></div>
  </dialog>

  <div class="toast" role="status" aria-live="polite" data-toast></div>
  <script type="module" src="${up}assets/js/site.js"></script>${script ? `\n  <script type="module">${script}</script>` : ""}
</body>
</html>
`;
  mkdirSync(dirname(join(ROOT, path)), { recursive: true });
  writeFileSync(join(ROOT, path), html);
  return path;
}

const price = (p, cls = "") => `<p class="price ${cls}"><strong>${taka(p.price)}</strong> <s><span class="sr">Regular price </span>${taka(p.was)}</s> <span class="save">Save ${taka(p.was - p.price)}</span></p>`;

const card = (p, up, eager = false) => `<article class="card" data-card="${p.id}">
        <a class="card-pic" href="${up}p/${p.slug}.html" tabindex="-1" aria-hidden="true">
          <img src="${up}assets/products/${p.id}/spin-00.webp" width="480" height="600" alt=""${eager ? "" : ' loading="lazy"'} decoding="async">
          <span class="tag">-${off(p)}%</span>
        </a>
        <h3><a href="${up}p/${p.slug}.html">${esc(p.name)}</a></h3>
        ${price(p)}
        <div class="card-buy" role="group" aria-label="Add ${esc(p.name)} to bag"><span aria-hidden="true">Add</span>${p.sizes.map((s) => `<button type="button" data-add="${p.id}" data-size="${s}" aria-label="Add size ${s}">${s}</button>`).join("")}</div>
      </article>`;

const grid = (list, up, cls = "", eagerN = 0) => `<div class="grid ${cls}">
      ${list.map((p, i) => card(p, up, i < eagerN)).join("\n      ")}
    </div>`;

const look = (l, up) => `<section class="look tile-${l.tile}" id="${l.id}" aria-labelledby="look-${l.id}">
      <div class="look-pics" style="--n:${l.items.length}">${l.items.map((id) => `<a href="${up}p/${byId[id].slug}.html"><img src="${up}assets/products/${id}/${byId[id].category === "shoes" ? "front" : "angle"}.webp" width="960" height="1200" alt="${esc(byId[id].name)}" loading="lazy" decoding="async"></a>`).join("")}</div>
      <div class="look-copy">
        <p class="look-bn">${bn(l.bn)}</p>
        <h2 id="look-${l.id}">${l.name}</h2>
        <p>${l.text}</p>
        <ul>${l.items.map((id) => `<li><a href="${up}p/${byId[id].slug}.html">${byId[id].name}</a> <span>${taka(byId[id].price)}</span></li>`).join("")}</ul>
      </div>
    </section>`;

const written = [];

/* ---------------------------------------------------------------- home */
const heroIds = ["dt-2", "dt-7", "dt-4", "dt-12", "dt-3", "dt-9"];
const hero = byId[heroIds[0]];
written.push(page({
  path: "index.html",
  title: "DeshThread: clothes from Bangladeshi cloth",
  description: "Panjabi, kurti, winter wear, gamcha and kantha. Turn every piece all the way round before you buy, then pay cash on delivery in any of the 64 districts.",
  body: `    <section class="hero" data-hero='${JSON.stringify(heroIds.map((id) => ({ id, slug: byId[id].slug, name: byId[id].name, line: byId[id].line, price: byId[id].price, was: byId[id].was }))).replace(/'/g, "&#39;")}' aria-label="Featured pieces">
      <p class="hero-word" aria-hidden="true">${bn("দেশ")}</p>
      <div class="spin hero-spin" data-spin="${hero.id}"><img src="assets/products/${hero.id}/front.webp" width="960" height="1200" alt="${esc(hero.name)}, front" fetchpriority="high"></div>
      <div class="wrap hero-copy">
        <h1>Bangladeshi cloth, cut for now.</h1>
        <div class="hero-piece" aria-live="polite">
          <h2><a data-hero-link href="p/${hero.slug}.html">${esc(hero.name)}</a></h2>
          <p data-hero-line>${esc(hero.line)}</p>
          <div data-hero-price>${price(hero, "big")}</div>
          <a class="btn" data-hero-cta href="p/${hero.slug}.html">See this piece</a>
        </div>
      </div>
      <div class="wrap hero-rail">
        <button class="round" type="button" data-hero-play aria-label="Pause">${icon.pause}</button>
        <div class="rail" role="group" aria-label="Choose a featured piece">${heroIds.map((id, i) => `<button type="button" data-hero-pick="${i}" aria-pressed="${i === 0}"><img src="assets/products/${id}/spin-00.webp" width="480" height="600" alt="${esc(byId[id].name)}"></button>`).join("")}</div>
      </div>
    </section>

    <section class="wrap block" aria-labelledby="cats">
      <h2 id="cats" class="sr">Shop by category</h2>
      <div class="cats">
        ${data.categories.map((c) => `<a class="cat tile-${c.tile}" href="shop.html?category=${c.id}"><span class="cat-name">${bn(c.bn)}<span>${c.name}</span></span><img src="assets/products/${c.cover}/${c.id === "street" ? "back" : "front"}.webp" width="960" height="1200" alt="" loading="lazy" decoding="async"></a>`).join("\n        ")}
      </div>
    </section>

    <section class="wrap block" aria-labelledby="deals">
      <div class="head"><h2 id="deals">Biggest savings</h2><a href="shop.html?sort=saving">See all ${data.products.length} pieces</a></div>
      ${grid([...data.products].sort((a, b) => off(b) - off(a)).slice(0, 8), "")}
    </section>

    ${look(data.looks[1], "")}

    <section class="wrap block quote" aria-labelledby="dq">
      <div>
        <h2 id="dq">What will delivery cost you?</h2>
        <p>Pick your district. You pay the rider in cash, or with bKash or Nagad.</p>
      </div>
      <form class="quote-form" data-quote>
        <label for="district">District</label>
        <select id="district" name="district"><option value="">Choose a district</option>${data.districts.map((d) => `<option>${esc(d)}</option>`).join("")}</select>
        <output for="district" data-quote-out>Free on every order of ${taka(data.delivery.freeFrom)} or more.</output>
      </form>
    </section>`,
}));

/* ---------------------------------------------------------------- shop */
written.push(page({
  path: "shop.html", current: "shop.html",
  title: "Shop all pieces | DeshThread",
  description: "Every DeshThread piece with its price, sizes and a full turn-around view. Filter by category or size and pay cash on delivery.",
  body: `    <div class="wrap page-head"><h1 data-shop-title>All pieces</h1><p data-shop-count aria-live="polite">${data.products.length} pieces</p></div>
    <form class="wrap filters" data-filters>
      <fieldset class="chips"><legend class="sr">Category</legend>
        <label><input type="radio" name="category" value="" checked><span>All</span></label>
        ${data.categories.map((c) => `<label><input type="radio" name="category" value="${c.id}"><span>${c.name}</span></label>`).join("\n        ")}
      </fieldset>
      <div class="filter-row">
        <label>Size <select name="size"><option value="">Any</option>${["S", "M", "L", "XL", "XXL", "30", "32", "34", "36", "40", "41", "42", "43"].map((s) => `<option>${s}</option>`).join("")}</select></label>
        <label>Sort <select name="sort"><option value="">Our order</option><option value="low">Price, low to high</option><option value="high">Price, high to low</option><option value="saving">Biggest saving</option></select></label>
        <label class="grow">Find <input name="q" type="search" placeholder="panjabi, gamcha, hoodie"></label>
      </div>
    </form>
    <div class="wrap block tight">
      <h2 class="sr">Results</h2>
      ${grid(data.products, "", "shop-grid", 4)}
      <div class="empty" data-empty hidden><h2>Nothing matches that yet</h2><p>Try another size or clear the filters to see everything.</p><button class="btn" type="button" data-clear>Clear filters</button></div>
    </div>`,
}));

/* ---------------------------------------------------------------- product pages */
rmSync(join(ROOT, "p"), { recursive: true, force: true });
for (const p of data.products) {
  const c = catById[p.category], g = data.guides[p.guide], up = "../", dir = `${up}assets/products/${p.id}`;
  const near = [...data.products.filter((x) => x.category === p.category && x.id !== p.id), ...data.looks.filter((l) => l.items.includes(p.id)).flatMap((l) => l.items.map((i) => byId[i])), ...data.products].filter((x, i, a) => x.id !== p.id && a.indexOf(x) === i).slice(0, 4);
  const views = [["angle", "Side"], ["back", "Back"], ["detail", "Close-up"]];
  written.push(page({
    path: `p/${p.slug}.html`, current: "shop.html",
    title: `${p.name}, ${taka(p.price)} | DeshThread`,
    description: `${p.line} ${taka(p.price)}, cash on delivery across Bangladesh.`,
    image: `assets/products/${p.id}/share.jpg`,
    jsonld: { "@context": "https://schema.org", "@type": "Product", name: p.name, sku: p.id, description: p.about, image: [`${SITE}assets/products/${p.id}/share.jpg`], brand: { "@type": "Brand", name: "DeshThread" }, material: p.fabric, offers: { "@type": "Offer", priceCurrency: "BDT", price: p.price, availability: "https://schema.org/InStock", url: `${SITE}p/${p.slug}.html` } },
    body: `    <nav class="wrap crumbs" aria-label="Breadcrumb"><a href="${up}shop.html">Shop</a> <a href="${up}shop.html?category=${c.id}">${c.name}</a></nav>
    <div class="wrap product" data-product="${p.id}">
      <div class="gallery">
        <div class="stage">
          <div class="spin" data-spin="${p.id}" data-auto><img src="${dir}/front.webp" width="960" height="1200" alt="${esc(p.name)}, front" fetchpriority="high"></div>
          <p class="stage-hint" data-spin-hint>Drag to turn it round</p>
        </div>
        <div class="views">${views.map(([f, t]) => `<button type="button" data-zoom="${dir}/${f}.webp" data-alt="${esc(p.name)}, ${t.toLowerCase()}"><img src="${dir}/${f}.webp" width="960" height="1200" alt="" loading="lazy" decoding="async"><span>${t}</span></button>`).join("")}</div>
      </div>
      <div class="buy">
        <p class="buy-bn">${bn(p.bn)}</p>
        <h1>${esc(p.name)}</h1>
        <p class="lead">${esc(p.line)}</p>
        ${price(p, "big")}
        <form data-buy>
          <fieldset class="sizes"><legend>Size${g ? ` <button class="link" type="button" data-open="guide">Size guide</button>` : ""}</legend>
            ${p.sizes.map((s) => `<label><input type="radio" name="size" value="${s}" required${p.sizes.length === 1 ? " checked" : ""}><span>${s}</span></label>`).join("\n            ")}
          </fieldset>
          <p class="error" data-size-error hidden>Choose a size first.</p>
          <button class="btn wide" type="submit">Add to bag</button>
        </form>
        <p class="note">Cash on delivery, bKash or Nagad. ${p.price >= data.delivery.freeFrom ? "Delivery is free for this piece." : `Delivery is ${taka(data.delivery.dhaka)} in Dhaka and ${taka(data.delivery.outside)} elsewhere, free from ${taka(data.delivery.freeFrom)}.`} Exchange the size within 7 days.</p>
        <p>${esc(p.about)}</p>
        <dl class="facts"><div><dt>Fabric</dt><dd>${esc(p.fabric)}</dd></div><div><dt>Fit</dt><dd>${esc(p.fit)}</dd></div><div><dt>Care</dt><dd>${esc(p.care)}</dd></div></dl>
      </div>
    </div>
    <section class="wrap block" aria-labelledby="near"><div class="head"><h2 id="near">Goes well with</h2></div>${grid(near, up)}</section>
    <div class="buybar" data-buybar hidden><span><b>${esc(p.name)}</b> ${taka(p.price)}</span><button class="btn" type="button" data-buybar-add>Add to bag</button></div>
    <dialog class="zoom" id="zoom" aria-label="Larger photo"><button class="round" type="button" data-close aria-label="Close photo">${icon.close}</button><img alt="" width="960" height="1200"></dialog>${g ? `
    <dialog class="modal" id="guide" aria-label="Size guide"><div class="sheet-head"><h2>Size guide</h2><button class="round" type="button" data-close aria-label="Close size guide">${icon.close}</button></div><p>Measured flat on the finished piece, in centimetres, and doubled for the chest. Compare with something you already own.</p><div class="scroll"><table><thead><tr>${g.head.map((h) => `<th scope="col">${h}</th>`).join("")}</tr></thead><tbody>${g.rows.map((r) => `<tr>${r.map((v, i) => (i ? `<td>${v}</td>` : `<th scope="row">${v}</th>`)).join("")}</tr>`).join("")}</tbody></table></div></dialog>` : ""}`,
  }));
}

/* ---------------------------------------------------------------- lookbook, story, delivery */
written.push(page({
  path: "lookbook.html", current: "lookbook.html",
  title: "Lookbook | DeshThread", description: "Four outfits for four Bangladeshi days: Eid morning, Pohela Boishakh, a cold January and an ordinary day on campus.",
  body: `    <div class="wrap page-head"><h1>Four days, four outfits</h1></div>\n    ${data.looks.map((l) => look(l, "")).join("\n    ")}`,
}));

written.push(page({
  path: "story.html", current: "story.html",
  title: "How it's made | DeshThread", description: "No camera was used. Every garment here was cut from pattern pieces, sewn and draped by a cloth simulator, then lit and photographed by a small path tracer.",
  body: `    <article class="story">
      <div class="wrap page-head"><h1>No camera was used in this shop</h1><p class="lead">Every piece you can turn round was cut, sewn, draped and lit in code. The whole studio is in this repository.</p></div>
      <ol class="wrap steps">
        <li><img src="assets/images/step-pattern.webp" width="960" height="1200" alt="Flat pattern pieces of a panjabi with seam lines" loading="lazy"><h2>Cut</h2><p>A garment starts as flat pattern pieces in centimetres: neck, shoulder, sleeve, side seam, slit. Changing a size means changing a number.</p></li>
        <li><img src="assets/images/step-drape.webp" width="960" height="1200" alt="The same panjabi as a draped wireframe mesh" loading="lazy"><h2>Sew and drape</h2><p>The pieces are stitched along their seams around an invisible body, then gravity takes over. Threads resist stretching, and the bias gives a little, as it does in real woven cotton.</p></li>
        <li><img src="assets/products/dt-2/angle.webp" width="960" height="1200" alt="The finished ivory jamdani panjabi" loading="lazy"><h2>Photograph</h2><p>A path tracer follows light from two softboxes and a pair of rim lights. It shoots each piece from 24 sides, which is why the back is a real back.</p></li>
      </ol>
      <section class="wrap block cloths" aria-labelledby="cloths">
        <h2 id="cloths">The cloth it borrows from</h2>
        <div class="cloth"><img src="assets/products/dt-2/detail.webp" width="960" height="1200" alt="Gold jamdani motifs on ivory cotton" loading="lazy"><div><h3>${bn("জামদানি")} Jamdani</h3><p>A fine cotton where the pattern is laid in by hand, one extra weft thread at a time, with no drawing on the cloth. UNESCO listed the craft as Intangible Cultural Heritage in 2013.</p></div></div>
        <div class="cloth"><img src="assets/products/dt-11/detail.webp" width="960" height="1200" alt="Red gamcha check" loading="lazy"><div><h3>${bn("গামছা")} Gamcha</h3><p>The checked cotton towel found in nearly every Bangladeshi home. Farmers, rickshaw pullers and students all carry one. The check changes from district to district.</p></div></div>
        <div class="cloth"><img src="assets/products/dt-12/detail.webp" width="960" height="1200" alt="Kantha lotus in running stitch" loading="lazy"><div><h3>${bn("নকশি কাঁথা")} Nakshi kantha</h3><p>Old saris layered into a quilt and covered in running stitch. Lotuses, fish and stories are drawn with nothing but dashes of thread.</p></div></div>
      </section>
    </article>`,
}));

written.push(page({
  path: "delivery.html", current: "delivery.html",
  title: "Delivery and exchange | DeshThread", description: "Delivery costs and times for all 64 districts, how cash on delivery works, and how to exchange a size within 7 days.",
  body: `    <div class="wrap page-head"><h1>Delivery and exchange</h1></div>
    <div class="wrap text">
      <div class="scroll"><table><caption class="sr">Delivery prices</caption><thead><tr><th scope="col">Where</th><th scope="col">Cost</th><th scope="col">Time</th></tr></thead><tbody>
        <tr><th scope="row">Dhaka district</th><td>${taka(data.delivery.dhaka)}</td><td>${data.delivery.dhakaTime}</td></tr>
        <tr><th scope="row">The other 63 districts</th><td>${taka(data.delivery.outside)}</td><td>${data.delivery.outsideTime}</td></tr>
        <tr><th scope="row">Any order of ${taka(data.delivery.freeFrom)} or more</th><td>Free</td><td>Same times</td></tr></tbody></table></div>
      <h2>Paying</h2><p>Pay the rider in cash when the parcel arrives, or send the amount by bKash or Nagad. Open the parcel and check the size before you pay.</p>
      <h2>Changing a size</h2><p>You have 7 days from delivery. Keep the tags on and do not wash the piece. We swap it for another size once, and you pay only the delivery fee.</p>
      <h2>This is a demo</h2><p>DeshThread is a portfolio project. The checkout works and the totals are real arithmetic, but orders stay in your browser. Nobody will ring your doorbell.</p>
    </div>`,
}));

/* ---------------------------------------------------------------- checkout, orders, 404 */
written.push(page({
  path: "checkout.html", robots: "noindex",
  title: "Checkout | DeshThread", description: "Enter your address and choose how to pay.",
  body: `    <div class="wrap page-head"><h1>Checkout</h1></div>
    <div class="wrap checkout" data-checkout>
      <form class="form" data-checkout-form novalidate>
        <p class="note">Demo checkout: your details stay in this browser.</p>
        <div class="field"><label for="name">Full name</label><input id="name" name="name" autocomplete="name" required minlength="3"><p class="error" data-for="name"></p></div>
        <div class="field"><label for="phone">Mobile number</label><input id="phone" name="phone" type="tel" inputmode="tel" autocomplete="tel-national" placeholder="01XXXXXXXXX" required><p class="error" data-for="phone"></p></div>
        <div class="field"><label for="district">District</label><select id="district" name="district" required><option value="">Choose a district</option>${data.districts.map((d) => `<option>${esc(d)}</option>`).join("")}</select><p class="error" data-for="district"></p></div>
        <div class="field"><label for="address">House, road and area</label><textarea id="address" name="address" rows="3" autocomplete="street-address" required minlength="8"></textarea><p class="error" data-for="address"></p></div>
        <fieldset class="pay"><legend>Payment</legend>
          <label><input type="radio" name="pay" value="Cash on delivery" checked><span>Cash on delivery</span></label>
          <label><input type="radio" name="pay" value="bKash"><span>bKash</span></label>
          <label><input type="radio" name="pay" value="Nagad"><span>Nagad</span></label>
        </fieldset>
        <button class="btn wide" type="submit">Place order</button>
      </form>
      <aside class="summary" aria-label="Order summary" data-summary></aside>
    </div>
    <div class="wrap empty" data-checkout-empty hidden><h2>Your bag is empty</h2><p>Add something first, then come back here to order it.</p><a class="btn" href="shop.html">Shop all pieces</a></div>`,
}));

written.push(page({
  path: "orders.html", robots: "noindex",
  title: "Your orders | DeshThread", description: "Orders placed from this browser.",
  body: `    <div class="wrap page-head"><h1>Your orders</h1></div>
    <div class="wrap block tight" data-orders></div>`,
}));

written.push(page({
  path: "404.html", robots: "noindex",
  title: "Page not found | DeshThread", description: "That page does not exist.",
  body: `    <div class="wrap empty lost"><p class="hero-word" aria-hidden="true">${bn("হারিয়ে গেছে")}</p><h1>That page has gone missing</h1><p>The link may be old. Everything we sell is one tap away.</p><a class="btn" href="shop.html">Shop all pieces</a></div>`,
}));
// GitHub Pages serves 404.html from any depth, so its links must be absolute to the site root.
const nf = join(ROOT, "404.html");
writeFileSync(nf, readFileSync(nf, "utf8").replace("<head>", '<head>\n  <script>document.write(\'<base href="\' + (location.hostname.endsWith("github.io") ? "/DeshThread/" : "/") + \'">\')</script>'));

/* ---------------------------------------------------------------- data module, sitemap, manifest */
const slim = { delivery: data.delivery, categories: data.categories.map(({ id, name }) => ({ id, name })), products: data.products.map(({ id, slug, name, bn: b, category, price: pr, was, sizes, line, fabric }) => ({ id, slug, name, bn: b, category, price: pr, was, sizes, line, fabric })) };
writeFileSync(join(ROOT, "assets/js/data.js"), `// Generated by scripts/build.mjs from src/products.json\nexport default ${JSON.stringify(slim, null, 1)};\n`);
writeFileSync(join(ROOT, "sitemap.xml"), `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${written.filter((w) => !["404.html", "checkout.html", "orders.html"].includes(w)).map((w) => `  <url><loc>${SITE}${w === "index.html" ? "" : w}</loc></url>`).join("\n")}\n</urlset>\n`);
writeFileSync(join(ROOT, "robots.txt"), `User-agent: *\nAllow: /\nSitemap: ${SITE}sitemap.xml\n`);
writeFileSync(join(ROOT, "manifest.webmanifest"), JSON.stringify({ name: "DeshThread", short_name: "DeshThread", start_url: "./index.html", scope: "./", display: "standalone", background_color: "#ffffff", theme_color: "#c4161c", icons: [{ src: "assets/images/icon-192.png", sizes: "192x192", type: "image/png" }, { src: "assets/images/icon-512.png", sizes: "512x512", type: "image/png" }] }, null, 2) + "\n");
console.log(`${written.length} pages, ${readdirSync(join(ROOT, "p")).length} products`);
