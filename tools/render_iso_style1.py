"""Northern European 2:1 isometric building proofs.

Run from the repository root: python tools/render_iso_style1.py
The geometry uses the existing software rasterizer; no game assets are touched.
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image

from render_iso_bld import Scene, fit_scene, render, validate

OUT = Path(__file__).resolve().parents[1] / "_tmp_3d_s1"
BRICK = (158, 76, 56)
SAND = (218, 206, 182)
PLASTER = (232, 224, 206)
OAK = (72, 49, 34)
SLATE = (68, 86, 108)
NAVY = (42, 62, 92)
GLASS = (232, 162, 62)
GOLD = (202, 166, 75)
STONE = (154, 151, 142)


def beam(s, a, b, radius=.05, color=OAK):
    """A connected square timber or metal beam, including diagonal beams."""
    ax, ay, az = a
    bx, by, bz = b
    dx, dy, dz = bx-ax, by-ay, bz-az
    length = math.sqrt(dx*dx + dy*dy + dz*dz)
    if length < 1e-7:
        return
    u = (dx/length, dy/length, dz/length)
    ref = (0, 0, 1) if abs(u[2]) < .9 else (0, 1, 0)
    cross = lambda v, w: (v[1]*w[2]-v[2]*w[1], v[2]*w[0]-v[0]*w[2], v[0]*w[1]-v[1]*w[0])
    v = cross(u, ref)
    n = math.sqrt(sum(t*t for t in v))
    v = tuple(t*radius/n for t in v)
    w = cross(u, v)
    corners = [(i*v[0]+j*w[0], i*v[1]+j*w[1], i*v[2]+j*w[2]) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
    p = lambda center, offset: tuple(center[k]+offset[k] for k in range(3))
    for i in range(4):
        j = (i+1)%4
        s.quad(p(a,corners[i]),p(a,corners[j]),p(b,corners[j]),p(b,corners[i]),color,"wood")
    s.quad(p(b,corners[0]),p(b,corners[1]),p(b,corners[2]),p(b,corners[3]),color,"wood")


def roof_taper_point(x, y, z, x0, y0, x1, y1, eave, rise):
    """Converge only roof-height vertices toward the far plan edges."""
    if z < eave:
        return x, y, z
    cx, cy = (x0+x1)/2, (y0+y1)/2
    far_x = min(1.0, max(0.0, (cx-x)/max(cx-x0, .001)))
    far_y = min(1.0, max(0.0, (cy-y)/max(cy-y0, .001)))
    return (x + .025*(x1-x0)*far_x,
            y + .025*(y1-y0)*far_y,
            z - .018*rise*far_x)


def steep_gable_roof(s, x0, y0, x1, y1, eave, rise, color=SLATE, axis="x", compact=False):
    """A solid pitched roof; axis names the direction of the ridge."""
    half_span = (y1-y0)/2 if axis == "x" else (x1-x0)/2
    if not compact:
        rise = max(rise, half_span*math.tan(math.radians(50)))
    if axis == "x":
        ym = (y0+y1)/2
        a,b = (x0,y0,eave),(x1,y0,eave)
        c,d = (x1,y1,eave),(x0,y1,eave)
        r0,r1 = (x0,ym,eave+rise),(x1,ym,eave+rise)
        if compact:
            taper = lambda p: roof_taper_point(*p, x0, y0, x1, y1, eave, rise)
            a,b,c,d,r0,r1 = map(taper, (a,b,c,d,r0,r1))
        s.quad(a,b,r1,r0,color,"tile")
        s.quad(r0,r1,c,d,color,"tile")
        s.tri(a,r0,d,BRICK)
        s.tri(b,c,r1,BRICK)
    elif axis == "y":
        xm = (x0+x1)/2
        a,b = (x0,y0,eave),(x1,y0,eave)
        c,d = (x1,y1,eave),(x0,y1,eave)
        r0,r1 = (xm,y0,eave+rise),(xm,y1,eave+rise)
        if compact:
            taper = lambda p: roof_taper_point(*p, x0, y0, x1, y1, eave, rise)
            a,b,c,d,r0,r1 = map(taper, (a,b,c,d,r0,r1))
        s.quad(a,r0,r1,d,color,"tile")
        s.quad(r0,b,c,r1,color,"tile")
        s.tri(a,b,r0,BRICK)
        s.tri(d,r1,c,BRICK)
    else:
        raise ValueError(axis)
    beam(s,r0,r1,.035,SAND)
    for start,end in ((a,b),(d,c)) if axis == "x" else ((a,d),(b,c)):
        beam(s,start,end,.025,SAND)


def stepped_gable(s, wall, x0, x1, y_base, z_eave, peak_h, steps=4, color=BRICK, trim=SAND):
    """Solid trapgevel stepped from both eaves toward a narrow peak."""
    if wall not in ("left","right"):
        raise ValueError(wall)
    width = (x1-x0)/2
    depth = .13
    for k in range(steps):
        inset = width*k/steps
        z0 = z_eave + peak_h*k/steps
        z1 = z_eave + peak_h*(k+1)/steps
        a,b = x0+inset,x1-inset
        if wall == "left":
            s.box(a,y_base,z0,b,y_base+depth,z1,color)
            s.box(a-.035,y_base-.025,z1-.055,b+.035,y_base+depth+.025,z1+.055,trim)
        else:
            s.box(y_base,a,z0,y_base+depth,b,z1,color)
            s.box(y_base-.025,a-.035,z1-.055,y_base+depth+.025,b+.035,z1+.055,trim)


def spire_cap(s, center, r, z0, h, color=SLATE, n=8):
    x,y = center
    for i in range(n):
        a,b = 2*math.pi*i/n,2*math.pi*(i+1)/n
        s.tri((x+r*math.cos(a),y+r*math.sin(a),z0),
              (x+r*math.cos(b),y+r*math.sin(b),z0),(x,y,z0+h),color,"tile")
    beam(s,(x,y,z0+h),(x,y,z0+h+.25),.035,GOLD)
    s.prism(center,.085,.085,z0+h+.20,z0+h+.34,GOLD,8,"metal")


def dormer(s, wall, pos, z, width, height, color=PLASTER):
    """Small projecting front or right roof dormer with a sharp gable."""
    if wall == "left":
        y = s.fh-.75
        s.box(pos-width/2,y,z,pos+width/2,y+.7,z+height*.72,color)
        s.tri((pos-width/2,y+.72,z+height*.72),(pos+width/2,y+.72,z+height*.72),
              (pos,y+.72,z+height),color)
        steep_gable_roof(s,pos-width/2-.08,y-.05,pos+width/2+.08,y+.75,z+height*.72,height*.28,axis="y")
        s.arch("left",pos,z+.09,width*.43,height*.5,.05,GLASS,"glass",plane=y+.73)
    else:
        x = s.fw-.75
        s.box(x,pos-width/2,z,x+.7,pos+width/2,z+height*.72,color)
        s.tri((x+.72,pos-width/2,z+height*.72),(x+.72,pos+width/2,z+height*.72),
              (x+.72,pos,z+height),color)
        steep_gable_roof(s,x-.05,pos-width/2-.08,x+.75,pos+width/2+.08,z+height*.72,height*.28,axis="x")
        s.arch("right",pos,z+.09,width*.43,height*.5,.05,GLASS,"glass",plane=x+.73)


def chimney(s, x0, y0, x1, y1, z0, z1, color=BRICK):
    s.box(x0,y0,z0,x1,y1,z1,color)
    s.box(x0-.09,y0-.09,z1-.18,x1+.09,y1+.09,z1+.02,SAND)
    s.box(x0-.04,y0-.04,z1+.02,x1+.04,y1+.04,z1+.10,color)


def foundation(s, fw, fh, height, color=BRICK):
    s.box(0,0,0,fw,fh,.30,STONE)
    s.box(.16,.16,.30,fw-.16,fh-.16,.52,SAND)
    s.box(.29,.29,.52,fw-.29,fh-.29,height,color)
    s.box(.24,fh-.32,1.93,fw-.24,fh-.17,2.06,SAND)
    s.box(fw-.32,.24,1.93,fw-.17,fh-.24,2.06,SAND)
    for x in (.32,fw-.32):
        s.box(x-.10,fh-.35,.52,x+.10,fh-.12,height,SAND)
    for y in (.32,fh-.32):
        s.box(fw-.35,y-.10,.52,fw-.12,y+.10,height,SAND)


def door(s, pos, width=1.05, height=1.62, plane=None):
    s.arch("left",pos,.53,width,height,.05,OAK,"wood",plane=plane)
    y = s.fh if plane is None else plane
    beam(s,(pos,y+.08,.59),(pos,y+.08,1.95),.025,SAND)
    s.box(pos-width*.67,y+.08,.35,pos+width*.67,y+.38,.49,SAND)


def windows(s, front, side, levels=(1.02,2.45), width=.60, height=.83):
    for z in levels:
        for x in front:
            s.arch("left",x,z,width,height,.035,GLASS,"glass")
        for y in side:
            s.arch("right",y,z,width,height,.035,GLASS,"glass")


def timber(s, fw, fh, z0, z1, jet=.3):
    """Jettied upper floor with visible posts, rails and corbels."""
    s.box(.23,.23,z0,fw-.23,fh+jet,z1,PLASTER)
    s.box(.23,.23,z0,fw+jet,fh+jet,z1,PLASTER)
    for z in (z0,z1-.10):
        beam(s,(.23,fh+jet+.02,z),(fw+jet,fh+jet+.02,z),.07,OAK)
        beam(s,(fw+jet+.02,.23,z),(fw+jet+.02,fh+jet,z),.07,OAK)
    for x in (.3,1.65,3.3,5.0,fw-.3):
        if x < fw:
            beam(s,(x,fh+jet+.05,z0),(x,fh+jet+.05,z1),.065,OAK)
            beam(s,(x,fh-.30,z0-.47),(x,fh+jet+.04,z0),.075,OAK)
    for y in (.3,1.65,3.3,fh-.3):
        beam(s,(fw+jet+.05,y,z0),(fw+jet+.05,y,z1),.065,OAK)
        beam(s,(fw-.30,y,z0-.47),(fw+jet+.04,y,z0),.075,OAK)


def crate(s,x,y,z=.52):
    s.box(x,y,z,x+.44,y+.44,z+.43,OAK,"wood")
    beam(s,(x,y+.46,z),(x+.44,y+.46,z+.43),.022,SAND)


def barrel(s,x,y,z=.52):
    s.prism((x,y),.22,.22,z,z+.48,OAK,12,"wood")
    for zz in (z+.08,z+.39):
        s.prism((x,y),.235,.235,zz,zz+.025,STONE,12,"metal")


def pots(s, xs, y):
    for x in xs:
        s.prism((x,y),.14,.14,.52,.77,BRICK,10,"tile")
        s.prism((x,y),.19,.19,.77,.91,(80,117,72),10,"stone")


def awning(s, wall, pos, z, width):
    # The shared awning geometry is re-colored navy and cream here.
    for i in range(8):
        u0=pos-width/2+i*width/8
        u1=u0+width/8
        color=NAVY if i%2==0 else PLASTER
        if wall=="left":
            s.quad((u0,s.fh+.01,z),(u1,s.fh+.01,z),(u1,s.fh+.67,z-.40),(u0,s.fh+.67,z-.40),color,"cloth")
            s.quad((u0,s.fh+.67,z-.40),(u1,s.fh+.67,z-.40),(u1,s.fh+.67,z-.52),(u0,s.fh+.67,z-.52),color,"cloth")
        else:
            s.quad((s.fw+.01,u0,z),(s.fw+.01,u1,z),(s.fw+.67,u1,z-.40),(s.fw+.67,u0,z-.40),color,"cloth")


def palace(s):
    foundation(s,14,8,4.05)
    windows(s,(1.4,2.7,4,10,11.3,12.6),(1.3,3,4.7,6.4),(.95,2.65),.65,1.05)
    door(s,7,1.65,2.35,plane=8.35)
    for x0,x1 in ((.22,5.25),(8.75,13.78)):
        steep_gable_roof(s,x0,.20,x1,7.82,4.08,2.55,axis="x")
        stepped_gable(s,"right",.3,7.7,x1-.03,4.08,2.60)
    s.box(5.12,5.7,.52,8.88,8.34,5.25,BRICK)
    steep_gable_roof(s,5.05,5.55,8.95,8.38,5.25,2.55,axis="y")
    stepped_gable(s,"left",5.05,8.95,8.30,5.25,2.65)
    for x in (5.8,8.2):
        s.arch("left",x,3.00,.55,1.0,.04,GLASS,"glass",plane=8.36)
        s.box(x-.23,8.38,1.2,x+.23,8.43,2.65,NAVY,"cloth")
    s.prism((7,6.15),.58,.58,7.55,8.25,SAND)
    spire_cap(s,(7,6.15),.65,8.25,2.55)
    for x,y in ((.75,7.20),(13.25,7.20)):
        s.prism((x,y),.66,.66,.52,6.5,BRICK)
        s.prism((x,y),.75,.75,6.42,6.70,SAND)
        spire_cap(s,(x,y),.78,6.70,2.55)
    for x in (3.1,10.9):
        chimney(s,x,1.1,x+.48,1.58,4.8,7.15)


def church(s):
    foundation(s,9,7,5.10,SAND)
    steep_gable_roof(s,1.1,.35,8.75,6.72,5.12,1.85,axis="y",compact=True)
    s.tri((1.1,6.76,5.1),(8.75,6.76,5.1),(4.925,6.76,6.97),SAND)
    door(s,4.85,1.55,2.50)
    # Radial rose beneath the front gable.
    s.prism((4.85,6.85),.44,.06,3.62,4.47,GLASS,16,"glass")
    for a in range(12):
        t=2*math.pi*a/12
        beam(s,(4.85,6.94,4.03),(4.85+.38*math.cos(t),6.94,4.03+.38*math.sin(t)),.018,SAND)
    for y in (1.2,2.55,3.9,5.25):
        s.box(8.66,y-.18,.52,9.1,y+.18,5.45,SAND)
        beam(s,(9.0,y,.65),(9.0,y-.63,4.85),.08,SAND)
        s.arch("right",y,1.85,.53,2.15,.06,GLASS,"glass",plane=9.11)
    s.box(.18,4.72,.52,2.08,6.89,7.65,SAND)
    for z in (5.2,6.35):
        s.arch("left",1.12,z,.57,.82,.04,OAK,plane=6.90)
    s.prism((1.12,5.75),.30,.10,4.38,4.94,GLASS,12,"glass")
    s.prism((1.12,5.75),1.08,1.08,7.55,7.86,SAND)
    spire_cap(s,(1.12,5.75),1.06,7.86,4.65)
    beam(s,(1.12,5.75,12.45),(1.12,5.75,13.12),.035,GOLD)
    beam(s,(.83,5.75,12.83),(1.41,5.75,12.83),.035,GOLD)


def shipyard(s):
    s.box(0,0,0,9,6,.45,STONE)
    s.box(.1,.1,.45,8.9,5.9,.58,SAND)
    for x in (.45,5.75):
        for y in (.4,5.7):
            beam(s,(x,y,.58),(x,y,3.55),.12,OAK)
    for y in (.4,5.7):
        beam(s,(.45,y,3.55),(5.75,y,3.55),.10,OAK)
        beam(s,(.45,y,3.55),(3.1,y,5.45),.10,OAK)
        beam(s,(3.1,y,5.45),(5.75,y,3.55),.10,OAK)
    steep_gable_roof(s,.35,.32,5.85,5.82,3.55,1.90,axis="y")
    # Keel and individually connected curved ribs remain visible through the front.
    beam(s,(3.12,.72,.95),(3.12,5.35,.95),.10,OAK)
    for y in (1.0,1.7,2.4,3.1,3.8,4.5,5.2):
        previous=None
        for i in range(13):
            t=math.pi*i/12
            point=(3.12+1.62*math.cos(t),y,.95+.82*math.sin(t))
            if previous is not None:
                beam(s,previous,point,.045,OAK)
            previous=point
    s.box(5.95,.35,.58,8.78,5.73,3.4,BRICK)
    steep_gable_roof(s,5.9,.30,8.83,5.78,3.42,1.65,axis="y")
    s.arch("right",3.1,.65,1.15,1.8,.04,OAK)
    s.arch("left",.95,.65,.85,1.6,.04,OAK)
    # Post, brace, jib, cable and hook share contact points.
    beam(s,(8.4,4.9,3.42),(8.4,4.9,5.55),.10,OAK)
    beam(s,(8.4,4.9,5.55),(9.85,5.65,5.15),.095,OAK)
    beam(s,(8.4,4.9,4.58),(9.85,5.65,5.15),.055,OAK)
    beam(s,(9.85,5.65,5.15),(9.85,5.65,3.73),.018,OAK)
    beam(s,(9.85,5.65,3.73),(9.99,5.65,3.64),.025,STONE)


def bank(s):
    foundation(s,8,6,4.15)
    door(s,4,1.26,2.0)
    windows(s,(.85,2,3.25,4.75,6,7.15),(1.2,3,4.8),(1.03,2.55),.48,.88)
    for x in (1.35,4,6.65):
        steep_gable_roof(s,x-1.25,.20,x+1.25,5.84,4.18,1.55,axis="y")
        stepped_gable(s,"left",x-1.25,x+1.25,5.80,4.18,2.25 if x==4 else 1.85)


def inn(s):
    foundation(s,8,6,2.08,BRICK)
    door(s,4.1)
    timber(s,8,6,2.08,4.02)
    windows(s,(1.15,3.0,5.3,7.0),(1.2,3,4.8),(2.72,),.54,.76)
    steep_gable_roof(s,.18,.16,8.30,6.35,4.03,1.82,axis="y",compact=True)
    dormer(s,"left",2.1,4.65,.9,1.15)
    dormer(s,"left",5.9,4.65,.9,1.15)
    chimney(s,6.55,.85,7.05,1.35,4.5,7.1)


def market(s):
    foundation(s,8,6,4.05)
    door(s,4,1.65,1.8)
    windows(s,(1.1,2.15,5.85,6.9),(1.0,2.4,3.8,5.1),(1.06,2.55),.52,.82)
    awning(s,"left",4,2.62,2.6)
    for y in (1.0,2.5,4.1):
        awning(s,"right",y,2.30,1.05)
    for x,y in ((1.0,6.35),(1.6,6.55),(6.3,6.4),(7.1,6.35)):
        crate(s,x,y)
    steep_gable_roof(s,.2,.18,7.8,5.83,4.08,1.76,axis="y",compact=True)
    stepped_gable(s,"left",2.6,5.4,5.82,4.08,2.58)
    s.prism((4,3.0),.40,.40,6.2,7.15,SAND)
    spire_cap(s,(4,3.0),.44,7.15,1.8)


def office(s):
    foundation(s,8,6,4.0)
    door(s,4,1.22,1.85)
    windows(s,(1.2,2.45,5.55,6.8),(1.2,3,4.8),(1.0,2.55),.54,.82)
    s.tri((3.2,6.08,2.43),(4.8,6.08,2.43),(4,6.08,2.95),SAND)
    for x in (3.15,4.85):
        beam(s,(x,6.10,.55),(x,6.10,2.45),.09,SAND)
    steep_gable_roof(s,.2,.2,7.8,5.83,4.03,1.80,axis="x",compact=True)
    stepped_gable(s,"right",.2,5.85,7.77,4.03,2.53)
    stepped_gable(s,"right",.2,5.85,.15,4.03,2.53)
    s.prism((4,3),.43,.43,6.17,7.08,SAND)
    s.arch("left",4,6.40,.43,.48,.04,GLASS,"glass",plane=3.45)
    spire_cap(s,(4,3),.48,7.08,1.75)


def tavern(s):
    foundation(s,8,6,2.12,BRICK)
    door(s,2.15)
    timber(s,8,6,2.12,3.93)
    windows(s,(1.0,3.75,6.8),(1.25,3.15,4.8),(2.65,),.55,.75)
    steep_gable_roof(s,.2,.2,7.75,5.78,3.95,1.80,axis="x",compact=True)
    s.box(4.15,3.42,2.12,7.85,6.55,3.80,PLASTER)
    for x in (4.2,5.75,7.75):
        beam(s,(x,6.58,2.12),(x,6.58,4.62),.08,OAK)
    # The tapered cross ridge begins exactly on the main ridge at y = 2.99.
    cross_y0 = (2.99 - .025*6.68)/.975
    steep_gable_roof(s,4.08,cross_y0,7.92,6.68,3.80,1.95,axis="y",compact=True)
    chimney(s,1.0,1.05,1.55,1.60,4.30,7.1)
    for x in (1.0,3.15):
        barrel(s,x,6.50)
    beam(s,(3.35,6.31,2.85),(3.95,6.31,2.85),.045,OAK)
    s.box(3.72,6.32,2.22,4.12,6.42,2.78,NAVY,"wood")


def wharf(s):
    foundation(s,7,6,6.15)
    # Three aligned cargo doors and pale lintels mark each warehouse floor.
    for z,h in ((.52,1.55),(2.28,1.48),(4.00,1.42)):
        s.box(2.52,5.75,z,4.48,5.88,z+h,OAK,"wood")
        beam(s,(3.5,5.93,z),(3.5,5.93,z+h),.035,SAND)
        s.box(2.42,5.80,z+h,4.58,6.0,z+h+.12,SAND)
    for x in (1.0,6.0):
        for z in (1.1,2.85,4.55):
            s.arch("left",x,z,.48,.7,.04,GLASS,"glass")
    steep_gable_roof(s,.18,.18,6.82,5.83,6.17,2.23,axis="y",compact=True)
    stepped_gable(s,"left",.18,6.82,5.84,6.17,4.10,steps=6)
    beam(s,(3.5,5.65,10.1),(3.5,7.0,10.1),.10,OAK)
    s.prism((3.5,6.88),.16,.16,9.94,10.20,STONE,12,"metal")
    beam(s,(3.5,7.0,10.1),(3.5,7.0,8.68),.02,OAK)
    for x,y in ((.65,6.35),(1.2,6.5),(5.7,6.35)):
        crate(s,x,y)
    for x in (2.0,5.2):
        barrel(s,x,6.45)


def fortune(s):
    foundation(s,7,5,2.05)
    door(s,3.3)
    timber(s,7,5,2.05,3.82)
    windows(s,(1.0,5.75),(1.1,3.8),(2.56,),.55,.75)
    steep_gable_roof(s,.18,.15,6.82,5.33,3.84,2.20,axis="y")
    stepped_gable(s,"left",.18,6.82,5.30,3.84,2.44)
    dormer(s,"right",2.2,4.50,.85,1.0)
    chimney(s,5.8,.75,6.3,1.25,4.15,6.55)
    pots(s,(1.15,5.85),5.42)
    s.box(4.38,5.34,1.75,4.78,5.43,2.22,GOLD,"metal")


def house_res(s):
    foundation(s,7,5,3.72)
    door(s,3.6)
    windows(s,(.9,2.1,4.9,6.1),(1.1,3.8),(1.0,2.4),.48,.75)
    for x in (.9,2.1,4.9,6.1):
        for dx in (-.31,.31):
            s.box(x+dx-.04,4.72,2.42,x+dx+.04,4.82,3.20,OAK,"wood")
    for x0,x1,peak,color in ((.15,3.55,2.42,BRICK),(3.55,6.85,2.05,(180,99,72))):
        steep_gable_roof(s,x0,.17,x1,4.83,3.75,1.85,axis="y")
        stepped_gable(s,"left",x0,x1,4.80,3.75,peak,color=color)
    chimney(s,6.0,.7,6.45,1.17,4.1,6.1)
    pots(s,(1.5,5.65),5.35)


def itemshop(s):
    foundation(s,7,5,2.02)
    door(s,3.45)
    timber(s,7,5,2.02,3.78)
    windows(s,(1.1,5.9),(1.1,3.8),(2.46,),.55,.76)
    awning(s,"left",3.45,2.52,2.4)
    steep_gable_roof(s,.18,.15,6.82,5.34,3.80,2.21,axis="x")
    s.box(2.45,3.65,3.65,4.58,5.46,4.47,PLASTER)
    steep_gable_roof(s,2.38,3.55,4.65,5.53,4.48,1.25,axis="y")
    s.arch("left",3.52,4.48,.48,.64,.04,GLASS,"glass",plane=5.48)
    chimney(s,5.7,.75,6.2,1.25,4.1,6.55)
    for x,y in ((.65,5.45),(5.72,5.5),(6.15,5.7)):
        crate(s,x,y)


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
