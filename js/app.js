(() => {
  const THEME_KEY = "deshthread_theme";
  const CART_KEY = "deshthread_cart";
  const $ = (s) => document.querySelector(s);

  const products = window.DESHTHREAD_DATA.products;
  const categories = window.DESHTHREAD_DATA.categories;
  let activeCat = "All";
  let searchQ = "";
  let sortMode = "featured";
  let cart = [];

  try { cart = JSON.parse(localStorage.getItem(CART_KEY) || "[]"); } catch (_) {}

  function setTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem(THEME_KEY, theme);
    const isDark = theme === "dark";
    $("#themeIcon").textContent = isDark ? "☀️" : "🌙";
    $("#themeLabel").textContent = isDark ? "Light" : "Dark";
  }

  const savedTheme = localStorage.getItem(THEME_KEY) || "light";
  setTheme(savedTheme);
  $("#themeToggle").onclick = () => {
    const curr = document.documentElement.getAttribute("data-theme");
    setTheme(curr === "dark" ? "light" : "dark");
  };

  const fmt = (n) => `৳${Number(n).toLocaleString()}`;
  const discountPct = (p) => p.oldPrice > p.price ? Math.round(((p.oldPrice - p.price) / p.oldPrice) * 100) : 0;

  function toast(msg) {
    const el = $("#toast");
    el.textContent = msg;
    el.hidden = false;
    clearTimeout(window.__dtToast);
    window.__dtToast = setTimeout(() => { el.hidden = true; }, 2400);
  }

  function cardHtml(p) {
    const pct = discountPct(p);
    return `
      <article class="prod-card">
        <div class="prod-img-wrap">
          ${pct > 0 ? `<span class="save-badge">-${pct}% OFF</span>` : ""}
          <img src="${p.image}" alt="${p.name}" loading="lazy" />
        </div>
        <div class="prod-body">
          <span class="prod-cat">${p.category}</span>
          <h3 class="prod-name">${p.name}</h3>
          <div class="size-row">${p.sizes.map((s) => `<span class="size-chip">${s}</span>`).join("")}</div>
          <div class="price-row">
            <span class="price-now">${fmt(p.price)}</span>
            ${p.oldPrice > p.price ? `<span class="price-old">${fmt(p.oldPrice)}</span>` : ""}
            ${pct > 0 ? `<span class="price-save">Save ${fmt(p.oldPrice - p.price)}</span>` : ""}
          </div>
          <button class="prod-btn" type="button" data-add="${p.id}">+ Add to Bag</button>
        </div>
      </article>
    `;
  }

  function bindAddButtons(container) {
    container.querySelectorAll("[data-add]").forEach((btn) => {
      btn.onclick = () => addToCart(btn.dataset.add);
    });
  }

  function renderCategories() {
    $("#subnavCats").innerHTML = categories.map((c) => `
      <button type="button" class="subnav-pill ${c === activeCat ? "active" : ""}" data-cat="${c}">${c}</button>
    `).join("");
    $("#subnavCats").querySelectorAll("[data-cat]").forEach((btn) => {
      btn.onclick = () => { activeCat = btn.dataset.cat; $("#categoryFilter").value = activeCat; renderCategories(); renderCatalog(); };
    });
    $("#categoryFilter").innerHTML = categories.map((c) => `<option value="${c}" ${c === activeCat ? "selected" : ""}>${c}</option>`).join("");
  }

  function renderFeatured() {
    const grid = $("#featuredGrid");
    grid.innerHTML = products.filter((p) => p.featured).map(cardHtml).join("");
    bindAddButtons(grid);
  }

  function renderCatalog() {
    let list = [...products];
    if (activeCat !== "All") list = list.filter((p) => p.category === activeCat);
    if (searchQ.trim()) {
      const q = searchQ.toLowerCase();
      list = list.filter((p) => p.name.toLowerCase().includes(q) || p.category.toLowerCase().includes(q));
    }
    if (sortMode === "price-asc") list.sort((a, b) => a.price - b.price);
    if (sortMode === "price-desc") list.sort((a, b) => b.price - a.price);
    if (sortMode === "discount") list.sort((a, b) => discountPct(b) - discountPct(a));

    $("#productCount").textContent = `${list.length} items`;
    const grid = $("#productGrid");
    grid.innerHTML = list.length ? list.map(cardHtml).join("") : `<p class="muted">No items match your filter.</p>`;
    bindAddButtons(grid);
  }

  function saveCart() { localStorage.setItem(CART_KEY, JSON.stringify(cart)); }

  function addToCart(id) {
    const p = products.find((x) => x.id === id);
    if (!p) return;
    const line = cart.find((c) => c.id === id);
    if (line) line.qty += 1;
    else cart.push({ id, qty: 1 });
    saveCart();
    renderCart();
    toast(`Added ${p.name}`);
  }

  function renderCart() {
    $("#cartCount").textContent = String(cart.reduce((s, c) => s + c.qty, 0));
    const body = $("#cartItems");
    if (!cart.length) {
      body.innerHTML = `<p class="muted">Your shopping bag is empty.</p>`;
    } else {
      body.innerHTML = cart.map((l) => {
        const p = products.find((x) => x.id === l.id);
        if (!p) return "";
        return `
          <div class="cart-line">
            <div><strong>${p.name}</strong><div class="muted">${fmt(p.price)} each</div></div>
            <div class="qty-row">
              <button type="button" data-dec="${p.id}">−</button>
              <span>${l.qty}</span>
              <button type="button" data-inc="${p.id}">+</button>
            </div>
          </div>`;
      }).join("");
      body.querySelectorAll("[data-dec]").forEach((b) => b.onclick = () => {
        const l = cart.find((x) => x.id === b.dataset.dec);
        if (!l) return;
        l.qty -= 1;
        if (l.qty <= 0) cart = cart.filter((x) => x.id !== l.id);
        saveCart(); renderCart();
      });
      body.querySelectorAll("[data-inc]").forEach((b) => b.onclick = () => {
        const l = cart.find((x) => x.id === b.dataset.inc);
        if (l) { l.qty += 1; saveCart(); renderCart(); }
      });
    }
    updateTotals();
  }

  function updateTotals() {
    const subtotal = cart.reduce((s, l) => {
      const p = products.find((x) => x.id === l.id);
      return s + (p ? p.price * l.qty : 0);
    }, 0);
    const fee = $("#deliveryZone").value === "outside" ? 130 : 70;
    const shipping = subtotal === 0 || subtotal >= 2500 ? 0 : fee;
    $("#subtotalVal").textContent = fmt(subtotal);
    $("#shippingVal").textContent = shipping === 0 ? "FREE" : fmt(shipping);
    $("#totalVal").textContent = fmt(subtotal + shipping);
  }

  $("#cartBtn").onclick = () => { $("#backdrop").hidden = false; $("#cartDrawer").hidden = false; };
  const closeBag = () => { $("#backdrop").hidden = true; $("#cartDrawer").hidden = true; };
  $("#closeCartBtn").onclick = closeBag;
  $("#backdrop").onclick = closeBag;

  $("#categoryFilter").onchange = (e) => { activeCat = e.target.value; renderCategories(); renderCatalog(); };
  $("#sortFilter").onchange = (e) => { sortMode = e.target.value; renderCatalog(); };
  $("#searchInput").oninput = (e) => { searchQ = e.target.value; renderCatalog(); };
  $("#deliveryZone").onchange = updateTotals;

  $("#checkoutForm").onsubmit = (e) => {
    e.preventDefault();
    if (!cart.length) { toast("Add an item first!"); return; }
    const fd = new FormData(e.target);
    const code = "DT-" + Math.floor(100000 + Math.random() * 900000);
    const box = $("#orderConfirm");
    box.hidden = false;
    box.textContent = `Order ${code} confirmed for ${fd.get("fullName")} (${$("#paymentMethod").value}) — ${$("#totalVal").textContent}. Demo mode: no real charge.`;
    cart = []; saveCart(); renderCart(); e.target.reset();
    toast(`Order ${code} placed!`);
  };

  $("#heroFeatureImg").src = products[0].image;
  $("#footerYear").textContent = String(new Date().getFullYear());
  renderCategories();
  renderFeatured();
  renderCatalog();
  renderCart();
})();
