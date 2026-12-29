"""Independent tropical Moon Town 3D UV atlas builder; importing is inert."""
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
SOURCE = ROOT / "tools/tex_style3_trop_moontown_2x2.png"
MANIFEST = ROOT / "tools/bld_styles_1_6_slots.json"
COLOR = ROOT / "web/assets/art/buildings/bld_style_3.png"
NORMAL = ROOT / "web/assets/art/buildings/bld_style_3_nrm.png"
PREVIEW = ROOT / "tools/out_bld_style_3_preview.png"
SHADOW = np.array((.87, .84, .80), np.float32)


def textures():
    with Image.open(SOURCE) as image:
        if image.size != (1024, 1024):
            raise ValueError(f"Expected 1024×1024 texture, got {image.size}")
        a = np.asarray(image.convert("RGB"), dtype=np.uint8)
    wood_full = a[516:1022, 2:508].copy()
    door_full = a[516:1022, 516:1022].copy()
    result = dict(thatch=a[215:506, 2:508].copy(),
                  adobe=a[2:508, 516:1022].copy(),
                  wood_full=wood_full, door_full=door_full,
                  wood_plank=wood_full[16:112, 16:494].copy(),
                  shutter_win=wood_full[126:396, 26:212].copy(),
                  door_crop=door_full[72:498, 72:442].copy(),
                  timber_solid=wood_full[16:64, 20:140].copy())
    for name in ("adobe", "wood_plank"):
        result[name + "_shade"] = np.clip(result[name].astype(np.float32) * SHADOW, 0, 255).astype(np.uint8)
    for name, color in (("straw_light", (198, 160, 92)), ("straw_dark", (158, 122, 68)),
                        ("awning_a", (168, 78, 58)), ("awning_b", (232, 214, 178)),
                        ("brass", (182, 142, 74)), ("ink", (59, 46, 37))):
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
        t = np.asarray(uv if uv is not None else [(0, 1), (1, 1), (1, 0), (0, 0)][:len(p)], np.float64)
        for i in range(1, len(p)-1):
            self.faces.append(Face(p[[0, i, i+1]], t[[0, i, i+1]], texture, repeat))

    def quad(self, points, texture, repeat=False):
        self.polygon(points, texture, repeat)

    def box(self, x0, y0, z0, x1, y1, z1, texture, top=None):
        side = texture + "_shade" if texture in ("adobe", "wood_plank") else texture
        repeat = texture in ("adobe", "wood_plank")
        self.quad([(x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)], texture, repeat)
        self.quad([(x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)], side, repeat)
        self.quad([(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)], top or texture)

    def beam(self, a, b, thick=.09, texture="timber_solid"):
        a, b = np.asarray(a, float), np.asarray(b, float)
        delta = b-a
        side = np.cross(delta, (0., 0., 1.))
        if np.linalg.norm(side) < 1e-8: side = np.array((1., 0., 0.))
        side = side / np.linalg.norm(side) * thick/2
        up = np.array((0., 0., thick/2))
        self.quad([a-side-up,b-side-up,b-side+up,a-side+up], texture)
        self.quad([a+side-up,b+side-up,b+side+up,a+side+up], texture)
        self.quad([a-side+up,b-side+up,b+side+up,a+side+up], texture)


def gable(m, x0, x1, y, z, rise, wall):
    m.polygon([(x0,y,z),(x1,y,z),((x0+x1)/2,y,z+rise)], wall,
              wall in ("adobe", "wood_plank"), [(0,1),(1,1),(.5,0)])


def gable_roof(m, x0, y0, x1, y1, z, rise, e=.32):
    mid = (x0+x1)/2
    for xa, xb in ((x0-e,mid),(x1+e,mid)):
        m.quad([(xa,y0-e,z),(xa,y1+e,z),(xb,y1+e,z+rise),(xb,y0-e,z+rise)], "thatch", True)
    m.beam((mid,y0-e,z+rise),(mid,y1+e,z+rise),.045,"straw_light")


def hip_roof(m, x0, y0, x1, y1, z, rise, e=.32):
    cx=(x0+x1)/2; inset=min(x1-x0,y1-y0)*.22
    ya=y0+inset; yb=y1-inset
    left=(cx,ya,z+rise); right=(cx,yb,z+rise)
    for edge, a, b in (([(x0-e,y0-e,z),(x0-e,y1+e,z)],left,right),
                       ([(x1+e,y1+e,z),(x1+e,y0-e,z)],right,left)):
        m.quad([edge[0],edge[1],b,a],"thatch",True)
    m.polygon([(x0-e,y0-e,z),(x1+e,y0-e,z),left],"thatch",True)
    m.polygon([(x1+e,y1+e,z),(x0-e,y1+e,z),right],"thatch",True)
    m.beam(left,right,.045,"straw_light")


