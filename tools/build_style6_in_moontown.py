"""Independent India / South Asia Mughal Moon Town atlas builder.

Run explicitly with Python 3, NumPy, Pillow and OpenCV. Importing is inert.
Geometry and texture coordinates in this file are original to style 6.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFilter

from uv_render_bld08 import INK, PAPER, VIEW, _paper_grain, camera, project, verify_eaves

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "tools/tex_style6_in_moontown_2x2.png"
MANIFEST = ROOT / "tools/bld_styles_1_6_slots.json"
COLOR = ROOT / "web/assets/art/buildings/bld_style_6.png"
NORMAL = ROOT / "web/assets/art/buildings/bld_style_6_nrm.png"
PREVIEW = ROOT / "tools/out_bld_style_6_preview.png"
SHADOW = np.array((.87, .85, .82), np.float32)


def textures():
    with Image.open(SOURCE) as image:
        if image.size != (1024, 1024):
            raise ValueError(f"Expected 1024×1024 texture, got {image.size}")
        a = np.asarray(image.convert("RGB"), dtype=np.uint8)
    sandstone_carved = a[2:508, 2:508].copy()
    marble = a[2:508, 516:1022].copy()
    jali_full = a[516:1022, 2:508].copy()
    door_full = a[516:1022, 516:1022].copy()
    result = dict(sandstone_carved=sandstone_carved,
                  terrace=sandstone_carved[140:420, 60:440].copy(),
                  marble=marble, jali_full=jali_full,
                  sandstone_plain=jali_full[16:88, 16:490].copy(),
                  jali_win=jali_full[122:452, 24:220].copy(),
                  door_full=door_full,
                  door_crop=door_full[42:498, 42:470].copy())
    for name in ("sandstone_plain", "marble"):
        result["sandstone_shade" if name == "sandstone_plain" else "marble_shade"] = np.clip(
            result[name].astype(np.float32) * SHADOW, 0, 255).astype(np.uint8)
    solids = dict(marble_light=(236,226,206), marble_dark=(204,192,170),
                  terracotta_light=(188,114,88), terracotta_dark=(152,86,66),
                  brass=(186,146,72), awning_a=(168,72,56),
                  awning_b=(224,186,112), ink=(59,46,37), wood=(105,63,40))
    for name, color in solids.items():
        result[name] = np.array([[color]], np.uint8)
    return result


@dataclass
class Face:
    xyz: np.ndarray
    uv: np.ndarray
    texture: str
    repeat: bool = False


class Mesh:
    def __init__(self):
        self.faces = []

    def polygon(self, points, texture, repeat=False, uv=None):
        p = np.asarray(points, np.float64)
        t = np.asarray(uv if uv is not None else [(0, 1), (1, 1),
                         (1, 0), (0, 0)][:len(p)], np.float64)
        for i in range(1, len(p)-1):
            self.faces.append(Face(p[[0, i, i+1]], t[[0, i, i+1]], texture, repeat))

    def quad(self, points, texture, repeat=False):
        self.polygon(points, texture, repeat)

    def box(self, x0, y0, z0, x1, y1, z1, texture, top=None):
        side = {"sandstone_plain": "sandstone_shade", "marble": "marble_shade"}.get(texture, texture)
        repeat = texture in ("sandstone_plain", "marble")
        self.quad([(x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)], texture, repeat)
        self.quad([(x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)], side, repeat)
        self.quad([(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)], top or texture)

    def beam(self, a, b, thick, texture="wood"):
        a, b = np.asarray(a), np.asarray(b)
        delta = b-a
        side = np.cross(delta, (0., 0., 1.))
        if np.linalg.norm(side) < 1e-8:
            side = np.array((1., 0., 0.))
        side = side / np.linalg.norm(side) * thick/2
        up = np.array((0., 0., thick/2))
        self.quad([a-side-up,b-side-up,b-side+up,a-side+up], texture)
        self.quad([a+side-up,b+side-up,b+side+up,a+side+up], texture)
        self.quad([a-side+up,b-side+up,b+side+up,a+side+up], texture)


def ring(cx, cy, z, radius, sides=12):
    return [(cx + radius*math.cos(2*math.pi*i/sides),
             cy + radius*math.sin(2*math.pi*i/sides), z) for i in range(sides)]


def column(m, x, y, z0, z1, r=.11, texture="marble_light", sides=8):
    bottom, top = ring(x,y,z0,r,sides), ring(x,y,z1,r,sides)
    for i in range(sides):
        j=(i+1)%sides
        m.quad([bottom[i],bottom[j],top[j],top[i]], texture)


def onion_dome(m, cx, cy, z, radius, height, drum=.28):
    """Vertical alternating marble gores over a solid drum and lotus neck."""
    column(m,cx,cy,z-.16,z+drum,radius*.72,"marble_light",16)
    levels=((0,.69),(.12,.86),(.29,1.0),(.51,.96),(.72,.69),(.89,.32),(1.0,.08))
    for k in range(len(levels)-1):
        a,ra=levels[k];b,rb=levels[k+1]
        lower=ring(cx,cy,z+drum+a*height,ra*radius,16)
        upper=ring(cx,cy,z+drum+b*height,rb*radius,16)
        for i in range(16):
            j=(i+1)%16
            m.quad([lower[i],lower[j],upper[j],upper[i]],
                   "marble_light" if i%2==0 else "marble_dark")
    column(m,cx,cy,z+drum+height-.02,z+drum+height+.20,radius*.075,"brass",8)
    m.beam((cx,cy,z+drum+height+.18),(cx,cy,z+drum+height+.43),.055,"brass")


def chhatri(m,cx,cy,z,r=.40):
    """Octagonal kiosk columns penetrate its terrace and support a small dome."""
    for i in range(8):
        a=2*math.pi*i/8
        column(m,cx+r*math.cos(a),cy+r*math.sin(a),z-.22,z+.66,.065)
    column(m,cx,cy,z+.61,z+.72,r*.95,"marble_dark",8)
    onion_dome(m,cx,cy,z+.68,r*.9,.53,.08)


def parapet(m,w,d,z,texture="sandstone_plain",merlons=True):
    t=.16
    m.box(0,-t,z,w,0,z+.26,texture)
    m.box(w-t,0,z,w,d,z+.26,texture)
    m.box(0,-t,z+.26,w,0,z+.34,"marble_light")
    m.box(w-t,0,z+.26,w,d,z+.34,"marble_light")
    if merlons:
        for i in range(max(1,int(w/.54))):
            x=(i+.15)*w/max(1,int(w/.54))
            m.box(x,-t,z+.34,min(x+.22,w),0,z+.53,"sandstone_carved")
        for i in range(max(1,int(d/.54))):
            y=(i+.15)*d/max(1,int(d/.54))
            m.box(w-t,y,z+.34,w,min(y+.22,d),z+.53,"sandstone_carved")


def cylinder(m, cx, cy, z0, z1, radius, texture="sandstone_plain", sides=20):
    """Faceted round drum with a flat cap and continuous stone courses."""
    bottom, top = ring(cx, cy, z0, radius, sides), ring(cx, cy, z1, radius, sides)
    shade = {"sandstone_plain": "sandstone_shade", "marble": "marble_shade"}.get(texture, texture)
    for i in range(sides):
        j = (i + 1) % sides
        m.quad([bottom[i], bottom[j], top[j], top[i]],
               texture if i < sides // 2 else shade, texture in ("sandstone_plain", "marble"))
    for i in range(sides):
        j = (i + 1) % sides
        m.polygon([(cx, cy, z1), top[i], top[j]], "marble_light")
    for z in (z0 + .22, z1 - .28):
        lower, upper = ring(cx, cy, z, radius + .035, sides), ring(cx, cy, z + .09, radius + .035, sides)
        for i in range(sides):
            j = (i + 1) % sides
            m.quad([lower[i], lower[j], upper[j], upper[i]], "marble_light")


def low_wing(m, x0, y0, x1, y1, h, texture="sandstone_plain", dome=False):
    m.box(x0, y0, 0, x1, y1, h, texture,
          top="marble_light" if texture == "marble" else "terrace")
    m.box(x0, y0 - .08, h, x1, y0 + .08, h + .25, "marble_light")
    m.box(x1 - .13, y0, h, x1, y1, h + .25, "marble_light")
    jali_window(m, x1, y0 + (y1-y0)*.42, .72, side=True)
    if dome:
        onion_dome(m, (x0+x1)/2, (y0+y1)/2, h + .05, .34, .45, .12)


def offset_parapet(m, x0, y0, w, d, z, texture="sandstone_plain"):
    """Pavilion parapet contained exactly within its supporting wall corners."""
    m.box(x0, y0, z, x0+w, y0+.15, z+.31, texture)
    m.box(x0+w-.15, y0, z, x0+w, y0+d, z+.31, texture)
    m.box(x0, y0, z+.31, x0+w, y0+.15, z+.39, "marble_light")
    m.box(x0+w-.15, y0, z+.31, x0+w, y0+d, z+.39, "marble_light")


def jali_window(m,x,y,z,width=.55,height=.95,side=False):
    if side:
        m.quad([(x+.035,y,z),(x+.035,y+width,z),
                (x+.035,y+width,z+height),(x+.035,y,z+height)],"jali_win")
        m.beam((x+.05,y,z+height),(x+.05,y+width,z+height),.055,"marble_light")
    else:
        m.quad([(x,y-.035,z),(x+width,y-.035,z),
                (x+width,y-.035,z+height),(x,y-.035,z+height)],"jali_win")
        m.beam((x,y-.05,z+height),(x+width,y-.05,z+height),.055,"marble_light")


def portal(m,w,height=1.75,width=1.17,offset=0):
    x=(w-width)/2+offset
    m.quad([(x,-.07,0),(x+width,-.07,0),
            (x+width,-.07,height),(x,-.07,height)],"door_crop")
    for xx in (x-.09,x+width+.09):
        m.box(xx-.07,-.11,0,xx+.07,.04,height+.10,"marble_light")
    m.beam((x-.12,-.12,height+.1),(x+width+.12,-.12,height+.1),.11,"marble_dark")


def walls(m,w,d,h,texture="sandstone_plain",rows=1,front=True):
    m.box(0,0,0,w,d,h,texture,top="terrace" if texture=="sandstone_plain" else "marble_light")
    for row in range(rows):
        z=.63+row*(h-.55)/rows
        if front:
            for x in (w*.12,w*.73):jali_window(m,x,0,z)
        for y in (d*.17,d*.51,d*.78):jali_window(m,w,y,z,side=True)
    if front:portal(m,w)


def trim(m,w,d,z):
    m.box(0,-.08,z,w,.03,z+.09,"marble_light")
    m.box(w-.07,0,z,w+.04,d,z+.09,"marble_dark")


def crate(m,x,y,z=0,s=.38):m.box(x,y,z,x+s,y+s,z+s,"wood")


def barrel(m,x,y,z=0):
    for i in range(10):
        a=2*math.pi*i/10;b=2*math.pi*(i+1)/10
        m.quad([(x+.19*math.cos(a),y+.19*math.sin(a),z),
                (x+.19*math.cos(b),y+.19*math.sin(b),z),
                (x+.19*math.cos(b),y+.19*math.sin(b),z+.46),
                (x+.19*math.cos(a),y+.19*math.sin(a),z+.46)],"wood")
    for zz in (z+.08,z+.38):m.beam((x-.20,y,zz),(x+.20,y,zz),.028,"brass")


def awning(m,w,d,z=2.10):
    for i in range(10):
        xa=w*i/10;xb=w*(i+1)/10
        m.quad([(xa,-.68,z-.52),(xb,-.68,z-.52),(xb,-.02,z),(xa,-.02,z)],
               "awning_a" if i%2 else "awning_b")
    for i in range(7):
        ya=d*i/7;yb=d*(i+1)/7
        m.quad([(w+.58,ya,z-.52),(w+.58,yb,z-.52),
                (w+.01,yb,z),(w+.01,ya,z)],"awning_a" if i%2 else "awning_b")


def curved_shed_roof(m,w,d,z):
    steps=12
    for i in range(steps):
        xa=w*i/steps;xb=w*(i+1)/steps
        za=z+.8*(1-((2*xa/w)-1)**2)
        zb=z+.8*(1-((2*xb/w)-1)**2)
        m.quad([(xa,-.25,za),(xb,-.25,zb),(xb,d+.12,zb),(xa,d+.12,za)],
               "terracotta_light" if i%2 else "terracotta_dark")


def make_building(slot):
    m=Mesh()
    if slot==0:  # Grand Palace.
        w,d,h=8.4,5.2,3.8
        walls(m,w,d,h,rows=2);trim(m,w,d,1.72);parapet(m,w,d,h)
        onion_dome(m,w/2,d*.48,h+.19,1.17,1.48,.42)
        for x in (.55,w-.55):
            for y in (.48,d-.5):chhatri(m,x,y,h+.04,.34)
        low_wing(m,w,.8,w+1.35,3.8,2.35)
        chhatri(m,w+1.08,3.45,2.42,.25)
        cylinder(m,-.18,d-.35,0,4.75,.55)
        chhatri(m,-.18,d-.35,4.74,.31)
    elif slot==1:  # Vaulted open boat shed.
        w,d,h=6.8,4.6,2.7
        m.box(0,0,0,w,d,.25,"marble_dark")
        for x in (.18,w-.18):
            for y in (.22,d-.22):column(m,x,y,.18,h,.15,"sandstone_plain")
        for y in (.28,d-.3):m.beam((0,y,h),(w,y,h),.15,"wood")
        for i in range(7):
            y=.45+i*.51
            for xa,xb,za,zb in ((1.05,2.1,1.24,.47),(2.1,4.7,.47,.47),(4.7,5.75,.47,1.24)):
                m.beam((xa,y,za),(xb,y,zb),.075,"wood")
        curved_shed_roof(m,w,d,h)
        m.box(w-.18,d*.60,.25,w,d,h-.16,"sandstone_plain")
        jali_window(m,w,d*.73,1.04,side=True)
        # Raised vented monitor follows the roof ridge of the workshop.
        m.box(w*.37,.55,h+.68,w*.63,d-.45,h+1.27,"terracotta_dark")
        for y in (1.0,2.2,3.4):
            jali_window(m,w*.63,y,h+.83,.38,.27,side=True)
        m.box(w*.35,.48,h+1.27,w*.65,d-.38,h+1.39,"terracotta_light")
        low_wing(m,w,1.6,w+1.25,4.0,2.15)
    elif slot==2:  # Ornate bank.
        w,d,h=6.0,4.8,3.9
        walls(m,w,d,h,rows=2);trim(m,w,d,1.81);trim(m,w,d,3.45)
        parapet(m,w,d,h)
        for x in (.27,w-.27):
            for y in (.27,d-.27):
                column(m,x,y,h-.08,h+.54,.085,"marble_light")
                onion_dome(m,x,y,h+.50,.13,.18,.04)
        cylinder(m,w+.3,3.3,0,4.4,.90)
        onion_dome(m,w+.3,3.3,4.35,.72,.88,.18)
    elif slot==3:  # Carved inn and chhajja.
        w,d,h=6.2,4.8,3.7
        walls(m,w,d,h,rows=2);trim(m,w,d,1.75);parapet(m,w,d,h)
        m.box(-.22,-.49,2.37,w+.22,.05,2.55,"sandstone_carved")
        for x in (.43,w-.43):m.beam((x,-.30,2.37),(x,0,2.04),.10,"marble_dark")
        for x in (.65,w-.65):chhatri(m,x,d*.56,h+.05,.36)
        low_wing(m,w,.5,w+1.25,3.0,2.25)
        portal(m,w,offset=-.55)
        barrel(m,.52,-.54);crate(m,w-.76,-.55)
    elif slot==4:  # Spice bazaar.
        w,d,h=6.0,4.8,2.9
        walls(m,w,d,h);parapet(m,w,d,h);awning(m,w,d)
        for x in (.35,4.95,5.44):crate(m,x,-.57)
        for x in (1.2,5.25):barrel(m,x,-.49)
        m.box(w,3.66,.0,w+1.22,3.86,1.18,"sandstone_carved")
        m.box(w+1.02,3.66,0,w+1.22,d+.48,1.18,"sandstone_carved")
        for x,y in ((w+.25,4.02),(w+.71,4.1),(w+.34,4.53)):crate(m,x,y)
    elif slot==5:  # White marble shrine.
        w,d,h=5.8,4.8,3.8
        walls(m,w,d,h,"marble",rows=2);trim(m,w,d,2.2)
        parapet(m,w,d,h,"marble_light",False)
        onion_dome(m,w*.43,d*.51,h+.16,1.04,1.75,.38)
        low_wing(m,w,1.0,w+1.2,3.6,2.2,"marble",dome=True)
        for x in (1.02,w-1.02):onion_dome(m,x,d*.58,h+.12,.37,.57,.15)
    elif slot==6:  # Stepped terrace office.
        w,d,h=6.0,4.8,3.5
        walls(m,w,d,h,rows=2);trim(m,w,d,1.65);parapet(m,w,d,h,merlons=False)
        px,py,pw,pd=.55,.95,2.75,2.87
        m.box(px,py,h-.02,px+pw,py+pd,h+.82,"sandstone_plain",top="terrace")
        offset_parapet(m,px,py,pw,pd,h+.82)
        low_wing(m,w,.9,w+1.2,3.5,2.15)
    elif slot==7:  # Arched dock gatehouse.
        w,d,h=5.8,4.6,3.6
        walls(m,w,d,h);parapet(m,w,d,h)
        portal(m,w,2.36,1.65)
        for x in (.48,w-.48):chhatri(m,x,.55,h+.03,.39)
        for x in (.2,4.88):crate(m,x,-.5)
        barrel(m,5.1,-.9)
        cylinder(m,w+.18,d-.18,0,4.2,.82)
        onion_dome(m,w+.18,d-.18,4.14,.62,.68,.16)
        crate(m,w+.62,d-.85);barrel(m,w+.98,d-.22)
    elif slot==8:  # Marble domed pavilion.
        w,d,h=5.6,4.6,3.4
        walls(m,w,d,h,"marble");parapet(m,w,d,h,"marble_light",False)
        for x in (.13,w-.13):
            for y in (.15,d-.15):column(m,x,y,0,h+.33,.16,"marble_dark")
        onion_dome(m,w/2,d*.5,h+.10,.94,1.19,.30)
        low_wing(m,w,.8,w+1.2,3.4,2.1,"marble")
        m.box(-.9,.55,0,0,.72,1.05,"marble_light")
        m.box(-.9,.55,1.05,0,.72,1.15,"marble_dark")
        for x in (-.8,-.38):column(m,x,.63,1.15,1.48,.07,"marble_light")
    elif slot==9:  # Courtyard house A.
        w,d,h=5.6,4.6,3.2
        walls(m,w,d,h);trim(m,w,d,h-.31);parapet(m,w,d,h,merlons=False)
        onion_dome(m,w*.52,d*.55,h+.10,.45,.70,.16)
        cylinder(m,w+.3,3.2,0,3.8,.85)
        onion_dome(m,w+.3,3.2,3.75,.66,.80,.17)
    elif slot==10:  # Merchant house B.
        w,d,h=5.6,4.6,3.1
        walls(m,w,d,h);parapet(m,w,d,h)
        awning(m,w*.72,d,2.15)
        low_wing(m,w,1.6,w+1.2,4.0,2.1)
        crate(m,.25,-.55);crate(m,4.85,-.61);barrel(m,5.12,-.99)
    else:raise ValueError(f"Unknown style 6 slot: {slot}")
    return m.faces


def render_in(faces, tex, final):
    """Depth-tested 2× orthographic rendering with world-space planar UVs."""
    size=(final[0]*2,final[1]*2)
    # Call the shared camera and slope verifier; fit locally to each manifest slot.
    reference_scale,reference_offset=camera(faces)
    verify_eaves(reference_scale,reference_offset)
    projected=project(np.concatenate([f.xyz for f in faces]))
    lo,hi=projected.min(0),projected.max(0)
    margin=12
    scale=min((size[0]-2*margin)/(hi[0]-lo[0]),(size[1]-2*margin)/(hi[1]-lo[1]))
    offset=np.array(((size[0]-scale*(hi[0]-lo[0]))/2-scale*lo[0],
                     size[1]-margin-scale*hi[1]))
    # The orthographic slope is invariant under scale and translation.
    p=project(np.array([(0,0,0),(1,0,0),(0,1,0)],float))*scale+offset
    front=abs((p[1,1]-p[0,1])/(p[1,0]-p[0,0]))
    right=abs((p[2,1]-p[0,1])/(p[2,0]-p[0,0]))
    error=max(abs(math.degrees(math.atan(front)-math.atan(.5))),
              abs(math.degrees(math.atan(right)-math.atan(.5))))
    assert abs(front-.5)<1e-9 and abs(right-.5)<1e-9
    print(f"eave slopes: front={front:.9f}, right={right:.9f}, error={error:.9f}°")
    width,height=size
    depth=np.full((height,width),-np.inf,np.float32)
    rgb=np.zeros((height,width,3),np.uint8)
    normals=np.zeros((height,width,3),np.float32)
    for f in faces:
        xy=project(f.xyz)*scale+offset
        x0=max(0,int(np.floor(xy[:,0].min())));x1=min(width,int(np.ceil(xy[:,0].max()))+1)
        y0=max(0,int(np.floor(xy[:,1].min())));y1=min(height,int(np.ceil(xy[:,1].max()))+1)
        if x0>=x1 or y0>=y1:continue
        det=np.linalg.det(np.array([[*xy[:,0]],[*xy[:,1]],[1,1,1]]))
        if abs(det)<1e-9:continue
        yy,xx=np.mgrid[y0:y1,x0:x1];px=xx+.5;py=yy+.5
        a=((xy[1,0]-px)*(xy[2,1]-py)-(xy[1,1]-py)*(xy[2,0]-px))/det
        b=((xy[2,0]-px)*(xy[0,1]-py)-(xy[2,1]-py)*(xy[0,0]-px))/det
        c=1-a-b
        valid=(a>=-1e-7)&(b>=-1e-7)&(c>=-1e-7)
        if not valid.any():continue
        zz=a*(f.xyz[0]@VIEW)+b*(f.xyz[1]@VIEW)+c*(f.xyz[2]@VIEW)
        old=depth[y0:y1,x0:x1]
        valid &= zz>old+1e-6
        if not valid.any():continue
        world=a[...,None]*f.xyz[0]+b[...,None]*f.xyz[1]+c[...,None]*f.xyz[2]
        source=tex[f.texture]
        if f.repeat and f.texture in ("sandstone_plain", "sandstone_shade", "marble", "marble_shade"):
            edge=f.xyz[1]-f.xyz[0]
            if abs(edge[2])<1e-9 and abs(f.xyz[2,2]-f.xyz[0,2])<1e-9:
                u=world[...,0]*.26
                v=world[...,1]*.26
            else:
                u=(world[...,0] if abs(edge[0])>=abs(edge[1]) else world[...,1])*.26
                v=-world[...,2]*.26
        else:
            uv=a[...,None]*f.uv[0]+b[...,None]*f.uv[1]+c[...,None]*f.uv[2]
            u,v=uv[...,0],uv[...,1]
        if f.repeat:u=np.mod(u,1);v=np.mod(v,1)
        else:u=np.clip(u,0,1);v=np.clip(v,0,1)
        sampled=cv2.remap(source,(u*(source.shape[1]-1)).astype(np.float32),
                          (v*(source.shape[0]-1)).astype(np.float32),cv2.INTER_LINEAR,
                          borderMode=cv2.BORDER_REPLICATE)
        rgb[y0:y1,x0:x1][valid]=sampled[valid]
        n=np.cross(f.xyz[1]-f.xyz[0],f.xyz[2]-f.xyz[0]);n/=max(np.linalg.norm(n),1e-10)
        if n@VIEW<0:n=-n
        normals[y0:y1,x0:x1][valid]=n
        old[valid]=zz[valid]
    alpha=(np.isfinite(depth).astype(np.uint8)*255)
    inside=cv2.erode(alpha,np.ones((3,3),np.uint8))>0
    crease=np.zeros((height,width),bool)
    for sl1,sl2 in ((np.s_[:,:-1],np.s_[:,1:]),(np.s_[:-1,:],np.s_[1:,:])):
        finite=np.isfinite(depth[sl1])&np.isfinite(depth[sl2])
        with np.errstate(invalid="ignore"):
            difference=np.abs(depth[sl1]-depth[sl2])
        edge=finite&((np.sum(normals[sl1]*normals[sl2],axis=-1)<.72)|
                     (difference>.18))
        crease[sl1]|=edge
    crease &= inside
    rgb[crease]=np.clip(rgb[crease].astype(np.float32)*.28+np.array(INK)*.72,0,255).astype(np.uint8)
    dilated=cv2.dilate(alpha,np.ones((3,3),np.uint8))
    outline=(dilated>0)&(cv2.erode(alpha,np.ones((3,3),np.uint8))==0)
    rgb[outline]=INK
    alpha=dilated
    color=Image.fromarray(np.dstack((rgb,alpha)),"RGBA").resize(final,Image.Resampling.LANCZOS)
    sharp=color.convert("RGB").filter(ImageFilter.UnsharpMask(radius=.7,percent=55,threshold=2))
    out=np.asarray(sharp,dtype=np.float32).copy()
    mask=np.asarray(color.getchannel("A"))>0
    grain=1+(_paper_grain(final[1],final[0])-1)*.22
    out[mask]*=grain[mask,None]
    out[~mask]=0
    color=Image.merge("RGBA",(*Image.fromarray(np.clip(out,0,255).astype(np.uint8),"RGB").split(),color.getchannel("A")))
    normal_rgb=np.clip((normals*.5+.5)*255*.45+np.array((128,128,255),np.float32)*.55,0,255).astype(np.uint8)
    normal_rgb[alpha==0]=0
    normal=Image.fromarray(np.dstack((normal_rgb,alpha)),"RGBA").resize(final,Image.Resampling.LANCZOS)
    return color,normal


def main():
    manifest=json.loads(MANIFEST.read_text(encoding="utf-8"))["6"]
    assert manifest["size"]==[4096,1760]
    assert set(manifest["slots"])=={str(i) for i in range(11)}
    tex=textures()
    color=Image.new("RGBA",tuple(manifest["size"]),(0,0,0,0))
    normal=Image.new("RGBA",tuple(manifest["size"]),(0,0,0,0))
    preview=Image.new("RGB",(1280,580),(239,227,202))
    cell_w,cell_h=1280//4,580//3
    for slot in range(11):
        x0,y0,x1,y1=manifest["slots"][str(slot)]
        patch,nrm=render_in(make_building(slot),tex,(x1-x0,y1-y0))
        color.paste(patch,(x0,y0))
        normal.paste(nrm,(x0,y0))
        thumb=patch.copy();thumb.thumbnail((cell_w-12,cell_h-12),Image.Resampling.LANCZOS)
        col,row=slot%4,slot//4
        preview.paste(thumb,(col*cell_w+(cell_w-thumb.width)//2,
                             row*cell_h+(cell_h-thumb.height)//2),thumb)
    COLOR.parent.mkdir(parents=True,exist_ok=True)
    color.save(COLOR);normal.save(NORMAL);preview.save(PREVIEW)
    for path in (COLOR,NORMAL,PREVIEW):
        assert path.is_file() and path.stat().st_size>0,path
        print(path)


if __name__=="__main__":main()
