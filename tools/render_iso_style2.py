"""Ottoman and Middle Eastern orthographic building proofs.

Run from the repository root: python tools/render_iso_style2.py
Only the existing software rasterizer is used; outputs go to _tmp_3d_s2.
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image

from render_iso_bld import Scene, fit_scene, render, validate

OUT = Path(__file__).resolve().parents[1] / "_tmp_3d_s2"
SAND = (224, 198, 152)
CREAM = (238, 224, 192)
OCHRE = (206, 166, 108)
TEAL = (42, 138, 132)
IZNIK = (46, 128, 162)
CEDAR = (102, 62, 38)
CRIMSON = (162, 42, 46)
GOLD = (218, 174, 68)
GLASS = (236, 164, 62)
SHADOW = (49, 43, 39)


def beam(s, a, b, radius=.04, color=CEDAR, material="wood"):
    """A narrow connected three-dimensional spar, including sloped spars."""
    d = tuple(b[i] - a[i] for i in range(3))
    length = math.sqrt(sum(v*v for v in d))
    if length < 1e-8:
        return
    u = tuple(v/length for v in d)
    ref = (0, 0, 1) if abs(u[2]) < .9 else (0, 1, 0)
    cross = lambda v, w: (v[1]*w[2]-v[2]*w[1], v[2]*w[0]-v[0]*w[2], v[0]*w[1]-v[1]*w[0])
    v = cross(u, ref)
    norm = math.sqrt(sum(t*t for t in v))
    v = tuple(t*radius/norm for t in v)
    w = cross(u, v)
    corners = [tuple(i*v[k]+j*w[k] for k in range(3))
               for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    add = lambda p, q: tuple(p[k]+q[k] for k in range(3))
    for i in range(4):
        j = (i+1) % 4
        s.quad(add(a, corners[i]), add(a, corners[j]),
               add(b, corners[j]), add(b, corners[i]), color, material)


def crescent(s, center, z, radius=.18):
    """Raised brass crescent in the vertical camera-facing plane."""
    x, y = center
    beam(s, (x, y, z-.21), (x, y, z+.04), .025, GOLD, "metal")
    for i in range(14):
        a = math.radians(-125 + 250*i/14)
        b = math.radians(-125 + 250*(i+1)/14)
        p = lambda t: (x + radius*math.cos(t), y+.015,
                       z+.21+radius*math.sin(t))
        beam(s, p(a), p(b), .025, GOLD, "metal")


def flat_parapet(s, x0, y0, x1, y1, z, h=.32,
                 merlon_step=.65, color=SAND, trim=IZNIK):
    """Solid flat terrace with a low parapet and discrete square merlons."""
    s.box(x0, y0, z-.12, x1, y1, z, color)
    thick = .17
    for a, b, c, d in ((x0, y1-thick, x1, y1),
                       (x1-thick, y0, x1, y1),
                       (x0, y0, x1, y0+thick),
                       (x0, y0, x0+thick, y1)):
        s.box(a, b, z, c, d, z+h, color)
    if trim is not None:
        s.box(x0, y1-.02, z-.20, x1, y1+.025, z-.10, trim, "tile")
        s.box(x1-.02, y0, z-.20, x1+.025, y1, z-.10, trim, "tile")
    for i in range(max(1, math.ceil((x1-x0)/merlon_step))):
        x = x0+(i+.12)*merlon_step
        if x+.27 < x1:
            for y in (y0, y1-thick):
                s.box(x, y, z+h, x+.27, y+thick, z+h+.23, color)
    for i in range(max(1, math.ceil((y1-y0)/merlon_step))):
        y = y0+(i+.12)*merlon_step
        if y+.27 < y1:
            for x in (x0, x1-thick):
                s.box(x, y, z+h, x+thick, y+.27, z+h+.23, color)


def onion_dome(s, center, rx, ry, z, h, color=TEAL, n=36, bands=12):
    """Continuous bulbous shell with a tapered crown and subdued radial ribs."""
    x, y = center
    for j in range(bands):
        t0, t1 = j/bands, (j+1)/bands
        def level(t):
            radius = max(.012, (1-t)**.68 * (1+.22*math.sin(math.pi*t)))
            return radius, z+h*(t-.065*math.sin(math.pi*t))
        r0, z0 = level(t0)
        r1, z1 = level(t1)
        for i in range(n):
            a, b = 2*math.pi*i/n, 2*math.pi*(i+1)/n
            p = lambda r, angle, zz: (x+rx*r*math.cos(angle),
                                      y+ry*r*math.sin(angle), zz)
            shade = 1+.027*math.sin(i*2.3+j*.7)
            tint = tuple(min(255, int(c*shade)) for c in color)
            s.quad(p(r0,a,z0), p(r0,b,z0), p(r1,b,z1), p(r1,a,z1),
                   tint, "tile")
    for i in range(0, n, max(1, n//9)):
        angle = 2*math.pi*i/n
        last = None
        for j in range(bands+1):
            t = j/bands
            radius = max(.012, (1-t)**.68*(1+.22*math.sin(math.pi*t)))
            p = (x+rx*radius*math.cos(angle)*1.008,
                 y+ry*radius*math.sin(angle)*1.008,
                 z+h*(t-.065*math.sin(math.pi*t))+.014)
            if last:
                beam(s, last, p, .012, IZNIK, "tile")
            last = p
    s.prism(center, .065, .065, z+h, z+h+.17, GOLD, 12, "metal")
    crescent(s, center, z+h+.20, min(.18, rx*.16))


def minaret(s, center, r, z0, h, color=CREAM, cap=TEAL):
    """Pencil minaret: octagonal shaft, şerefe, lantern, cone, crescent."""
    x, y = center
    s.prism(center, r*1.18, r*1.18, z0, z0+.38, SAND, 12)
    s.prism(center, r, r, z0+.38, z0+h*.72, color, 12)
    for zz in (z0+h*.31, z0+h*.53):
        s.prism(center, r*1.04, r*1.04, zz, zz+.055, OCHRE, 12)
    balcony = z0+h*.72
    s.prism(center, r*1.65, r*1.65, balcony-.10, balcony+.07, SAND, 24)
    for i in range(16):
        a = 2*math.pi*i/16
        px, py = x+r*1.55*math.cos(a), y+r*1.55*math.sin(a)
        beam(s, (px,py,balcony+.07), (px,py,balcony+.39), .018, SAND)
    s.prism(center, r*1.58, r*1.58, balcony+.37, balcony+.43,
            OCHRE, 24)
    s.prism(center, r*.72, r*.72, balcony+.08, z0+h*.88, CREAM, 12)
    s.prism(center, r*1.1, r*1.1, z0+h*.87, z0+h*.91, SAND, 12)
    top = z0+h*.91
    for i in range(24):
        a, b = 2*math.pi*i/24, 2*math.pi*(i+1)/24
        s.tri((x+r*1.12*math.cos(a),y+r*1.12*math.sin(a),top),
              (x+r*1.12*math.cos(b),y+r*1.12*math.sin(b),top),
              (x,y,z0+h+.78), cap, "tile")
    crescent(s, center, z0+h+.82, r*.32)


def pointed_arch(s, wall, pos, z, width, height, depth, color,
                 material="wood", plane=None):
    """A raised lancet face with two true intersecting ogive curves."""
    if wall not in ("left", "right") or depth <= .04:
        raise ValueError("pointed_arch requires a visible wall and depth > .04")
    face = (s.fh if wall == "left" else s.fw) if plane is None else plane
    def point(u, zz):
        return (pos+u, face+depth, zz) if wall == "left" else (face+depth, pos+u, zz)
    half = width/2
    spring = z+height-width*.54
    s.quad(point(-half,z),point(half,z),point(half,spring),
           point(-half,spring),color,material)
    for side in (-1, 1):
        prev = point(side*half, spring)
        for i in range(1, 13):
            t = i/12
            u = side*half*(1-t)
            zz = spring+(z+height-spring)*math.sin(t*math.pi/2)
            curr = point(u,zz)
            s.quad(point(0,spring),prev,curr,point(0,spring),color,material)
            beam(s, prev, curr, .034, CREAM)
            prev = curr
        beam(s, point(side*half,z),point(side*half,spring),.035,CREAM)
    if material == "glass":
        beam(s,point(0,z),point(0,z+height*.87),.022,CEDAR)
        beam(s,point(-half,z+height*.36),point(half,z+height*.36),.019,CEDAR)


def barrel_vault(s, x0, y0, x1, y1, z, rise, axis="x", color=SAND):
    """Smooth extruded semicircular masonry roof, with no ridge or gable."""
    if axis not in ("x", "y"):
        raise ValueError(axis)
    count = 24
    for i in range(count):
        a = math.pi*i/count
        b = math.pi*(i+1)/count
        if axis == "x":
            mid, radius = (y0+y1)/2, (y1-y0)/2
            p = lambda x,t: (x,mid+radius*math.cos(t),z+rise*math.sin(t))
            s.quad(p(x0,a),p(x1,a),p(x1,b),p(x0,b),color)
        else:
            mid, radius = (x0+x1)/2, (x1-x0)/2
            p = lambda y,t: (mid+radius*math.cos(t),y,z+rise*math.sin(t))
            s.quad(p(y0,a),p(y1,a),p(y1,b),p(y0,b),color)
    for end in ((x0,x1) if axis == "x" else (y0,y1)):
        for i in range(count):
            a,b = math.pi*i/count,math.pi*(i+1)/count
            beam(s,p(end,a),p(end,b),.025,OCHRE)


def mashrabiya(s, wall, pos, z, width, height, depth=.32, color=CEDAR):
    """Projecting cedar oriel with an open, fine lattice on both visible faces."""
    if depth <= .04:
        raise ValueError("mashrabiya must project from its wall")
    if wall == "left":
        x0,x1 = pos-width/2,pos+width/2
        y0,y1 = s.fh+.055,s.fh+depth
    else:
        x0,x1 = s.fw+.055,s.fw+depth
        y0,y1 = pos-width/2,pos+width/2
    s.box(x0-.05,y0-.05,z-.09,x1+.05,y1+.05,z+.03,color,"wood")
    s.box(x0-.05,y0-.05,z+height-.03,x1+.05,y1+.05,z+height+.10,color,"wood")
    for x in (x0,x1):
        for y in (y0,y1):
            beam(s,(x,y,z),(x,y,z+height),.042,color)
    for i in range(1,7):
        zz = z+height*i/7
        for ya in (y0,y1):
            beam(s,(x0,ya,zz),(x1,ya,zz),.018,color)
        for xa in (x0,x1):
            beam(s,(xa,y0,zz),(xa,y1,zz),.018,color)
    for i in range(1,max(2,int(width/.22))):
        t=i/max(2,int(width/.22))
        if wall == "left":
            beam(s,(x0+width*t,y1+.012,z),(x0+width*t,y1+.012,z+height),.017,color)
        else:
            beam(s,(x1+.012,y0+width*t,z),(x1+.012,y0+width*t,z+height),.017,color)


def badgir(s, x0, y0, x1, y1, z0, z1, color=SAND):
    """Rectangular windcatcher with dark vertical vent slots on two faces."""
    s.box(x0,y0,z0,x1,y1,z1,color)
    for i in range(3):
        x=x0+(i+.5)*(x1-x0)/3
        s.box(x-.10,y1+.012,z0+.65,x+.10,y1+.035,z1-.25,SHADOW)
        y=y0+(i+.5)*(y1-y0)/3
        s.box(x1+.012,y-.09,z0+.65,x1+.035,y+.09,z1-.25,SHADOW)
    s.box(x0-.08,y0-.08,z1-.09,x1+.08,y1+.08,z1+.14,CREAM)


def foundation(s, fw, fh, height, color=SAND, frieze=False):
    s.box(0,0,0,fw,fh,.28,OCHRE)
    s.box(.13,.13,.28,fw-.13,fh-.13,.46,CREAM)
    s.box(.28,.28,.46,fw-.28,fh-.28,height,color)
    flat_parapet(s,.23,.23,fw-.23,fh-.23,height,trim=IZNIK if frieze else None)


def doorway(s, pos, width=1.25, height=2.0, plane=None):
    pointed_arch(s,"left",pos,.48,width,height,.10,CEDAR,plane=plane)
    y=s.fh if plane is None else plane
    beam(s,(pos,y+.15,.55),(pos,y+.15,1.75),.025,GOLD,"metal")
    s.prism((pos+.22,y+.18),.045,.045,1.17,1.25,GOLD,8,"metal")
    for i in range(2):
        s.box(pos-width*.65,y+.08+i*.19,.27+i*.10,
              pos+width*.65,y+.40+i*.19,.38+i*.10,CREAM)


def windows(s, front=(), side=(), levels=(1.08,), width=.58,
            height=.94):
    for z in levels:
        for x in front:
            pointed_arch(s,"left",x,z,width,height,.075,GLASS,"glass")
        for y in side:
            pointed_arch(s,"right",y,z,width,height,.075,GLASS,"glass")


def lantern(s, wall, pos, z=1.85):
    x,y=(pos,s.fh+.23) if wall=="left" else (s.fw+.23,pos)
    beam(s,(x,y-.13,z+.45),(x,y,z+.36),.025,CEDAR)
    s.prism((x,y),.13,.13,z,z+.32,GOLD,8,"metal")
    s.prism((x,y),.105,.105,z+.045,z+.28,GLASS,8,"glass")


def jar(s,x,y,z=.46):
    s.prism((x,y),.20,.20,z,z+.48,OCHRE,16,"tile")
    s.prism((x,y),.14,.14,z+.45,z+.52,CEDAR,16,"tile")


def crate(s,x,y,z=.46):
    s.box(x,y,z,x+.46,y+.44,z+.48,CEDAR,"wood")
    beam(s,(x,y+.45,z),(x+.46,y+.45,z+.48),.023,OCHRE)


def awning(s, wall, pos, z, width, colors=(CRIMSON,GOLD)):
    for i in range(10):
        a=pos-width/2+width*i/10
        b=a+width/10
        color=colors[i%2]
        if wall=="left":
            s.quad((a,s.fh+.04,z),(b,s.fh+.04,z),
                   (b,s.fh+.76,z-.47),(a,s.fh+.76,z-.47),color,"cloth")
            s.quad((a,s.fh+.76,z-.47),(b,s.fh+.76,z-.47),
                   (b,s.fh+.76,z-.57),(a,s.fh+.76,z-.57),color,"cloth")
        else:
            s.quad((s.fw+.04,a,z),(s.fw+.04,b,z),
                   (s.fw+.76,b,z-.47),(s.fw+.76,a,z-.47),color,"cloth")


def drum(s, center, radius, z, height, color=CREAM):
    s.prism(center,radius,radius,z,z+height,color,16)
    s.prism(center,radius*1.06,radius*1.06,z+height-.07,z+height+.04,IZNIK,16,"tile")
    x,y=center
    for i in range(8):
        a=2*math.pi*i/8
        px,py=x+radius*math.cos(a),y+radius*math.sin(a)
        s.prism((px,py),.085,.085,z+.22,z+height-.16,GLASS,8,"glass")


def palace(s):
    foundation(s,14,8,4.15,frieze=True)
    windows(s,(1.15,2.45,3.75,10.25,11.55,12.85),
            (1.2,2.7,4.2,5.7),(1.10,2.65),.58,.93)
    s.box(5.04,6.65,.46,8.96,8.22,5.16,CREAM)
    s.box(4.84,8.10,.46,9.16,8.35,5.30,OCHRE)
    s.box(5.07,8.36,.51,8.93,8.42,5.02,CREAM)
    pointed_arch(s,"left",7,.48,2.35,3.75,.13,CEDAR,plane=8.43)
    for x in (5.62,8.38):
        pointed_arch(s,"left",x,2.55,.48,1.03,.10,GLASS,"glass",plane=8.43)
        s.box(x-.22,8.55,1.17,x+.22,8.62,2.42,CRIMSON,"cloth")
        s.box(x-.06,8.63,1.65,x+.06,8.68,1.77,GOLD,"metal")
    drum(s,(7,3.7),1.78,4.15,.72)
    onion_dome(s,(7,3.7),1.92,1.92,4.91,2.05)
    for x in (4.50,9.50):
        drum(s,(x,3.8),.90,4.15,.35)
        onion_dome(s,(x,3.8),1.02,1.02,4.50,.85)
    for x in (.78,13.22):
        minaret(s,(x,.80),.36,4.12,6.65)


def church(s):
    foundation(s,9,7,4.08,frieze=True)
    doorway(s,4.50,1.75,2.60)
    windows(s,(2.25,6.75),(1.0,2.25,3.5,4.75,6.0),
            (1.12,2.58),.58,1.12)
    drum(s,(4.55,3.30),1.85,4.08,.77)
    onion_dome(s,(4.55,3.30),2.03,2.03,4.85,2.10)
    for x in (2.08,7.02):
        drum(s,(x,3.75),.78,4.08,.34)
        onion_dome(s,(x,3.75),.92,.92,4.42,.79)
    minaret(s,(.67,6.38),.36,.46,9.25)


def shipyard(s):
    s.box(0,0,0,9,6,.43,OCHRE)
    s.box(.13,.13,.43,8.87,5.87,.59,CREAM)
    # The dark back wall closes the bay; the front remains visually open.
    s.box(.35,.30,.59,5.20,.48,3.60,SHADOW)
    s.box(.35,.42,.59,.59,5.82,3.60,SAND)
    s.box(4.96,.42,.59,5.20,5.82,3.60,SAND)
    s.box(.35,5.68,3.33,5.20,5.86,3.60,SAND)
    s.box(.35,.42,3.58,5.20,5.82,3.76,SAND)
    flat_parapet(s,.31,.36,5.23,5.86,3.77,trim=None)
    # An ogive surround makes the broad working bay legible without filling it.
    for side in (-1,1):
        x=2.76+side*1.95
        beam(s,(x,5.91,.59),(x,5.91,2.80),.10,CREAM)
        last=(x,5.91,2.80)
        for i in range(1,13):
            t=i/12
            p=(2.76+side*1.95*(1-t),5.91,
               2.80+1.00*math.sin(t*math.pi/2))
            beam(s,last,p,.10,CREAM)
            last=p
    beam(s,(2.76,.70,.86),(2.76,5.30,.86),.10,CEDAR)
    for y in (1.0,1.72,2.44,3.16,3.88,4.60):
        last=None
        for i in range(17):
            t=math.pi*i/16
            p=(2.76+1.52*math.cos(t),y,.87+.75*math.sin(t))
            if last:beam(s,last,p,.048,CEDAR)
            last=p
    for y in (1.45,3.2,4.95):
        s.box(2.51,y-.17,.60,3.01,y+.17,.81,OCHRE)
    s.box(5.28,.34,.59,8.72,5.70,3.10,SAND)
    barrel_vault(s,5.20,.27,8.80,5.76,3.10,1.04,axis="y")
    pointed_arch(s,"right",3.0,.59,1.20,1.95,.10,CEDAR)
    # Crane is fixed to the shed terrace, clear of the vault.
    beam(s,(4.62,1.15,4.02),(4.62,1.15,5.65),.09,CEDAR)
    beam(s,(4.62,1.15,5.65),(6.45,2.12,5.35),.085,CEDAR)
    beam(s,(4.62,1.15,4.72),(6.45,2.12,5.35),.04,CEDAR)
    beam(s,(6.45,2.12,5.35),(6.45,2.12,3.83),.018,CEDAR)
    beam(s,(6.45,2.12,3.83),(6.60,2.12,3.72),.028,GOLD,"metal")


def bank(s):
    foundation(s,8,6,4.20)
    windows(s,(1.05,2.15,5.85,6.95),(1.2,3.0,4.8),
            (1.06,2.60),.52,.91)
    mashrabiya(s,"left",1.60,2.53,.88,.95)
    s.box(2.87,5.44,.46,5.13,6.30,5.27,CREAM)
    s.box(2.73,6.24,.46,5.27,6.39,5.39,OCHRE)
    pointed_arch(s,"left",4,.48,1.70,2.92,.14,CEDAR,plane=6.40)
    for x in (3.25,4.75):
        beam(s,(x,6.55,.50),(x,6.55,3.22),.025,GOLD,"metal")
    drum(s,(4,2.6),.75,4.20,.30)
    onion_dome(s,(4,2.6),.86,.86,4.50,.80)


def inn(s):
    foundation(s,8,6,3.80)
    doorway(s,4.0,1.38,2.06)
    windows(s,(1.14,6.85),(1.15,3.0,4.85),(1.08,),.62,.94)
    mashrabiya(s,"left",2.18,2.35,1.35,1.08,.45)
    mashrabiya(s,"right",3.22,2.35,1.42,1.08,.43)
    for x in (3.05,4.95):lantern(s,"left",x)
    for x in (2.15,5.78):
        drum(s,(x,2.10),.54,3.80,.20)
        onion_dome(s,(x,2.10),.61,.61,4.0,.48,CREAM)
    badgir(s,6.28,.55,7.37,1.74,3.78,6.35)


def market(s):
    foundation(s,8,6,3.60)
    doorway(s,4,2.13,2.23)
    awning(s,"left",4,3.12,3.18)
    for x in (1.2,6.8):
        pointed_arch(s,"left",x,1.15,.65,.95,.075,GLASS,"glass")
    for y in (1.13,3.0,4.83):
        pointed_arch(s,"right",y,.73,.95,1.63,.09,CEDAR)
        awning(s,"right",y,2.65,1.17,(TEAL,CREAM))
    for x in (1.45,4.0,6.55):
        for y in (1.65,4.02):
            drum(s,(x,y),.78,3.60,.22)
            onion_dome(s,(x,y),.86,.82,3.82,.66,
                       TEAL if (x+y)%2>1 else CREAM,24,8)
    for x,y in ((1.35,6.45),(1.85,6.58),(6.25,6.43)):
        jar(s,x,y)
    for x,y in ((2.40,6.46),(5.62,6.48)):
        crate(s,x,y)
    for x,y,col in ((6.65,6.61,CRIMSON),(7.05,6.49,TEAL)):
        s.prism((x,y),.21,.32,.46,.67,col,12,"cloth")


def office(s):
    foundation(s,8,6,3.62,frieze=True)
    windows(s,(.93,7.07),(1.2,3.0,4.8),(1.14,2.52))
    s.box(1.55,5.78,.46,6.45,6.45,2.89,CREAM)
    for x in (2.28,4.0,5.72):
        pointed_arch(s,"left",x,.48,1.36,2.22,.12,
                     CEDAR if x==4 else SHADOW,plane=6.46)
    s.box(1.42,6.35,2.78,6.58,6.53,3.05,OCHRE)
    center=(4.0,2.45)
    s.prism(center,1.28,1.28,3.62,3.78,CREAM,8)
    for i in range(8):
        a=2*math.pi*i/8
        x,y=center[0]+1.13*math.cos(a),center[1]+1.13*math.sin(a)
        beam(s,(x,y,3.78),(x,y,5.01),.065,CREAM)
    onion_dome(s,center,1.26,1.26,5.02,1.05)


def tavern(s):
    foundation(s,8,6,2.54)
    s.box(.30,.30,2.54,7.70,3.20,4.00,SAND)
    flat_parapet(s,.27,.27,7.73,3.23,4.00,trim=None)
    doorway(s,2.25,1.24,1.82)
    windows(s,(5.65,6.85),(1.22,2.9,4.7),(1.11,))
    mashrabiya(s,"right",4.20,1.60,1.34,1.10)
    drum(s,(5.76,1.35),.60,4.00,.20)
    onion_dome(s,(5.76,1.35),.68,.68,4.20,.52,CREAM)
    for x in (1.05,3.65):
        for y in (3.65,5.53):
            beam(s,(x,y,2.90),(x,y,4.35),.055,CEDAR)
    for y in (3.65,4.10,4.55,5.00,5.53):
        beam(s,(1.05,y,4.35),(3.65,y,4.35),.045,CEDAR)
    for x in (1.18,3.35):jar(s,x,6.47)
    lantern(s,"right",2.25)
    # Eight spoke ship's wheel: an intentional maritime teahouse sign.
    center=(8.24,4.25,2.28)
    for i in range(12):
        a=2*math.pi*i/12
        beam(s,center,(center[0],center[1]+.36*math.cos(a),
                       center[2]+.36*math.sin(a)),.020,CEDAR)


def wharf(s):
    foundation(s,7,6,4.10)
    doorway(s,3.43,2.25,2.40)
    windows(s,(.92,6.08),(1.1,3.1,4.9),(2.55,),.54,.80)
    for x,y in ((.70,6.42),(1.3,6.54),(5.62,6.40)):
        crate(s,x,y)
    for x,y in ((2.08,6.51),(5.95,6.76)):
        jar(s,x,y)
    center=(5.75,1.08)
    s.prism(center,.78,.78,4.1,7.25,CREAM,8)
    for a in (0,math.pi/2,math.pi,3*math.pi/2):
        x,y=center[0]+.67*math.cos(a),center[1]+.67*math.sin(a)
        s.prism((x,y),.11,.11,6.06,6.70,GLASS,8,"glass")
    s.prism(center,.87,.87,7.15,7.38,IZNIK,8,"tile")
    onion_dome(s,center,.87,.87,7.38,.95)


def fortune(s):
    foundation(s,7,5,3.55,OCHRE)
    doorway(s,3.32,1.16,1.89)
    windows(s,(1.04,5.96),(1.08,3.62),(1.14,2.35))
    mashrabiya(s,"left",5.45,2.24,1.08,1.08,.42)
    drum(s,(2.47,2.06),1.22,3.55,.45)
    onion_dome(s,(2.47,2.06),1.31,1.31,4.0,1.12)
    lantern(s,"left",4.35,2.02)
    for x in (1.35,6.22):
        jar(s,x,5.42)
        onion_dome(s,(x,5.42),.20,.20,.90,.25,(73,125,76),16,5)


def house_res(s):
    foundation(s,7,5,2.60)
    s.box(.28,.28,2.60,6.72,2.56,3.86,SAND)
    flat_parapet(s,.25,.25,6.75,2.59,3.86,trim=None)
    doorway(s,3.15,1.17,1.82)
    windows(s,(1.0,5.95),(1.05,2.45,3.75),(1.18,))
    mashrabiya(s,"left",5.25,1.91,1.38,1.02,.45)
    for x in (.72,1.55,2.38,3.21,4.04,4.87,5.70,6.53):
        beam(s,(x,2.50,3.50),(x,2.91,3.50),.045,CEDAR)
    for y in (.80,1.65,2.50,3.35,4.20):
        beam(s,(6.58,y,2.35),(6.98,y,2.35),.043,CEDAR)
    for x in (1.30,6.25):jar(s,x,5.44)


def itemshop(s):
    foundation(s,7,5,3.54,OCHRE)
    doorway(s,3.42,1.29,1.95)
    awning(s,"left",3.42,2.76,2.60)
    windows(s,(1.10,5.90),(1.1,3.75),(1.13,2.46),.60,.94)
    for x in (1.1,5.9):
        beam(s,(x,5.10,1.15),(x,5.10,1.85),.03,CEDAR)
    drum(s,(5.72,1.16),.54,3.54,.20)
    onion_dome(s,(5.72,1.16),.62,.62,3.74,.57,CREAM)
    for x,y in ((.78,5.40),(1.34,5.62),(5.52,5.53)):
        crate(s,x,y)
    for x,y in ((2.0,5.60),(4.90,5.58)):
        jar(s,x,y)
    for i,col in enumerate((CRIMSON,TEAL,GOLD)):
        s.prism((5.78+i*.31,5.92),.13,.31,.46,.63,col,12,"cloth")


BUILDINGS = (
    ("palace", (1344,768),14,8,palace),
    ("church", (864,672),9,7,church),
    ("shipyard", (864,576),9,6,shipyard),
    ("bank", (768,576),8,6,bank),
    ("inn", (768,576),8,6,inn),
    ("market", (768,576),8,6,market),
    ("office", (768,576),8,6,office),
    ("tavern", (768,576),8,6,tavern),
    ("wharf", (672,576),7,6,wharf),
    ("fortune", (672,480),7,5,fortune),
    ("house_res", (672,480),7,5,house_res),
    ("itemshop", (672,480),7,5,itemshop),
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


if __name__ == "__main__":
    main()