def wall_house(m,w,d,h,wall="adobe",roof="hip",rise=1.35,z0=0):
    m.box(0,0,z0,w,d,h,wall)
    if roof=="hip": hip_roof(m,0,0,w,d,h,rise)
    elif roof=="gable":
        gable(m,0,w,0,h,rise,wall)
        gable_roof(m,0,0,w,d,h,rise)


def window(m,x,y,z,w=.5,h=.67,side=False):
    if side:
        m.quad([(x+.04,y,z),(x+.04,y+w,z),(x+.04,y+w,z+h),(x+.04,y,z+h)],"shutter_win")
        m.beam((x+.06,y,z+h),(x+.06,y+w,z+h),.05,"straw_dark")
    else:
        m.quad([(x,y-.04,z),(x+w,y-.04,z),(x+w,y-.04,z+h),(x,y-.04,z+h)],"shutter_win")
        m.beam((x,y-.06,z+h),(x+w,y-.06,z+h),.05,"straw_dark")


def windows(m,w,d,h,rows=1,front=2,side=2,z0=0):
    for row in range(rows):
        z=z0+.65+row*(h-z0-.85)/rows
        for i in range(front):
            x=(i+.5)*w/front-.25
            if abs(x-w/2)<.53: continue
            window(m,x,0,z)
        for i in range(side): window(m,w,(i+.5)*d/side-.25,z,side=True)


def door(m,w,z=0,x=None):
    x=w/2-.49 if x is None else x
    m.quad([(x,-.045,z),(x+.98,-.045,z),(x+.98,-.045,z+1.68),(x,-.045,z+1.68)],"door_crop")


def barrel(m,x,y,z=0):
    for i in range(10):
        a=2*math.pi*i/10;b=2*math.pi*(i+1)/10
        q=lambda t,zz:(x+.18*math.cos(t),y+.18*math.sin(t),zz)
        m.quad([q(a,z),q(b,z),q(b,z+.42),q(a,z+.42)],"timber_solid")
    for zz in (z+.08,z+.35): m.beam((x-.2,y,zz),(x+.2,y,zz),.025,"ink")


def crate(m,x,y,z=0,s=.38): m.box(x,y,z,x+s,y+s,z+s,"timber_solid")


def porch(m,w,z,depth=.85,balcony=False):
    m.box(-.17,-depth,z-.11,w+.17,.08,z,"wood_plank")
    for x in (.18,w-.18):
        m.box(x-.09,-depth,z-1.7 if z>1.7 else 0,x+.09,-depth+.18,z+1.35,"timber_solid")
    if balcony:
        for x in np.linspace(.22,w-.22,9): m.beam((x,-depth,z),(x,-depth,z+.72),.045)
        m.beam((.22,-depth,z+.72),(w-.22,-depth,z+.72),.06)


def awnings(m,w,d,z=2.2):
    for i in range(10):
        a=i*w/10;b=(i+1)*w/10
        m.quad([(a,-.95,z-.62),(b,-.95,z-.62),(b,0,z),(a,0,z)],"awning_a" if i%2 else "awning_b")
    for i in range(7):
        a=i*d/7;b=(i+1)*d/7
        m.quad([(w,a,z),(w,b,z),(w+.75,b,z-.62),(w+.75,a,z-.62)],"awning_a" if i%2 else "awning_b")


def steps(m,w,top,depth=1.35):
    for i in range(5):
        front=-depth+(depth/5)*i
        m.box(w/2-.53,front,0,w/2+.53,front+depth/5,top*(i+1)/5,"wood_plank")


def stilts(m,w,d,top):
    for x in (.28,w-.28):
        for y in (.26,d-.26): m.box(x-.12,y-.12,0,x+.12,y+.12,top,"timber_solid")
    m.box(-.2,-.2,top-.12,w+.2,d+.2,top,"wood_plank")


def side_wing(m, w, x_width, y0, y1, height, wall="adobe"):
    """Compact annex; its inner roof edge meets the main wall without an overhang."""
    x1 = w + x_width
    m.box(w, y0, 0, x1, y1, height, wall)
    e_inner = 0
    e_outer = .22
    m.quad([(w-e_inner, y0-.18, height+.22),
            (w-e_inner, y1+.18, height+.22),
            (x1+e_outer, y1+.18, height-.12),
            (x1+e_outer, y0-.18, height-.12)], "thatch", True)
    window(m, x1, (y0+y1)/2-.25, .83, side=True)


def offset_steps(m, x, top, depth):
    for i in range(5):
        front=-depth+(depth/5)*i
        m.box(x-.53,front,0,x+.53,front+depth/5,top*(i+1)/5,"wood_plank")


