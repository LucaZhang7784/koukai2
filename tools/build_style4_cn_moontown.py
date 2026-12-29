"""Independent Ming Dynasty Moon Town atlas builder.

Run explicitly with Python 3, NumPy, Pillow and OpenCV. Importing is inert.
Geometry and texture coordinates are original to style 4.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFilter

from uv_render_bld08 import INK, VIEW, _paper_grain, camera, project, verify_eaves

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "tools/tex_style4_cn_moontown_2x2.png"
MANIFEST = ROOT / "tools/bld_styles_1_6_slots.json"
COLOR = ROOT / "web/assets/art/buildings/bld_style_4.png"
NORMAL = ROOT / "web/assets/art/buildings/bld_style_4_nrm.png"
PREVIEW = ROOT / "tools/out_bld_style_4_preview.png"
SHADOW = np.array((.87, .85, .82), np.float32)


def textures():
    with Image.open(SOURCE) as image:
        if image.size != (1024, 1024):
            raise ValueError(f"Expected 1024×1024 texture, got {image.size}")
        a = np.asarray(image.convert("RGB"), dtype=np.uint8)
    jade_tile = a[10:496, 10:506].copy()
    wall_full = a[10:506, 516:1012].copy()
    bay_full = a[516:1012, 10:506].copy()
    door_full = a[516:1012, 516:1012].copy()
    result = dict(
        jade_tile=jade_tile[10:425, 10:486].copy(),
        wall_full=wall_full,
        plaster=wall_full[16:400, 16:480].copy(),
        bay_full=bay_full,
        lattice_win=bay_full[185:395, 130:355].copy(),
        door_full=door_full,
        door_crop=door_full[105:495, 105:408].copy(),
    )
    for name in ("plaster", "bay_full"):
        key = "bay_shade" if name == "bay_full" else "plaster_shade"
        result[key] = np.clip(result[name].astype(np.float32) * SHADOW, 0, 255).astype(np.uint8)
    for name, color in (
        ("vermilion", (164, 72, 58)), ("jade_light", (206, 162, 78)),
        ("jade_dark", (168, 126, 56)), ("wood_dark", (108, 72, 52)),
        ("brass", (186, 146, 72)), ("stone_base", (212, 202, 182)),
        ("ink", (59, 46, 37)),
    ):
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
        t = np.asarray(uv if uv is not None else
                       [(0, 1), (1, 1), (1, 0), (0, 0)][:len(p)], np.float64)
        for i in range(1, len(p) - 1):
            self.faces.append(Face(p[[0, i, i + 1]], t[[0, i, i + 1]], texture, repeat))

    def quad(self, points, texture, repeat=False):
        self.polygon(points, texture, repeat)

    def box(self, x0, y0, z0, x1, y1, z1, texture, top=None):
        side = {"plaster": "plaster_shade", "bay_full": "bay_shade"}.get(texture, texture)
        self.quad([(x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)], texture)
        self.quad([(x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)], side)
        self.quad([(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)], top or texture)

    def beam(self, a, b, thick, texture="vermilion"):
        a, b = np.asarray(a, float), np.asarray(b, float)
        delta = b-a
        side = np.cross(delta, (0., 0., 1.))
        if np.linalg.norm(side) < 1e-8:
            side = np.array((1., 0., 0.))
        side = side / np.linalg.norm(side) * thick/2
        up = np.array((0., 0., thick/2))
        self.quad([a-side-up,b-side-up,b-side+up,a-side+up], texture)
        self.quad([a+side-up,b+side-up,b+side+up,a+side+up], texture)
        self.quad([a-side+up,b-side+up,b+side+up,a+side+up], texture)


def chinese_hip_roof(m, x0, y0, x1, y1, z, rise, e=.26):
    """Four attached slopes with a shortened ridge and lifted corner tips."""
    a=(x0-e,y0-e,z); b=(x1+e,y0-e,z)
    c=(x1+e,y1+e,z); d=(x0-e,y1+e,z)
    cy=(y0+y1)/2
    r0=(x0+(x1-x0)*.24,cy,z+rise)
    r1=(x1-(x1-x0)*.24,cy,z+rise)
    m.quad([a,b,r1,r0],"jade_tile",True)
    m.polygon([b,c,r1],"jade_tile",True)
    m.quad([d,c,r1,r0],"jade_tile",True)
    m.polygon([a,d,r0],"jade_tile",True)
    m.beam(r0,r1,.065,"jade_dark")
    for start, end in ((a,r0),(b,r1),(c,r1),(d,r0)):
        m.beam(start,end,.04,"jade_dark")
    for corner in (a,b,c,d):
        lift=(corner[0],corner[1],z+.09)
        m.beam(corner,lift,.06,"jade_light")
        m.beam(lift,(corner[0],corner[1],z+.13),.025,"brass")
    for start,end in ((a,b),(b,c),(d,c),(a,d)):
        m.beam(start,end,.07,"jade_dark")


def double_eave_pavilion(m, x0, y0, x1, y1, z, rise, e=.28):
    chinese_hip_roof(m,x0,y0,x1,y1,z,rise*.55,e)
    inset=.55
    upper_z=z+rise*.55
    m.box(x0+inset,y0+inset,upper_z-.05,x1-inset,y1-inset,upper_z+.48,"plaster")
    chinese_hip_roof(m,x0+inset,y0+inset,x1-inset,y1-inset,upper_z+.48,rise*.45,e*.9)


def vermilion_colonnade(m, x0, x1, y, z0, z1, n_cols):
    for i in range(n_cols):
        x=x0+(x1-x0)*i/(n_cols-1)
        m.box(x-.075,y-.075,z0,x+.075,y+.075,z1,"vermilion")
        m.box(x-.13,y-.13,z0,x+.13,y+.13,z0+.11,"stone_base")
        m.box(x-.12,y-.11,z1-.13,x+.12,y+.11,z1,"brass")
    m.beam((x0,y,z1),(x1,y,z1),.14,"vermilion")
    m.beam((x0,y,z1-.17),(x1,y,z1-.17),.06,"wood_dark")


def lattice_window(m, x, y, z, w, h, wall="front"):
    if wall=="front":
        m.quad([(x,y-.045,z),(x+w,y-.045,z),(x+w,y-.045,z+h),(x,y-.045,z+h)],"lattice_win")
        for xx in (x,x+w):
            m.beam((xx,y-.06,z),(xx,y-.06,z+h),.06,"vermilion")
        m.beam((x,y-.06,z+h),(x+w,y-.06,z+h),.06,"wood_dark")
    else:
        m.quad([(x+.045,y,z),(x+.045,y+w,z),(x+.045,y+w,z+h),(x+.045,y,z+h)],"lattice_win")
        for yy in (y,y+w):
            m.beam((x+.06,yy,z),(x+.06,yy,z+h),.06,"vermilion")
        m.beam((x+.06,y,z+h),(x+.06,y+w,z+h),.06,"wood_dark")


def vermilion_door(m, x, y, z, w, h):
    m.quad([(x,y-.055,z),(x+w,y-.055,z),(x+w,y-.055,z+h),(x,y-.055,z+h)],"door_crop")
    for xx in (x-.05,x+w+.05):
        m.beam((xx,y-.07,z),(xx,y-.07,z+h),.09,"vermilion")
    m.beam((x-.05,y-.07,z+h),(x+w+.05,y-.07,z+h),.09,"vermilion")


def stone_platform(m, x0, y0, x1, y1, h):
    m.box(x0-.2,y0-.2,0,x1+.2,y1+.2,h,"stone_base")
    m.beam((x0-.2,y0-.21,h),(x1+.2,y0-.21,h),.06,"ink")


def windows(m,w,d,z=.65,h=.72,front=True,right=True):
    if front:
        for x in (.55,w-.55-.52):
            lattice_window(m,x,0,z,.52,h)
    if right:
        for fraction in (.24,.66):
            lattice_window(m,w,fraction*d,z,.55,h,"right")


def corner_columns(m,w,d,z0,z1):
    for x in (.08,w-.08):
        for y in (.08,d-.08):
            m.box(x-.08,y-.08,z0,x+.08,y+.08,z1,"vermilion")


def steps(m,w,z=.2):
    for i in range(3):
        m.box(w/2-.75-i*.13,-.22-i*.23,0,w/2+.75+i*.13,-.01-i*.23,z-i*.045,"stone_base")


def crate(m,x,y,z=0,s=.38):
    m.box(x,y,z,x+s,y+s,z+s,"wood_dark")
    m.beam((x,y-.01,z),(x+s,y-.01,z+s),.028,"brass")


def barrel(m,x,y,z=0):
    for i in range(10):
        a=2*math.pi*i/10;b=2*math.pi*(i+1)/10
        p=lambda t,zz:(x+.19*math.cos(t),y+.19*math.sin(t),zz)
        m.quad([p(a,z),p(b,z),p(b,z+.45),p(a,z+.45)],"wood_dark")
    for zz in (z+.1,z+.36):
        m.beam((x-.19,y,zz),(x+.19,y,zz),.025,"brass")


def cloth_awning(m,w,d,z=2.15):
    for i in range(10):
        xa=i*w/10;xb=(i+1)*w/10
        m.quad([(xa,-.72,z-.5),(xb,-.72,z-.5),(xb,0,z),(xa,0,z)],
               "vermilion" if i%2 else "plaster")
    for i in range(7):
        ya=i*d/7;yb=(i+1)*d/7
        m.quad([(w,ya,z),(w,yb,z),(w+.62,yb,z-.5),(w+.62,ya,z-.5)],
               "vermilion" if i%2 else "plaster")



def shed_roof(m, x0, y0, x1, y1, z, rise=.45):
    """A shallow single-plane jade roof for a compact attached wing."""
    e=.12
    m.quad([(x0-e,y0-e,z+rise),(x1+e,y0-e,z),
            (x1+e,y1+e,z),(x0-e,y1+e,z+rise)],"jade_tile",True)
    for a,b in (((x0-e,y0-e,z+rise),(x0-e,y1+e,z+rise)),
                ((x1+e,y0-e,z),(x1+e,y1+e,z))):
        m.beam(a,b,.055,"jade_dark")


def side_wing(m, x0, y0, x1, y1, height, roof="shed"):
    m.box(x0,y0,0,x1,y1,height,"plaster")
    m.box(x0,y0,0,x1,y0+.08,height,"vermilion")
    if roof=="hip":
        chinese_hip_roof(m,x0,y0,x1,y1,height,.38,.12)
    else:
        shed_roof(m,x0,y0,x1,y1,height,.38)
    lattice_window(m,x1,y0+.45,.55,min(.55,y1-y0-.6),.72,"right")


def round_tower(m, x, y, radius, height, vermilion_base=False):
    """Sixteen solid wall facets and independent conical color wedges."""
    count=16
    def point(angle,z,r=radius):
        return (x+r*math.cos(angle),y+r*math.sin(angle),z)
    for i in range(count):
        a=2*math.pi*i/count;b=2*math.pi*(i+1)/count
        wall="vermilion" if vermilion_base and i%4==0 else "plaster"
        m.quad([point(a,0),point(b,0),point(b,height),point(a,height)],wall)
        m.polygon([point(a,height),point(b,height),(x,y,height+.95)],
                  "jade_light" if i%2==0 else "jade_dark")
    m.box(x-.065,y-.065,height+.95,x+.065,y+.065,height+1.18,"brass")
    m.box(x-.13,y-.13,height+1.12,x+.13,y+.13,height+1.24,"brass")


def courtyard_wall(m,x0,y0,x1,y1,height=1.15):
    m.box(x0,y0,0,x1,y1,height,"plaster")
    m.box(x0-.04,y0-.04,height,x1+.04,y1+.04,height+.11,"jade_dark")
    m.box(x0-.02,y0-.02,height+.11,x1+.02,y1+.02,height+.15,"jade_light")

def make_building(slot):
    m=Mesh()
    if slot==0:  # Grand palace / yamen.
        w,d,h=8.4,5.2,3.8
        stone_platform(m,0,0,w,d,.34)
        m.box(0,0,.34,w,d,3.06,"plaster")
        corner_columns(m,w,d,.34,3.13)
        vermilion_colonnade(m,.22,w-.22,-.37,.34,3.08,8)
        double_eave_pavilion(m,0,0,w,d,3.06,1.5,.38)
        vermilion_door(m,w/2-.73,0,.34,1.46,2.02)
        windows(m,w,d,1.04,1.05)
        steps(m,w,.34)
        m.beam((0,-.03,2.86),(w,-.03,2.86),.11,"wood_dark")
        side_wing(m,w,.8,w+1.4,3.8,2.35,"hip")
        courtyard_wall(m,-.95,-.05,0,.10)
    elif slot==1:  # Open shipyard, rib cage visible under roof.
        w,d,h=6.8,4.6,2.7
        stone_platform(m,0,0,w,d,.16)
        for x in (.16,w-.16):
            for y in (.08,d-.08):
                m.box(x-.1,y-.1,.16,x+.1,y+.1,h,"vermilion")
        for y in (.08,d-.08):
            m.beam((.1,y,h),(w-.1,y,h),.16,"wood_dark")
        chinese_hip_roof(m,0,0,w,d,h,1.18,.32)
        for i in range(8):
            y=.42+i*.48
            m.beam((.9,y,1.45),(2.1,y,.37),.075,"wood_dark")
            m.beam((2.1,y,.37),(4.7,y,.37),.075,"wood_dark")
            m.beam((4.7,y,.37),(5.9,y,1.45),.075,"wood_dark")
        m.beam((.85,.4,1.48),(5.95,.4,1.48),.1,"wood_dark")
        m.box(w-.13,d-.9,.16,w+.22,d-.48,1.35,"plaster_shade")
        lattice_window(m,w+.22,d-.85,.48,.29,.45,"right")
        # A repeated clerestory monitor gives the dockyard its factory profile.
        m.box(1.0,1.72,h+.58,w-1.0,2.88,h+1.28,"plaster")
        chinese_hip_roof(m,1.0,1.72,w-1.0,2.88,h+1.28,.42,.12)
        for x in (1.5,2.65,3.8,4.95):
            lattice_window(m,x,1.72,h+.77,.48,.34)
        side_wing(m,w,1.6,w+1.25,4.0,2.15)
    elif slot==2:  # Courtyard guildhall.
        w,d,h=6.,4.8,3.4
        stone_platform(m,0,0,w,d,.24)
        m.box(0,0,.24,w,d,h,"plaster")
        corner_columns(m,w,d,.24,h)
        chinese_hip_roof(m,0,0,w,d,h,1.2,.3)
        vermilion_door(m,w/2-.55,0,.24,1.1,1.8)
        windows(m,w,d,.85,1.0)
        steps(m,w,.24)
        round_tower(m,w+.3,3.3,.95,3.9)
    elif slot==3:  # Two-story chamber and projecting lower eave skirt.
        w,d,h=5.8,4.8,4.2
        stone_platform(m,0,0,w,d,.18)
        m.box(0,0,.18,w,d,2.36,"plaster")
        m.box(-.24,.12,2.36,w-.24,d-.12,h,"plaster")
        m.box(-.22,-.25,2.03,w+.22,d+.2,2.14,"jade_dark")
        m.beam((-.22,-.25,2.16),(w+.22,-.25,2.16),.08,"jade_light")
        for x in np.linspace(.18,w-.18,10):
            m.box(x-.035,-.32,2.18,x+.035,-.25,2.75,"vermilion")
        m.beam((.15,-.3,2.75),(w-.15,-.3,2.75),.075,"vermilion")
        chinese_hip_roof(m,-.24,.12,w-.24,d-.12,h,1.38,.33)
        vermilion_door(m,w/2-.48,0,.18,.96,1.62)
        windows(m,w,d,.52,.75)
        for x in (.42,w-1.0):
            lattice_window(m,x,.12,2.73,.52,.85)
        for y in (1.25,3.0):
            lattice_window(m,w-.24,y,2.73,.55,.85,"right")
        side_wing(m,w,.4,w+1.3,3.0,2.35)
    elif slot==4:  # Tea shop with front and side cloth.
        w,d,h=6.,4.8,2.9
        m.box(0,0,0,w,d,h,"plaster")
        corner_columns(m,w,d,0,h)
        chinese_hip_roof(m,0,0,w,d,h,1.08,.3)
        cloth_awning(m,w,d,2.28)
        vermilion_door(m,w/2-.45,0,0,.9,1.63)
        windows(m,w,d,.72,.78)
        crate(m,.32,-.65);crate(m,.76,-.56);barrel(m,5.45,-.42)
        courtyard_wall(m,w,3.15,w+1.3,3.25,.9)
        courtyard_wall(m,w+1.2,3.15,w+1.3,d+.3,.9)
        crate(m,w+.24,3.52);crate(m,w+.7,3.82)
        m.quad([(w-.35,2.7,2.2),(w+.82,2.7,1.85),
                (w+.82,3.45,1.85),(w-.35,3.45,2.2)],"vermilion")
    elif slot==5:  # Double-eave temple.
        w,d,h=6.,4.8,3.8
        stone_platform(m,0,0,w,d,.3)
        m.box(0,0,.3,w,d,3.05,"plaster")
        vermilion_colonnade(m,.18,w-.18,-.26,.3,3.08,6)
        double_eave_pavilion(m,0,0,w,d,3.05,1.55,.34)
        vermilion_door(m,w/2-.55,0,.3,1.1,1.82)
        windows(m,w,d,.95,.9)
        steps(m,w,.3)
        round_tower(m,-1.22,2.65,1.35,3.25,True)
        for x in (1.05,4.6):
            m.box(x,-.58,0,x+.34,-.25,.48,"brass")
    elif slot==6:  # Two-story wine tavern and wrap-around balcony.
        w,d,h=6.,4.8,4.1
        m.box(0,0,0,w,d,h,"plaster")
        m.box(-.35,-.4,2.02,w+.37,d+.32,2.15,"wood_dark")
        for x in np.linspace(0,w,9):
            m.box(x-.035,-.43,2.15,x+.035,-.37,2.8,"vermilion")
        for y in np.linspace(0,d,7):
            m.box(w+.32,y-.035,2.15,w+.38,y+.035,2.8,"vermilion")
        m.beam((0,-.4,2.8),(w,-.4,2.8),.08,"vermilion")
        m.beam((w+.35,0,2.8),(w+.35,d,2.8),.08,"vermilion")
        chinese_hip_roof(m,0,0,w,d,h,1.42,.32)
        vermilion_door(m,1.05,0,0,.94,1.64)
        side_wing(m,w,1.8,w+1.2,4.2,2.2)
        windows(m,w,d,.67,.72)
        windows(m,w,d,2.93,.76)
        for x in (.7,w-.7):
            m.box(x-.17,-.48,2.75,x+.17,-.24,3.2,"brass")
            m.box(x-.17,-.5,2.94,x+.17,-.46,3.1,"vermilion")
            barrel(m,x,-.65)
    elif slot==7:  # Two-tier gate pavilion with open central portal.
        w,d,h=5.8,4.6,3.9
        stone_platform(m,0,0,w,d,.2)
        for x0,x1 in ((0,1.65),(w-1.65,w)):
            m.box(x0,0,.2,x1,d,2.12,"plaster")
        m.box(0,0,2.12,w,d,3.36,"plaster")
        m.box(1.65,0,1.98,w-1.65,d,2.13,"vermilion")
        for x in (1.58,w-1.58):
            m.box(x-.09,-.06,.2,x+.09,.1,2.18,"vermilion")
        m.box(-.18,-.18,2.05,w+.18,d+.18,2.16,"jade_dark")
        chinese_hip_roof(m,0,0,w,d,3.36,1.18,.29)
        lattice_window(m,.7,0,2.43,.7,.66)
        lattice_window(m,w-1.4,0,2.43,.7,.66)
        windows(m,w,d,.84,.66,front=False)
        windows(m,w,d,2.48,.61,front=False)
        round_tower(m,w+.28,3.55,.85,4.3)
        side_wing(m,w,.35,w+1.15,2.15,2.0)
    elif slot==8:  # Courtyard house A, arched lattice surround.
        w,d,h=5.6,4.6,3.1
        m.box(0,0,0,w,d,h,"plaster")
        m.box(0,-.03,0,w,.03,.18,"vermilion")
        m.box(w-.03,0,0,w+.03,d,.18,"vermilion")
        chinese_hip_roof(m,0,0,w,d,h,1.15,.27)
        vermilion_door(m,w/2-.42,0,0,.84,1.55)
        windows(m,w,d,.78,.9)
        for x in (.55,w-1.07):
            m.beam((x,0,.78),(x+.26,0,1.79),.035,"vermilion")
            m.beam((x+.26,0,1.79),(x+.52,0,.78),.035,"vermilion")
        side_wing(m,w,.8,w+1.25,3.6,2.15)
        courtyard_wall(m,-.9,-.05,0,.1)
    elif slot==9:  # Courtyard house B, timber veranda and gable roof.
        w,d,h=5.6,4.6,3.3
        m.box(0,0,0,w,d,h,"plaster")
        for x in (.25,1.95,3.65,w-.25):
            m.box(x-.075,-.72,0,x+.075,-.58,2.62,"vermilion")
        m.beam((.2,-.65,2.62),(w-.2,-.65,2.62),.14,"wood_dark")
        m.box(0,-.75,0,w,0,.13,"stone_base")
        mid=w/2
        for xa,xb in ((-.3,mid),(w+.3,mid)):
            m.quad([(xa,-.82,h),(xa,d+.3,h),(xb,d+.3,h+1.35),
                    (xb,-.82,h+1.35)],"jade_tile",True)
        m.beam((mid,-.82,h+1.35),(mid,d+.3,h+1.35),.065,"jade_dark")
        for x in (-.3,w+.3):
            m.beam((x,-.82,h),(x,-.82,h+.1),.05,"jade_light")
        vermilion_door(m,w/2-.42,0,0,.84,1.6)
        windows(m,w,d,.8,.88)
        round_tower(m,w+.35,3.2,.95,3.5)
    elif slot==10:  # Corner merchant house, cloth and goods.
        w,d,h=5.6,4.6,3.1
        m.box(0,0,0,w,d,h,"plaster")
        corner_columns(m,w,d,0,h)
        chinese_hip_roof(m,0,0,w,d,h,1.16,.28)
        cloth_awning(m,w-.55,d,2.27)
        side_wing(m,w,1.6,w+1.2,4.0,2.05)
        vermilion_door(m,w/2-.42,0,0,.84,1.55)
        windows(m,w,d,.7,.85)
        for x,y in ((.25,-.59),(.66,-.6),(4.8,-.5)):
            crate(m,x,y)
        barrel(m,5.4,-.56)
    else:
        raise ValueError(f"Unknown slot {slot}")
    return m.faces


def render_cn(faces, tex, final):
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
        with np.errstate(invalid="ignore"):
            valid &= zz>old+1e-6
        if not valid.any():continue
        world=a[...,None]*f.xyz[0]+b[...,None]*f.xyz[1]+c[...,None]*f.xyz[2]
        source=tex[f.texture]
        if f.texture=="jade_tile":
            edge=f.xyz[1]-f.xyz[0]
            u=world[...,0]*.32 if abs(edge[0])>=abs(edge[1]) else world[...,1]*.32
            n=np.cross(f.xyz[1]-f.xyz[0],f.xyz[2]-f.xyz[0])
            eave=f.xyz[np.argmin(f.xyz[:,2])]
            v=-np.abs(world[...,1]-eave[1])*.36 if abs(n[1])>abs(n[0]) else -np.abs(world[...,0]-eave[0])*.36
        elif f.repeat and f.texture in ("plaster","plaster_shade","bay_full","bay_shade"):
            edge=f.xyz[1]-f.xyz[0]
            u=(world[...,0] if abs(edge[0])>=abs(edge[1]) else world[...,1])*.28
            v=-world[...,2]*.28
        else:
            uv=a[...,None]*f.uv[0]+b[...,None]*f.uv[1]+c[...,None]*f.uv[2]
            u,v=uv[...,0],uv[...,1]
        if f.repeat or f.texture=="jade_tile":u=np.mod(u,1);v=np.mod(v,1)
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
            depth_diff=np.abs(depth[sl1]-depth[sl2])
        edge=finite&((np.sum(normals[sl1]*normals[sl2],axis=-1)<.72)|
                     (depth_diff>.18))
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
    manifest=json.loads(MANIFEST.read_text(encoding="utf-8"))["4"]
    assert manifest["size"]==[4096,1760]
    assert set(manifest["slots"])=={str(i) for i in range(11)}
    tex=textures()
    color=Image.new("RGBA",tuple(manifest["size"]),(0,0,0,0))
    normal=Image.new("RGBA",tuple(manifest["size"]),(0,0,0,0))
    preview=Image.new("RGB",(1280,580),(239,227,202))
    cell_w,cell_h=1280//4,580//3
    for slot in range(11):
        x0,y0,x1,y1=manifest["slots"][str(slot)]
        patch,nrm=render_cn(make_building(slot),tex,(x1-x0,y1-y0))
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
