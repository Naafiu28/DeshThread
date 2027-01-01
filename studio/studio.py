"""Shoot the catalogue: studio.py <outdir> <item ...>.  Stills (front, angle, back, detail) + a 24-frame spin, transparent WebP."""
import json, sys, time
from pathlib import Path
from catalog import *
from shoot import *
out=Path(sys.argv[1]); names=sys.argv[2:]
DETAIL={"dt-1":(0,-16),"dt-2":(0,-18),"dt-3":(0,-12),"dt-4":(0,-12),"dt-5":(9,-19),"dt-6":(18,-47),"dt-7":(0,-15),"dt-8":(-8,-30),"dt-9":None,"dt-10":(0,11),"dt-11":(0,-70),"dt-12":(0,-50),
        "prod-101":None,"prod-102":None,"prod-201":(0,-22),"prod-202":(0,-12),"prod-301":(0,-16),"prod-302":(0,-18),"prod-401":(-6,20),"prod-402":(0,23)}
for nm in names:
    d=out/nm; d.mkdir(parents=True,exist_ok=True)
    if (d/"done").exists(): continue
    t=time.time(); s,vh,cy=ITEMS[nm](); b=f"/tmp/scene-{nm}.bin"; s.write(b); y0=SPIN0.get(nm,0); pt=7 if nm in SPIN0 else 3
    c=(0,cy,0); k=meter(b,y0,pt,vh,c,GAIN.get(nm,1.1))
    def shot(size,spp,yaw,view=vh,ctr=c,pitch=pt): return frame(b,size,spp,yaw,pitch,view,ctr,gain=k)
    for tag,yaw in (("front",0),("angle",38),("back",180)):
        to_img(shot((1200,1500),40,y0+yaw),(960,1200)).save(d/f"{tag}.webp",quality=84,method=6)
    p=DETAIL.get(nm); z=.30
    if p is None: p=(4,5.5); z=.52
    to_img(shot((1200,1500),40,y0+(0 if nm in SPIN0 else 14),vh*z,(p[0],p[1],0)),(960,1200)).save(d/"detail.webp",quality=82,method=6)
    for f in range(24):
        to_img(shot((600,750),32,y0+f*15),(480,600)).save(d/f"spin-{f:02d}.webp",quality=76,method=6)
    (d/"done").write_text("ok"); print(nm,round(time.time()-t),"s",sum(x.stat().st_size for x in d.glob("*.webp"))//1024,"KB",flush=True)