def make_building(slot):
    m=Mesh()
    if slot==0:  # Mission with a raised stepped bell facade.
        w,d,h=8.2,5.,3.6;wall_house(m,w,d,h,rise=1.25)
        for i in range(9):
            x=i*w/9; level=1-abs(i-3)/5
            m.box(x,-.18,h-.2,x+w/9,-.02,h+.35+level*1.65,"adobe")
        m.box(2.38,-.22,h+1.08,3.52,-.01,h+2.02,"ink")
        m.beam((2.95,-.24,h+1.23),(2.95,-.24,h+1.83),.13,"brass")
        m.box(2.75,-.3,h+1.3,3.15,-.17,h+1.55,"brass")
        windows(m,w,d,h,1,5,3);door(m,w)
        side_wing(m,w,1.4,.9,3.9,2.35)
    elif slot==1:  # Open stilt boat shed.
        w,d,h=6.8,4.6,2.7
        for x in (.18,w-.18):
            for y in (.15,d-.15): m.box(x-.17,y-.17,0,x+.17,y+.17,h,"timber_solid")
        for y in (.15,d-.15):m.beam((.18,y,h),(w-.18,y,h),.18)
        gable_roof(m,0,0,w,d,h,1.55,e=.45)
        for i in range(8):
            y=.42+i*.46
            m.beam((1.,y,1.25),(2.1,y,.32),.07)
            m.beam((2.1,y,.32),(4.7,y,.32),.07)
            m.beam((4.7,y,.32),(5.8,y,1.25),.07)
        for i in range(4):m.beam((5.9+i*.14,-.5,.15),(6.2+i*.14,1.1,.15),.12)
        side_wing(m,w-.05,1.4,2.0,4.3,2.15,"wood_plank")
        for i in range(3): m.beam((-.65,1.1+i*.3,.13),(.5,1.1+i*.3,.13),.16)
    elif slot==2:
        w,d,h=5.8,4.8,3.6;wall_house(m,w,d,h,rise=.85)
        m.box(0,-.025,1.85,w+.02,.025,2.42,"wood_plank")
        windows(m,w,d,h,2,4,3);door(m,w,x=1.15)
        m.box(w-1.8,-.85,0,w,0,2.15,"wood_plank")
        m.quad([(w-1.8,-1.03,2.26),(w-1.8,0,2.26),
                (w+.2,0,2.05),(w+.2,-1.03,2.05)],"thatch",True)
        window(m,w,-.48,.9,side=True)
    elif slot==3:
        w,d,h=6.,4.8,4.;wall_house(m,w,d,h,"wood_plank",rise=1.3)
        porch(m,w,1.8,1.0,True);porch(m,w,.12,1.0)
        windows(m,w,d,h,2,4,3);door(m,w)
        side_wing(m,w,1.25,1.8,4.3,2.25,"wood_plank")
    elif slot==4:
        w,d,h=6.,4.8,2.9;wall_house(m,w,d,h,rise=1.05)
        awnings(m,w,d);windows(m,w,d,h,1,3,3);door(m,w)
        for x in (.15,5.3):crate(m,x,-.72)
        barrel(m,4.8,-.45)
        m.box(w+.28,1.25,0,w+.43,4.35,1.05,"adobe")
        m.box(w-.25,4.2,0,w+.43,4.35,1.05,"adobe")
        crate(m,w+.02,2.9)
        m.quad([(w+.08,1.55,2.05),(w+.08,3.1,2.05),
                (w+.78,3.1,1.68),(w+.78,1.55,1.68)],"thatch",True)
    elif slot==5:
        w,d,h=6.4,4.8,3.4;m.box(0,0,0,w,d,1.6,"adobe")
        m.box(0,0,1.6,w,d,h,"wood_plank");hip_roof(m,0,0,w,d,h,1.5,e=.48)
        porch(m,w*2/3,.15,.85);m.box(0,-.9,2.25,w*2/3,.1,2.39,"wood_plank")
        windows(m,w,d,h,1,4,3);door(m,w,x=1.65);crate(m,.2,-.55);barrel(m,5.7,-.5)
        side_wing(m,w,1.25,1.2,3.8,2.15,"wood_plank")
    elif slot==6:
        w,d,h=6.2,4.8,3.5
        for xa,xb,y0,eave,rise in ((0,w/2,0,h+.45,1.5),(w/2,w,.35,h-.30,1.5)):
            m.box(xa,y0,0,xb,d,eave,"adobe")
            gable(m,xa,xb,y0,eave,rise,"adobe")
            gable_roof(m,xa,y0,xb,d,eave,rise)
        for x in (.5,2.05): window(m,x,0,.85)
        for x in (3.65,5.15): window(m,x,.35,.85)
        for y in (1.05,2.65,4.05): window(m,w,y,.85,side=True)
        door(m,w,x=1.08)
    elif slot==7:
        w,d,h=5.8,4.6,3.7;stilts(m,w,d,1.1)
        m.box(0,0,1.1,w,d,h,"wood_plank")
        gable(m,0,w,0,h,1.6,"wood_plank");gable_roof(m,0,0,w,d,h,1.6)
        porch(m,w,1.1,.9,True);offset_steps(m,1.65,1.1,1.6)
        m.box(w,.5,.98,w+1.15,3.2,1.1,"wood_plank")
        for y in (.65,1.85,3.05): m.beam((w+1.05,y,1.1),(w+1.05,y,1.78),.06)
        m.beam((w+1.05,.65,1.78),(w+1.05,3.05,1.78),.06)
        windows(m,w,d,h,1,3,3,z0=1.1);door(m,w,1.1)
    elif slot==8:
        w,d,h=5.6,4.6,3.;wall_house(m,w,d,h,rise=1.35)
        windows(m,w,d,h,1,3,3);door(m,w)
        side_wing(m,w,1.2,1.2,3.6,1.95)
    elif slot==9:
        w,d,h=5.6,4.6,3.1;m.box(0,0,0,w,d,1.65,"adobe")
        m.box(0,0,1.65,w,d,h,"wood_plank")
        gable(m,0,w,0,h,1.55,"wood_plank");gable_roof(m,0,0,w,d,h,1.55)
        porch(m,w*.62,.12,.72);windows(m,w,d,h,1,3,3);door(m,w,x=1.15);barrel(m,.3,-.48)
        m.box(-1.0,-.05,0,0,.10,1.05,"timber_solid")
    elif slot==10:
        w,d,h=5.6,4.6,3.;wall_house(m,w,d,h,rise=1.15)
        awnings(m,w,d,2.1);windows(m,w,d,h,1,3,3);door(m,w)
        crate(m,.2,-.6);crate(m,4.9,-.55);barrel(m,4.3,-.65)
        side_wing(m,w,1.1,1.8,4.1,1.95,"wood_plank")
        barrel(m,w+.55,3.6);barrel(m,w+.35,2.25)
    elif slot==11:
        w,d,h=5.6,4.6,3.1;stilts(m,w,d,.55)
        m.box(0,0,.55,w,d,h,"wood_plank")
        gable(m,0,w,0,h,1.65,"wood_plank");gable_roof(m,0,0,w,d,h,1.65)
        porch(m,w,.55,.67,True);offset_steps(m,1.55,.55,.95)
        m.box(w,.6,.43,w+1.0,3.2,.55,"wood_plank")
        barrel(m,w+.48,1.2,.55);barrel(m,w+.52,2.55,.55)
        windows(m,w,d,h,1,3,3,z0=.55);door(m,w,.55,x=1.06)
    else: raise ValueError(slot)
    return m.faces


