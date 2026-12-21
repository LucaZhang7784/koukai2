"""Tropical colonial 2:1 orthographic building proofs.

Run from the repository root: python tools/render_iso_style3.py
Outputs only to _tmp_3d_s3; game assets are untouched.
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image
from render_iso_bld import Scene, fit_scene, render, validate

OUT = Path(__file__).resolve().parents[1] / "_tmp_3d_s3"
ADOBE = (224, 186, 152)
CORAL = (196, 186, 170)
THATCH = (206, 168, 78)
MOSS = (118, 128, 62)
TIMBER = (112, 74, 44)
DECK = (138, 94, 54)
RED = (176, 66, 54)
CREAM = (238, 224, 194)
GLASS = (232, 164, 60)
GOLD = (214, 168, 62)
DARK = (66, 47, 35)
BRONZE = (151, 105, 47)


def tint(color, factor):
    return tuple(min(255, round(c * factor)) for c in color)


def beam(s, a, b, radius=.04, color=TIMBER, material="wood"):
    """A connected square beam, including diagonals and palm stems."""
    delta = tuple(b[i] - a[i] for i in range(3))
    length = math.sqrt(sum(v*v for v in delta))
    if length < 1e-8:
        return
    u = tuple(v / length for v in delta)
    ref = (0, 0, 1) if abs(u[2]) < .9 else (0, 1, 0)
    cross = lambda v, w: (v[1]*w[2]-v[2]*w[1], v[2]*w[0]-v[0]*w[2], v[0]*w[1]-v[1]*w[0])
    v = cross(u, ref)
    n = math.sqrt(sum(t*t for t in v))
    v = tuple(t*radius/n for t in v)
    w = cross(u, v)
    corners = [tuple(i*v[k]+j*w[k] for k in range(3)) for i, j in ((-1,-1),(1,-1),(1,1),(-1,1))]
    add = lambda p, q: tuple(p[k]+q[k] for k in range(3))
    for i in range(4):
        j = (i+1)%4
        s.quad(add(a,corners[i]),add(a,corners[j]),add(b,corners[j]),add(b,corners[i]),color,material)


def thatch_roof(s, x0, y0, x1, y1, eave, rise, overhang=.35, color=THATCH):
    """Chunky overhanging hip, with thick rounded eaves, reed courses and bound ridge."""
    x0 -= overhang; y0 -= overhang; x1 += overhang; y1 += overhang
    inset = min(x1-x0,y1-y0)*.27
    a=(x0,y0,eave); b=(x1,y0,eave); c=(x1,y1,eave); d=(x0,y1,eave)
    if x1-x0 >= y1-y0:
        r0=(x0+inset,(y0+y1)/2,eave+rise)
        r1=(x1-inset,(y0+y1)/2,eave+rise)
        faces=((a,b,r1,r0),(d,c,r1,r0))
        tips=((a,d,r0),(b,c,r1))
    else:
        r0=((x0+x1)/2,y0+inset,eave+rise)
        r1=((x0+x1)/2,y1-inset,eave+rise)
        faces=((a,d,r1,r0),(b,c,r1,r0))
        tips=((a,b,r0),(d,c,r1))
    for face in faces:
        s.quad(*face,color,"tile")
    for face in tips:
        s.tri(*face,tint(color,.86),"tile")
    for start,end in ((a,b),(b,c),(c,d),(d,a)):
        s.quad(start,end,(end[0],end[1],eave-.28),(start[0],start[1],eave-.28),tint(color,.72),"tile")
        beam(s,(start[0],start[1],eave-.16),(end[0],end[1],eave-.16),.11,tint(color,1.07),"tile")
    for face in faces:
        edge0,edge1,peak1,peak0=face
        for k in range(1,8):
            t=k/8
            p=lambda low,high: tuple(low[i]*(1-t)+high[i]*t for i in range(3))
            beam(s,p(edge0,peak0),p(edge1,peak1),.018,tint(color,.85 if k%2 else 1.08),"tile")
    for start,end,tip in tips:
        for k in range(1,6):
            t=k/6
            p=tuple(start[i]*(1-t)+end[i]*t for i in range(3))
            q=tuple(p[i]*.55+tip[i]*.45 for i in range(3))
            beam(s,p,q,.018,tint(color,.88),"tile")
    beam(s,r0,r1,.13,tint(color,1.11),"tile")
    for k in range(1,8):
        p=tuple(r0[i]*(1-k/8)+r1[i]*k/8 for i in range(3))
        beam(s,(p[0],p[1]-.15,p[2]+.05),(p[0],p[1]+.15,p[2]+.05),.022,TIMBER,"wood")


def thatch_gable_roof(s, x0, y0, x1, y1, eave, rise, axis="x", color=THATCH, converge=0.0, far_drop=0.0):
    """Solid thick golden gable with reed courses and a bound ridge."""
    o=.32; x0-=o; x1+=o; y0-=o; y1+=o
    x0+=converge*(x1-x0); y0+=converge*(y1-y0)
    a=(x0,y0,eave);b=(x1,y0,eave);c=(x1,y1,eave);d=(x0,y1,eave)
    if axis=="x":
        r0=(x0,(y0+y1)/2,eave+rise-far_drop*rise);r1=(x1,(y0+y1)/2,eave+rise)
        faces=((a,b,r1,r0),(d,c,r1,r0)); ends=((a,d,r0),(b,c,r1))
        edges=((a,b),(d,c))
    elif axis=="y":
        a=(x0,y0,eave-far_drop*rise);d=(x0,y1,eave-far_drop*rise)
        r0=((x0+x1)/2,y0,eave+rise-far_drop*rise*.5);r1=((x0+x1)/2,y1,eave+rise-far_drop*rise*.5)
        faces=((a,d,r1,r0),(b,c,r1,r0)); ends=((a,b,r0),(d,c,r1))
        edges=((a,d),(b,c))
    else:
        raise ValueError(axis)
    for f in faces:s.quad(*f,color,"tile")
    for f in ends:s.tri(*f,tint(color,.77),"tile")
    for start,end in edges:
        s.quad(start,end,(end[0],end[1],eave-.28),(start[0],start[1],eave-.28),tint(color,.72),"tile")
        beam(s,(start[0],start[1],eave-.15),(end[0],end[1],eave-.15),.12,tint(color,1.08),"tile")
    for edge0,edge1,peak1,peak0 in faces:
        for k in range(1,8):
            t=k/8
            p=lambda low,high: tuple(low[i]*(1-t)+high[i]*t for i in range(3))
            beam(s,p(edge0,peak0),p(edge1,peak1),.018,tint(color,.84 if k%2 else 1.08),"tile")
    beam(s,r0,r1,.13,tint(color,1.10),"tile")


def espadana(s, wall_y, x0, x1, z_base, h):
    """Three-niche stepped mission bell-gable, with bells and cross."""
    mid=(x0+x1)/2; y=wall_y
    # Opaque masonry behind the niches prevents transparency in the facade.
    s.box(x0,y-.18,z_base,x1,y+.18,z_base+.32,CORAL)
    s.box(x0+.35,y-.16,z_base+.32,x1-.35,y+.16,z_base+h*.68,CREAM)
    s.box(x0+.66,y-.15,z_base+h*.68,x1-.66,y+.15,z_base+h*.82,CORAL)
    s.box(mid-.82,y-.15,z_base+h*.82,mid+.82,y+.15,z_base+h*1.13,CREAM)
    for lo,hi,z in ((x0+.36,x0+.65,z_base+h*.66),(x1-.65,x1-.36,z_base+h*.66),
                     (mid-.84,mid-.59,z_base+h*1.10),(mid+.59,mid+.84,z_base+h*1.10)):
        s.box(lo,y-.20,z_base+.22,hi,y+.22,z,CORAL)
    for x,z,width,height in ((mid-.93,z_base+.51,.62,.83),(mid+.93,z_base+.51,.62,.83),
                              (mid,z_base+h*.82,.54,.67)):
        s.arch("left",x,z,width,height,.035,DARK,"wood",plane=y+.20)
        s.prism((x,y+.29),.13,.09,z+.16,z+.51,BRONZE,12,"metal")
        s.prism((x,y+.29),.17,.11,z+.39,z+.47,GOLD,12,"metal")
        s.prism((x,y+.29),.055,.055,z+.12,z+.21,DARK,8,"metal")
    # Curved shoulders and cap distinguish this silhouette from a plain pediment.
    for side in (-1,1):
        points=[(mid+side*1.95,y,z_base+.35),(mid+side*1.70,y,z_base+h*.70),
                (mid+side*1.12,y,z_base+h*.79),(mid+side*.78,y,z_base+h*1.12)]
        for a,b in zip(points,points[1:]):beam(s,a,b,.10,CORAL,"stone")
    beam(s,(mid-.88,y,z_base+h*1.13),(mid+.88,y,z_base+h*1.13),.11,CORAL,"stone")
    cross(s,mid,y,z_base+h*1.13,.64)


def veranda_posts(s, x0, y0, x1, y1, z0, z1, step=1.4, color=TIMBER):
    """Posts around the visible front and side, with a low balustrade."""
    nx=max(1,math.ceil((x1-x0)/step));ny=max(1,math.ceil((y1-y0)/step))
    front=[x0+(x1-x0)*i/nx for i in range(nx+1)]
    side=[y0+(y1-y0)*i/ny for i in range(ny+1)]
    for x in front:beam(s,(x,y1,z0),(x,y1,z1),.075,color)
    for y in side:beam(s,(x1,y,z0),(x1,y,z1),.075,color)
    beam(s,(x0,y1,z1),(x1,y1,z1),.08,color)
    beam(s,(x1,y0,z1),(x1,y1,z1),.08,color)
    for a,b in zip(front,front[1:]):
        beam(s,(a,y1,z0+.50),(b,y1,z0+.50),.043,color)
        for j in (1,2,3):
            x=a+(b-a)*j/4
            beam(s,(x,y1,z0+.08),(x,y1,z0+.50),.022,color)
    for a,b in zip(side,side[1:]):
        beam(s,(x1,a,z0+.50),(x1,b,z0+.50),.043,color)
        for j in (1,2,3):
            y=a+(b-a)*j/4
            beam(s,(x1,y,z0+.08),(x1,y,z0+.50),.022,color)


def palm_pot(s, x, y, z=.4):
    """Terracotta vessel and readable fanned palm fronds."""
    s.prism((x,y),.22,.22,z,z+.36,RED,12,"tile")
    s.prism((x,y),.26,.26,z+.31,z+.39,tint(RED,.82),12,"tile")
    beam(s,(x,y,z+.37),(x,y,z+1.10),.035,TIMBER)
    for i in range(9):
        a=2*math.pi*i/9
        end=(x+.55*math.cos(a),y+.55*math.sin(a),z+.76)
        beam(s,(x,y,z+1.13),end,.022,MOSS,"wood")
        # Two broad triangular leaf halves form each frond.
        side=(-math.sin(a)*.12,math.cos(a)*.12)
        s.tri((x,y,z+1.13),(x+.30*math.cos(a)+side[0],y+.30*math.sin(a)+side[1],z+.96),end,MOSS,"cloth")
        s.tri((x,y,z+1.13),end,(x+.30*math.cos(a)-side[0],y+.30*math.sin(a)-side[1],z+.96),tint(MOSS,.86),"cloth")


def cross(s,x,y,z,h=.62):
    beam(s,(x,y,z),(x,y,z+h),.055,DARK,"metal")
    beam(s,(x-.24,y,z+h*.68),(x+.24,y,z+h*.68),.048,DARK,"metal")


def foundation(s,fw,fh,height,color=ADOBE,deck=False):
    s.box(0,0,0,fw,fh,.28,CORAL)
    s.box(.10,.10,.28,fw-.10,fh-.10,.43,DECK if deck else CREAM,"wood" if deck else "stone")
    s.box(.30,.28,.43,fw-.30,fh-.30,height,color,"wood" if deck else "stone")
    s.box(.26,fh-.34,height-.15,fw-.26,fh-.19,height+.03,tint(CORAL,.85))
    s.box(fw-.34,.26,height-.15,fw-.19,fh-.26,height+.03,tint(CORAL,.85))
    for x in (.5,fw-.5):
        s.box(x-.11,fh-.38,.43,x+.11,fh-.17,height,tint(color,.83))
    for y in (.5,fh-.5):
        s.box(fw-.38,y-.11,.43,fw-.17,y+.11,height,tint(color,.83))


def door(s,x,z=.44,width=1.1,height=1.75,plane=None,steps=True):
    face=s.fh if plane is None else plane
    s.arch("left",x,z,width,height,.055,TIMBER,"wood",plane=face)
    beam(s,(x,face+.09,z),(x,face+.09,z+height-.13),.021,DARK)
    s.prism((x+.22,face+.13),.035,.035,z+.85,z+.91,GOLD,8,"metal")
    if steps:
        for i in range(2):
            s.box(x-width*.66-i*.08,face+.08+i*.13,.18+i*.12,
                  x+width*.66+i*.08,face+.40+i*.15,.29+i*.12,CORAL)


def shutter_window(s,wall,pos,z,width=.62,height=.82,plane=None,bars=False):
    s.arch(wall,pos,z,width,height,.045,GLASS,"glass",plane=plane)
    face=(s.fh if wall=="left" else s.fw) if plane is None else plane
    for side in (-1,1):
        q=pos+side*(width*.67)
        if wall=="left":s.box(q-.15,face+.035,z,q+.15,face+.09,z+height,TIMBER,"wood")
        else:s.box(face+.035,q-.15,z,face+.09,q+.15,z+height,TIMBER,"wood")
    if bars:
        for u in (-width*.23,width*.23):
            a=(pos+u,face+.12,z+.05) if wall=="left" else (face+.12,pos+u,z+.05)
            b=(pos+u,face+.12,z+height-.08) if wall=="left" else (face+.12,pos+u,z+height-.08)
            beam(s,a,b,.022,DARK,"metal")


def barrel(s,x,y,z=.43):
    s.prism((x,y),.23,.23,z,z+.53,TIMBER,16,"wood")
    for zz in (z+.08,z+.42):s.prism((x,y),.25,.25,zz,zz+.035,DARK,16,"metal")


def crate(s,x,y,z=.43,w=.46):
    s.box(x,y,z,x+w,y+w,z+w,DECK,"wood")
    beam(s,(x,y+w+.01,z),(x+w,y+w+.01,z+w),.022,CREAM)


def sack(s,x,y,z=.43,color=RED):
    s.prism((x,y),.23,.28,z,z+.37,color,12,"cloth")
    s.prism((x,y),.16,.20,z+.35,z+.42,tint(color,.82),12,"cloth")


def lantern(s,wall,pos,z,plane=None):
    face=(s.fh if wall=="left" else s.fw) if plane is None else plane
    x,y=(pos,face+.22) if wall=="left" else (face+.22,pos)
    s.prism((x,y),.13,.13,z,z+.30,GLASS,8,"glass")
    s.prism((x,y),.17,.17,z+.27,z+.34,TIMBER,8,"metal")
    beam(s,(x,y,z+.35),(x,y,z+.57),.022,DARK,"metal")


def striped_awning(s,wall,pos,z,width,projection=.68,segments=10):
    face=s.fh if wall=="left" else s.fw
    for i in range(segments):
        u0=pos-width/2+width*i/segments;u1=pos-width/2+width*(i+1)/segments
        color=RED if i%2==0 else CREAM
        if wall=="left":
            s.quad((u0,face,z),(u1,face,z),(u1,face+projection,z-.38),(u0,face+projection,z-.38),color,"cloth")
            s.tri((u0,face+projection,z-.38),(u1,face+projection,z-.38),((u0+u1)/2,face+projection,z-.50),color,"cloth")
        else:
            s.quad((face,u0,z),(face,u1,z),(face+projection,u1,z-.38),(face+projection,u0,z-.38),color,"cloth")
            s.tri((face+projection,u0,z-.38),(face+projection,u1,z-.38),(face+projection,(u0+u1)/2,z-.50),color,"cloth")


def steps(s,x,y_top,z_top,width=1.6,depth=.85):
    for i in range(4):
        y0=y_top+i*depth/4
        top=z_top*(3-i)/4
        s.box(x-width/2,y0,0,x+width/2,y0+depth/4,top,DECK,"wood")


def small_house(s,fw,fh,door_x,roof_z=3.25):
    foundation(s,fw,fh,roof_z,ADOBE)
    door(s,door_x)
    for x in (1.15,fw-1.15):shutter_window(s,"left",x,1.36)
    for y in (1.25,fh-1.25):shutter_window(s,"right",y,1.36)
    thatch_roof(s,.28,.28,fw-.28,fh-.28,roof_z+.06,1.35,color=tint(THATCH,.96))


def church(s):
    foundation(s,9,7,4.25,CORAL)
    s.box(.72,.60,.43,8.28,6.72,4.47,ADOBE)
    for y in (1.45,3.45,5.35):s.arch("right",y,1.32,.58,1.65,.05,GLASS,"glass")
    door(s,4.5,width=1.55,height=2.35,plane=7.02)
    s.arch("left",4.5,3.03,.70,.76,.05,GLASS,"glass",plane=7.02)
    for i in range(10):
        a=2*math.pi*i/10
        beam(s,(4.5,7.09,3.40),(4.5+.34*math.cos(a),7.09,3.40+.34*math.sin(a)),.019,CORAL)
    thatch_gable_roof(s,.85,.55,8.15,6.62,4.49,1.35,axis="y")
    espadana(s,7.04,1.35,7.65,4.43,1.85)
    for x in (1.25,7.75):palm_pot(s,x,7.39)


def shipyard(s):
    s.box(0,0,0,9,6,.28,CORAL)
    s.box(.12,.12,.28,8.88,5.88,.45,DECK,"wood")
    # A continuous dark rear wall keeps the large open bay opaque.
    s.box(.42,.30,.45,6.0,.52,3.20,DARK,"wood")
    for x in (.55,2.25,4.05,5.85):
        for y in (.52,5.78):beam(s,(x,y,.45),(x,y,3.35),.11,TIMBER)
    for y in (.52,5.78):
        beam(s,(.55,y,3.35),(5.85,y,3.35),.11,TIMBER)
        beam(s,(.55,y,3.35),(3.20,y,4.48),.09,TIMBER)
        beam(s,(3.20,y,4.48),(5.85,y,3.35),.09,TIMBER)
    # Keel and five rib arches are mounted on visible support blocks.
    beam(s,(3.2,1.0,.80),(3.2,5.0,.80),.10,TIMBER)
    for y in (1.0,1.9,2.8,3.7,4.6):
        s.box(2.8,y-.15,.45,3.6,y+.15,.84,DECK,"wood")
        previous=None
        for j in range(17):
            a=math.pi*j/16
            point=(3.2+1.75*math.cos(a),y,.88+.95*math.sin(a))
            if previous:beam(s,previous,point,.06,DECK)
            previous=point
    thatch_gable_roof(s,.46,.42,5.94,5.67,3.48,1.14,axis="y",converge=.025,far_drop=.018)
    for x in (6.25,7.00,7.75):
        for y in (1.1,1.52):beam(s,(x,y,.53),(x+.12,y,1.32),.09,DECK)
    for y in (4.30,4.85):crate(s,6.5,y)
    for x in (6.45,7.25):barrel(s,x,5.27)
    beam(s,(8.22,1.18,.45),(8.22,1.18,5.30),.10,TIMBER)
    beam(s,(8.22,1.18,5.30),(9.45,2.25,4.85),.09,TIMBER)
    beam(s,(8.22,1.18,4.30),(9.45,2.25,4.85),.05,TIMBER)
    beam(s,(9.45,2.25,4.85),(9.45,2.25,.74),.018,DARK,"metal")
    beam(s,(9.45,2.25,.74),(9.57,2.25,.65),.033,BRONZE,"metal")


def bank(s):
    foundation(s,8,6,4.30,CORAL)
    s.box(.28,.28,2.42,7.72,5.72,2.56,CREAM)
    door(s,4,width=1.42,height=2.16)
    for z in (1.0,2.94):
        for x in (1.15,2.35,5.65,6.85):shutter_window(s,"left",x,z,.50,.74,bars=True)
        for y in (1.18,3.0,4.82):shutter_window(s,"right",y,z,.53,.78,bars=True)
    for x in (.36,2.85,5.15,7.64):s.box(x-.13,5.60,.43,x+.13,5.92,4.33,CREAM)
    for y in (.36,2.0,4.0,5.64):s.box(7.61,y-.13,.43,7.94,y+.13,4.33,CREAM)
    s.box(.18,.16,4.30,7.82,5.84,4.56,tint(CORAL,.84))
    thatch_roof(s,.22,.20,7.78,5.80,4.57,.58,overhang=.12,color=(140, 143, 108))
    s.box(.18,5.67,4.31,7.82,5.92,4.65,tint(CORAL,.74))
    s.box(7.68,.17,4.31,7.94,5.83,4.65,tint(CORAL,.74))
    for x in (1.42,6.58):lantern(s,"left",x,2.08)


def inn(s):
    foundation(s,8,6,4.35,ADOBE)
    s.box(.31,.30,2.25,7.69,5.71,2.39,TIMBER,"wood")
    door(s,4)
    for z in (1.18,2.96):
        for x in (1.2,2.45,5.55,6.8):shutter_window(s,"left",x,z,.52,.72)
        for y in (1.2,3.0,4.8):shutter_window(s,"right",y,z,.53,.73)
    # Wrap-around lower porch and second-floor balcony.
    for z in (.48,2.43):
        s.box(.16,5.64,z,8.40,6.68,z+.17,DECK,"wood")
        s.box(7.70,.18,z,8.44,6.68,z+.17,DECK,"wood")
    veranda_posts(s,.22,.20,8.37,6.62,.64,2.39,step=1.55)
    veranda_posts(s,.22,.20,8.37,6.62,2.60,4.18,step=1.55)
    steps(s,4,6.60,.63,1.64,.75)
    for x,y in ((.75,6.89),(7.35,6.88),(8.72,2.2)):palm_pot(s,x,y,.48)
    thatch_roof(s,.15,.12,8.22,6.34,4.48,1.43)


def market(s):
    foundation(s,8,6,3.68,ADOBE)
    s.box(1.04,5.75,.46,6.98,5.84,3.10,DARK,"wood")
    for x in (.48,1.03,6.98,7.52):beam(s,(x,5.84,.44),(x,5.84,3.65),.10,TIMBER)
    s.box(1.22,5.86,.45,6.81,6.15,1.18,DECK,"wood")
    striped_awning(s,"left",4,3.12,6.65,.74,12)
    for y in (1.05,2.95,4.82):
        s.arch("right",y,1.07,.76,1.08,.05,GLASS,"glass")
        striped_awning(s,"right",y,2.78,1.12,.48,6)
        crate(s,8.07,y-.24)
    for x,y,col in ((1.42,6.35,RED),(2.12,6.48,GOLD),(2.83,6.31,MOSS),(5.78,6.42,BRONZE)):
        sack(s,x,y,.43,col)
    for x,y in ((3.62,6.32),(4.22,6.40),(6.50,6.25)):crate(s,x,y)
    for i in range(3):
        y=5.96+i*.16
        beam(s,(5.02,y,.48),(5.56,y,.48),.025,CREAM)
    thatch_roof(s,.27,.25,7.73,5.75,3.76,1.35)


def office(s):
    foundation(s,8,6,3.80,ADOBE,deck=True)
    door(s,4,width=1.30,height=1.94)
    for x in (1.15,2.35,5.65,6.85):shutter_window(s,"left",x,1.35,.53,.82)
    for y in (1.1,2.95,4.75):shutter_window(s,"right",y,1.30,.58,.83)
    s.box(.22,5.70,.42,8.26,6.73,.67,DECK,"wood")
    s.box(7.70,.25,.42,8.28,6.73,.67,DECK,"wood")
    veranda_posts(s,.24,.28,8.23,6.69,.66,3.57,step=1.46)
    steps(s,4,6.68,.64,1.75,.72)
    for x in (2.97,5.03):lantern(s,"left",x,2.33)
    for x in (.92,7.05):palm_pot(s,x,6.94,.45)
    thatch_roof(s,.16,.16,8.16,6.40,3.87,1.38)


def tavern(s):
    foundation(s,8,6,3.42,CREAM)
    door(s,2.18)
    for x in (1.1,3.68,6.75):shutter_window(s,"left",x,1.42,.55,.79)
    for y in (1.18,3.12,4.82):shutter_window(s,"right",y,1.40,.55,.77)
    # Dark timber framing is structural, not a painted surface pattern.
    for x in (.36,2.68,4.36,7.62):beam(s,(x,5.78,.48),(x,5.78,3.42),.075,TIMBER)
    for y in (.36,2.65,5.67):beam(s,(7.77,y,.48),(7.77,y,3.42),.075,TIMBER)
    for z in (1.04,2.55):
        beam(s,(.36,5.83,z),(7.64,5.83,z),.057,TIMBER)
        beam(s,(7.80,.36,z),(7.80,5.67,z),.057,TIMBER)
    thatch_gable_roof(s,.28,.28,7.74,5.72,3.48,1.40,axis="x",color=tint(THATCH,.91),converge=.025)
    s.box(4.24,3.30,3.10,7.70,5.95,4.05,ADOBE)
    thatch_gable_roof(s,4.10,2.68,7.86,6.02,4.06,.82,axis="y",color=tint(THATCH,.88),converge=.025)
    s.box(5.53,5.97,4.10,6.39,6.21,4.57,ADOBE)
    s.arch("left",5.96,4.18,.43,.45,.04,GLASS,"glass",plane=6.21)
    thatch_gable_roof(s,5.45,5.75,6.48,6.24,4.60,.35,axis="y")
    for x in (1.0,3.30):barrel(s,x,6.38)
    for x in (1.38,3.04):lantern(s,"left",x,2.45)
    s.box(8.04,3.69,1.12,8.29,4.55,1.26,DECK,"wood")
    for y in (3.86,4.12,4.38):s.prism((8.20,y),.10,.10,1.24,1.42,RED,8,"cloth")


def wharf(s):
    # Pier pilings, visible under a plank deck suspended above ground.
    for x in (.48,1.85,3.5,5.15,6.52):
        for y in (.52,3.0,5.55):beam(s,(x,y,0),(x,y,1.04),.12,TIMBER)
    s.box(.10,.10,.94,6.90,5.95,1.16,DECK,"wood")
    for x in range(1,7):
        beam(s,(x,.12,1.17),(x,5.93,1.17),.012,tint(TIMBER,.9))
    for y in (.52,1.75,3.0,4.25,5.52):
        for x in (.17,6.83):beam(s,(x,y,1.13),(x,y,2.04),.05,TIMBER)
    beam(s,(.17,.52,1.91),(.17,5.52,1.91),.05,TIMBER)
    beam(s,(6.83,.52,1.91),(6.83,5.52,1.91),.05,TIMBER)
    for x in (.20,1.40,5.60,6.80):beam(s,(x,5.86,1.13),(x,5.86,1.96),.05,TIMBER)
    beam(s,(.20,5.86,1.93),(1.40,5.86,1.93),.05,TIMBER)
    beam(s,(5.60,5.86,1.93),(6.80,5.86,1.93),.05,TIMBER)
    steps(s,3.5,5.90,1.12,2.15,1.48)
    s.box(.75,.75,1.17,6.25,4.64,3.72,TIMBER,"wood")
    for y in (1.45,2.20,2.95,3.70):
        beam(s,(6.28,y,1.25),(6.28,y,3.55),.025,DECK)
    door(s,3.42,z=1.18,width=1.52,height=2.15,plane=4.64,steps=False)
    for x in (1.35,5.65):shutter_window(s,"left",x,2.22,.55,.72,plane=4.64)
    thatch_roof(s,.72,.69,6.28,4.68,3.76,1.24)
    for x,y in ((1.13,5.07),(5.82,5.15)):barrel(s,x,y,1.17)
    for x,y in ((.55,4.67),(5.37,4.88),(6.03,4.92)):crate(s,x,y,1.17)


def fortune(s):
    small_house(s,7,5,3.24)
    for x in (1.18,5.80):palm_pot(s,x,5.45)
    lantern(s,"left",4.55,2.14)
    beam(s,(4.55,5.23,2.78),(4.55,5.56,2.78),.028,TIMBER)
    for i in range(12):
        a=math.radians(-115+i*230/12);b=math.radians(-115+(i+1)*230/12)
        beam(s,(4.55+.18*math.cos(a),5.58,2.78+.18*math.sin(a)),
             (4.55+.18*math.cos(b),5.58,2.78+.18*math.sin(b)),.022,GOLD,"metal")
    for x in (1.75,5.20):s.box(x-.38,5.02,1.18,x+.38,5.10,1.28,tint(CORAL,.82))


def house_res(s):
    small_house(s,7,5,3.5,3.48)
    for x in (2.12,4.86):
        s.prism((x,5.50),.18,.18,.40,.69,RED,10,"tile")
        for i in range(5):
            a=2*math.pi*i/5
            s.prism((x+.10*math.cos(a),5.5+.10*math.sin(a)),.06,.06,.70,.82,MOSS,8,"cloth")
    for x in (1.15,5.85):
        beam(s,(x-.35,5.12,1.20),(x+.35,5.12,1.20),.026,TIMBER)
    palm_pot(s,7.32,3.70)


def itemshop(s):
    small_house(s,7,5,3.47)
    striped_awning(s,"left",3.47,2.72,2.46,.70,8)
    for x,y in ((.67,5.40),(1.28,5.70),(5.85,5.41)):crate(s,x,y)
    for x,y,col in ((2.05,5.69,CREAM),(5.06,5.66,RED),(6.50,5.58,GOLD)):
        sack(s,x,y,.42,col)
    palm_pot(s,7.35,3.77)


def house_deco(s):
    small_house(s,6,5,2.92,3.10)
    for x in (1.15,4.95):palm_pot(s,x,5.43)
    s.box(.40,4.84,.40,1.54,5.20,.52,CORAL)
    s.box(4.43,4.84,.40,5.57,5.20,.52,CORAL)


BUILDINGS = (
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
    ("house_deco", (576,480),6,5,house_deco),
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
