"""Independent East Asian Japanese Moon Town atlas builder. Importing is inert."""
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
SOURCE = ROOT / "tools/tex_style5_jp_moontown_2x2.png"
MANIFEST = ROOT / "tools/bld_styles_1_6_slots.json"
COLOR = ROOT / "web/assets/art/buildings/bld_style_5.png"
NORMAL = ROOT / "web/assets/art/buildings/bld_style_5_nrm.png"
PREVIEW = ROOT / "tools/out_bld_style_5_preview.png"
SHADOW = np.array((.87, .85, .82), np.float32)


def textures():
    with Image.open(SOURCE) as image:
        if image.size != (1024, 1024):
            raise ValueError(f"Expected 1024×1024 texture, got {image.size}")
        a = np.asarray(image.convert("RGB"), dtype=np.uint8)
    kawara = a[2:508, 2:508].copy()
    wall_full = a[2:508, 516:1022].copy()
    koshi_full = a[516:1022, 2:508].copy()
    door_full = a[516:1022, 516:1022].copy()
    result = dict(kawara=kawara, wall_full=wall_full,
                  shikkui=wall_full[16:230, 16:490].copy(),
                  yakisugi=wall_full[270:496, 16:490].copy(),
                  koshi_full=koshi_full,
                  shoji_win=koshi_full[60:420, 16:246].copy(),
                  door_full=door_full,
                  noren_door=door_full[75:496, 70:446].copy())
    result["koshi"] = result["koshi_full"]
    for name in ("shikkui", "yakisugi", "koshi", "wall_full"):
        result[name + "_shade"] = np.clip(result[name].astype(np.float32) * SHADOW, 0, 255).astype(np.uint8)
    for name, color in (("kawara_light", (92, 100, 114)),
                        ("kawara_dark", (62, 68, 80)), ("cedar", (98, 72, 52)),
                        ("indigo", (68, 88, 112)), ("ink", (59, 46, 37)),
                        ("stone", (139, 132, 119)), ("lantern", (230, 181, 111))):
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
        side = texture + "_shade" if texture in ("shikkui", "yakisugi", "koshi", "wall_full") else texture
        repeat = texture in ("shikkui", "yakisugi", "koshi", "wall_full")
        self.quad([(x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)], texture, repeat)
        self.quad([(x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)], side, repeat)
        self.quad([(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)], top or texture)

    def beam(self, a, b, thick, texture="cedar"):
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


def gable(m,w,d,h,rise,e=.25):
    mid=w/2
    m.polygon([(0,0,h),(w,0,h),(mid,0,h+rise)],"shikkui",True,[(0,1),(1,1),(.5,0)])
    for edge in (-e,w+e):
        m.quad([(edge,-e,h),(edge,d+e,h),(mid,d+e,h+rise),(mid,-e,h+rise)],"kawara",True)
    m.beam((mid,-e,h+rise),(mid,d+e,h+rise),.09,"kawara_dark")
    for y in (-e,d+e):
        m.beam((-e,y,h),(mid,y,h+rise),.06,"kawara_light")
        m.beam((mid,y,h+rise),(w+e,y,h),.06,"kawara_light")


def hip(m,w,d,h,rise,e=.38):
    # All four eaves lie on the wall-top plane.
    ridge0=(w/2,1.05,h+rise);ridge1=(w/2,d-1.05,h+rise)
    for q in ([(-e,-e,h),(w+e,-e,h),ridge0],
              [(w+e,-e,h),(w+e,d+e,h),ridge1,ridge0],
              [(w+e,d+e,h),(-e,d+e,h),ridge1],
              [(-e,d+e,h),(-e,-e,h),ridge0,ridge1]):
        m.polygon(q,"kawara",True)
    m.beam(ridge0,ridge1,.09,"kawara_dark")


def shoji(m,w,d,z=.75,rows=1):
    for row in range(rows):
        zz=z+row*1.45
        for x in (.55,w-1.5):
            m.quad([(x,-.04,zz),(x+.95,-.04,zz),(x+.95,-.04,zz+.83),(x,-.04,zz+.83)],"shoji_win")
        for y in (.65,d-1.65):
            m.quad([(w+.04,y,zz),(w+.04,y+.95,zz),(w+.04,y+.95,zz+.83),(w+.04,y,zz+.83)],"shoji_win")


