"""Painted cloth: every function returns (H, W, 4) = linear rgb + height (cm)."""
import numpy as np
from tailor import noise

def lin(hexs):
    h=hexs.lstrip("#"); c=np.array([int(h[i:i+2],16)/255 for i in (0,2,4)])
    return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)

def plain(X,Y,col,seed=1,slub=.035,mottle=.025):
    """Cotton with slubby warp and weft threads."""
    H,W=X.shape; t=np.empty((H,W,4),"f4")
    a=noise((H,W),(.5,9),seed)*slub+noise((H,W),(9,.5),seed+1)*slub+noise((H,W),6,seed+2)*mottle
    t[...,:3]=np.clip(np.asarray(col)*(1+a)[...,None],0,1); t[...,3]=(noise((H,W),(.5,5),seed+3)+noise((H,W),(5,.5),seed+4))*.004
    return t

def line(t,d,w,depth=-.03,shade=.72):
    """Groove where |d|<w (cm): seams and placket edges."""
    k=np.clip(1-np.abs(d)/w,0,1)
    t[...,:3]*=(1-(1-shade)*k)[...,None]; t[...,3]+=depth*k
    return t

def stitch(t,d,along,col=None,w=.07,pitch=.42,mask=None,shade=.78):
    """Dashed top-stitching at distance d, running along `along`."""
    on=(np.abs(d)<w)&((along/pitch)%1<.68)
    if mask is not None: on&=mask
    if col is None: t[...,:3][on]*=shade
    else: t[...,:3][on]=t[...,:3][on]*.25+np.asarray(col)*.75
    t[...,3][on]+=.012
    return t

JAMDANI={
 "tesri":["....1....","...111...","..1.1.1..",".11...11.","11..1..11",".11...11.","..1.1.1..","...111...","....1...."],
 "buti":["...1...","..111..",".1.1.1.","111.111",".1.1.1.","..111..","...1..."],
 "kolka":["....11...","...1111..","..11..11.",".11.11.1.",".1.1..11.",".1.1.11..",".11.11...","..1111...","...11...."],
 "border":["1...1...","11.111.1",".111.111","..1...1.",".111.111","11.111.1","1...1..."],
}
def motif(name):
    return np.array([[c=="1" for c in r] for r in JAMDANI[name]],bool)

def stamp(X,Y,m,cell,px,py,brick=True,x0=0,y0=0):
    """Repeat a woven motif. cell = one weft step in cm."""
    h,w=m.shape
    row=np.floor((Y-y0)/py); xs=X-x0+(np.where(row%2==0,0,px/2) if brick else 0)
    u=((xs/px+.5)%1-.5)*px/cell+w/2; v=(((Y-y0)/py)%1-.5)*py/cell+h/2
    i,j=np.floor(u).astype(int),np.floor(v).astype(int); ok=(i>=0)&(i<w)&(j>=0)&(j<h)
    o=np.zeros(X.shape,bool); o[ok]=m[h-1-j[ok],i[ok]]
    return o

def inlay(t,on,col,Y,lift=.03):
    """Supplementary weft: soft thicker yarn, with visible horizontal threads."""
    thr=.9+.1*np.cos(2*np.pi*Y/.2)
    t[...,:3][on]=(np.asarray(col)*thr[...,None])[on]; t[...,3][on]+=lift*thr[on]
    return t

def gamcha(X,Y,pal,scale=1.0):
    """The Bengali checked towel: uneven coloured stripes crossed in warp and weft."""
    seq=[(0,2.2),(1,.5),(0,.5),(1,.5),(0,2.2),(2,1.1),(3,.4),(2,1.1)]
    tot=sum(w for _,w in seq)*scale
    def idx(Z):
        z=Z%tot; o=np.zeros(Z.shape,int); a=0
        for c,w in seq: o[(z>=a)&(z<a+w*scale)]=c; a+=w*scale
        return o
    P=np.array([lin(p) for p in pal]); return (P[idx(X)]+P[idx(Y)])/2
