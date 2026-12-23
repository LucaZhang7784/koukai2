"""Deterministic orthographic UV renderer for the Moon Town building.

Run with Python 3, numpy, Pillow, and OpenCV. Importing this module does no I/O.
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "tools/tex_bld08_moontown_2x2.png"
PREVIEW = ROOT / "tools/out_bld08_uv_moontown.png"
COLOR_ATLAS = ROOT / "web/assets/art/buildings/bld_style_0.png"
NORMAL_ATLAS = ROOT / "web/assets/art/buildings/bld_style_0_nrm.png"
BOX = (3144, 871, 3748, 1351)
FINAL = (604, 480)
SIZE = (1208, 960)
W, D, H = 5.6, 4.9, 3.25
EAVE, RIDGE = 3.20, 4.95
E = .26
CX, CY = W / 2, D / 2
INK = (59, 46, 37)
PAPER = (239, 227, 202)
PAPER_TEX = ROOT / "web/assets/art/ui/title_paper_tex.png"
P2 = .8944271909999159
P1 = .4472135954999579
VIEW = np.array((.5, -.5, 1.), np.float64)
VIEW /= np.linalg.norm(VIEW)


@dataclass(frozen=True)
class Face:
    xyz: np.ndarray
    uv: np.ndarray
    texture: str
    repeat: bool = False
    shade: tuple[float, float, float] = (1., 1., 1.)
    effect: str = ""


def project(v: np.ndarray) -> np.ndarray:
    return np.stack(((v[..., 0] + v[..., 1]) * P2,
                     (v[..., 0] - v[..., 1]) * P1 - v[..., 2]), axis=-1)


@lru_cache(maxsize=8)
def _paper_grain(h: int, w: int) -> np.ndarray:
    with Image.open(PAPER_TEX) as im:
        gray = np.asarray(im.convert("L"), dtype=np.float32)
    tiled = np.tile(gray, (math.ceil(h / gray.shape[0]),
                           math.ceil(w / gray.shape[1])))[:h, :w]
    return np.clip(tiled / max(float(gray.mean()), 1e-6), .85, 1.15)


def clean_gouache_tex(img_arr: np.ndarray, is_dark_wall: bool = False,
                      is_roof: bool = False) -> np.ndarray:
    # Identify source pen strokes before smoothing and palette adjustment.
    original = img_arr.astype(np.float32)
    luminance = original @ np.array((.2126, .7152, .0722), np.float32)
    ink = luminance < 85
    clean = cv2.bilateralFilter(img_arr, d=7, sigmaColor=46, sigmaSpace=26)
    clean = cv2.bilateralFilter(clean, d=7, sigmaColor=46, sigmaSpace=26)
    color = clean.astype(np.float32)
    if is_roof:
        hsv = cv2.cvtColor(clean, cv2.COLOR_RGB2HSV).astype(np.float32)
        hsv[..., 1] = np.clip(hsv[..., 1] * .68, 0, 255)
        color = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB).astype(np.float32)
        color = np.clip((color - 128) * .96 + 128, 0, 255)
        color = np.where((~ink)[..., None],
                         color * .84 + np.array((182, 102, 74), np.float32) * .16,
                         color)
    elif is_dark_wall:
        glass = ((color[..., 2] > color[..., 0] * 1.06) &
                 (color[..., 1] > color[..., 0] * 1.02) & (luminance < 118))
        plaster = (~glass & ~ink)[..., None]
        clean_lum = (color @ np.array((.2126, .7152, .0722), np.float32))[..., None]
        warm_stone = np.clip((clean_lum / 165.0) * 0.24 + 0.76, 0.72, 1.12) * np.array((206, 193, 169), np.float32)
        color = np.where(plaster, color * .14 + warm_stone * .86, color)
        color = np.where((glass & ~ink)[..., None],
                         color * .65 + np.array((76, 94, 102), np.float32) * .35,
                         color)
    else:
        cream = np.array((240, 229, 206), np.float32)
        color = np.where((~ink)[..., None], color * .62 + cream * .38, color)
    color[ink] = np.asarray(INK, np.float32) * .65 + original[ink] * .35
    return np.clip(color, 0, 255).astype(np.uint8)


def textures() -> dict[str, np.ndarray]:
    with Image.open(SOURCE) as im:
        if im.size != (1254, 1254):
            raise ValueError(f"Expected 1254 x 1254 texture atlas, got {im.size}")
        a = np.asarray(im.convert("RGB"))
    half = a.shape[0] // 2
    # Four pixels at each inner seam are discarded; the outer artwork is kept.
    roof = a[:half - 4, :half - 4].copy()
    front = a[:half - 4, half + 4:].copy()
    side = a[half + 4:, :half - 4].copy()
    clock = a[half + 4:, half + 4:].copy()
    roof = clean_gouache_tex(roof, is_roof=True)
    front = clean_gouache_tex(front)
    side = clean_gouache_tex(side, is_dark_wall=True)
    clock = clean_gouache_tex(clock)
    # Plain plaster from above the side windows, away from quoins and edges.
    plaster = side[int(side.shape[0] * .10):int(side.shape[0] * .27),
                   int(side.shape[1] * .28):int(side.shape[1] * .72)].copy()
    # The entrance is central in the front atlas; keep the crop within the door.
    wood = front[int(front.shape[0] * .51):int(front.shape[0] * .86),
                 int(front.shape[1] * .43):int(front.shape[1] * .57)].copy()
    wood_color = wood.astype(np.float32)
    wood_lum = wood_color @ np.array((.2126, .7152, .0722), np.float32)
    wood_color = wood_color * .82 + wood_lum[..., None] * .18
    wood = np.clip(wood_color * .88 +
                   np.array((156, 112, 74), np.float32) * .12,
                   0, 255).astype(np.uint8)
    stone = front[int(front.shape[0] * .91):int(front.shape[0] * .98),
                  int(front.shape[1] * .25):int(front.shape[1] * .75)].copy()
    solid = lambda rgb: np.array([[rgb]], np.uint8)
    return dict(roof=roof, front=front, side=side, clock=clock,
                plaster=plaster, wood=wood, stone=stone,
                ink=solid(INK), cap_light=solid((178, 96, 68)),
                cap_dark=solid((144, 70, 48)), brass=solid((176, 134, 68)))


def mesh() -> list[Face]:
    faces: list[Face] = []

    def face(points, uv, tex, repeat=False, shade=(1., 1., 1.), effect=""):
        p = np.asarray(points, np.float64)
        t = np.asarray(uv, np.float64)
        for i in range(1, len(p) - 1):
            faces.append(Face(p[[0, i, i + 1]], t[[0, i, i + 1]], tex,
                              repeat, shade, effect))

    def quad(p, tex, u=1., v=1., repeat=False, shade=(1., 1., 1.), effect=""):
        face(p, [(0, 1), (u, 1), (u, 1-v), (0, 1-v)],
             tex, repeat, shade, effect)

    def box(x0, y0, z0, x1, y1, z1, tex, side=None, top=None):
        side = side or tex
        top = top or tex
        quad([(x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)], tex)
        quad([(x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)], side)
        quad([(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)], top)

    def cap(a, b, width, tex):
        a, b = np.asarray(a, float), np.asarray(b, float)
        direction = b - a
        sideways = np.cross(direction, (0., 0., 1.))
        if np.linalg.norm(sideways) < 1e-10:
            sideways = np.array((1., 0., 0.))
        sideways *= width / (2 * np.linalg.norm(sideways))
        up = np.array((0., 0., .018))
        quad([a-sideways+up,b-sideways+up,b+sideways+up,a+sideways+up], tex)
        # Narrow ink edge, carried by the cap rather than face-ID outlines.
        edge = sideways * .86
        quad([a+edge+up,b+edge+up,b+sideways+up,a+sideways+up], "ink")

    # Wall faces are single affine UV planes; the source art supplies the door,
    # quoins, plinth, and three windows without duplicate modeled details.
    quad([(0,0,0),(W,0,0),(W,0,H),(0,0,H)], "front", effect="front")
    quad([(W,0,0),(W,D,0),(W,D,H),(W,0,H)], "side", effect="side")

    a=(-E,-E,EAVE); b=(W+E,-E,EAVE)
    c=(W+E,D+E,EAVE); d=(-E,D+E,EAVE)
    r0=(1.45,D/2,RIDGE); r1=(W-1.45,D/2,RIDGE)
    # The flat source roof has horizontal courses: U follows the eave, V
    # follows the slope. Triangular hips collapse the far UV edge at the tip.
    quad([a,b,r1,r0], "roof", 1.9, .85, True)
    quad([b,c,r1], "roof", 1.65, .85, True, (.85,.86,.90))
    quad([d,c,r1,r0], "roof", 1.9, .85, True, (.90,.91,.94))
    quad([a,d,r0], "roof", 1.65, .85, True)
    for start, end in ((a,r0),(d,r0),(r0,r1),(r1,b),(r1,c)):
        cap(start,end,.055,"cap_light")

    x0,x1=CX-.72,CX+.72
    y0,y1=CY-.72,CY+.72
    quad([(x0,y0,4.10),(x1,y0,4.10),(x1,y0,4.85),(x0,y0,4.85)], "plaster")
    quad([(x0,y0,4.85),(x1,y0,4.85),(x1,y0,5.68),(x0,y0,5.68)], "clock")
    quad([(x0,y0,5.68),(x1,y0,5.68),(x1,y0,5.75),(x0,y0,5.75)], "plaster")
    quad([(x1,y0,4.10),(x1,y1,4.10),(x1,y1,5.75),(x1,y0,5.75)], "plaster",
         shade=(.90,.93,.98))
    ce=.18; ze=5.72; peak=(CX,CY,6.45)
    ca=(x0-ce,y0-ce,ze); cb=(x1+ce,y0-ce,ze)
    cc=(x1+ce,y1+ce,ze); cd=(x0-ce,y1+ce,ze)
    for edge, shade in (((ca,cb), (1.,1.,1.)),
                        ((cb,cc),(.85,.86,.90)),
                        ((cd,cc),(.90,.91,.94)),
                        ((ca,cd),(1.,1.,1.))):
        face([edge[0],edge[1],peak], [(0,1),(.75,1),(.375,.45)],
             "roof", True, shade)
        cap(edge[0],peak,.032,"cap_dark")
    # Sphere touches the roof at its exact peak; no shaft passes through it.
    radius=.055
    for j in range(4):
        t0=-math.pi/2+j*math.pi/4
        t1=-math.pi/2+(j+1)*math.pi/4
        for i in range(12):
            a0=2*math.pi*i/12; a1=2*math.pi*(i+1)/12
            def sphere_point(t, ang):
                return (CX+radius*math.cos(t)*math.cos(ang),
                        CY+radius*math.cos(t)*math.sin(ang),
                        6.45+radius+radius*math.sin(t))
            quad([sphere_point(t0,a0),sphere_point(t0,a1),
                  sphere_point(t1,a1),sphere_point(t1,a0)], "brass")

    # Compact entrance props; texture from the source door and stone plinth.
    box(2.35,-.44,.01,3.85,.02,.13,"stone")
    box(2.48,-.26,.13,3.72,.02,.23,"stone")
    box(.40,-.34,.02,.80,.02,.43,"wood",top="wood")
    box(.83,-.23,.02,1.15,.08,.34,"wood",top="wood")
    # A modest barrel, its curved surface composed of narrow UV wood strips.
    bx,by,bz=.32,-.48,.02
    for i in range(12):
        t0=2*math.pi*i/12; t1=2*math.pi*(i+1)/12
        def bp(t,z): return (bx+.17*math.cos(t),by+.17*math.sin(t),z)
        quad([bp(t0,bz),bp(t1,bz),bp(t1,bz+.43),bp(t0,bz+.43)],
             "wood", u=.22)
    for z in (bz+.09,bz+.36):
        cap((bx-.18,by,z),(bx+.18,by,z),.018,"ink")
    return faces


def camera(faces: list[Face]) -> tuple[float, np.ndarray]:
    p = project(np.concatenate([f.xyz for f in faces]))
    lo, hi = p.min(axis=0), p.max(axis=0)
    margin = 16
    scale = min((SIZE[0]-2*margin)/(hi[0]-lo[0]),
                (SIZE[1]-2*margin)/(hi[1]-lo[1]))
    offset = np.array(((SIZE[0]-scale*(hi[0]-lo[0]))/2-scale*lo[0],
                       SIZE[1]-margin-scale*hi[1]))
    return scale, offset


def verify_eaves(scale: float, offset: np.ndarray) -> None:
    corners = np.array([(-E,-E,EAVE),(W+E,-E,EAVE),
                        (W+E,D+E,EAVE),(-E,D+E,EAVE)])
    p = (project(corners)*scale+offset)/2
    front = (p[1,1]-p[0,1])/(p[1,0]-p[0,0])
    right = (p[1,1]-p[2,1])/(p[2,0]-p[1,0])
    error = max(abs(math.degrees(math.atan(front)-math.atan(.5))),
                abs(math.degrees(math.atan(right)-math.atan(.5))))
    assert abs(front-.5)<1e-9 and abs(right-.5)<1e-9 and error<.001
    for name, xy in zip(("left","front","right","back"),p):
        print(f"eave {name}: ({xy[0]:.8f}, {xy[1]:.8f})")
    print(f"eave slopes: front={front:.9f}, right={right:.9f}; "
          f"angular error={error:.9f} degrees")


def render(faces: list[Face], tex: dict[str,np.ndarray]):
    w,h=SIZE
    scale,offset=camera(faces)
    verify_eaves(scale,offset)
    depth=np.full((h,w),-np.inf,np.float32)
    rgb=np.zeros((h,w,3),np.uint8)
    normals=np.zeros((h,w,3),np.float32)
    for f in faces:
        xy=project(f.xyz)*scale+offset
        x0=max(0,int(math.floor(xy[:,0].min())))
        x1=min(w,int(math.ceil(xy[:,0].max()))+1)
        y0=max(0,int(math.floor(xy[:,1].min())))
        y1=min(h,int(math.ceil(xy[:,1].max()))+1)
        if x0>=x1 or y0>=y1: continue
        det=np.linalg.det(np.array([[xy[0,0],xy[1,0],xy[2,0]],
                                    [xy[0,1],xy[1,1],xy[2,1]], [1,1,1]]))
        if abs(det)<1e-9: continue
        yy,xx=np.mgrid[y0:y1,x0:x1]
        px=xx+.5; py=yy+.5
        aa=((xy[1,0]-px)*(xy[2,1]-py)-(xy[1,1]-py)*(xy[2,0]-px))/det
        bb=((xy[2,0]-px)*(xy[0,1]-py)-(xy[2,1]-py)*(xy[0,0]-px))/det
        cc=1-aa-bb
        valid=(aa>=-1e-7)&(bb>=-1e-7)&(cc>=-1e-7)
        if not valid.any(): continue
        d3=f.xyz@VIEW
        zz=aa*d3[0]+bb*d3[1]+cc*d3[2]
        old=depth[y0:y1,x0:x1]
        valid &= zz>old+1e-6
        if not valid.any(): continue
        source=tex[f.texture]
        if f.texture=="roof":
            world=aa[...,None]*f.xyz[0]+bb[...,None]*f.xyz[1]+cc[...,None]*f.xyz[2]
            n=np.cross(f.xyz[1]-f.xyz[0],f.xyz[2]-f.xyz[0])
            eave=f.xyz[np.argmin(f.xyz[:,2])]
            tile_u_scale=.28; tile_v_scale=.36
            if abs(n[1])>abs(n[0]):
                u=world[...,0]*tile_u_scale
                v=-abs(world[...,1]-eave[1])*tile_v_scale
            else:
                u=world[...,1]*tile_u_scale
                v=-abs(world[...,0]-eave[0])*tile_v_scale
        else:
            uv=aa[...,None]*f.uv[0]+bb[...,None]*f.uv[1]+cc[...,None]*f.uv[2]
            u=uv[...,0]; v=uv[...,1]
        if f.repeat:
            u=np.mod(u,1.); v=np.mod(v,1.)
        else:
            u=np.clip(u,0,1); v=np.clip(v,0,1)
        # cv2.remap is bilinear and processes only this triangle's bounding box.
        sampled=cv2.remap(source,(u*(source.shape[1]-1)).astype(np.float32),
                          (v*(source.shape[0]-1)).astype(np.float32),
                          cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        sampled=sampled.astype(np.float32)*np.asarray(f.shade,np.float32)
        if f.effect:
            world_z=aa*f.xyz[0,2]+bb*f.xyz[1,2]+cc*f.xyz[2,2]
            if f.effect=="front":
                top=np.clip((H-world_z)/(H*.10),0,1)
                bottom=np.clip(world_z/(H*.08),0,1)
                multiplier=(.90+.10*top)*(.95+.05*bottom)
            else:
                top=np.clip((H-world_z)/(H*.10),0,1)
                multiplier=.88+.12*top
            sampled*=multiplier[...,None]
        rgb[y0:y1,x0:x1][valid]=np.clip(sampled,0,255).astype(np.uint8)[valid]
        n=np.cross(f.xyz[1]-f.xyz[0],f.xyz[2]-f.xyz[0])
        n/=max(np.linalg.norm(n),1e-10)
        if n@VIEW<0: n=-n
        normals[y0:y1,x0:x1][valid]=n
        old[valid]=zz[valid]
    alpha=(np.isfinite(depth).astype(np.uint8)*255)
    inside = cv2.erode(alpha, np.ones((3, 3), np.uint8)) > 0
    normal_crease = np.zeros((h, w), dtype=bool)
    depth_crease = np.zeros((h, w), dtype=bool)
    for current, neighbor, current_depth, neighbor_depth, edge_norm, edge_depth in (
            (normals[:, :-1], normals[:, 1:], depth[:, :-1], depth[:, 1:],
             normal_crease[:, :-1], depth_crease[:, :-1]),
            (normals[:-1, :], normals[1:, :], depth[:-1, :], depth[1:, :],
             normal_crease[:-1, :], depth_crease[:-1, :])):
        # Both samples must belong to visible geometry before comparing them.
        finite = np.isfinite(current_depth) & np.isfinite(neighbor_depth)
        delta = np.zeros_like(current_depth)
        np.subtract(current_depth, neighbor_depth, out=delta, where=finite)
        edge_norm |= finite & (np.sum(current * neighbor, axis=-1) < .72)
        edge_depth |= finite & (np.abs(delta) > .18)
    crease = (normal_crease | depth_crease) & inside
    rgb[crease] = np.clip(rgb[crease].astype(np.float32) * .24 +
                          np.asarray(INK, np.float32) * .76,
                          0, 255).astype(np.uint8)
    # Exterior contour at supersampled resolution.
    exterior=cv2.dilate(alpha,np.ones((3,3),np.uint8))
    outline=cv2.dilate(alpha,np.ones((3,3),np.uint8))>0
    outline &= cv2.erode(alpha,np.ones((3,3),np.uint8))==0
    rgb[outline]=INK
    alpha=exterior
    rgb[alpha==0]=0
    rgba=Image.fromarray(np.dstack((rgb,alpha)),"RGBA").resize(
        FINAL,Image.Resampling.LANCZOS)
    sharp = rgba.convert("RGB").filter(ImageFilter.UnsharpMask(
        radius=.8, percent=65, threshold=2))
    final_alpha = rgba.getchannel("A")
    final_rgb = np.asarray(sharp, dtype=np.float32).copy()
    opaque = np.asarray(final_alpha) > 0
    final_rgb[opaque] = (final_rgb[opaque] * .94 +
                         np.asarray(PAPER, np.float32) * .06)
    paper_mult = 1.0 + (_paper_grain(FINAL[1], FINAL[0]) - 1.0) * .42
    final_rgb[opaque] *= paper_mult[opaque, None]
    final_rgb[~opaque] = 0
    final_rgb = np.clip(final_rgb, 0, 255).astype(np.uint8)
    rgba = Image.merge("RGBA", (*Image.fromarray(final_rgb, "RGB").split(),
                                final_alpha))
    encoded=np.clip((normals*.5+.5)*255*.45+
                    np.array((128,128,255),np.float32)*.55,0,255).astype(np.uint8)
    encoded[alpha==0]=0
    normal=Image.fromarray(np.dstack((encoded,alpha)),"RGBA").resize(
        FINAL,Image.Resampling.LANCZOS)
    return rgba,normal


def paste(path: Path, patch: Image.Image) -> None:
    with Image.open(path) as source:
        atlas=source.convert("RGBA")
    if atlas.width<BOX[2] or atlas.height<BOX[3]:
        raise ValueError(f"Atlas {path} is too small for {BOX}")
    atlas.paste(patch,BOX[:2])
    atlas.save(path)


def main() -> None:
    start=time.perf_counter()
    tex=textures()
    faces=mesh()
    color,normal=render(faces,tex)
    preview=Image.new("RGB",FINAL,PAPER)
    preview.paste(color,mask=color.getchannel("A"))
    preview.save(PREVIEW)
    paste(COLOR_ATLAS,color)
    paste(NORMAL_ATLAS,normal)
    count=int(np.count_nonzero(np.asarray(color.getchannel("A"))>0))
    print(f"opaque pixels: {count}; elapsed: {time.perf_counter()-start:.3f}s")
    print(f"preview: {PREVIEW}")


if __name__=="__main__":
    main()
