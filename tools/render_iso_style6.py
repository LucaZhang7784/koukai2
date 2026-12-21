"""Mughal / Indian coastal port orthographic building blueprints.

Run from the repository root: python tools/render_iso_style6.py
The shared rasterizer projects both ground axes at exactly atan(1/2).
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image

from render_iso_bld import Scene, fit_scene, render, validate

OUT = Path(__file__).resolve().parents[1] / "_tmp_3d_s6"
RED = (178, 86, 63)
DEEP_RED = (137, 57, 45)
OCHRE = (207, 162, 104)
PALE = (226, 197, 153)
MARBLE = (234, 228, 218)
WHITE = (247, 241, 231)
GOLD = (212, 166, 63)
BRASS = (169, 119, 48)
WOOD = (111, 69, 43)
DARK = (52, 43, 39)
AMBER = (237, 159, 70)
SAFFRON = (222, 128, 43)
CRIMSON = (158, 48, 48)
TURQUOISE = (39, 136, 139)
SPICE = ((191, 68, 39), (217, 148, 45), (137, 77, 43),
         (85, 111, 64), (171, 91, 49))


def beam(s, a, b, radius=.035, color=WOOD, material="wood"):
    """A real narrow rectangular spar along any 3D vector."""
    d = tuple(b[k] - a[k] for k in range(3))
    length = math.sqrt(sum(v*v for v in d))
    if length < 1e-9:
        return
    u = tuple(v/length for v in d)
    ref = (0, 0, 1) if abs(u[2]) < .9 else (0, 1, 0)
    cross = lambda v, w: (v[1]*w[2]-v[2]*w[1],
                          v[2]*w[0]-v[0]*w[2],
                          v[0]*w[1]-v[1]*w[0])
    v = cross(u, ref)
    norm = math.sqrt(sum(q*q for q in v))
    v = tuple(radius*q/norm for q in v)
    w = cross(u, v)
    offsets = [tuple(i*v[k]+j*w[k] for k in range(3))
               for i, j in ((-1,-1),(1,-1),(1,1),(-1,1))]
    add = lambda p, q: tuple(p[k]+q[k] for k in range(3))
    for i in range(4):
        j = (i+1) % 4
        s.quad(add(a,offsets[i]),add(a,offsets[j]),
               add(b,offsets[j]),add(b,offsets[i]),color,material)


def lotus_dome(s, center, rx, ry, z, height, fluted=True):
    """Bulbous Makrana marble shell with a narrow lotus crown and brass finial."""
    x, y = center
    n, bands = 40, 14
    def level(t):
        t = min(1.0, max(0.0, t))
        base = max(0.0, 1.0-t)
        radius = max(.009, base**.72*(1+.38*math.sin(math.pi*t)))
        return radius, z+height*(t-.06*math.sin(math.pi*t))
    for j in range(bands):
        r0,z0 = level(j/bands)
        r1,z1 = level((j+1)/bands)
        for i in range(n):
            a,b = 2*math.pi*i/n,2*math.pi*(i+1)/n
            p = lambda r,angle,zz:(x+rx*r*math.cos(angle),
                                   y+ry*r*math.sin(angle),zz)
            tone = MARBLE if i%5 else WHITE
            s.quad(p(r0,a,z0),p(r0,b,z0),p(r1,b,z1),p(r1,a,z1),
                   tone,"stone")
    if fluted:
        for i in range(0,n,5):
            a = 2*math.pi*i/n
            previous = None
            for j in range(bands+1):
                r,zz = level(j/bands)
                point = (x+rx*r*1.01*math.cos(a),
                         y+ry*r*1.01*math.sin(a),zz+.012)
                if previous is not None:
                    beam(s,previous,point,.012,PALE,"stone")
                previous = point
    s.prism(center,.11,.11,z+height,z+height+.12,GOLD,12,"metal")
    beam(s,(x,y,z+height+.11),(x,y,z+height+.48),.035,GOLD,"metal")
    s.prism(center,.075,.075,z+height+.42,z+height+.54,GOLD,12,"metal")


def cusped_arch(s, wall, pos, z, width, height, plane, color=DARK,
                border=MARBLE, material="stone", lobes=7):
    """Filled recessed opening plus a scalloped raised frame on a visible face."""
    if wall not in ("front","side"):
        raise ValueError(wall)
    half = width/2
    spring = z+height-width*.49
    face = plane+.015
    def point(u,zz,offset=0):
        return (pos+u,face+offset,zz) if wall=="front" else (face+offset,pos+u,zz)
    s.quad(point(-half,z),point(half,z),point(half,spring),
           point(-half,spring),color,material)
    def curve(t):
        t = min(1.0,max(0.0,t))
        angle = math.pi*t
        u = -half*math.cos(angle)
        zz = spring+half*.98*math.sin(angle)
        zz += .055*math.sin(lobes*angle)**2*math.sin(angle)
        return point(u,zz)
    previous = curve(0)
    for i in range(1,49):
        current = curve(i/48)
        s.tri(point(0,spring),previous,current,color,material)
        beam(s,previous,current,.037,border)
        previous = current
    for u in (-half,half):
        beam(s,point(u,z),point(u,spring),.042,border)


def jali(s, wall, pos, z, width=.64, height=.83, plane=None):
    plane = (s.fh-.30 if wall=="front" else s.fw-.30) if plane is None else plane
    cusped_arch(s,wall,pos,z,width,height,plane,AMBER,RED,"glass")
    if wall=="front":
        a=lambda u,zz:(pos+u,plane+.065,zz)
    else:
        a=lambda u,zz:(plane+.065,pos+u,zz)
    for i in (-2,-1,0,1,2):
        u=i*width/7
        beam(s,a(u,z+.08),a(u,z+height*.69),.017,DEEP_RED)
    for j in (1,2,3):
        zz=z+j*height/5
        beam(s,a(-width*.38,zz),a(width*.38,zz),.016,DEEP_RED)


def chhajja(s,x0,y0,x1,y1,z,color=MARBLE):
    """Broad carved horizontal eave with visible brackets."""
    s.box(x0,y0,z,x1,y1,z+.13,color)
    for x in (x0+.28,(x0+x1)/2,x1-.28):
        beam(s,(x,y1-.13,z-.23),(x,y1-.13,z+.025),.035,PALE)
    for y in (y0+.28,y1-.28):
        beam(s,(x1-.13,y,z-.23),(x1-.13,y,z+.025),.035,PALE)


def parapet(s,x0,y0,x1,y1,z,color=RED):
    """Crenellated roof edge, leaving an open flat terrace."""
    s.box(x0,y0,z-.12,x1,y1,z,color)
    thick=.16
    for a,b,c,d in ((x0,y0,x1,y0+thick),(x0,y1-thick,x1,y1),
                    (x0,y0,x0+thick,y1),(x1-thick,y0,x1,y1)):
        s.box(a,b,z,c,d,z+.27,color)
    for i in range(math.ceil((x1-x0)/.56)):
        x=x0+i*.56
        if x+.23<x1:
            for y in (y0,y1-thick):
                s.box(x,y,z+.27,x+.23,y+thick,z+.48,color)
    for i in range(math.ceil((y1-y0)/.56)):
        y=y0+i*.56
        if y+.23<y1:
            for x in (x0,x1-thick):
                s.box(x,y,z+.27,x+thick,y+.23,z+.48,color)


def plinth(s,fw,fh,level=.46):
    s.box(0,0,0,fw,fh,.24,OCHRE)
    s.box(.12,.12,.24,fw-.12,fh-.12,level,MARBLE)


def shell(s,fw,fh,height,lower=RED,upper=None):
    plinth(s,fw,fh)
    s.box(.31,.31,.46,fw-.31,fh-.31,1.98 if upper is not None else height,lower)
    if upper is not None:
        s.box(.31,.31,1.98,fw-.31,fh-.31,height,upper)
        s.box(.29,fh-.37,1.93,fw-.29,fh-.22,2.04,MARBLE)
    chhajja(s,.17,fh-.52,fw-.17,fh+.08,height-.27)
    parapet(s,.24,.24,fw-.24,fh-.24,height+.03,lower)


def steps(s,pos,wall_y,width=1.8):
    for i in range(3):
        y0=wall_y+.08+i*.20
        s.box(pos-width/2-i*.10,y0,.18+i*.09,
              pos+width/2+i*.10,y0+.32,.28+i*.09,MARBLE)


def portal(s,pos,plane,width=1.6,height=2.6,project=.24):
    """Carved projecting pishtaq, with a deep dark entrance."""
    z=.46
    face=plane+project
    s.box(pos-width*.66,plane-.20,z,pos+width*.66,face+.02,
          z+height+.43,MARBLE)
    s.box(pos-width*.55,face+.025,z+.02,pos+width*.55,face+.055,
          z+height+.29,RED)
    cusped_arch(s,"front",pos,z,width,height,face+.06,DARK,WHITE)
    for x in (pos-width*.57,pos+width*.57):
        beam(s,(x,face+.10,z),(x,face+.10,z+height+.24),.035,PALE)
    s.box(pos-width*.69,face-.03,z+height+.37,
          pos+width*.69,face+.20,z+height+.48,MARBLE)
    steps(s,pos,face+.08,width*.70)


def chhatri(s,center,z,r=.71):
    """Open four-column rooftop pavilion, wide chhajja and lotus cap."""
    x,y=center
    s.prism(center,r*.92,r*.92,z,z+.14,MARBLE,8)
    for dx in (-r*.54,r*.54):
        for dy in (-r*.54,r*.54):
            s.prism((x+dx,y+dy),.075,.075,z+.14,z+.91,MARBLE,8)
    s.prism(center,r*1.04,r*1.04,z+.90,z+1.04,MARBLE,16)
    for i in range(16):
        a,b=2*math.pi*i/16,2*math.pi*(i+1)/16
        s.tri((x+r*1.04*math.cos(a),y+r*1.04*math.sin(a),z+1.04),
              (x+r*1.04*math.cos(b),y+r*1.04*math.sin(b),z+1.04),
              (x,y,z+1.31),PALE)
    lotus_dome(s,center,r*.60,r*.60,z+1.27,.54,False)


def lantern(s,x,y,z=.5):
    s.prism((x,y),.11,.11,z,z+.38,BRASS,8,"metal")
    s.prism((x,y),.09,.09,z+.07,z+.31,AMBER,8,"glass")
    s.prism((x,y),.15,.15,z+.38,z+.48,GOLD,8,"metal")


def jar(s,x,y,z=.46,color=BRASS):
    s.prism((x,y),.21,.21,z,z+.39,color,16,"metal")
    s.prism((x,y),.15,.15,z+.36,z+.44,GOLD,16,"metal")


def sack(s,x,y,z=.46,color=SPICE[0]):
    s.prism((x,y),.29,.23,z,z+.27,(130,91,54),12,"cloth")
    s.dome((x,y),.26,.21,z+.22,.22,color,16,5)


def barrel(s,x,y,z=.46):
    s.prism((x,y),.25,.25,z,z+.51,WOOD,16,"wood")
    for zz in (z+.08,z+.42):
        s.prism((x,y),.255,.255,zz,zz+.035,BRASS,16,"metal")


def woven_awning(s,pos,width,z,projection=.83,
                 colors=(SAFFRON,CRIMSON,TURQUOISE)):
    front=s.fh-.23
    for i in range(12):
        a=pos-width/2+i*width/12
        b=pos-width/2+(i+1)*width/12
        col=colors[i%len(colors)]
        s.quad((a,front,z),(b,front,z),
               (b,front+projection,z-.43),
               (a,front+projection,z-.43),col,"cloth")
        s.quad((a,front+projection,z-.43),
               (b,front+projection,z-.43),
               (b,front+projection,z-.53),
               (a,front+projection,z-.53),col,"cloth")


def barrel_vault(s,x0,y0,x1,y1,z,rise,color=RED,converge=0.0,far_drop=0.0):
    for i in range(24):
        a,b=math.pi*i/24,math.pi*(i+1)/24
        q=lambda x,t:(x+converge*(x1-x0) if x==x0 else x,
                       (y0+y1)/2+(y1-y0)/2*math.cos(t)*(1-converge if x==x0 else 1),
                       z+rise*math.sin(t)-(far_drop*rise if x==x0 else 0))
        s.quad(q(x0,a),q(x1,a),q(x1,b),q(x0,b),color)


def jharokha(s,wall,pos,z,width=1.2):
    """A carved projecting bay whose lattice is outside the wall plane."""
    if wall=="front":
        x0,x1=pos-width/2,pos+width/2
        y0,y1=s.fh-.28,s.fh+.34
    else:
        x0,x1=s.fw-.28,s.fw+.34
        y0,y1=pos-width/2,pos+width/2
    s.box(x0-.08,y0-.08,z-.09,x1+.08,y1+.08,z+.03,MARBLE)
    s.box(x0-.16,y0-.16,z+.91,x1+.16,y1+.16,z+1.08,MARBLE)
    for x in (x0,x1):
        for y in (y0,y1):
            beam(s,(x,y,z),(x,y,z+.92),.05,RED)
    if wall=="front":
        jali(s,"front",pos,z+.07,width*.78,.77,y1+.015)
    else:
        jali(s,"side",pos,z+.07,width*.78,.77,x1+.015)


def church(s):
    shell(s,9,7,4.02,RED)
    portal(s,4.5,6.69,2.12,3.05,.35)
    for x in (1.4,7.6):
        jali(s,"front",x,1.38,.75,1.16,6.69)
    for y in (1.35,3.5,5.65):
        jali(s,"side",y,1.40,.63,1.12,8.69)
    s.prism((4.5,3.22),1.74,1.74,4.06,4.69,MARBLE,16)
    lotus_dome(s,(4.5,3.22),1.95,1.95,4.69,2.06)
    for x in (1.28,7.72):
        chhatri(s,(x,2.82),4.10,.72)
    for x in (2.0,7.0):
        lantern(s,x,7.27,.46)


def shipyard(s):
    plinth(s,9,6)
    # Only a rear wall: both the front and the left workshop bay stay open.
    s.box(.38,.32,.46,5.82,.51,2.92,RED)
    for x in (.45,3.15,5.78):
        for y in (.48,5.70):
            s.prism((x,y),.14,.14,.46,3.02,OCHRE,8)
    for y in (.48,5.70):
        beam(s,(.45,y,3.04),(5.78,y,3.04),.11,WOOD)
    barrel_vault(s,.27,.28,6.10,5.90,3.05,.86,RED,converge=.025,far_drop=.018)
    for y in (1.10,1.88,2.66,3.44,4.22,5.0):
        previous=None
        for i in range(17):
            t=min(1.0,max(0.0,i/16))
            a=math.pi*t
            point=(3.12+1.55*math.cos(a),y,.78+.72*math.sin(a))
            if previous is not None:
                beam(s,previous,point,.055,WOOD)
            previous=point
    beam(s,(3.12,.80,.72),(3.12,5.30,.72),.11,WOOD)
    # Small arched annex at the right; its front opening is genuinely recessed.
    s.box(6.05,.38,.46,8.67,5.66,3.08,OCHRE)
    cusped_arch(s,"front",7.35,.46,1.55,2.07,5.68,DARK,MARBLE)
    barrel_vault(s,5.96,.30,8.78,5.78,3.08,.63,RED,converge=.025,far_drop=.018)
    # The hoist is planted on a visible stone pad outside the annex plane.
    s.box(5.88,5.86,.46,6.64,6.54,.64,MARBLE)
    beam(s,(6.23,6.18,.64),(6.23,6.18,3.55),.105,WOOD)
    beam(s,(6.23,6.18,3.53),(8.20,6.18,3.28),.085,WOOD)
    beam(s,(6.23,6.18,2.60),(8.20,6.18,3.28),.05,WOOD)
    beam(s,(8.20,6.18,3.28),(8.20,6.18,2.15),.023,BRASS,"metal")
    s.prism((8.20,6.18),.12,.12,2.05,2.17,GOLD,8,"metal")


def bank(s):
    shell(s,8,6,4.15,RED)
    portal(s,4,5.68,1.73,2.77,.36)
    for x in (1.12,2.18,5.82,6.88):
        jali(s,"front",x,2.68,.48,.71,5.69)
    for y in (1.35,3.0,4.65):
        jali(s,"side",y,2.63,.5,.70,7.69)
    for x in (1.05,6.95):
        s.prism((x,1.02),.48,.48,4.18,4.42,MARBLE,12)
        lotus_dome(s,(x,1.02),.54,.54,4.42,.67,False)
    for x in (2.70,5.30):
        lantern(s,x,6.26,1.72)


def inn(s):
    shell(s,8,6,3.65,RED,OCHRE)
    portal(s,4,5.68,1.42,2.04,.22)
    for x in (1.22,6.78):
        jali(s,"front",x,1.05,.63,.83,5.69)
    for y in (1.2,3.0,4.8):
        jali(s,"side",y,1.08,.60,.81,7.69)
    jharokha(s,"front",2.10,2.32,1.24)
    jharokha(s,"front",5.90,2.32,1.24)
    jharokha(s,"side",3.25,2.32,1.22)
    chhajja(s,.17,5.49,7.83,6.16,3.47)
    for x in (1.0,7.0):
        s.dome((x,1.0),.23,.23,3.71,.26,MARBLE,16,5)
        s.prism((x,1.0),.09,.09,3.91,4.18,GOLD,8,"metal")


def market(s):
    plinth(s,8,6)
    # Backing wall lies behind the open arcades and all market goods.
    s.box(.30,.29,.46,7.70,.48,3.15,RED)
    for x in (.38,2.18,4.0,5.82,7.62):
        s.prism((x,5.62),.15,.15,.46,3.08,OCHRE,8)
    for x in (.38,7.62):
        s.prism((x,.49),.15,.15,.46,3.08,OCHRE,8)
    for i in range(4):
        x=.38+1.81*i
        a=(x,5.67,2.15)
        b=(x+1.81,5.67,2.15)
        beam(s,a,(x+.91,5.67,3.10),.085,MARBLE)
        beam(s,(x+.91,5.67,3.10),b,.085,MARBLE)
    chhajja(s,.20,.25,7.80,5.88,3.13,OCHRE)
    parapet(s,.23,.25,7.77,5.77,3.30,RED)
    woven_awning(s,4,6.90,3.11)
    for x,col in ((1.05,SPICE[0]),(1.53,SPICE[1]),(2.70,SPICE[2]),
                  (4.10,SPICE[3]),(5.45,SPICE[4]),(6.70,SPICE[1])):
        sack(s,x,4.55,.46,col)
    for x in (3.20,6.16):
        jar(s,x,5.02,.46,GOLD)


def office(s):
    shell(s,8,6,3.69,OCHRE)
    # Shaded three-arch hall is a projecting open colonnade.
    s.box(1.11,5.72,.46,6.89,6.28,.58,MARBLE)
    for x in (1.22,3.06,4.94,6.78):
        s.prism((x,6.16),.12,.12,.58,2.84,MARBLE,8)
    for x in (2.14,4.0,5.86):
        cusped_arch(s,"front",x,.58,1.57,2.18,5.70,DARK,MARBLE)
    chhajja(s,1.02,5.64,6.98,6.47,2.92)
    steps(s,4,6.42,1.30)
    s.prism((4,2.67),1.32,1.32,3.75,4.25,MARBLE,16)
    lotus_dome(s,(4,2.67),1.47,1.47,4.25,1.46)
    for x in (1.08,6.92):
        chhatri(s,(x,2.22),3.76,.65)
    for x in (1.01,6.99):
        lantern(s,x,6.49,1.50)


def tavern(s):
    shell(s,8,6,3.45,OCHRE,RED)
    portal(s,3.77,5.68,1.29,1.96,.18)
    for x in (1.32,6.48):
        cusped_arch(s,"front",x,.52,.88,1.43,5.69,DARK,MARBLE)
    for x in (1.25,3.72,6.30):
        jali(s,"front",x,2.38,.69,.77,5.69)
    for y in (1.27,3.12,4.85):
        jali(s,"side",y,2.37,.63,.78,7.69)
    chhajja(s,.17,5.42,7.83,6.22,3.28)
    chhatri(s,(6.63,1.40),3.53,.66)
    for x in (2.55,5.13):
        jar(s,x,6.41,.46,BRASS)


def wharf(s):
    shell(s,7,6,3.56,RED)
    # Recessed cargo bay: backing is behind the goods at y=5.8.
    s.box(1.76,5.72,.48,5.24,5.88,2.85,DARK)
    portal(s,3.5,5.69,3.20,2.67,.08)
    for x,y in ((2.36,5.89),(3.03,5.94),(4.38,5.91)):
        sack(s,x,y,.47,SPICE[int(x)%len(SPICE)])
    for x,y in ((3.72,5.89),(4.91,6.27)):
        barrel(s,x,y)
    for y in (1.25,3.05,4.83):
        jali(s,"side",y,1.67,.58,.72,6.69)
    chhatri(s,(5.77,1.13),3.64,.68)


def fortune(s):
    plinth(s,7,5)
    # Eight-sided pavilion, with shallow inset jali panels on visible sides.
    s.prism((3.5,2.37),2.18,1.85,.46,3.04,OCHRE,8)
    jali(s,"front",3.5,1.09,.66,1.26,2.37+1.85*math.cos(math.pi/8))
    jali(s,"side",2.37,1.10,.60,1.22,3.5+2.18*math.cos(math.pi/8))
    s.prism((3.5,2.37),2.32,1.99,3.04,3.19,MARBLE,8)
    s.prism((3.5,2.37),1.70,1.70,3.19,3.57,MARBLE,8)
    lotus_dome(s,(3.5,2.37),1.79,1.79,3.57,1.63)
    for x in (1.17,5.83):
        lantern(s,x,5.35,.46)
    steps(s,3.5,4.48,1.38)


def palm(s,x,y,z=.46):
    s.prism((x,y),.22,.22,z,z+.35,RED,12)
    beam(s,(x,y,z+.32),(x,y,z+1.58),.055,WOOD)
    for i in range(8):
        a=2*math.pi*i/8
        tip=(x+.66*math.cos(a),y+.66*math.sin(a),z+1.06)
        mid=(x+.36*math.cos(a),y+.36*math.sin(a),z+1.72)
        beam(s,(x,y,z+1.57),mid,.055,(64,112,70),"cloth")
        beam(s,mid,tip,.045,(64,112,70),"cloth")


def house_res(s):
    shell(s,7,5,3.37,OCHRE,RED)
    portal(s,3.08,4.68,1.20,1.81,.17)
    jharokha(s,"front",5.35,2.06,1.18)
    for x in (1.20,5.85):
        jali(s,"front",x,.88,.59,.87,4.69)
    for y in (1.12,3.30):
        jali(s,"side",y,1.00,.56,.82,6.69)
    chhajja(s,.18,4.41,6.82,5.17,3.20)
    # This pot lies beyond the right wall plane, on the outside stone apron.
    s.box(6.69,4.76,.18,7.45,5.49,.46,MARBLE)
    palm(s,7.09,5.10)


def itemshop(s):
    shell(s,7,5,3.36,RED,OCHRE)
    for x in (1.28,3.5,5.72):
        cusped_arch(s,"front",x,.47,1.48,1.89,4.69,DARK,MARBLE)
    woven_awning(s,3.5,5.80,2.94,.74,(SAFFRON,TURQUOISE,CRIMSON))
    jali(s,"side",2.65,1.17,.70,1.02,6.69)
    # The counter and wares stand forward of the front wall under the canopy.
    s.box(1.65,5.00,.46,5.37,5.49,1.12,WOOD,"wood")
    for x in (2.05,2.75,4.18,4.92):
        jar(s,x,5.34,1.12,GOLD)
    for x in (1.03,5.98):
        s.prism((x,5.46),.24,.24,.46,.70,TURQUOISE,12,"tile")
    steps(s,3.5,5.52,1.05)


BUILDINGS = (
    ("church",(864,672),9,7,church),
    ("shipyard",(864,576),9,6,shipyard),
    ("bank",(768,576),8,6,bank),
    ("inn",(768,576),8,6,inn),
    ("market",(768,576),8,6,market),
    ("office",(768,576),8,6,office),
    ("tavern",(768,576),8,6,tavern),
    ("wharf",(672,576),7,6,wharf),
    ("fortune",(672,480),7,5,fortune),
    ("house_res",(672,480),7,5,house_res),
    ("itemshop",(672,480),7,5,itemshop),
)


def main():
    OUT.mkdir(exist_ok=True)
    for name,size,fw,fh,build in BUILDINGS:
        scene=Scene(*size,fw,fh,50)
        build(scene)
        fit_scene(scene,margin=12)
        rgba=render(scene)
        rgba_path=OUT/f"{name}_3d_rgba.png"
        rgba.save(rgba_path)
        white=Image.new("RGB",size,"#FFFFFF")
        white.paste(rgba,mask=rgba.getchannel("A"))
        white.save(OUT/f"{name}_3d.png")
        validate(rgba_path,size,fw,fh,scene.scale)
        print(f"{name}: {len(scene.tris)} triangles")


if __name__=="__main__":
    main()
