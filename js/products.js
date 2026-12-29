/* DeshThread — Editorial Garment Catalog with Custom SVG Silhouettes & Multi-Angle Views */

const GARMENT_PATHS = {
  panjabi: `<path d="M220 140 L265 115 L335 115 L380 140 L455 215 L410 250 L375 215 L375 560 Q300 580 225 560 L225 215 L190 250 L145 215 Z" fill="GARMENT" stroke="STROKE" stroke-width="3"/><line x1="300" y1="115" x2="300" y2="290" stroke="ACCENT" stroke-width="4"/><circle cx="300" cy="170" r="4" fill="ACCENT"/><circle cx="300" cy="205" r="4" fill="ACCENT"/><circle cx="300" cy="240" r="4" fill="ACCENT"/><rect x="276" y="110" width="48" height="22" rx="4" fill="GARMENT" stroke="ACCENT" stroke-width="2"/>`,
  hoodie: `<path d="M225 170 Q300 90 375 170 L450 230 L420 420 L380 420 L375 280 L375 535 L225 535 L225 280 L220 420 L180 420 L150 230 Z" fill="GARMENT" stroke="STROKE" stroke-width="3"/><path d="M250 175 Q300 225 350 175" fill="none" stroke="ACCENT" stroke-width="3"/><line x1="282" y1="205" x2="278" y2="278" stroke="ACCENT" stroke-width="2.5"/><line x1="318" y1="205" x2="322" y2="278" stroke="ACCENT" stroke-width="2.5"/><path d="M250 405 L350 405 L368 485 L232 485 Z" fill="rgba(255,255,255,0.06)" stroke="STROKE" stroke-width="2"/>`,
  jacket: `<path d="M220 155 L265 130 L335 130 L380 155 L460 225 L430 430 L385 430 L380 270 L380 540 L220 540 L220 270 L215 430 L170 430 L140 225 Z" fill="GARMENT" stroke="STROKE" stroke-width="3"/><line x1="300" y1="130" x2="300" y2="540" stroke="ACCENT" stroke-width="3.5"/><line x1="220" y1="265" x2="380" y2="265" stroke="STROKE" stroke-width="1.5" opacity="0.45"/><line x1="220" y1="355" x2="380" y2="355" stroke="STROKE" stroke-width="1.5" opacity="0.45"/><line x1="220" y1="445" x2="380" y2="445" stroke="STROKE" stroke-width="1.5" opacity="0.45"/>`,
  tee: `<path d="M220 165 L265 140 Q300 170 335 140 L380 165 L465 245 L415 305 L375 260 L375 535 L225 535 L225 260 L185 305 L135 245 Z" fill="GARMENT" stroke="STROKE" stroke-width="3"/><rect x="260" y="265" width="80" height="80" fill="none" stroke="ACCENT" stroke-width="2"/><text x="300" y="313" text-anchor="middle" fill="ACCENT" font-family="Georgia,serif" font-size="22" font-weight="700">DT</text>`,
  joggers: `<path d="M220 155 L380 155 L410 555 L335 555 L300 320 L265 555 L190 555 Z" fill="GARMENT" stroke="STROKE" stroke-width="3"/><rect x="220" y="155" width="160" height="28" fill="rgba(255,255,255,0.08)" stroke="ACCENT" stroke-width="2"/><rect x="198" y="305" width="44" height="66" fill="rgba(255,255,255,0.05)" stroke="ACCENT" stroke-width="2"/><rect x="358" y="305" width="44" height="66" fill="rgba(255,255,255,0.05)" stroke="ACCENT" stroke-width="2"/>`,
  kurti: `<path d="M235 145 L265 125 L335 125 L365 145 L440 220 L405 255 L365 220 L415 575 Q300 600 185 575 L235 220 L195 255 L160 220 Z" fill="GARMENT" stroke="STROKE" stroke-width="3"/><path d="M270 125 L300 190 L330 125" fill="none" stroke="ACCENT" stroke-width="3"/><line x1="205" y1="538" x2="395" y2="538" stroke="ACCENT" stroke-width="2.5" stroke-dasharray="8 6"/>`,
  sneaker: `<path d="M115 410 Q140 310 215 295 L295 345 Q380 355 465 390 Q495 405 495 440 L495 470 L110 470 Q105 440 115 410 Z" fill="GARMENT" stroke="STROKE" stroke-width="3"/><path d="M110 448 L495 448 L495 478 L110 478 Z" fill="ACCENT"/><line x1="255" y1="322" x2="292" y2="346" stroke="ACCENT" stroke-width="3"/><line x1="285" y1="335" x2="322" y2="357" stroke="ACCENT" stroke-width="3"/><line x1="315" y1="346" x2="352" y2="365" stroke="ACCENT" stroke-width="3"/>`,
  bag: `<path d="M225 220 Q225 130 300 130 Q375 130 375 220" fill="none" stroke="ACCENT" stroke-width="6"/><rect x="165" y="220" width="270" height="315" rx="18" fill="GARMENT" stroke="STROKE" stroke-width="3"/><line x1="165" y1="305" x2="435" y2="305" stroke="ACCENT" stroke-width="2.5"/><rect x="278" y="294" width="44" height="22" rx="4" fill="ACCENT"/>`,
};

