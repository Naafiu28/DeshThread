(() => {
  const THEME_KEY = "deshthread_theme_v2";
  const CART_KEY = "deshthread_cart_v2";
  const $ = (s) => document.querySelector(s);

  const DATA = window.DESHTHREAD_DATA;
  const products = DATA.products;
  const categories = DATA.categories;
  const heroSlides = DATA.heroSlides;

  let cart = [];
  let heroIdx = 0;
  let heroTimer = null;
  let spinTimer = null;

  try { cart = JSON.parse(localStorage.getItem(CART_KEY) || "[]"); } catch (_) {}

  const fmt = (n) => `৳${Number(n).toLocaleString()}`;
  const discountPct = (p) => (p.oldPrice > p.price ? Math.round(((p.oldPrice - p.price) / p.oldPrice) * 100) : 0);

  function toast(msg) {
    const el = $("#toast");
    el.textContent = msg;
    el.hidden = false;
    clearTimeout(window.__dtToast);
    window.__dtToast = setTimeout(() => { el.hidden = true; }, 2400);
  }

  /* ── Theme Switcher (White / Black) ── */
  function setTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem(THEME_KEY, theme);
    const dark = theme === "dark";
    $("#themeIcon").textContent = dark ? "☀" : "☾";
    $("#themeLabel").textContent = dark ? "Light" : "Dark";
  }
  setTheme(localStorage.getItem(THEME_KEY) || "light");
  $("#themeToggle").addEventListener("click", () => {
    setTheme(document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark");
  });

  /* ── Shopping Bag Drawer (Bulletproof Open/Close) ── */
  function openCart() {
    renderCart();
    $("#backdrop").hidden = false;
    $("#cartDrawer").hidden = false;
    document.body.style.overflow = "hidden";
  }
  function closeCart() {
    $("#backdrop").hidden = true;
    $("#cartDrawer").hidden = true;
    document.body.style.overflow = "";
  }
  $("#cartBtn").addEventListener("click", openCart);
  $("#closeCartBtn").addEventListener("click", (e) => { e.preventDefault(); e.stopPropagation(); closeCart(); });
  $("#backdrop").addEventListener("click", closeCart);
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !$("#cartDrawer").hidden) closeCart();
  });

  function saveCart() { localStorage.setItem(CART_KEY, JSON.stringify(cart)); }
  function addToCart(id, size) {
    const p = products.find((x) => x.id === id);
    if (!p) return;
    const chosenSize = size || p.sizes[0];
    const key = `${id}__${chosenSize}`;
    const line = cart.find((c) => c.key === key);
    if (line) line.qty += 1;
    else cart.push({ key, id, size: chosenSize, qty: 1 });
    saveCart();
    renderCart();
    toast(`Added ${p.name} (${chosenSize})`);
  }

  function renderCart() {
    $("#cartCount").textContent = String(cart.reduce((s, l) => s + l.qty, 0));
    const body = $("#cartItems");
    if (!cart.length) {
      body.innerHTML = `<p class="muted" style="padding:20px 0;">Your shopping bag is currently empty.</p>`;
    } else {
      body.innerHTML = cart.map((l) => {
        const p = products.find((x) => x.id === l.id);
        if (!p) return "";
        return `
          <div class="cart-line">
            <div>
              <strong style="font-size:14px;">${p.name}</strong>
              <div class="muted">Size ${l.size} · ${fmt(p.price)}</div>
            </div>
            <div class="qty-row">
              <button type="button" data-dec="${l.key}">−</button>
              <span>${l.qty}</span>
              <button type="button" data-inc="${l.key}">+</button>
            </div>
          </div>`;
      }).join("");
      body.querySelectorAll("[data-dec]").forEach((b) => {
        b.addEventListener("click", () => {
          const line = cart.find((x) => x.key === b.dataset.dec);
          if (!line) return;
          line.qty -= 1;
          if (line.qty <= 0) cart = cart.filter((x) => x.key !== line.key);
          saveCart();
          renderCart();
        });
      });
      body.querySelectorAll("[data-inc]").forEach((b) => {
        b.addEventListener("click", () => {
          const line = cart.find((x) => x.key === b.dataset.inc);
          if (line) { line.qty += 1; saveCart(); renderCart(); }
        });
      });
    }
    updateTotals();
  }

  function updateTotals() {
    const subtotal = cart.reduce((sum, l) => {
      const p = products.find((x) => x.id === l.id);
      return sum + (p ? p.price * l.qty : 0);
    }, 0);
    const fee = $("#deliveryZone").value === "outside" ? 130 : 70;
    const shipping = subtotal === 0 || subtotal >= 2500 ? 0 : fee;
    $("#subtotalVal").textContent = fmt(subtotal);
    $("#shippingVal").textContent = shipping === 0 ? "FREE" : fmt(shipping);
    $("#totalVal").textContent = fmt(subtotal + shipping);
  }
  $("#deliveryZone").addEventListener("change", updateTotals);

  $("#checkoutForm").addEventListener("submit", (e) => {
    e.preventDefault();
    if (!cart.length) { toast("Add an item first"); return; }
    const fd = new FormData(e.target);
    const code = "DT-" + Math.floor(100000 + Math.random() * 900000);
    const box = $("#orderConfirm");
    box.hidden = false;
    box.textContent = `Order ${code} confirmed for ${fd.get("fullName")} (${$("#paymentMethod").value}) — ${$("#totalVal").textContent}. Demo mode: no real charge.`;
    cart = [];
    saveCart();
    renderCart();
    e.target.reset();
    toast(`Order ${code} confirmed`);
  });

  /* ── Shared Product Card Component ── */
  function productCardHtml(p) {
    const pct = discountPct(p);
    return `
      <article class="prod-card">
        <a href="#/product/${p.id}" class="prod-img-wrap">
          ${pct > 0 ? `<span class="save-tag">−${pct}%</span>` : ""}
          <img src="${p.image}" alt="${p.name}" loading="lazy" />
          <span class="quick-spin-tag">360° View</span>
        </a>
        <div class="prod-body">
          <span class="prod-cat">${p.category}</span>
          <a href="#/product/${p.id}" class="prod-title">${p.name}</a>
          <div class="size-row">${p.sizes.map((s) => `<span class="size-chip">${s}</span>`).join("")}</div>
          <div class="price-row">
            <span class="price-now">${fmt(p.price)}</span>
            ${p.oldPrice > p.price ? `<span class="price-old">${fmt(p.oldPrice)}</span>` : ""}
            ${pct > 0 ? `<span class="price-save">Save ${fmt(p.oldPrice - p.price)}</span>` : ""}
          </div>
          <div class="card-actions">
            <button type="button" class="btn-solid" data-add="${p.id}">Add to Bag</button>
            <a href="#/product/${p.id}" class="btn-outline" title="Inspect &amp; Rotate">↻</a>
          </div>
        </div>
      </article>
    `;
  }

  function bindAdd(container) {
    container.querySelectorAll("[data-add]").forEach((btn) => {
      btn.addEventListener("click", () => addToCart(btn.dataset.add));
    });
  }

  /* ── Page 1: Home (Auto-Rotating Hero + Marquee + Featured) ── */
  function renderHome() {
    const slide = heroSlides[heroIdx];
    const prod = products.find((p) => p.id === slide.productId) || products[0];
    const marqueeItems = [...products, ...products].map((p) => `
      <a href="#/product/${p.id}" class="rotate-chip">
        <img src="${p.image}" alt="${p.name}" />
        <span>${p.name} · ${fmt(p.price)}</span>
      </a>
    `).join("");

    $("#appRoot").innerHTML = `
      <section class="hero">
        <div class="container hero-inner">
          <div>
            <span class="kicker">${slide.kicker}</span>
            <h1>${slide.title}</h1>
            <p>${slide.copy}</p>
            <div class="hero-actions">
              <a href="${slide.ctaHref}" class="btn-solid">${slide.ctaText}</a>
              <a href="#/product/${prod.id}" class="btn-outline">Rotate Piece ↻</a>
            </div>
            <div class="hero-controls">
              <button type="button" class="hero-arrow" id="heroPrev" aria-label="Previous slide">‹</button>
              ${heroSlides.map((_, i) => `<button type="button" class="hero-dot ${i === heroIdx ? "active" : ""}" data-slide="${i}" aria-label="Slide ${i + 1}"></button>`).join("")}
              <button type="button" class="hero-arrow" id="heroNext" aria-label="Next slide">›</button>
            </div>
          </div>

          <div class="hero-stage">
            <a href="#/product/${prod.id}" class="turntable-card" style="text-decoration:none;color:inherit;" id="heroCard">
              <img src="${prod.image}" alt="${prod.name}" />
              <div class="turntable-meta">
                <div>
                  <span class="kicker">${prod.category}</span>
                  <h3>${prod.name}</h3>
                </div>
                <strong style="font-size:18px;">${fmt(prod.price)}</strong>
              </div>
            </a>
          </div>
        </div>
      </section>

      <div class="rotate-strip" aria-label="Rotating product showcase">
        <div class="rotate-track">${marqueeItems}</div>
      </div>

      <section class="container section">
        <div class="section-head">
          <div>
            <span class="kicker">Signature Pieces</span>
            <h2>Featured Collection</h2>
          </div>
          <a href="#/shop" class="text-link">View All Pieces →</a>
        </div>
        <div class="product-grid" id="homeFeatured">
          ${products.filter((p) => p.featured).slice(0, 4).map(productCardHtml).join("")}
        </div>
      </section>

      <section class="proof-band">
        <div class="container proof-grid">
          <div><strong>1,200+</strong><span>Orders Delivered</span></div>
          <div><strong>4.9★</strong><span>Client Rating</span></div>
          <div><strong>64</strong><span>Districts COD</span></div>
          <div><strong>7 Days</strong><span>Size Exchange</span></div>
        </div>
      </section>

      <section class="container section">
        <div class="section-head">
          <div>
            <span class="kicker">Seasonal Direction</span>
            <h2>Crafted for Dhaka</h2>
          </div>
          <a href="#/about" class="text-link">Our Story →</a>
        </div>
        <div class="story-grid">
          <div class="story-card"><span class="kicker">01</span><h3>Natural Weaves</h3><p class="muted">Combed cotton, half-silk muslin, and breathable jersey tailored for humid days and cool evenings.</p></div>
          <div class="story-card"><span class="kicker">02</span><h3>Honest Pricing</h3><p class="muted">Direct atelier-to-wardrobe pricing in ৳ with clear discount badges and zero hidden fees.</p></div>
          <div class="story-card"><span class="kicker">03</span><h3>Pay at Doorstep</h3><p class="muted">Nationwide Cash on Delivery with bKash and Nagad options plus 7-day easy size exchange.</p></div>
        </div>
      </section>
    `;

    bindAdd($("#appRoot"));
    $("#heroPrev").addEventListener("click", () => { heroIdx = (heroIdx - 1 + heroSlides.length) % heroSlides.length; renderHome(); restartHeroTimer(); });
    $("#heroNext").addEventListener("click", () => { heroIdx = (heroIdx + 1) % heroSlides.length; renderHome(); restartHeroTimer(); });
    document.querySelectorAll("[data-slide]").forEach((d) => {
      d.addEventListener("click", () => { heroIdx = Number(d.dataset.slide); renderHome(); restartHeroTimer(); });
    });

    // Subtle mouse-driven 3D tilt on hero card
    const card = $("#heroCard");
    if (card) {
      card.addEventListener("mousemove", (e) => {
        const r = card.getBoundingClientRect();
        const rx = (((e.clientY - r.top) / r.height) - 0.5) * -10;
        const ry = (((e.clientX - r.left) / r.width) - 0.5) * 14;
        card.style.transform = `rotateX(${rx}deg) rotateY(${ry}deg)`;
      });
      card.addEventListener("mouseleave", () => { card.style.transform = "rotateX(0deg) rotateY(0deg)"; });
    }
    restartHeroTimer();
  }

  function restartHeroTimer() {
    clearInterval(heroTimer);
    heroTimer = setInterval(() => {
      if ((location.hash || "#/") !== "#/") return;
      heroIdx = (heroIdx + 1) % heroSlides.length;
      renderHome();
    }, 5200);
  }

  /* ── Page 2: Shop All ── */
  function renderShop(initialCat = "All") {
    clearInterval(heroTimer);
    let activeCat = categories.includes(initialCat) ? initialCat : "All";
    let searchQ = "";
    let sortMode = "featured";

    $("#appRoot").innerHTML = `
      <section class="container section">
        <div class="section-head">
          <div>
            <span class="kicker">Full Collection</span>
            <h2>Shop All Pieces</h2>
          </div>
          <span class="muted" id="shopCount"></span>
        </div>

        <div class="cat-tabs" id="shopCats"></div>

        <div class="filter-bar">
          <div class="filter-group">
            <input id="shopSearch" type="search" placeholder="Search panjabi, hoodie, kurti..." />
          </div>
          <div class="filter-group">
            <select id="shopSort" aria-label="Sort products">
              <option value="featured">Featured</option>
              <option value="price-asc">Price: Low to High</option>
              <option value="price-desc">Price: High to Low</option>
              <option value="discount">Biggest Savings</option>
            </select>
          </div>
        </div>

        <div class="product-grid" id="shopGrid"></div>
      </section>
    `;

    const draw = () => {
      $("#shopCats").innerHTML = categories.map((c) => `
        <button type="button" class="cat-tab ${c === activeCat ? "active" : ""}" data-cat="${c}">${c}</button>
      `).join("");
      $("#shopCats").querySelectorAll("[data-cat]").forEach((b) => {
        b.addEventListener("click", () => { activeCat = b.dataset.cat; draw(); });
      });

      let list = [...products];
      if (activeCat !== "All") list = list.filter((p) => p.category === activeCat);
      if (searchQ.trim()) {
        const q = searchQ.toLowerCase();
        list = list.filter((p) => p.name.toLowerCase().includes(q) || p.category.toLowerCase().includes(q));
      }
      if (sortMode === "price-asc") list.sort((a, b) => a.price - b.price);
      if (sortMode === "price-desc") list.sort((a, b) => b.price - a.price);
      if (sortMode === "discount") list.sort((a, b) => discountPct(b) - discountPct(a));

      $("#shopCount").textContent = `${list.length} pieces`;
      $("#shopGrid").innerHTML = list.length ? list.map(productCardHtml).join("") : `<p class="muted">No pieces found for your filter.</p>`;
      bindAdd($("#shopGrid"));
    };

    $("#shopSearch").addEventListener("input", (e) => { searchQ = e.target.value; draw(); });
    $("#shopSort").addEventListener("change", (e) => { sortMode = e.target.value; draw(); });
    draw();
  }

  /* ── Page 3: Product Detail with Interactive 360° Turntable Rotation ── */
  function renderProductDetail(id) {
    clearInterval(heroTimer);
    clearInterval(spinTimer);
    const p = products.find((x) => x.id === id) || products[0];
    const pct = discountPct(p);
    let selectedSize = p.sizes[0];
    let angle = 0;
    let autoSpin = false;

    const related = products.filter((x) => x.id !== p.id).slice(0, 4);

    $("#appRoot").innerHTML = `
      <section class="container section">
        <div style="margin-bottom:24px;">
          <a href="#/shop" class="text-link">← Back to Shop</a>
        </div>

        <div class="detail-grid">
          <div class="rotator-stage">
            <div class="rotator-viewport" id="rotViewport">
              <div class="rotator-object" id="rotObj">
                <img src="${p.image}" alt="${p.name}" />
              </div>
              <span class="angle-badge" id="angleReadout">0° · FRONT</span>
            </div>

            <div class="rotator-controls">
              <span class="kicker">Rotate</span>
              <input id="rotSlider" type="range" min="-180" max="180" value="0" aria-label="Rotate product angle" />
              <button type="button" class="btn-outline" id="autoSpinBtn" style="padding:7px 12px;">Auto Spin</button>
            </div>

            <div class="angle-pills">
              <button type="button" class="angle-pill active" data-deg="0">Front</button>
              <button type="button" class="angle-pill" data-deg="35">3/4 Right</button>
              <button type="button" class="angle-pill" data-deg="180">Back</button>
              <button type="button" class="angle-pill" data-deg="-35">3/4 Left</button>
            </div>
          </div>

          <div class="detail-info">
            <span class="kicker">${p.category}</span>
            <h1>${p.name}</h1>
            <div class="detail-price">
              <span class="price-now">${fmt(p.price)}</span>
              ${p.oldPrice > p.price ? `<span class="price-old">${fmt(p.oldPrice)}</span>` : ""}
              ${pct > 0 ? `<span class="price-save">Save ${pct}%</span>` : ""}
            </div>
            <p class="muted" style="font-size:15px;line-height:1.65;">${p.description}</p>

            <div style="margin-top:24px;">
              <span class="kicker">Select Size</span>
              <div class="size-picker" id="sizePicker">
                ${p.sizes.map((s) => `<button type="button" class="size-btn ${s === selectedSize ? "active" : ""}" data-size="${s}">${s}</button>`).join("")}
              </div>
            </div>

            <div class="hero-actions" style="margin-bottom:20px;">
              <button type="button" class="btn-solid full" id="detailAddBtn">Add to Bag — ${fmt(p.price)}</button>
            </div>

            <div class="spec-table">
              <div class="spec-row"><span>Fabric</span><strong>${p.fabric}</strong></div>
              <div class="spec-row"><span>Fit</span><strong>${p.fit}</strong></div>
              <div class="spec-row"><span>Care</span><strong>${p.care}</strong></div>
              <div class="spec-row"><span>Delivery</span><strong>Dhaka ৳70 · Outside ৳130</strong></div>
              <div class="spec-row"><span>Payment</span><strong>Cash on Delivery / bKash / Nagad</strong></div>
            </div>
          </div>
        </div>
      </section>

      <section class="section section-alt">
        <div class="container">
          <div class="section-head">
            <div><span class="kicker">Complete the Look</span><h2>You May Also Like</h2></div>
          </div>
          <div class="product-grid" id="relGrid">${related.map(productCardHtml).join("")}</div>
        </div>
      </section>
    `;

    const applyAngle = (deg) => {
      angle = deg;
      const obj = $("#rotObj");
      const label = $("#angleReadout");
      const slider = $("#rotSlider");
      if (!obj) return;
      obj.style.transform = `rotateY(${deg}deg) scale(${deg === 0 ? 1 : 0.96})`;
      slider.value = String(deg);
      const abs = Math.abs(deg);
      const viewName = abs > 135 ? "BACK" : deg > 12 ? "3/4 RIGHT" : deg < -12 ? "3/4 LEFT" : "FRONT";
      label.textContent = `${Math.round(deg)}° · ${viewName}`;
    };

    $("#rotSlider").addEventListener("input", (e) => {
      autoSpin = false;
      clearInterval(spinTimer);
      $("#autoSpinBtn").textContent = "Auto Spin";
      applyAngle(Number(e.target.value));
    });

    document.querySelectorAll("[data-deg]").forEach((btn) => {
      btn.addEventListener("click", () => {
        autoSpin = false;
        clearInterval(spinTimer);
        $("#autoSpinBtn").textContent = "Auto Spin";
        document.querySelectorAll("[data-deg]").forEach((x) => x.classList.remove("active"));
        btn.classList.add("active");
        applyAngle(Number(btn.dataset.deg));
      });
    });

    $("#autoSpinBtn").addEventListener("click", () => {
      autoSpin = !autoSpin;
      $("#autoSpinBtn").textContent = autoSpin ? "Pause" : "Auto Spin";
      clearInterval(spinTimer);
      if (autoSpin) {
        spinTimer = setInterval(() => {
          let next = angle + 4;
          if (next > 180) next = -180;
          applyAngle(next);
        }, 55);
      }
    });

    // Drag to rotate horizontally
    const vp = $("#rotViewport");
    let dragging = false;
    let startX = 0;
    let baseAngle = 0;
    vp.addEventListener("pointerdown", (e) => { dragging = true; startX = e.clientX; baseAngle = angle; autoSpin = false; clearInterval(spinTimer); });
    window.addEventListener("pointermove", (e) => {
      if (!dragging) return;
      const delta = (e.clientX - startX) * 0.7;
      let next = Math.max(-180, Math.min(180, baseAngle + delta));
      applyAngle(next);
    });
    window.addEventListener("pointerup", () => { dragging = false; });

    $("#sizePicker").querySelectorAll("[data-size]").forEach((b) => {
      b.addEventListener("click", () => {
        selectedSize = b.dataset.size;
        $("#sizePicker").querySelectorAll("[data-size]").forEach((x) => x.classList.remove("active"));
        b.classList.add("active");
      });
    });
    $("#detailAddBtn").addEventListener("click", () => addToCart(p.id, selectedSize));
    bindAdd($("#relGrid"));
  }

  /* ── Page 4: Lookbook ── */
  function renderLookbook() {
    clearInterval(heroTimer);
    clearInterval(spinTimer);
    const items = products.slice(0, 6);
    $("#appRoot").innerHTML = `
      <section class="container section">
        <div class="section-head">
          <div><span class="kicker">Editorial Archive</span><h2>Season 2026 Lookbook</h2></div>
          <a href="#/shop" class="text-link">Shop Full Drop →</a>
        </div>
        <div class="lookbook-grid">
          ${items.map((p, idx) => `
            <article class="look-card">
              <img src="${p.image}" alt="${p.name}" loading="lazy" />
              <div class="look-overlay">
                <div>
                  <span class="kicker">LOOK 0${idx + 1}</span>
                  <h3 style="font-size:20px;">${p.name}</h3>
                </div>
                <a href="#/product/${p.id}" class="btn-outline">Shop</a>
              </div>
            </article>
          `).join("")}
        </div>
      </section>
    `;
  }

  /* ── Page 5: Our Story / About ── */
  function renderAbout() {
    clearInterval(heroTimer);
    clearInterval(spinTimer);
    $("#appRoot").innerHTML = `
      <section class="container section">
        <div class="section-head">
          <div><span class="kicker">Dhaka Atelier</span><h2>Our Story &amp; Craft</h2></div>
        </div>
        <p style="max-width:700px;font-size:18px;line-height:1.7;color:var(--muted);">
          DeshThread was founded in Dhaka with a simple standard: modern Bangladeshi fashion should feel composed, durable, and fairly priced — whether worn in bright daylight or midnight city streets.
        </p>
        <div class="story-grid">
          <div class="story-card"><span class="kicker">FABRIC</span><h3>Small-Batch Quality</h3><p class="muted">We source combed cotton, half-silk muslin, and heavyweight fleece directly from trusted local mills.</p></div>
          <div class="story-card"><span class="kicker">DELIVERY</span><h3>All 64 Districts</h3><p class="muted">24–48 hour express delivery inside Dhaka Metro (৳70) and reliable nationwide shipping (৳130).</p></div>
          <div class="story-card"><span class="kicker">EXCHANGE</span><h3>7-Day Size Guarantee</h3><p class="muted">Need another fit? Contact our team within 7 days of delivery for a straightforward size swap.</p></div>
        </div>
      </section>
    `;
  }

  /* ── Client-Side Multipage Hash Router ── */
  function route() {
    clearInterval(spinTimer);
    const raw = location.hash || "#/";
    const [pathPart, queryPart] = raw.slice(1).split("?");
    const path = pathPart || "/";
    const params = new URLSearchParams(queryPart || "");

    document.querySelectorAll(".main-nav a").forEach((a) => {
      const target = a.dataset.nav;
      const active = target === "/" ? path === "/" : path.startsWith(target);
      a.classList.toggle("active", active);
    });

    window.scrollTo({ top: 0, behavior: "instant" });

    if (path === "/") renderHome();
    else if (path === "/shop") renderShop(params.get("cat") || "All");
    else if (path.startsWith("/product/")) renderProductDetail(path.split("/product/")[1]);
    else if (path === "/lookbook") renderLookbook();
    else if (path === "/about") renderAbout();
    else renderHome();
  }

  window.addEventListener("hashchange", route);
  $("#footerYear").textContent = String(new Date().getFullYear());
  renderCart();
  route();
})();