def door(m,w,z=0,width=1.12,height=1.75):
    x=(w-width)/2
    m.quad([(x,-.055,z),(x+width,-.055,z),(x+width,-.055,z+height),(x,-.055,z+height)],"noren_door")
    for xx in (x,x+width): m.beam((xx,-.065,z),(xx,-.065,z+height),.07)
    m.beam((x,-.065,z+height),(x+width,-.065,z+height),.07)


def barrel(m,x,y):
    for i in range(10):
        a=2*math.pi*i/10;b=2*math.pi*(i+1)/10
        q=lambda t,z:(x+.18*math.cos(t),y+.18*math.sin(t),z)
        m.quad([q(a,0),q(b,0),q(b,.43),q(a,.43)],"cedar")
    for z in (.09,.35):m.beam((x-.2,y,z),(x+.2,y,z),.025,"ink")


def crate(m,x,y,s=.38):m.box(x,y,0,x+s,y+s,s,"cedar")


def body(m,w,d,h,lower=.8,upper="shikkui"):
    m.box(0,0,0,w,d,lower,"yakisugi")
    m.box(0,0,lower,w,d,h,upper)
    m.beam((0,-.055,lower),(w,-.055,lower),.07)



def side_window(m, x, y, z, width=.72, height=.68):
    m.quad([(x,y,z),(x,y+width,z),(x,y+width,z+height),(x,y,z+height)],"shoji_win")


def shed(m, x0, x1, y0, y1, height, wall="yakisugi", rise=.42):
    """A narrow attached room with an outward-sloping kawara roof."""
    m.box(x0,y0,0,x1,y1,height,wall)
    m.quad([(x0-.06,y0-.12,height+rise),(x1+.24,y0-.12,height-.08),
            (x1+.24,y1+.12,height-.08),(x0-.06,y1+.12,height+rise)],"kawara",True)
    m.beam((x1+.24,y0-.12,height-.08),(x1+.24,y1+.12,height-.08),.055,"kawara_dark")
    side_window(m,x1+.012,y0+.32,.74,min(.72,y1-y0-.55))


def drum(m, x, y, radius, height, bands=16):
    """Faceted cylindrical plaster drum with dark timber base and striped cap."""
    for i in range(bands):
        a=2*math.pi*i/bands;b=2*math.pi*(i+1)/bands
        point=lambda angle,z:(x+radius*math.cos(angle),y+radius*math.sin(angle),z)
        m.quad([point(a,0),point(b,0),point(b,1.05),point(a,1.05)],"yakisugi",True)
        m.quad([point(a,1.05),point(b,1.05),point(b,height),point(a,height)],"shikkui",True)
        m.polygon([point(a,height),point(b,height),(x,y,height+.8)],
                  "kawara_light" if i%2==0 else "kawara_dark")
    # A slit window faces the exposed right-hand side.
    side_window(m,x+radius+.012,y-.32,1.62,.54,.72)


def courtyard_wall(m, x0, x1, y0, y1, height=1.15):
    m.box(x0,y0,0,x1,y1,height,"shikkui")
    m.box(x0-.06,y0-.07,height,x1+.06,y1+.07,height+.13,"kawara_dark")

