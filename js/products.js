function makeFashionPoster(title, tag, bg1, bg2, accent) {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 750">
    <defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="${bg1}"/><stop offset="100%" stop-color="${bg2}"/>
    </linearGradient></defs>
    <rect width="600" height="750" fill="url(#g)"/>
    <circle cx="460" cy="180" r="170" fill="${accent}" fill-opacity="0.16"/>
    <circle cx="140" cy="580" r="130" fill="#ffffff" fill-opacity="0.06"/>
    <rect x="44" y="44" width="512" height="662" rx="18" fill="none" stroke="rgba(255,255,255,0.22)" stroke-width="2"/>
    <text x="300" y="340" text-anchor="middle" fill="${accent}" font-family="Segoe UI,Arial,sans-serif" font-size="22" font-weight="800" letter-spacing="4">${tag}</text>
    <text x="300" y="400" text-anchor="middle" fill="#ffffff" font-family="Segoe UI,Arial,sans-serif" font-size="40" font-weight="900">${title}</text>
    <text x="300" y="448" text-anchor="middle" fill="rgba(255,255,255,0.72)" font-family="Segoe UI,Arial,sans-serif" font-size="16" font-weight="600" letter-spacing="3">DESHTHREAD DHAKA</text>
  </svg>`;
  return `data:image/svg+xml;charset=UTF-8,${encodeURIComponent(svg)}`;
}

window.DESHTHREAD_DATA = {
  categories: ["All", "Panjabi", "Winter Wear", "Streetwear", "Women & Ethnic", "Footwear", "Accessories"],
  products: [
    { id: "dt-1", name: "Midnight Heritage Panjabi", category: "Panjabi", price: 1890, oldPrice: 2450, sizes: ["M", "L", "XL", "XXL"], featured: true, image: makeFashionPoster("Heritage Panjabi", "FESTIVE EDIT", "#111827", "#374151", "#facc15") },
    { id: "dt-2", name: "Ivory Jamdani Kurta", category: "Panjabi", price: 2150, oldPrice: 2690, sizes: ["M", "L", "XL"], featured: false, image: makeFashionPoster("Jamdani Kurta", "COTTON WEAVE", "#3f3f46", "#71717a", "#fef08a") },
    { id: "dt-3", name: "Dhaka Heavy Fleece Hoodie", category: "Winter Wear", price: 1490, oldPrice: 1950, sizes: ["S", "M", "L", "XL"], featured: true, image: makeFashionPoster("Fleece Hoodie", "380GSM WINTER", "#0f172a", "#1e3a8a", "#38bdf8") },
    { id: "dt-4", name: "Quilted Bomber Jacket", category: "Winter Wear", price: 2690, oldPrice: 3400, sizes: ["M", "L", "XL"], featured: true, image: makeFashionPoster("Bomber Jacket", "OUTERWEAR", "#18181b", "#27272a", "#fb923c") },
    { id: "dt-5", name: "Oversized Graphic Tee", category: "Streetwear", price: 690, oldPrice: 950, sizes: ["M", "L", "XL"], featured: true, image: makeFashionPoster("Graphic Tee", "DROP SHOULDER", "#1f2937", "#0f766e", "#5eead4") },
    { id: "dt-6", name: "Tactical Cargo Joggers", category: "Streetwear", price: 1350, oldPrice: 1750, sizes: ["30", "32", "34", "36"], featured: false, image: makeFashionPoster("Cargo Joggers", "UTILITY FIT", "#1c1917", "#44403c", "#a3e635") },
    { id: "dt-7", name: "Minimal Cotton Kurti Set", category: "Women & Ethnic", price: 1790, oldPrice: 2290, sizes: ["S", "M", "L", "XL"], featured: false, image: makeFashionPoster("Cotton Kurti", "NEW ARRIVAL", "#4c1d95", "#6d28d9", "#e9d5ff") },
    { id: "dt-8", name: "Muslin Festive Three-Piece", category: "Women & Ethnic", price: 3250, oldPrice: 3990, sizes: ["M", "L", "XL"], featured: false, image: makeFashionPoster("Muslin 3-Piece", "EID SPECIAL", "#831843", "#be185d", "#fbcfe8") },
    { id: "dt-9", name: "Urban Monochrome Sneakers", category: "Footwear", price: 2290, oldPrice: 2890, sizes: ["40", "41", "42", "43"], featured: false, image: makeFashionPoster("Mono Sneakers", "FOOTWEAR", "#0a0a0a", "#262626", "#facc15") },
    { id: "dt-10", name: "Canvas Crossbody Sling", category: "Accessories", price: 890, oldPrice: 1200, sizes: ["One Size"], featured: false, image: makeFashionPoster("Crossbody Sling", "EVERYDAY CARRY", "#365314", "#4d7c0f", "#d9f99d") },
  ],
};
