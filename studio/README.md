# The studio

Every product picture in DeshThread and [DiDixCZAR](https://github.com/Naafiu28/DiDixCZAR) was made here. There is no camera, no 3D model from a library and no image generator: a garment is cut from pattern pieces, sewn and draped by a cloth simulator, and photographed by a path tracer.

| File | What it does |
| :--- | :--- |
| `tailor.py` | Pattern pieces, sewing, draping, seams, buttons, tubes and ribbons |
| `sim.cpp` | Cloth simulator: position-based dynamics with separate warp, weft and bias, a body made of capsules, and self-collision |
| `tops.py` | Panjabis, tees, hoodies, jackets, trousers, collars and hoods |
| `goods.py` | Shoes, bags and scarves |
| `fabric.py` | Cloth surfaces: plain weave, jamdani inlay, kantha running stitch and gamcha check |
| `trace.cpp` | Path tracer with two softboxes, two rim lights, woven-cloth shading and see-through muslin |
| `shoot.py` | Metering, film curve and denoising |
| `catalog.py` | The twenty products |
| `studio.py` | Shoots four stills and a 24-frame turn of each product |
| `plates.py` | The pattern and wireframe drawings on the "How it's made" page |

## Shoot something

You need a C++ compiler with OpenMP, and Python with NumPy, SciPy, Matplotlib and Pillow. One product takes about four minutes on two cores.

```bash
cd studio
g++ -O3 -march=native -ffast-math -fopenmp -std=c++17 -o sim sim.cpp
g++ -O3 -march=native -ffast-math -fopenmp -std=c++17 -o trace trace.cpp
python studio.py shots dt-2
```

The pictures land in `shots/dt-2/`. Copy them to `assets/products/dt-2/` and run `python scripts/images.py` to refresh the share image.

On GitHub you can do the same without a computer of your own: **Actions > Studio > Run workflow**, and name the products. `glb.py` exports the runner as a small 3D model, which DiDixCZAR uses in its home page.