def make_building(slot):
    m=Mesh()
    if slot==0:  # Open boat shed, visible ribs and dock stones.
        w,d,h=6.8,4.6,2.7
        m.box(-.15,-.25,-.16,w+.15,d+.25,0,"stone")
        for x in (.16,w-.16):
            for y in (0,d-.15):m.box(x-.13,y,0,x+.13,y+.15,h,"cedar")
        for y in (0,d-.15):m.beam((0,y,h),(w,y,h),.14)
        for i in range(8):
            y=.42+i*.48
            m.beam((1.05,y,1.2),(2.2,y,.3),.07)
            m.beam((2.2,y,.3),(4.6,y,.3),.07)
            m.beam((4.6,y,.3),(5.75,y,1.2),.07)
        gable(m,w,d,h,1.4)
        # Raised ridge monitor turns the open shed into a factory hall.
        m.box(2.35,.65,h+1.0,4.45,d-.65,h+1.7,"yakisugi")
        for y in (1.05,2.55): side_window(m,4.462,y,h+1.12,.72,.4)
        for left,right in ((2.18,3.4),(4.62,3.4)):
            m.quad([(left,.48,h+1.7),(left,d-.48,h+1.7),
                    (right,d-.48,h+2.08),(right,.48,h+2.08)],"kawara",True)
        shed(m,w,w+1.25,1.5,4.0,2.1)
    elif slot==1:  # Thick white kura.
        w,d,h=6.,4.8,3.6;body(m,w,d,h,1.1)
        m.box(0,-.12,0,w,d+.08,.2,"stone")
        gable(m,w,d,h,1.85)
        m.box(2.34,-.07,.18,3.66,.01,2.25,"kawara_dark")
        for x in (.35,5.5):m.beam((x,-.1,.2),(x,-.1,h),.12,"kawara_dark")
        shoji(m,w,d,1.78)
        drum(m,w+.3,3.3,.90,4.0)
    elif slot==2:  # Two-story inn with projecting balcony.
        w,d,h=6.,4.8,4.;body(m,w,d,h,1.55,"koshi")
        m.box(-.25,-.43,2.05,w+.25,.15,2.2,"cedar")
        for x in np.arange(.2,w,.55):m.beam((x,-.42,2.2),(x,-.42,2.83),.045)
        m.beam((0,-.42,2.83),(w,-.42,2.83),.06)
        shoji(m,w,d,.65,2)
        door(m,w-1.55)
        shed(m,w,w+1.25,.5,3.0,2.2,"shikkui")
        hip(m,w,d,h,1.55)
    elif slot==3:  # Low shop with a long indigo cloth strip.
        w,d,h=6.,4.8,2.9;body(m,w,d,h,.65,"koshi")
        shoji(m,w,d,.85);door(m,w-1.25)
        gable(m,w,d,h,1.38)
        m.quad([(.5,-.55,1.75),(w-.38,-.55,1.75),(w-.38,-.55,2.2),(.5,-.55,2.2)],"indigo")
        for x in np.arange(.55,w-.2,.72):m.beam((x,-.57,1.75),(x,-.57,2.2),.012,"ink")
        for x in (.25,5.2):crate(m,x,-.7)
        barrel(m,4.85,-.45)
        courtyard_wall(m,w,w+1.2,1.2,3.9)
        barrel(m,w+.58,2.1);barrel(m,w+.58,2.65)
    elif slot==4:  # Raised lord's hall.
        w,d,h=6.,4.8,3.7
        m.box(-.2,-.2,-.24,w+.2,d+.2,.18,"stone")
        body(m,w,d,h,.55)
        for x in (.28,2.0,4.0,5.72):m.beam((x,-.08,.18),(x,-.08,h),.09,"cedar")
        shoji(m,w,d,1.05);door(m,w,.18,1.35,1.95)
        gable(m,w,d,h,1.75,.35)
        m.beam((w/2,-.35,h+1.75),(w/2,d+.35,h+1.75),.16,"kawara_dark")
        shed(m,w,w+1.35,.8,3.8,2.3,"shikkui")
        courtyard_wall(m,-.9,0,1.15,3.75)
    elif slot==5:  # Dark izakaya with lit lanterns.
        w,d,h=5.8,4.6,3.2;body(m,w,d,h,1.4)
        shoji(m,w,d,1.55);door(m,w)
        hip(m,w,d,h,1.48,.5)
        for x in (1.25,4.65):
            m.beam((x,-.55,2.5),(x,-.55,2.12),.025,"ink")
            m.box(x-.18,-.7,1.7,x+.18,-.42,2.12,"lantern")
        barrel(m,.4,-.46);barrel(m,5.3,-.46)
        shed(m,w,w+1.15,1.8,4.0,2.05)
    elif slot==6:  # Compact harbor office.
        w,d,h=5.6,4.6,3.1;body(m,w,d,h,1.05)
        shoji(m,w,d,1.38);door(m,w)
        gable(m,w,d,h,1.68)
        for x,y in ((.2,-.45),(4.95,-.6)):crate(m,x,y)
        barrel(m,4.55,-.5)
        drum(m,w+.18,3.75,.78,3.8)
        crate(m,w+.55,1.15);crate(m,w+.82,1.55,.3)
    elif slot==7:  # Slatted machiya merchant house.
        w,d,h=5.6,4.6,3.1;body(m,w,d,h,.5,"koshi")
        for x in np.arange(.24,w,.29):m.beam((x,-.075,.55),(x,-.075,2.35),.027)
        shoji(m,w,d,1.18);door(m,w)
        gable(m,w,d,h,1.45)
        shed(m,w,w+1.2,1.0,3.6,2.05,"shikkui")
        courtyard_wall(m,-.85,0,1.25,3.65)
    elif slot==8:  # Two-tier townhouse and connected lower eave skirt.
        w,d,h=5.6,4.6,3.3;body(m,w,d,h,1.4)
        shoji(m,w,d,.62,2);door(m,w)
        m.quad([(-.28,-.38,1.62),(w+.28,-.38,1.62),(w+.28,.18,1.98),(-.28,.18,1.98)],"kawara",True)
        m.beam((-.28,-.38,1.62),(w+.28,-.38,1.62),.055,"kawara_dark")
        gable(m,w,d,h,1.55)
        m.box(w-.05,2.0,0,w+1.3,4.2,3.05,"yakisugi")
        side_window(m,w+1.312,2.65,1.0,.7,.78)
        side_window(m,w+1.312,2.65,2.12,.7,.62)
        # Steep cap reaches 3.8; its eaves stay below the main 3.3 eaves.
        m.polygon([(w-.12,1.9,3.05),(w+1.42,1.9,3.05),
                   (w+.65,1.9,3.8)],"shikkui",True,[(0,1),(1,1),(.5,0)])
        for xa,xb in ((w-.18,w+.65),(w+1.48,w+.65)):
            m.quad([(xa,1.88,3.05),(xa,4.32,3.05),
                    (xb,4.32,3.8),(xb,1.88,3.8)],"kawara",True)
    else:raise ValueError(slot)
    return m.faces


