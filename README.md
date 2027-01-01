# DeshThread

An online clothing store for Bangladesh: panjabi, kurti, winter wear, sneakers, gamcha and kantha, priced in taka with cash on delivery. You can turn every piece all the way round before you buy it. It is a demo store, so orders stay in your browser.

**[Visit the store](https://naafiu28.github.io/DeshThread/)**

![The home page in the white theme and in the black theme, with an ivory jamdani panjabi in front of the word desh](assets/readme/home.webp)

[![CI](https://github.com/Naafiu28/DeshThread/actions/workflows/ci.yml/badge.svg)](https://github.com/Naafiu28/DeshThread/actions/workflows/ci.yml)

## What you can do there

- **Turn a product** by dragging it, or with the arrow keys. Cards turn under the mouse.
- **Shop by category, size, price or saving.** The filters live in the address, so a filtered page can be shared.
- **Add a size straight from the card,** change quantities in the bag, and see how far you are from free delivery.
- **Check out** with cash on delivery, bKash or Nagad. Delivery is ৳70 in Dhaka and ৳130 in the other 63 districts, free from ৳2,500. The phone field accepts Bangla digits.
- **Switch between a white and a black theme.** The store remembers which one you chose.

![A product page, the shop, and the bag on a phone](assets/readme/pages.webp)

## No camera was used

The product photos are not stock pictures. Each garment starts as flat pattern pieces, gets sewn and draped by a cloth simulator, and is then photographed from 24 sides by a path tracer. All of that code is in [`studio/`](studio).

![Pattern pieces, the draped mesh, and the finished panjabi](assets/readme/made.webp)

## Change the store

Products, prices, sizes and delivery costs are in [`src/products.json`](src/products.json). After an edit, rebuild the pages:

```bash
node scripts/build.mjs        # writes the 20 HTML pages, the sitemap and the product data
python3 -m http.server 8000   # then open http://localhost:8000
```

There are no packages to install. The site is plain HTML, CSS and JavaScript, and it works from any static host.

```text
src/products.json      the catalogue
scripts/build.mjs      turns it into pages
scripts/images.py      icons and share images
assets/js/bag.js       the bag, delivery and orders
assets/js/spin.js      the turning product viewer
assets/js/site.js      everything else on the page
studio/                the virtual photo studio
```

## Tests

```bash
node --test tests/*.test.mjs   # arithmetic, catalogue, every link and picture
python tests/browser.py        # shops in Chrome: bag, filters, themes, checkout, phone layout
```

GitHub Actions runs both on every push.

## Credits

Typefaces: [Anek Latin and Anek Bangla](https://github.com/EkType/Anek) by Ek Type, SIL Open Font License. Code and pictures: [MIT License](LICENSE).