def render_trop(faces, tex, final):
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
        if f.texture=="thatch":
            edge=f.xyz[1]-f.xyz[0]
            u=world[...,0]*.35 if abs(edge[0])>=abs(edge[1]) else world[...,1]*.35
            n=np.cross(f.xyz[1]-f.xyz[0],f.xyz[2]-f.xyz[0])
            eave=f.xyz[np.argmin(f.xyz[:,2])]
            v=-np.abs(world[...,1]-eave[1])*.45 if abs(n[1])>abs(n[0]) else -np.abs(world[...,0]-eave[0])*.45
        elif f.repeat and f.texture in ("adobe","adobe_shade","wood_plank","wood_plank_shade"):
            edge=f.xyz[1]-f.xyz[0]
            u=(world[...,0] if abs(edge[0])>=abs(edge[1]) else world[...,1])*.28
            v=-world[...,2]*.28
        else:
            uv=a[...,None]*f.uv[0]+b[...,None]*f.uv[1]+c[...,None]*f.uv[2]
            u,v=uv[...,0],uv[...,1]
        if f.repeat or f.texture=="thatch":u=np.mod(u,1);v=np.mod(v,1)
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
            depth_gap=np.abs(depth[sl1]-depth[sl2])
        edge=finite&((np.sum(normals[sl1]*normals[sl2],axis=-1)<.72)|
                     (depth_gap>.18))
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
    manifest=json.loads(MANIFEST.read_text(encoding="utf-8"))["3"]
    assert manifest["size"]==[4096,1760]
    assert set(manifest["slots"])=={str(i) for i in range(12)}
    tex=textures()
    color=Image.new("RGBA",tuple(manifest["size"]),(0,0,0,0))
    normal=Image.new("RGBA",tuple(manifest["size"]),(0,0,0,0))
    preview=Image.new("RGB",(1280,580),(239,227,202))
    cell_w,cell_h=1280//4,580//3
    for slot in range(12):
        x0,y0,x1,y1=manifest["slots"][str(slot)]
        patch,nrm=render_trop(make_building(slot),tex,(x1-x0,y1-y0))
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