def render_jp(faces, tex, final):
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
        if f.texture=="kawara":
            edge=f.xyz[1]-f.xyz[0]
            u=world[...,0]*.34 if abs(edge[0])>=abs(edge[1]) else world[...,1]*.34
            n=np.cross(f.xyz[1]-f.xyz[0],f.xyz[2]-f.xyz[0])
            eave=f.xyz[np.argmin(f.xyz[:,2])]
            v=-np.abs(world[...,1]-eave[1])*.38 if abs(n[1])>abs(n[0]) else -np.abs(world[...,0]-eave[0])*.38
        elif f.repeat and f.texture in ("wall_full","wall_full_shade","shikkui","shikkui_shade","yakisugi","yakisugi_shade","koshi","koshi_shade"):
            edge=f.xyz[1]-f.xyz[0]
            u=(world[...,0] if abs(edge[0])>=abs(edge[1]) else world[...,1])*.28
            v=-world[...,2]*.28
        else:
            uv=a[...,None]*f.uv[0]+b[...,None]*f.uv[1]+c[...,None]*f.uv[2]
            u,v=uv[...,0],uv[...,1]
        if f.repeat or f.texture=="kawara":u=np.mod(u,1);v=np.mod(v,1)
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
    manifest=json.loads(MANIFEST.read_text(encoding="utf-8"))["5"]
    assert manifest["size"]==[4096,1176]
    assert set(manifest["slots"])=={str(i) for i in range(9)}
    tex=textures()
    color=Image.new("RGBA",tuple(manifest["size"]),(0,0,0,0))
    normal=Image.new("RGBA",tuple(manifest["size"]),(0,0,0,0))
    preview=Image.new("RGB",(1280,420),(239,227,202))
    cell_w,cell_h=1280//3,420//3
    for slot in range(9):
        x0,y0,x1,y1=manifest["slots"][str(slot)]
        patch,nrm=render_jp(make_building(slot),tex,(x1-x0,y1-y0))
        color.paste(patch,(x0,y0))
        normal.paste(nrm,(x0,y0))
        thumb=patch.copy();thumb.thumbnail((cell_w-12,cell_h-12),Image.Resampling.LANCZOS)
        col,row=slot%3,slot//3
        preview.paste(thumb,(col*cell_w+(cell_w-thumb.width)//2,
                             row*cell_h+(cell_h-thumb.height)//2),thumb)
    COLOR.parent.mkdir(parents=True,exist_ok=True)
    color.save(COLOR);normal.save(NORMAL);preview.save(PREVIEW)
    for path in (COLOR,NORMAL,PREVIEW):
        assert path.is_file() and path.stat().st_size>0,path
        print(path)


if __name__=="__main__":main()