function makeEditorialImage(type, code, title, bg1, bg2, garmentColor, accentColor, strokeColor = "rgba(255,255,255,0.22)") {
  const shape = (GARMENT_PATHS[type] || GARMENT_PATHS.panjabi)
    .replaceAll("GARMENT", garmentColor)
    .replaceAll("ACCENT", accentColor)
    .replaceAll("STROKE", strokeColor);

  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 750">
    <defs>
      <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="${bg1}"/>
        <stop offset="100%" stop-color="${bg2}"/>
      </linearGradient>
    </defs>
    <rect width="600" height="750" fill="url(#bg)"/>
    <circle cx="300" cy="340" r="220" fill="${accentColor}" fill-opacity="0.06"/>
    <ellipse cx="300" cy="605" rx="150" ry="18" fill="#000000" fill-opacity="0.16"/>
    ${shape}
    <text x="36" y="48" fill="${accentColor}" font-family="Plus Jakarta Sans,Arial,sans-serif" font-size="13" font-weight="700" letter-spacing="4">${code}</text>
    <text x="564" y="48" text-anchor="end" fill="${strokeColor}" font-family="Plus Jakarta Sans,Arial,sans-serif" font-size="11" font-weight="700" letter-spacing="3">DESHTHREAD</text>
    <line x1="36" y1="668" x2="564" y2="668" stroke="${accentColor}" stroke-opacity="0.35" stroke-width="1"/>
    <text x="36" y="704" fill="${strokeColor}" font-family="Georgia,serif" font-size="22" letter-spacing="0.5">${title}</text>
    <text x="564" y="702" text-anchor="end" fill="${accentColor}" font-family="Plus Jakarta Sans,Arial,sans-serif" font-size="10" font-weight="700" letter-spacing="3">360° STUDIO</text>
  </svg>`;
  return `data:image/svg+xml;charset=UTF-8,${encodeURIComponent(svg)}`;
}

window.DESHTHREAD_DATA = {
  categories: ["All", "Panjabi", "Winter Wear", "Streetwear", "Women & Ethnic", "Footwear", "Accessories"],
  heroSlides: [
    {
      kicker: "AUTUMN / WINTER 2026",
      title: "Quiet Luxury, Tailored in Dhaka.",
      copy: "Architectural silhouettes in breathable combed cotton, brushed 380gsm fleece, and muslin weaves — crafted for modern Bangladesh.",
      ctaText: "Explore Collection",
      ctaHref: "#/shop",
      productId: "dt-1",
    },
    {
      kicker: "CAPSULE 02 // OUTERWEAR",
      title: "Heavyweight Layers for Cool Evenings.",
      copy: "Matte-finish quilted bombers and structured fleece hoodies designed for effortless layering across Dhaka & beyond.",
      ctaText: "Shop Winter Wear",
      ctaHref: "#/shop?cat=Winter%20Wear",
      productId: "dt-3",
    },
    {
      kicker: "FESTIVE & STREET EDIT",
      title: "Heritage Craft Meets Street Utility.",
      copy: "From minimal Jamdani-inspired kurtas to tactical cargo joggers — transparent ৳ pricing and Cash on Delivery in 64 districts.",
      ctaText: "View Lookbook",
      ctaHref: "#/lookbook",
      productId: "dt-7",
    },
  ],
  products: [
    {
      id: "dt-1",
      name: "Midnight Heritage Panjabi",
      category: "Panjabi",
      price: 1890,
      oldPrice: 2450,
      sizes: ["M", "L", "XL", "XXL"],
      fabric: "100% Egyptian Combed Cotton",
      fit: "Tailored Regular",
      care: "Cold gentle wash, steam iron",
      description: "A minimalist mandarin-collar panjabi finished with antique brass-tone buttons and clean hidden placket stitching.",
      featured: true,
      image: makeEditorialImage("panjabi", "DT-PJ-01", "Midnight Heritage", "#161618", "#27272c", "#111113", "#d4af6a"),
    },
    {
      id: "dt-2",
      name: "Ivory Jamdani Kurta",
      category: "Panjabi",
      price: 2150,
      oldPrice: 2690,
      sizes: ["M", "L", "XL"],
      fabric: "Handloom Cotton Blend",
      fit: "Relaxed Heritage",
      care: "Dry clean or delicate hand wash",
      description: "Warm ivory tonal kurta celebrating classic Dhaka weave textures with refined contemporary proportions.",
      featured: false,
      image: makeEditorialImage("panjabi", "DT-PJ-02", "Ivory Jamdani", "#ede9e0", "#d8d1c2", "#faf8f3", "#9a7b47", "rgba(17,17,17,0.4)"),
    },
    {
      id: "dt-3",
      name: "Dhaka Heavy Fleece Hoodie",
      category: "Winter Wear",
      price: 1490,
      oldPrice: 1950,
      sizes: ["S", "M", "L", "XL"],
      fabric: "380gsm Brushed Cotton Fleece",
      fit: "Boxy Drop-Shoulder",
      care: "Wash inside out, hang dry",
      description: "Structured double-lined hood with zero-sag rib cuffs and a rich matte charcoal finish.",
      featured: true,
      image: makeEditorialImage("hoodie", "DT-WN-01", "Heavy Fleece Hoodie", "#101318", "#1d2430", "#171c24", "#d4af6a"),
    },
    {
      id: "dt-4",
      name: "Quilted Bomber Jacket",
      category: "Winter Wear",
      price: 2690,
      oldPrice: 3400,
      sizes: ["M", "L", "XL"],
      fabric: "Water-Repellent Matte Nylon",
      fit: "Structured Outer",
      care: "Spot clean or gentle cold wash",
      description: "Insulated horizontal-baffle bomber built with brushed inner lining and matte zipper hardware.",
      featured: true,
      image: makeEditorialImage("jacket", "DT-WN-02", "Quilted Bomber", "#1d1b18", "#2d2923", "#23201b", "#c9a66b"),
    },
    {
      id: "dt-5",
      name: "Atelier Drop-Shoulder Tee",
      category: "Streetwear",
      price: 690,
      oldPrice: 950,
      sizes: ["M", "L", "XL"],
      fabric: "240gsm Compact Jersey",
      fit: "Oversized Clean",
      care: "Machine wash cold",
      description: "Crisp heavyweight everyday tee with subtle tonal DT monogram emblem and high-density collar.",
      featured: true,
      image: makeEditorialImage("tee", "DT-ST-01", "Atelier Tee", "#e8e6e0", "#d4d0c7", "#f5f3ee", "#111111", "rgba(17,17,17,0.35)"),
    },
    {
      id: "dt-6",
      name: "Utility Cargo Joggers",
      category: "Streetwear",
      price: 1350,
      oldPrice: 1750,
      sizes: ["30", "32", "34", "36"],
      fabric: "Stretch Cotton Twill",
      fit: "Tapered Utility",
      care: "Machine wash cold, low iron",
      description: "Gusseted bellows pockets and reinforced seams engineered for effortless city movement.",
      featured: false,
      image: makeEditorialImage("joggers", "DT-ST-02", "Cargo Joggers", "#1f221d", "#2c3128", "#2a3026", "#d4af6a"),
    },
    {
      id: "dt-7",
      name: "Minimal Cotton Kurti Set",
      category: "Women & Ethnic",
      price: 1790,
      oldPrice: 2290,
      sizes: ["S", "M", "L", "XL"],
      fabric: "Soft Breathable Cotton",
      fit: "Flowing A-Line",
      care: "Gentle cold hand wash",
      description: "Graceful straight-cut neckline paired with fine brass-thread hem accents for timeless daytime elegance.",
      featured: true,
      image: makeEditorialImage("kurti", "DT-WM-01", "Minimal Kurti", "#271b1f", "#3a272d", "#332127", "#e0c088"),
    },
    {
      id: "dt-8",
      name: "Muslin Festive Three-Piece",
      category: "Women & Ethnic",
      price: 3250,
      oldPrice: 3990,
      sizes: ["M", "L", "XL"],
      fabric: "Half-Silk Muslin",
      fit: "Classic Tailored",
      care: "Dry clean recommended",
      description: "Luminous Dhaka muslin ensemble finished with subtle woven border detailing for festive occasions.",
      featured: false,
      image: makeEditorialImage("kurti", "DT-WM-02", "Muslin Ensemble", "#efe8e2", "#dfd3c8", "#f7f1ec", "#8a6d3b", "rgba(17,17,17,0.35)"),
    },
    {
      id: "dt-9",
      name: "Noir Monochrome Sneakers",
      category: "Footwear",
      price: 2290,
      oldPrice: 2890,
      sizes: ["40", "41", "42", "43"],
      fabric: "Vegan Matte Leather & Knit",
      fit: "True to Size",
      care: "Wipe with damp microfiber cloth",
      description: "Sculpted low-profile silhouette with cushioned footbed and contrast champagne midsole accent.",
      featured: false,
      image: makeEditorialImage("sneaker", "DT-FW-01", "Noir Sneakers", "#121214", "#232327", "#0d0d0f", "#d4af6a"),
    },
    {
      id: "dt-10",
      name: "Atelier Crossbody Carry",
      category: "Accessories",
      price: 890,
      oldPrice: 1200,
      sizes: ["One Size"],
      fabric: "16oz Waxed Canvas",
      fit: "Compact Daily Carry",
      care: "Brush clean, air dry",
      description: "Structured everyday crossbody tote with brass clasp hardware and protective internal organizer.",
      featured: false,
      image: makeEditorialImage("bag", "DT-AC-01", "Crossbody Carry", "#e6e2d8", "#cfc8b9", "#3d3932", "#d4af6a", "rgba(17,17,17,0.35)"),
    },
  ],
};
