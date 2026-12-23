"""Deterministic 3D gouache model and orthographic rasterizer for Lisbon bld_08.

Run from any directory with Python 3, numpy, Pillow and OpenCV installed.
The source atlas is modified only by ``main()``; this module does no I/O on import.
All roof decoration is evaluated in world coordinates on its supporting plane.
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ATLAS = ROOT / "web/assets/art/buildings/bld_style_0.png"
NORMAL_ATLAS = ROOT / "web/assets/art/buildings/bld_style_0_nrm.png"
PAPER = ROOT / "web/assets/art/ui/title_paper_tex.png"
PREVIEW = ROOT / "tools/out_bld08_3d_moontown.png"
BOX = (3144, 871, 3748, 1351)
FINAL = (604, 480)
SS = 2
SIZE = (FINAL[0] * SS, FINAL[1] * SS)
INK = np.array((59, 50, 44), np.float32)
SEPIA = np.array((87, 68, 54), np.float32)
IVORY = (245, 236, 218)
BLUE = (114, 143, 164)
STONE = (230, 214, 184)
WOOD = (169, 110, 60)
GLASS = (67, 97, 120)


@dataclass(frozen=True)
class Face:
    vertices: np.ndarray
    color: tuple[int, int, int]
    group: int
    material: str
    strength: float = 1.0


class Model:
    def __init__(self) -> None:
        self.faces: list[Face] = []
        self.group = 0

    def add(self, points, color, material="plaster", group=None, strength=1.0):
        a = np.asarray(points, dtype=np.float64)
        if group is None:
            self.group += 1
            group = self.group
        if len(a) == 3:
            self.faces.append(Face(a, color, group, material, strength))
        else:
            for i in range(1, len(a) - 1):
                self.faces.append(Face(a[[0, i, i + 1]], color, group, material, strength))

    def box(self, x0, y0, z0, x1, y1, z1, front=IVORY, side=BLUE,
            top=STONE, material="plaster"):
        q = self.add
        q([(x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)], front, material)
        q([(x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)], side, material)
        q([(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)], top, material)
        q([(x0,y1,z0),(x1,y1,z0),(x1,y1,z1),(x0,y1,z1)], front, material)
        q([(x0,y0,z0),(x0,y1,z0),(x0,y1,z1),(x0,y0,z1)], side, material)

    def strip(self, a, b, width, color, material="detail", group=None):
        a, b = np.asarray(a, float), np.asarray(b, float)
        axis = b - a
        side = np.cross(axis, (0, 0, 1.0))
        if np.linalg.norm(side) < 1e-8:
            side = np.array((1.0, 0, 0))
        side *= width / (2 * np.linalg.norm(side))
        self.add((a-side, b-side, b+side, a+side), color, material, group)

    def cylinder(self, x, y, z0, z1, radius, color, n=12, material="wood"):
        for i in range(n):
            a, b = 2*math.pi*i/n, 2*math.pi*(i+1)/n
            p = lambda t,z: (x+radius*math.cos(t), y+radius*math.sin(t), z)
            shade = 0.88 + 0.12*math.cos((a+b)/2-.7)
            c = tuple(int(v*shade) for v in color)
            self.add((p(a,z0),p(b,z0),p(b,z1),p(a,z1)), c, material)
        self.add([(x+radius*math.cos(2*math.pi*i/n),
                   y+radius*math.sin(2*math.pi*i/n),z1) for i in range(n)],
                 color, material)

    def sphere(self, x,y,z,r,color, n=10, bands=5):
        for j in range(bands):
            t0, t1 = -math.pi/2+j*math.pi/bands, -math.pi/2+(j+1)*math.pi/bands
            for i in range(n):
                a,b = 2*math.pi*i/n,2*math.pi*(i+1)/n
                p=lambda t,u:(x+r*math.cos(u)*math.cos(t),
                              y+r*math.cos(u)*math.sin(t),z+r*math.sin(u))
                self.add((p(a,t0),p(b,t0),p(b,t1),p(a,t1)),color,"metal")


def hip_roof(m, x0,y0,x1,y1,eave,peak, courses=7):
    """Four planar slopes with individually shaded, world-space barrel tiles."""
    inset = min(x1-x0,y1-y0)/2
    a=np.array((x0,y0,eave)); b=np.array((x1,y0,eave))
    c=np.array((x1,y1,eave)); d=np.array((x0,y1,eave))
    r0=np.array((x0+inset,(y0+y1)/2,peak))
    r1=np.array((x1-inset,(y0+y1)/2,peak))
    facets=[(a,b,r1,r0),(d,c,r1,r0),(a,d,r0),(b,c,r1)]
    colors=((196,81,56),(182,71,47),(196,81,56),(182,71,47))
    palette=((196,81,56),(182,70,47),(207,98,70),(172,63,42))
    def roof_line(u,v,width,color,normal):
        axis=np.asarray(v)-u
        side=np.cross(normal,axis)
        side*=width/(2*np.linalg.norm(side))
        lift=normal*.018
        m.add((u-side+lift,v-side+lift,v+side+lift,u+side+lift),color,"tile")
    for k,(poly,col) in enumerate(zip(facets,colors)):
        m.add(poly,col,"roof")
        normal=np.cross(poly[1]-poly[0],poly[2]-poly[0])
        normal/=np.linalg.norm(normal)
        if normal[2]<0: normal=-normal
        # Bilinear coordinates also cover triangular hips by collapsing their
        # high edge to the tip. Every tile remains on its supporting plane.
        low0,low1=poly[:2]
        high0,high1=(poly[3],poly[2]) if len(poly)==4 else (poly[2],poly[2])
        columns=max(5,round(np.linalg.norm(low1-low0)*1.7))
        def point(s,t):
            return ((1-t)*((1-s)*low0+s*low1)
                    +t*((1-s)*high0+s*high1)+normal*.022)
        for j in range(courses):
            t0=j/courses; t1=(j+1)/courses
            for i in range(columns):
                s0=i/columns; s1=(i+1)/columns
                seed=(i*37+j*71+k*113) % 4
                tile=np.array(palette[seed],float)
                tile=np.clip(tile*(.91+.035*((i*17+j*13+k)%5)),0,255)
                p00,p10,p11,p01=(point(s0,t0),point(s1,t0),
                                  point(s1,t1),point(s0,t1))
                m.add((p00,p10,p11,p01),tuple(tile.astype(int)),"tile_fill")
                rib=point(s0+(s1-s0)*.18,t0),point(s0+(s1-s0)*.18,t1)
                roof_line(*rib,.013,tuple(np.clip(tile*1.20,0,255).astype(int)),normal)
                rib=point(s1-(s1-s0)*.12,t0),point(s1-(s1-s0)*.12,t1)
                roof_line(*rib,.012,tuple(np.clip(tile*.70,0,255).astype(int)),normal)
                roof_line(point(s0,t0),point(s1,t0),.016,(126,55,43),normal)
    for u,v in ((a,r0),(d,r0),(r0,r1),(r1,b),(r1,c)):
        m.strip(u+np.array((0,0,.026)),v+np.array((0,0,.026)),.072,
                (225,128,93),"ridge")
    for u,v in ((a,b),(b,c),(c,d),(d,a)):
        m.strip(u+np.array((0,0,.035)),v+np.array((0,0,.035)),.064,
                (126,62,45),"eave")


def front_arch(m,cx,y,z0,width,height):
    half=width/2; spring=z0+height-half
    # The door and its stone arch are separate vertical 3D surfaces.
    m.add([(cx-half,y,z0),(cx+half,y,z0),(cx+half,y,spring),
           (cx-half,y,spring)],(126,78,46),"door")
    n=16
    for i in range(n):
        a=math.pi*i/n; b=math.pi*(i+1)/n
        pt=lambda t,r:(cx-r*math.cos(t),y,spring+r*math.sin(t))
        m.add((pt(a,half),pt(b,half),pt(b,half+.145),pt(a,half+.145)),
              (238,225,201) if i%2 else (222,205,176),"stone")
        m.add((pt(a,half-.018),pt(b,half-.018),(cx,y,spring)),
              (164,103,56),"door")
    m.strip((cx,y-.028,z0),(cx,y-.028,spring+half*.96),.035,
            (63,53,45),"iron")
    for zz in (z0+.40,z0+.95,z0+1.48):
        m.strip((cx-half+.08,y-.035,zz),(cx+half-.08,y-.035,zz),
                .036,(62,53,48),"iron")
        for xx in (cx-half+.13,cx-.07,cx+.07,cx+half-.13):
            m.cylinder(xx,y-.042,zz-.015,zz+.015,.024,(204,167,91),8,"metal")
    # Anchor relief on the central keystone, in the same vertical plane.
    kz=spring+half+.068; ky=y-.055
    m.cylinder(cx,ky,kz-.055,kz+.052,.021,(68,59,48),8,"iron")
    m.strip((cx-.063,ky,kz+.014),(cx+.063,ky,kz+.014),.018,(68,59,48),"iron")
    m.strip((cx-.065,ky,kz-.055),(cx,ky,kz-.095),.016,(68,59,48),"iron")
    m.strip((cx,ky,kz-.095),(cx+.065,ky,kz-.055),.016,(68,59,48),"iron")


def side_window(m,y,z):
    x=6.215; w=.68; h=.83
    m.add([(x,y-w/2,z),(x,y+w/2,z),(x,y+w/2,z+h),(x,y-w/2,z+h)],
          GLASS,"glass")
    m.box(x-.025,y-w/2-.065,z-.055,x+.075,y+w/2+.065,z+.035,
          STONE,STONE,STONE,"stone")
    m.box(x-.025,y-w/2-.075,z+h-.035,x+.07,y+w/2+.075,z+h+.065,
          STONE,STONE,STONE,"stone")
    for yy in (y-w/2,y,y+w/2):
        m.strip((x+.06,yy,z),(x+.06,yy,z+h),.035,(243,229,203),"mullion")
    m.strip((x+.065,y-w/2,z+h*.51),(x+.065,y+w/2,z+h*.51),
            .034,(243,229,203),"mullion")
    m.box(x-.05,y-w/2-.12,z-.14,x+.20,y+w/2+.12,z-.025,
          STONE,STONE,STONE,"stone")


def crate(m,x,y,z,w=.47):
    m.box(x,y,z,x+w,y+w,z+w,(154,100,59),(129,83,52),(181,123,73),"wood")
    for xx in (x+.045,x+w-.045):
        m.strip((xx,y-.018,z+.04),(xx,y-.018,z+w-.04),.035,
                (86,60,43),"brace")
    m.strip((x+.06,y-.022,z+.05),(x+w-.06,y-.022,z+w-.05),
            .047,(211,148,82),"brace")
    m.strip((x+w-.06,y-.024,z+.05),(x+.06,y-.024,z+w-.05),
            .047,(210,145,79),"brace")


def barrel(m,x,y,z):
    m.cylinder(x,y,z,z+.55,.215,(139,86,51),16,"wood")
    for zz in (z+.09,z+.41):
        m.cylinder(x,y,zz,zz+.035,.228,(61,61,60),16,"iron")


def build_model():
    m=Model()
    # Base, walls, quoins, cornice and entrance steps.
    m.box(-.10,-.10,0,6.30,5.50,.19,(205,188,159),(178,179,177),STONE,"stone")
    m.box(0,0,.19,6.2,5.4,2.65,IVORY,BLUE,IVORY,"plaster")
    m.box(-.06,-.06,2.52,6.26,5.46,2.72,STONE,(186,190,188),STONE,"stone")
    for z in (.30,.73,1.16,1.59,2.02,2.44):
        m.box(-.035,-.075,z,.22,.045,min(z+.24,2.58),STONE,STONE,STONE,"quoin")
        m.box(6.16,-.075,z,6.27,.23,min(z+.24,2.58),STONE,STONE,STONE,"quoin")
    m.box(2.22,-.53,.02,4.22,.03,.15,STONE,STONE,STONE,"stone")
    m.box(2.36,-.35,.15,4.08,.03,.27,STONE,STONE,STONE,"stone")
    m.box(2.51,-.18,.27,3.93,.04,.38,STONE,STONE,STONE,"stone")
    front_arch(m,3.22,-.052,.25,1.16,1.88)
    for y in (1.10,2.72,4.34):
        side_window(m,y,1.03)
    hip_roof(m,-.23,-.20,6.43,5.60,2.72,4.35)
    # Cupola rises through the roof and has its own true hip roof.
    cupola_x0, cupola_y0, cupola_roof_peak = 2.55, 1.77, 5.55
    cupola_yc = 2.36
    m.box(cupola_x0,1.77,3.55,3.73,2.95,4.75,IVORY,BLUE,STONE,"plaster")
    m.box(2.48,1.70,4.69,3.80,3.02,4.81,STONE,STONE,STONE,"stone")
    hip_roof(m,2.40,1.63,3.88,3.09,4.81,cupola_roof_peak,4)
    assert cupola_roof_peak > 4.35
    assert abs(3.14-(2.40+3.88)/2)<1e-9
    assert abs(cupola_yc-(1.63+3.09)/2)<1e-9
    # Collar touches the peak; there is no stem through the roof.
    m.cylinder(3.14,cupola_yc,cupola_roof_peak,cupola_roof_peak+.045,
               .075,(171,126,57),12,"metal")
    m.sphere(3.14,cupola_yc,cupola_roof_peak+.105,.07,(202,160,70),16,8)
    # The dial lies flat on the visible y-min cupola face.
    dial_y, cx, cz, rr = cupola_y0-.012, 3.14, 4.40, .25
    def clock_line(a,b,width,color):
        dx,dz=b[0]-a[0],b[2]-a[2]
        length=math.hypot(dx,dz)
        sx,sz=-dz*width/(2*length),dx*width/(2*length)
        m.add(((a[0]-sx,a[1],a[2]-sz),(b[0]-sx,b[1],b[2]-sz),
               (b[0]+sx,b[1],b[2]+sz),(a[0]+sx,a[1],a[2]+sz)),
              color,"clockmark")
    n=32
    for i in range(n):
        a,b=2*math.pi*i/n,2*math.pi*(i+1)/n
        p=lambda t,r,y=dial_y:(cx+r*math.sin(t),y,cz+r*math.cos(t))
        m.add((p(a,0),p(a,rr),p(b,rr)),(239,224,190),"clock")
        m.add((p(a,rr+.012,dial_y-.008),p(b,rr+.012,dial_y-.008),
               p(b,rr-.008,dial_y-.008),p(a,rr-.008,dial_y-.008)),
              (82,66,51),"clockmark")
    for i in range(12):
        t=2*math.pi*i/12
        p=lambda r:(cx+r*math.sin(t),dial_y-.015,cz+r*math.cos(t))
        clock_line(p(.18),p(.215),.016,(66,54,46))
    hand_y=cupola_y0-.025
    clock_line((cx,hand_y,cz),(cx+.13,hand_y,cz+.08),.019,(61,49,41))
    clock_line((cx,hand_y,cz),(cx-.04,hand_y,cz+.17),.018,(61,49,41))
    for x,y,z in ((.55,-.63,.10),(1.10,-.45,.10),(1.47,-.57,.10)):
        crate(m,x,y,z)
    for x,y in ((5.73,-.47),(6.42,.33)):
        barrel(m,x,y,.08)
    return m


def projection(vertices):
    """Affine, 2:1 slopes: +X down-right, +Y up-right, +Z vertically up."""
    v=np.asarray(vertices,float)
    return np.stack((v[...,0]+v[...,1],
                     .5*(v[...,0]-v[...,1])-v[...,2]),axis=-1)


def verify_eaves(scale, offset):
    """Check the four equal-height eaves in final screen coordinates."""
    eave_z=2.72
    corners=np.array(((-.23,-.20,eave_z),(6.43,-.20,eave_z),
                      (6.43,5.60,eave_z),(-.23,5.60,eave_z)))
    assert np.all(corners[:,2]==eave_z)
    projected=projection(corners)*scale+offset
    left,front,right,back=projected
    front_slope=(front[1]-left[1])/(front[0]-left[0])
    right_slope=(front[1]-right[1])/(right[0]-front[0])
    assert abs(front_slope-.5)<.01 and abs(right_slope-.5)<.01
    for label,xy in zip(("left","front","right","back"),projected):
        print(f"eave {label}: ({xy[0]:.6f}, {xy[1]:.6f})")
    print(f"eave slopes: front={front_slope:.9f}, right={right_slope:.9f}; "
          f"angular error={max(abs(math.atan(front_slope)-math.atan(.5)),abs(math.atan(right_slope)-math.atan(.5)))*180/math.pi:.8f} degrees")


def camera(faces):
    all_v=np.concatenate([f.vertices for f in faces])
    p=projection(all_v)
    lo=p.min(axis=0); hi=p.max(axis=0)
    margin=8*SS
    scale=min((SIZE[0]-2*margin)/(hi[0]-lo[0]),
              (SIZE[1]-2*margin)/(hi[1]-lo[1]))
    offset=np.array(((SIZE[0]-scale*(hi[0]-lo[0]))/2-scale*lo[0],
                     SIZE[1]-margin-scale*hi[1]))
    return scale,offset


def paper_field():
    if not PAPER.exists():
        return np.full((SIZE[1],SIZE[0]),.5,np.float32)
    src=Image.open(PAPER).convert('L').resize(SIZE,Image.Resampling.BILINEAR)
    g=np.asarray(src,np.float32)/255
    return cv2.GaussianBlur(g,(0,0),.65)


def render(model):
    w,h=SIZE; scale,offset=camera(model.faces)
    depth=np.full((h,w),-np.inf,np.float32)
    ids=np.zeros((h,w),np.int32)
    normals=np.zeros((h,w,3),np.float32)
    color=np.zeros((h,w,3),np.float32)
    grain=paper_field()
    rng=np.random.default_rng(80408)
    coarse=cv2.resize(rng.uniform(-1,1,(29,37)).astype(np.float32),(w,h),
                      interpolation=cv2.INTER_CUBIC)
    fine=cv2.resize(rng.uniform(-1,1,(97,121)).astype(np.float32),(w,h),
                    interpolation=cv2.INTER_CUBIC)
    yy,xx=np.indices((h,w),dtype=np.float32)
    # A single 3D viewing direction determines both depth and surface normals.
    view=np.array((.5,-.5,1.0),np.float64)
    view/=np.linalg.norm(view)
    for f in model.faces:
        v=f.vertices; uv=projection(v)*scale+offset
        area=(uv[1,0]-uv[0,0])*(uv[2,1]-uv[0,1])-(uv[1,1]-uv[0,1])*(uv[2,0]-uv[0,0])
        if abs(area)<1e-7: continue
        x0=max(0,int(np.floor(uv[:,0].min()))); x1=min(w,int(np.ceil(uv[:,0].max()))+1)
        y0=max(0,int(np.floor(uv[:,1].min()))); y1=min(h,int(np.ceil(uv[:,1].max()))+1)
        if x0>=x1 or y0>=y1: continue
        px=xx[y0:y1,x0:x1]+.5; py=yy[y0:y1,x0:x1]+.5
        a=((uv[1,0]-px)*(uv[2,1]-py)-(uv[1,1]-py)*(uv[2,0]-px))/area
        b=((uv[2,0]-px)*(uv[0,1]-py)-(uv[2,1]-py)*(uv[0,0]-px))/area
        c=1-a-b
        mask=(a>=-1e-6)&(b>=-1e-6)&(c>=-1e-6)
        if not mask.any(): continue
        z3=v@view; dz=a*z3[0]+b*z3[1]+c*z3[2]
        old=depth[y0:y1,x0:x1]
        mask &= dz>old+1e-5
        if not mask.any(): continue
        n=np.cross(v[1]-v[0],v[2]-v[0]); n/=max(np.linalg.norm(n),1e-10)
        if n@view<0: n=-n
        g=grain[y0:y1,x0:x1]-.5
        wash=(coarse[y0:y1,x0:x1]*3.8+fine[y0:y1,x0:x1]*1.7
              +g*8.0)
        base=np.asarray(f.color,np.float32)
        if f.material=="plaster":
            varied=base[None,None,:]+wash[...,None]
            if base[2]>base[0]:
                # Slate wall: vertical wash, sun bounce at the foundation.
                varied += (2.2*np.sin(px/scale*8.1)+1.4*np.sin(px/scale*17.3))[...,None]
                varied += np.clip((py/h-.57)*24,0,9)[...,None]*np.array((1,.68,.24))
            else:
                # Antique ivory: ochre weathering and a narrow eave AO band.
                world_z=a*v[0,2]+b*v[1,2]+c*v[2,2]
                varied += np.clip((.80-world_z)*4.5,0,5)[...,None]*np.array((1,.68,.15))
                varied -= np.clip((world_z-2.30)*23,0,8)[...,None]
        elif f.material in ("roof","tile_fill","tile"):
            varied=base[None,None,:]+g[...,None]*7+fine[y0:y1,x0:x1][...,None]*2
        else:
            varied=base[None,None,:]+g[...,None]*5
        color[y0:y1,x0:x1][mask]=np.clip(varied,0,255)[mask]
        normals[y0:y1,x0:x1][mask]=n
        ids[y0:y1,x0:x1][mask]=f.group
        old[mask]=dz[mask]
    # Matte foliage is built from overlapping smooth 3D-centered discs. A
    # single group gives only its organic outer silhouette an ink contour.
    foliage=np.zeros((h,w),np.uint8)
    for i in range(27):
        t=2.399963229728653*i
        radius=math.sqrt((i+.5)/27)
        wx=6.39+.39*radius*math.cos(t)
        wy=5.13+.31*radius*math.sin(t)
        wz=.51+.28*(1-radius)+.065*math.sin(i*1.9)
        xy=projection(np.array((wx,wy,wz)))*scale+offset
        rr=round(scale*(.10+.105*(1-radius)))
        cx,cy=map(lambda q:int(round(q)),xy)
        cv2.circle(foliage,(cx,cy),max(2,rr),i%3+1,-1,cv2.LINE_AA)
    foliage_colors=np.array(((58,76,54),(88,112,75),(119,143,99)),np.float32)
    fm=foliage>0
    color[fm]=foliage_colors[foliage[fm]-1]
    normals[fm]=np.array((.42,-.42,.80),np.float32)
    ids[fm]=model.group+1
    alpha=(ids>0).astype(np.uint8)*255
    # Face-ID and depth discontinuities make the ink follow the rasterized solid.
    outside=cv2.morphologyEx(alpha,cv2.MORPH_GRADIENT,np.ones((5,5),np.uint8))>0
    inner=np.zeros((h,w),bool)
    tile_ids=np.zeros(model.group+2,bool)
    for face in model.faces:
        if face.material in ("tile","tile_fill","quoin"):
            tile_ids[face.group]=True
    fine_ink=np.zeros((h,w),bool)
    for axis in (0,1):
        if axis==0:
            first,second=ids[1:,:],ids[:-1,:]
            da,db=depth[1:,:],depth[:-1,:]
            target=inner[1:,:]
            fine_target=fine_ink[1:,:]
        else:
            first,second=ids[:,1:],ids[:,:-1]
            da,db=depth[:,1:],depth[:,:-1]
            target=inner[:,1:]
            fine_target=fine_ink[:,1:]
        valid=(first>0)&(second>0)&(first!=second)
        delta=np.zeros_like(da)
        np.subtract(da,db,out=delta,where=valid & np.isfinite(da) & np.isfinite(db))
        edge=valid & (np.abs(delta)>.018)
        fine_target |= edge & (tile_ids[first] | tile_ids[second])
        target |= edge
    major=cv2.dilate((inner & ~fine_ink).astype(np.uint8),
                     np.ones((3,3),np.uint8))>0
    minor=(cv2.dilate(fine_ink.astype(np.uint8),
                      np.ones((2,2),np.uint8))>0) & ~major
    color[major]=color[major]*.28+INK*.72
    color[minor]=color[minor]*.35+SEPIA*.65
    color[outside & (alpha>0)]=INK
    # Normal map: positive XYZ world normal, softly biased 55% toward neutral.
    encoded=(normals*.5+.5)*255
    encoded=np.clip(encoded*.45+np.array((128,128,255))*.55,0,255).astype(np.uint8)
    encoded[alpha==0]=0
    rgba=np.dstack((np.clip(color,0,255).astype(np.uint8),alpha))
    nrgb=np.dstack((encoded,alpha))
    out=Image.fromarray(rgba,'RGBA').resize(FINAL,Image.Resampling.LANCZOS)
    nrm=Image.fromarray(nrgb,'RGBA').resize(FINAL,Image.Resampling.LANCZOS)
    return out,nrm


def paste_exact(path,patch):
    if not path.exists():
        raise FileNotFoundError(path)
    with Image.open(path) as source:
        atlas=source.convert('RGBA')
    if atlas.width<BOX[2] or atlas.height<BOX[3]:
        raise ValueError(f"Atlas too small for {BOX}: {atlas.size}")
    atlas.paste(patch,BOX[:2])
    atlas.save(path)


def main():
    started=time.perf_counter()
    model=build_model()
    verify_eaves(*camera(model.faces))
    color,normal=render(model)
    if color.size!=FINAL or normal.size!=FINAL:
        raise AssertionError("Unexpected patch size")
    # Finish all rendering before either source atlas is touched.
    paste_exact(ATLAS,color)
    paste_exact(NORMAL_ATLAS,normal)
    background=Image.new('RGBA',FINAL,(239,227,202,255))
    background.alpha_composite(color)
    background.save(PREVIEW)
    opaque=int(np.count_nonzero(np.asarray(color.getchannel('A'))==255))
    print(f"bld_08: {time.perf_counter()-started:.3f}s; opaque pixels={opaque}; preview={PREVIEW}")


if __name__=='__main__':
    main()
