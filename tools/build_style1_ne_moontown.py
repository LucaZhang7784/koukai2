"""Independent Northern European Moon Town atlas builder.

Run explicitly with Python 3, NumPy, Pillow and OpenCV. Importing is inert.
Geometry and texture coordinates in this file are original to style 1.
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
SOURCE = ROOT / "tools/tex_style1_ne_moontown_2x2.png"
MANIFEST = ROOT / "tools/bld_styles_1_6_slots.json"
COLOR = ROOT / "web/assets/art/buildings/bld_style_1.png"
NORMAL = ROOT / "web/assets/art/buildings/bld_style_1_nrm.png"
PREVIEW = ROOT / "tools/out_bld_style_1_preview.png"
SHADOW = np.array((.86, .85, .82), np.float32)


def textures():
    with Image.open(SOURCE) as image:
        if image.size != (1024, 1024):
            raise ValueError(f"Expected 1024×1024 texture, got {image.size}")
        a = np.asarray(image.convert("RGB"), dtype=np.uint8)
    slate = a[2:508, 2:508].copy()
    brick = a[2:508, 516:1022].copy()
    timber = a[516:1022, 2:508].copy()
    door_full = a[516:1022, 516:1022].copy()
    result = dict(slate=slate, brick=brick, timber=timber,
                  door_full=door_full,
                  door_crop=door_full[110:498, 118:390].copy(),
                  plaster_plain=door_full[20:140, 20:115].copy(),
                  stone_trim=door_full[360:470, 128:172].copy(),
                  oak_solid=door_full[250:420, 220:268].copy(),
                  window_leaded=timber[100:230, 165:270].copy())
    for name in ("brick", "timber", "plaster_plain"):
        key = "plaster_shade" if name == "plaster_plain" else name + "_shade"
        result[key] = np.clip(result[name].astype(np.float32) * SHADOW, 0, 255).astype(np.uint8)
    for name, color in (("ink", (59, 46, 37)), ("cap_light", (104, 110, 118)),
                        ("cap_dark", (74, 80, 88)), ("brass", (182, 142, 74))):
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
        side = texture + "_shade" if texture in ("brick", "timber") else texture
        repeat = texture in ("brick", "timber")
        self.quad([(x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)], texture, repeat)
        self.quad([(x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)], side, repeat)
        self.quad([(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)], top or texture)

    def beam(self, a, b, thick, texture="oak_solid"):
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


def steep_gable_roof(m, x0, y0, x1, y1, z, rise, e=.22, e_front=None):
    """Ridge runs along y; roof edge begins directly on the side walls."""
    mid = (x0+x1)/2
    front = e if e_front is None else e_front
    for xa, xb in ((x0-e, mid), (x1+e, mid)):
        m.quad([(xa,y0-front,z),(xa,y1+e,z),(xb,y1+e,z+rise),
                (xb,y0-front,z+rise)], "slate", True)
    m.beam((mid,y0-front,z+rise),(mid,y1+e,z+rise),.035,"cap_light")


def gable_fill(m, x0, x1, y, z, rise, texture="brick"):
    m.polygon([(x0,y,z),(x1,y,z),((x0+x1)/2,y,z+rise)], texture,
              texture in ("brick", "timber"), [(0,1),(1,1),(.5,0)])


def crow_stepped_gable(m, x0, x1, y, z_base, rise, steps, tex="brick", cap_tex="stone_trim"):
    """Brick parapet in front of the roof, with level limestone stair caps."""
    step_w=(x1-x0)/(2*steps)
    for i in range(2*steps):
        xa=x0+i*step_w;xb=xa+step_w
        level=min(i+1,2*steps-i)
        top=z_base+rise*level/steps+.28
        m.box(xa,y-.14,z_base,xb,y,top,tex)
        m.box(xa-.02,y-.14,top,xb+.02,y,top+.09,cap_tex)


def octagonal_spire(m, cx, cy, z_base, r, shaft_h, spire_h):
    ring=lambda radius,z:[(cx+radius*math.cos(2*math.pi*i/8),
                            cy+radius*math.sin(2*math.pi*i/8),z) for i in range(8)]
    bottom,top=ring(r,z_base),ring(r,z_base+shaft_h)
    tip=(cx,cy,z_base+shaft_h+spire_h)
    for i in range(8):
        j=(i+1)%8
        m.quad([bottom[i],bottom[j],top[j],top[i]],"brick" if i<4 else "brick_shade",True)
        m.polygon([top[i],top[j],tip],"slate",True,[(0,1),(1,1),(.5,0)])
    m.beam(tip,(cx,cy,tip[2]+.13),.045,"brass")


def hoist_beam(m,x,y,z):
    m.beam((x,y,z),(x,y-.86,z+.08),.12)
    m.beam((x,y-.86,z+.08),(x,y-.86,z-.56),.025,"ink")
    m.box(x-.14,y-.96,z-.68,x+.14,y-.72,z-.55,"oak_solid")


def brick_chimney(m,x,y,z,h):
    m.box(x-.22,y-.22,z-.42,x+.22,y+.22,z+h,"brick")
    m.box(x-.28,y-.28,z+h-.12,x+.28,y+.28,z+h,"stone_trim")


def stone_course(m,w,d,z):
    m.box(-.025,-.055,z,w+.025,.04,z+.08,"stone_trim")
    m.box(w-.05,0,z,w+.04,d,z+.08,"stone_trim")


def leaded_window(m,x,y,z,w,h,wall="front"):
    if wall=="front":
        m.quad([(x,y-.036,z),(x+w,y-.036,z),(x+w,y-.036,z+h),(x,y-.036,z+h)],"window_leaded")
        for xx in (x,x+w):m.beam((xx,y-.05,z),(xx,y-.05,z+h),.045,"stone_trim")
        m.beam((x,y-.05,z+h),(x+w,y-.05,z+h),.045,"stone_trim")
    else:
        m.quad([(x+.036,y,z),(x+.036,y+w,z),(x+.036,y+w,z+h),(x+.036,y,z+h)],"window_leaded")
        m.beam((x+.05,y,z+h),(x+.05,y+w,z+h),.045,"stone_trim")


def oak_door(m,x,y,z,w,h):
    m.quad([(x,y-.045,z),(x+w,y-.045,z),(x+w,y-.045,z+h),(x,y-.045,z+h)],"door_crop")
    for xx in (x-.04,x+w+.04):m.beam((xx,y-.06,z),(xx,y-.06,z+h),.075,"stone_trim")
    m.beam((x-.04,y-.06,z+h),(x+w+.04,y-.06,z+h),.08,"stone_trim")


def barrel(m,x,y,z=0):
    for i in range(10):
        a=2*math.pi*i/10;b=2*math.pi*(i+1)/10
        q=lambda t,zz:(x+.18*math.cos(t),y+.18*math.sin(t),zz)
        m.quad([q(a,z),q(b,z),q(b,z+.42),q(a,z+.42)],"oak_solid")
    for zz in (z+.08,z+.35):m.beam((x-.2,y,zz),(x+.2,y,zz),.025,"cap_dark")


def crate(m,x,y,z=0,s=.35):m.box(x,y,z,x+s,y+s,z+s,"oak_solid")


def house(m,w,d,h,wall="brick",rise=1.65,roof=True,e_front=None,e=.22):
    m.box(0,0,0,w,d,h,wall)
    if roof:
        gable_fill(m,0,w,0,h,rise,wall)
        steep_gable_roof(m,0,0,w,d,h,rise,e=e,e_front=e_front)


def front_windows(m,w,h,rows=2,count=3):
    for row in range(rows):
        z=.65+row*(h-.9)/rows
        for i in range(count):
            x=(i+.5)*w/count-.2
            if row==0 and abs(x-w/2)<.5:continue
            leaded_window(m,x,0,z,.4,.67)


def side_windows(m,w,d,h,rows=2):
    for row in range(rows):
        z=.65+row*(h-.9)/rows
        for fraction in (.2,.5,.8):
            leaded_window(m,w,fraction*d-.2,z,.4,.67,"side")


def side_shed(m, x0, x1, y0, y1, z_outer, z_inner, wall="brick"):
    """A compact right wing: its roof ends at the shared wall, e_inner = 0."""
    m.box(x0, y0, 0, x1, y1, z_outer, wall)
    m.quad([(x0,y0,z_inner),(x1,y0,z_outer),
            (x1,y1,z_outer),(x0,y1,z_inner)], "slate", True)


def porch_roof(m, x0, x1, y0, y1, eave, rise):
    """Perpendicular gable, with its rear edge exactly on the front wall."""
    mid=(y0+y1)/2
    for ya,yb in ((y0,mid),(y1,mid)):
        m.quad([(x0,ya,eave),(x1,ya,eave),
                (x1,yb,eave+rise),(x0,yb,eave+rise)],"slate",True)


def make_building(slot):
    m=Mesh()
    if slot==0:  # Three staggered guildhall crowns.
        w,d,h=8.4,5.2,3.8
        for x0,x1,y0,hh in ((0,2.8,-.35,h+.55),(2.8,5.6,0,h),(5.6,w,0,h-.35)):
            m.box(x0,y0,0,x1,d,hh,"brick")
            steep_gable_roof(m,x0,y0,x1,d,hh,1.45,e=0,e_front=0)
            crow_stepped_gable(m,x0,x1,y0,hh,1.58,5)
            for z in (.8,2.3):
                leaded_window(m,x0+.75,y0,z,.48,.7)
        octagonal_spire(m,.45,d-.48,h+.55,.3,2.25,1.8)
        side_windows(m,w,d,h-.35)
        oak_door(m,3.2,0,0,1.0,1.55)
    elif slot==1:  # Left-front bell tower and low sacristy.
        w,d,h=5.4,4.8,3.6
        house(m,w,d,h,"brick",2.25,e=0)
        tower_top=h+2.2
        m.box(0,-.35,0,1.75,1.45,tower_top,"brick")
        octagonal_spire(m,.875,.55,tower_top,.62,0,2.1)
        oak_door(m,.42,-.35,0,.9,1.55)
        for z in (2.0,4.3):leaded_window(m,.52,-.35,z,.62,.85)
        side_shed(m,w,w+1.15,1.4,3.8,1.7,2.15)
        leaded_window(m,w+1.15,2.25,.72,.55,.72,"side")
        leaded_window(m,w,.5,1.3,.45,1.1,"side")
        leaded_window(m,w,4.1,1.3,.45,1.1,"side")
    elif slot==2:  # Boat shed with offset workshop lookout.
        w,d,h=7.,4.6,2.7
        for x in (.15,w-.15):
            for y in (0,d-.18):m.box(x-.16,y,0,x+.16,y+.2,h,"oak_solid")
        for y in (0,d-.18):m.beam((0,y,h),(w,y,h),.18)
        steep_gable_roof(m,0,0,w,d,h,1.65,e=0)
        for y in (.65,d-.65):m.beam((.15,y,h-.08),(w-.15,y,h-.08),.12)
        for i in range(7):
            y=.45+i*.52
            m.beam((1.1,y,1.3),(2.2,y,.38),.075)
            m.beam((2.2,y,.38),(4.65,y,.38),.075)
            m.beam((4.65,y,.38),(5.8,y,1.3),.075)
        m.beam((.8,.35,1.4),(6.1,.35,1.4),.12)
        m.box(w,2.65,0,w+1.6,d,2.15,"brick")
        steep_gable_roof(m,w,2.65,w+1.6,d,2.15,.9,e=0)
        m.box(w+.15,3.1,2.15,w+.95,4.15,3.0,"brick")
        steep_gable_roof(m,w+.15,3.1,w+.95,4.15,3.0,.55,e=0)
        leaded_window(m,w+.95,3.4,2.35,.35,.5,"side")
        leaded_window(m,w+1.6,3.25,.7,.4,.7,"side")
        hoist_beam(m,w+1.2,d-.1,2.45)
        for y in (.25,.85,1.45):m.beam((-.5,y,.55),(0,y,.55),.06)
        for y in (.3,1.4):m.box(-.47,y,0,-.39,y+.1,.83,"oak_solid")
        for z in (.1,.24,.38):m.box(-.45,2.1,z,0,2.28,z+.09,"oak_solid")
    elif slot==3:  # Unequal Dutch merchant fronts.
        w,d,h=6.,4.8,4.2
        for x0,x1,hh in ((0,2.7,h+.5),(2.7,w,h-.25)):
            m.box(x0,0,0,x1,d,hh,"brick")
            steep_gable_roof(m,x0,0,x1,d,hh,1.7,e=0,e_front=0)
            crow_stepped_gable(m,x0,x1,0,hh,1.82,5)
        for x,z in ((.55,.8),(.55,2.55),(3.15,2.4),(4.85,2.4)):
            leaded_window(m,x,0,z,.45,.73)
        side_windows(m,w,d,h-.25)
        oak_door(m,4.0,0,0,.94,1.65)
        m.beam((3.98,-.08,1.62),(4.94,-.08,1.62),.1,"stone_trim")
    elif slot==4:  # Jettied inn with left stair bay.
        w,d,h=6.4,4.8,3.9
        m.box(0,0,0,w,d,1.72,"brick")
        m.box(-.25,-.22,1.72,w+.25,d+.12,h,"timber")
        steep_gable_roof(m,-.25,-.22,w+.25,d+.12,h,1.8)
        gable_fill(m,-.25,w+.25,-.22,h,1.8,"timber")
        steep_gable_roof(m,3.55,-.7,5.05,.65,h+.45,.9)
        gable_fill(m,3.55,5.05,-.7,h+.45,.9,"timber")
        m.box(-.1,-.75,0,1.5,0,1.75,"brick")
        m.quad([(-.1,-.75,1.75),(1.5,-.75,1.75),
                (1.5,0,2.2),(-.1,0,2.2)],"slate",True)
        leaded_window(m,.22,-.75,.55,.48,.65)
        brick_chimney(m,w-.4,d-.6,h,1.2)
        oak_door(m,2.7,0,0,.95,1.55)
        front_windows(m,w,h,2,5)
        side_windows(m,w,d,h)
        barrel(m,.4,-.48);crate(m,5.6,-.35)
    elif slot==5:  # Market shop with right storage shed.
        w,d,h=5.8,4.8,2.9
        house(m,w,d,h,"brick",1.48,e=0)
        for i in range(8):
            xa=i*w/8;xb=(i+1)*w/8
            m.quad([(xa,-.76,1.55),(xb,-.76,1.55),
                    (xb,0,2.2),(xa,0,2.2)],
                   "slate" if i%2 else "plaster_plain")
        side_shed(m,w,w+1.1,2.0,4.5,1.65,2.05)
        leaded_window(m,w+1.1,2.9,.62,.45,.65,"side")
        brick_chimney(m,.8,3.95,h+.7,1.05)
        oak_door(m,2.46,0,0,.9,1.52)
        for x,y in ((5.85,-.48),(6.28,-.36),(6.1,-.55)):
            crate(m,x,y)
        barrel(m,4.7,-.4)
        leaded_window(m,w,.65,.75,.45,.7,"side")
    elif slot==6:  # Counting house with left dormer and walled yard.
        w,d,h=5.8,4.8,3.5
        house(m,w,d,h,"brick",1.55)
        crow_stepped_gable(m,.8,2.6,0,h+.52,.82,4)
        oak_door(m,2.47,0,0,.86,1.55)
        m.beam((2.32,-.13,1.63),(3.48,-.13,1.63),.13,"stone_trim")
        front_windows(m,w,h,2,5)
        side_windows(m,w,d,h)
        m.box(w,.6,0,w+1.25,3.8,1.15,"brick")
        m.box(w-.02,.58,1.15,w+1.27,3.82,1.27,"stone_trim")
        barrel(m,w+.43,1.1);crate(m,w+.65,2.4)
        brick_chimney(m,5.05,3.3,h,1.06)
    elif slot==7:  # L-shaped half-timber tavern.
        w,d,h=6.,4.8,3.2
        house(m,w,d,h,"timber",1.95)
        for x in (.5,2.,4.,5.5):m.beam((x,-.06,0),(x,-.06,h),.065)
        for x in (.65,2.65,4.65):m.beam((x,-.07,.65),(x+1.1,-.07,2.6),.055)
        m.box(w-1.8,-.85,0,w,0,2.25,"timber")
        porch_roof(m,w-1.8,w,-.85,0,2.25,.6)
        oak_door(m,w-1.35,-.85,0,.85,1.55)
        leaded_window(m,w,-.6,.9,.32,.7,"side")
        brick_chimney(m,w+.12,2.9,1.25,3.65)
        front_windows(m,w,h,2,4)
        side_windows(m,w,d,h)
        m.beam((3.7,-.08,2.45),(3.7,-.8,2.45),.07)
        m.box(3.42,-.84,1.86,3.98,-.69,2.35,"oak_solid")
        barrel(m,.4,-.43)
    elif slot==8:  # Hanseatic warehouse and right scale house.
        w,d,h=5.4,4.8,4.1
        house(m,w,d,h,"brick",1.85,e_front=0,e=0)
        crow_stepped_gable(m,0,w,0,h,2.0,7)
        hoist_beam(m,1.9,0,h+1.6)
        side_shed(m,w,w+1.25,.4,2.8,1.7,2.15)
        leaded_window(m,w+1.25,1.1,.7,.45,.7,"side")
        for x in (.82,3.42):oak_door(m,x,0,0,1.15,1.88)
        front_windows(m,w,h,2,4)
        leaded_window(m,w,3.55,1.0,.45,.7,"side")
        for x,y in ((.1,-.5),(4.85,-.48),(4.4,-.9)):crate(m,x,y)
        barrel(m,.6,-.7)
    elif slot==9:  # Narrow canal house with lower stepped neighbour.
        w,d,h=4.65,4.6,4.1
        house(m,w,d,h,"brick",1.75,e_front=0,e=0)
        crow_stepped_gable(m,0,w,0,h,1.9,6)
        x0,x1=w,w+1.55
        m.box(x0,.5,0,x1,4.1,2.65,"brick")
        steep_gable_roof(m,x0,.5,x1,4.1,2.65,.9,e=0,e_front=0)
        crow_stepped_gable(m,x0,x1,.5,2.65,1.0,4)
        leaded_window(m,x1,1.55,.8,.4,.68,"side")
        leaded_window(m,w,4.35,.85,.32,.68,"side")
        brick_chimney(m,3.95,3.35,h,.95)
        front_windows(m,w,h,2,3)
        oak_door(m,1.88,0,0,.86,1.53)
    elif slot==10:  # Staggered townhouse fronts.
        w,d,h=5.6,4.6,3.7
        for x0,x1,y0,hh in ((0,2.8,0,h+.45),(2.8,w,.35,h-.3)):
            m.box(x0,y0,0,x1,d,hh,"brick")
            steep_gable_roof(m,x0,y0,x1,d,hh,1.55,e=0,e_front=0)
            crow_stepped_gable(m,x0,x1,y0,hh,1.64,5)
            leaded_window(m,x0+.52,y0,.8,.42,.68)
            leaded_window(m,x0+.52,y0,2.45,.42,.68)
        side_windows(m,w,d,h-.3)
        oak_door(m,3.64,.35,0,.88,1.52)
        m.beam((3.6,.25,1.55),(4.57,.25,1.55),.1,"stone_trim")
    else:  # 11: cottage with timber garden shed and low garden wall.
        w,d,h=5.6,4.6,3.4
        m.box(0,0,0,w,d,1.58,"brick")
        m.box(-.12,-.12,1.58,w+.12,d,h,"timber")
        gable_fill(m,-.12,w+.12,-.12,h,1.62,"timber")
        steep_gable_roof(m,-.12,-.12,w+.12,d,h,1.62,e=0)
        side_shed(m,w+.12,w+1.32,1.6,4.0,1.55,2.0,"timber")
        leaded_window(m,w+1.32,2.45,.6,.42,.65,"side")
        m.box(-.95,-.05,0,0,.10,1.05,"brick")
        m.box(-.97,-.07,1.05,.02,.12,1.17,"stone_trim")
        brick_chimney(m,4.9,3.35,h,.98)
        front_windows(m,w,h,2,4)
        oak_door(m,2.35,0,0,.9,1.5)
        leaded_window(m,w+.12,4.15,.7,.34,.6,"side")
        barrel(m,.42,-.45)
    return m.faces

def render_ne(faces, tex, final):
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
        if f.texture=="slate":
            edge=f.xyz[1]-f.xyz[0]
            u=world[...,0]*.34 if abs(edge[0])>=abs(edge[1]) else world[...,1]*.34
            n=np.cross(f.xyz[1]-f.xyz[0],f.xyz[2]-f.xyz[0])
            eave=f.xyz[np.argmin(f.xyz[:,2])]
            v=-np.abs(world[...,1]-eave[1])*.38 if abs(n[1])>abs(n[0]) else -np.abs(world[...,0]-eave[0])*.38
        elif f.repeat and f.texture in ("brick","brick_shade","timber","timber_shade"):
            edge=f.xyz[1]-f.xyz[0]
            u=(world[...,0] if abs(edge[0])>=abs(edge[1]) else world[...,1])*.28
            v=-world[...,2]*.28
        else:
            uv=a[...,None]*f.uv[0]+b[...,None]*f.uv[1]+c[...,None]*f.uv[2]
            u,v=uv[...,0],uv[...,1]
        if f.repeat or f.texture=="slate":u=np.mod(u,1);v=np.mod(v,1)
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
        edge=finite&((np.sum(normals[sl1]*normals[sl2],axis=-1)<.72)|
                     (np.abs(depth[sl1]-depth[sl2])>.18))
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
    manifest=json.loads(MANIFEST.read_text(encoding="utf-8"))["1"]
    assert manifest["size"]==[4096,1856]
    assert set(manifest["slots"])=={str(i) for i in range(12)}
    tex=textures()
    color=Image.new("RGBA",tuple(manifest["size"]),(0,0,0,0))
    normal=Image.new("RGBA",tuple(manifest["size"]),(0,0,0,0))
    preview=Image.new("RGB",(1280,580),(239,227,202))
    cell_w,cell_h=1280//4,580//3
    for slot in range(12):
        x0,y0,x1,y1=manifest["slots"][str(slot)]
        patch,nrm=render_ne(make_building(slot),tex,(x1-x0,y1-y0))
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
