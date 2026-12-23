"""Build the eleven remaining Lisbon building atlas cells.

Requires Python 3, numpy, Pillow and OpenCV. Run explicitly; import is side-effect free.
The rasterizer, projection, texture cleanup, contour and normal encoding are
imported unchanged from the verified bld_08 renderer.
"""
from __future__ import annotations

import math
import time
from pathlib import Path

import numpy as np
from PIL import Image

import uv_render_bld08 as engine

ROOT = Path(__file__).resolve().parents[1]
COLOR = ROOT / "web/assets/art/buildings/bld_style_0.png"
NORMAL = ROOT / "web/assets/art/buildings/bld_style_0_nrm.png"
PREVIEW = ROOT / "tools/out_bld0_all12_preview.png"
SLOTS = {
    0: (161,49,1200,765), 1: (1451,35,2133,669),
    2: (2350,0,2977,571), 3: (3172,35,3804,572),
    4: (48,811,738,1348), 5: (825,810,1512,1348),
    6: (1610,810,2278,1348), 7: (2379,811,3059,1348),
    9: (79,1385,608,1836), 10: (761,1386,1288,1835),
    11: (1440,1388,1969,1837),
}
PRESERVE = (3144,871,3748,1351)
SLIVER = (3748,871,3785,1351)
PARCHMENT = (239,227,202)


class Mesh:
    def __init__(self):
        self.faces: list[engine.Face] = []

    def face(self, points, texture="stone", uv=None, repeat=False, shade=(1.,1.,1.), effect=""):
        p = np.asarray(points, np.float64)
        if uv is None:
            uv = [(0,1),(1,1),(1,0),(0,0)][:len(p)]
        t = np.asarray(uv, np.float64)
        for i in range(1,len(p)-1):
            self.faces.append(engine.Face(p[[0,i,i+1]],t[[0,i,i+1]],
                                          texture,repeat,shade,effect))

    def beam(self, a, b, width=.08, texture="wood"):
        a,b = np.asarray(a,float),np.asarray(b,float)
        d=b-a
        q=np.cross(d,(0.,0.,1.))
        if np.linalg.norm(q)<1e-8:
            q=np.array((1.,0.,0.))
        q=q/np.linalg.norm(q)*width/2
        self.face([a-q,b-q,b+q,a+q],texture)


def box_uv(m,x0,y0,z0,x1,y1,z1,front="ivory_plain",side="slate_plain",top="stone"):
    m.face([(x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)],front)
    m.face([(x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)],side)
    m.face([(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)],top)


def hip_roof(m,x0,y0,x1,y1,z,rise=.95,e=.20):
    a=(x0-e,y0-e,z); b=(x1+e,y0-e,z)
    c=(x1+e,y1+e,z); d=(x0-e,y1+e,z)
    inset=min((x1-x0)*.24,(y1-y0)*.38)
    r0=(x0+inset,(y0+y1)/2,z+rise)
    r1=(x1-inset,(y0+y1)/2,z+rise)
    for poly,shade in (([a,b,r1,r0],(1,1,1)),
                       ([b,c,r1],(.85,.86,.90)),
                       ([d,c,r1,r0],(.90,.91,.94)),
                       ([a,d,r0],(1,1,1))):
        m.face(poly,"roof",repeat=True,shade=shade)
    for u,v in ((a,r0),(d,r0),(r0,r1),(r1,b),(r1,c)):
        m.beam(u,v,.045,"cap_light")


def gable_roof(m,x0,y0,x1,y1,z,rise=1.,e=.20):
    # Ridge follows Y; the front gable looks toward -Y.
    a=(x0-e,y0-e,z); b=(x1+e,y0-e,z)
    c=(x1+e,y1+e,z); d=(x0-e,y1+e,z)
    f=((x0+x1)/2,y0-e,z+rise)
    r=((x0+x1)/2,y1+e,z+rise)
    m.face([a,d,r,f],"roof",repeat=True)
    m.face([f,r,c,b],"roof",repeat=True,shade=(.86,.88,.92))
    m.face([a,b,f],"stone")
    for u,v in ((a,f),(f,b),(f,r),(d,r),(r,c)):
        m.beam(u,v,.045,"cap_light")


def dome_uv(m,cx,cy,z,rx,ry,height=1.3):
    n=16; rings=6
    for j in range(rings):
        t0=(j/rings)*math.pi/2
        t1=((j+1)/rings)*math.pi/2
        for i in range(n):
            a0=2*math.pi*i/n; a1=2*math.pi*(i+1)/n
            def pt(t,a):
                return (cx+rx*math.cos(t)*math.cos(a),
                        cy+ry*math.cos(t)*math.sin(a),
                        z+height*math.sin(t))
            m.face([pt(t0,a0),pt(t0,a1),pt(t1,a1),pt(t1,a0)],
                   "roof",repeat=True,shade=(.93,.91,.90) if i%2 else (1,1,1))
    for i in range(n):
        a=2*math.pi*i/n
        m.beam((cx+rx*math.cos(a),cy+ry*math.sin(a),z),
               (cx,cy,z+height),.025,"cap_dark")
    box_uv(m,cx-.055,cy-.055,z+height,cx+.055,cy+.055,z+height+.24,"brass","brass","brass")


def cupola(m,cx,cy,z,w=.85):
    box_uv(m,cx-w/2,cy-w/2,z,cx+w/2,cy+w/2,z+.75)
    hip_roof(m,cx-w/2,cy-w/2,cx+w/2,cy+w/2,z+.75,.42,.09)


def window_3d(m,x,y,z,w=.62,h=.80,wall="front",arched=False):
    if wall=="front":
        yy=y-.018
        p=[(x-w/2,yy,z),(x+w/2,yy,z),(x+w/2,yy,z+h),(x-w/2,yy,z+h)]
        m.face(p,"window_single")
        for a,b in ((p[0],p[3]),(p[1],p[2]),(p[3],p[2])):
            m.beam(a,b,.075,"stone")
        m.beam((x,yy-.006,z),(x,yy-.006,z+h),.035,"stone")
        m.beam((x-w/2-.08,yy-.03,z-.045),(x+w/2+.08,yy-.03,z-.045),.085,"stone")
    else:
        xx=x+.018
        p=[(xx,y-w/2,z),(xx,y+w/2,z),(xx,y+w/2,z+h),(xx,y-w/2,z+h)]
        m.face(p,"window_single")
        for a,b in ((p[0],p[3]),(p[1],p[2]),(p[3],p[2])):
            m.beam(a,b,.075,"stone")
        m.beam((xx+.006,y,z),(xx+.006,y,z+h),.035,"stone")
        m.beam((xx+.03,y-w/2-.08,z-.045),(xx+.03,y+w/2+.08,z-.045),.085,"stone")
    if arched:
        # Faceted raised masonry arch stays in the wall plane.
        for i in range(6):
            a0=math.pi*i/6; a1=math.pi*(i+1)/6
            if wall=="front":
                a=(x+(w/2)*math.cos(a0),y-.025,z+h+.17*math.sin(a0))
                b=(x+(w/2)*math.cos(a1),y-.025,z+h+.17*math.sin(a1))
            else:
                a=(x+.025,y+(w/2)*math.cos(a0),z+h+.17*math.sin(a0))
                b=(x+.025,y+(w/2)*math.cos(a1),z+h+.17*math.sin(a1))
            m.beam(a,b,.035,"stone")


def door_arch_3d(m,x,y=0,z=.22,w=1.20,h=1.72,wall="front"):
    if wall=="front":
        m.face([(x-w/2,y-.035,z),(x+w/2,y-.035,z),
                (x+w/2,y-.035,z+h),(x-w/2,y-.035,z+h)],"door_single")
        for edge in (x-w/2,x+w/2):
            m.beam((edge,y-.055,z),(edge,y-.055,z+h-.16),.095,"stone")
        for i in range(7):
            a=math.pi*i/7; b=math.pi*(i+1)/7
            m.beam((x+w/2*math.cos(a),y-.055,z+h-.16+.16*math.sin(a)),
                   (x+w/2*math.cos(b),y-.055,z+h-.16+.16*math.sin(b)),.09,"stone")
    else:
        m.face([(x+.035,y-w/2,z),(x+.035,y+w/2,z),
                (x+.035,y+w/2,z+h),(x+.035,y-w/2,z+h)],"door_single")


def awning_3d(m,x0,x1,y,z,depth=.62):
    bands=8
    for i in range(bands):
        xa=x0+(x1-x0)*i/bands; xb=x0+(x1-x0)*(i+1)/bands
        tex="roof" if i%2 else "ivory_plain"
        m.face([(xa,y,z),(xb,y,z),(xb,y-depth,z-.35),(xa,y-depth,z-.35)],tex)
    m.beam((x0,y-depth,z-.35),(x1,y-depth,z-.35),.04,"wood")


def side_awning_3d(m,x,y0,y1,z,depth=.48):
    for i in range(8):
        ya=y0+(y1-y0)*i/8; yb=y0+(y1-y0)*(i+1)/8
        tex="roof" if i%2 else "ivory_plain"
        m.face([(x,ya,z),(x,yb,z),(x+depth,yb,z-.35),
                (x+depth,ya,z-.35)],tex)
    m.beam((x+depth,y0,z-.35),(x+depth,y1,z-.35),.04,"wood")


def balcony_3d(m,x0,y0,x1,y1,z):
    box_uv(m,x0,y0,z,x1,y1,z+.10,"wood","wood","wood")
    for x in np.linspace(x0,x1,7):
        box_uv(m,x-.025,y0-.015,z+.1,x+.025,y0+.04,z+.43,"wood","wood","wood")
    for y in np.linspace(y0,y1,5):
        box_uv(m,x1-.04,y-.025,z+.1,x1+.015,y+.025,z+.43,"wood","wood","wood")
    m.beam((x0,y0,z+.43),(x1,y0,z+.43),.055,"wood")
    m.beam((x1,y0,z+.43),(x1,y1,z+.43),.055,"wood")


def crate_3d(m,x,y,z=.02,s=.34):
    box_uv(m,x,y,z,x+s,y+s,z+s,"wood","wood","wood")
    m.beam((x,y-.01,z),(x+s,y-.01,z+s),.025,"ink")


def barrel_3d(m,x,y,z=.02,r=.17,h=.43):
    n=12
    for i in range(n):
        a=2*math.pi*i/n; b=2*math.pi*(i+1)/n
        def p(t,zz): return (x+r*math.cos(t),y+r*math.sin(t),zz)
        m.face([p(a,z),p(b,z),p(b,z+h),p(a,z+h)],"wood")
    for zz in (z+.09,z+h-.08):
        m.beam((x-r,y,zz),(x+r,y,zz),.018,"ink")


def stone_plinth(m,x0,y0,x1,y1,z=.22):
    m.face([(x0,y0-.026,0),(x1,y0-.026,0),
            (x1,y0-.026,z),(x0,y0-.026,z)],"stone_strip")
    m.face([(x1+.026,y0,0),(x1+.026,y1,0),
            (x1+.026,y1,z),(x1+.026,y0,z)],"stone_strip")


def string_course(m,w,d,z,thickness=.055):
    m.face([(0,-.038,z),(w,-.038,z),(w,-.038,z+thickness),
            (0,-.038,z+thickness)],"stone_strip")
    m.face([(w+.038,0,z),(w+.038,d,z),(w+.038,d,z+thickness),
            (w+.038,0,z+thickness)],"stone_strip")


def front_windows(m,w,z,h=.78,positions=(.2,.5,.8),width=.48):
    for fraction in positions:
        window_3d(m,w*fraction,0,z,width,h)


def side_windows(m,w,d,z,h=.78,positions=(.22,.5,.78),width=.48):
    for fraction in positions:
        window_3d(m,w,d*fraction,z,width,h,"side")


def door_pediment(m,x,y,width,z_top,depth=.35):
    # Open stone jambs and lintel keep the doorway visible.
    for edge in (x-width/2,x+width/2):
        box_uv(m,edge-.07,y-depth,.22,edge+.07,y-.04,z_top,
               "stone","stone","stone")
    m.beam((x-width/2-.12,y-depth,z_top),
           (x+width/2+.12,y-depth,z_top),.12,"stone")
    apex=(x,y-depth,z_top+.43)
    m.face([(x-width/2-.18,y-depth,z_top),
            (x+width/2+.18,y-depth,z_top),apex],"stone")


def timber_frame_3d(m,x0,y0,x1,y1,z):
    for x in (x0,x1):
        for y in (y0,y1):
            box_uv(m,x-.10,y-.10,0,x+.10,y+.10,z,"wood","wood","wood")
    for y in (y0,y1):
        m.beam((x0,y,z),(x1,y,z),.20,"wood")
        m.beam((x0,y,z),(x0+(x1-x0)/2,y,z+1.0),.19,"wood")
        m.beam((x1,y,z),(x0+(x1-x0)/2,y,z+1.0),.19,"wood")
    for x in (x0,x1):
        m.beam((x,y0,z),(x,y1,z),.18,"wood")


def ship_hull_frame_3d(m,cx,cy,z,length=3.15):
    # Heavy open caravel hull: nine curved frames and two planking ribbons.
    y0=cy-length/2; y1=cy+length/2
    m.beam((cx,y0,z),(cx,y1,z),.22,"cap_dark")
    for y in np.linspace(y0+.15,y1-.15,9):
        for side in (-1,1):
            p0=(cx,y,z)
            p1=(cx+side*.48,y,z+.27)
            p2=(cx+side*.82,y,z+.83)
            m.beam(p0,p1,.16,"wood")
            m.beam(p1,p2,.15,"wood")
    for side in (-1,1):
        for x,zz in ((.48,.27),(.68,.58),(.82,.83)):
            m.beam((cx+side*x,y0+.15,z+zz),
                   (cx+side*x,y1-.15,z+zz),.13,"wood")
    for y in (y0+.35,cy,y1-.35):
        box_uv(m,cx-.24,y-.20,z-.32,cx+.24,y+.20,z-.02,
               "cap_dark","cap_dark","cap_dark")


def standard(m,w,d,h,style,roof="hip"):
    box_uv(m,0,0,0,w,d,h)
    stone_plinth(m,0,0,w,d)
    if roof=="hip": hip_roof(m,0,0,w,d,h)
    else: gable_roof(m,0,0,w,d,h,1.1)
    door_x=w*.37 if style in ("residence_a","residence_c") else w*.50
    door_w=1.30 if style=="church" else 1.17 if style.startswith("residence") else 1.20
    door_h=1.80 if style=="church" else 1.68 if style.startswith("residence") else 1.72
    door_arch_3d(m,door_x,0,.22,door_w,door_h)
    if style=="church":
        front_windows(m,w,.70,1.12,(.18,.82),.58)
        window_3d(m,w/2,0,h+.12,.58,.64,arched=True)
        side_windows(m,w,d,.72,1.18,(.22,.50,.78),.68)
    elif style in ("bank","inn","office","residence_a","residence_b","residence_c"):
        if style in ("bank","inn","office"):
            front_windows(m,w,.48,.88,(.18,.82),.68)
            side_windows(m,w,d,.48,.88,(.20,.50,.80),.68)
        else:
            front_windows(m,w,.48,.88,(.78,) if style!="residence_b" else (.17,.83),.68)
            side_windows(m,w,d,.48,.88,(.30,.70),.68)
        upper=2.55 if style=="inn" else 2.40 if style=="bank" else 2.35
        front_windows(m,w,upper,.80,
                      (.25,.75) if style.startswith("residence") else (.18,.50,.82),.60)
        side_windows(m,w,d,upper,.80,
                     (.30,.70) if style.startswith("residence") else (.20,.50,.80),.60)
    else:
        front_windows(m,w,.64,.92,(.19,.81),.72)
        side_windows(m,w,d,.64,.92,(.20,.50,.80),.70)
        if style=="tavern":
            front_windows(m,w,2.40,.82,(.18,.50,.82),.62)
            side_windows(m,w,d,2.40,.82,(.20,.50,.80),.62)


def build(idx):
    m=Mesh()
    dims={
        0:(8.6,5.2,3.35),1:(5.6,4.8,3.20),2:(6.9,4.6,3.1),
        3:(5.6,4.8,4.15),4:(5.8,4.9,4.15),5:(5.8,4.9,3.35),
        6:(5.6,4.8,3.85),7:(5.7,4.9,3.95),
        9:(4.8,4.2,3.75),10:(4.8,4.2,3.85),11:(4.8,4.2,3.75)}
    w,d,h=dims[idx]
    if idx==0:
        box_uv(m,0,0,0,w,d,h)
        stone_plinth(m,0,0,w,d)
        hip_roof(m,0,0,2.25,d,h,.85)
        hip_roof(m,w-2.25,0,w,d,h,.85)
        box_uv(m,2.25,.35,0,w-2.25,d-.35,h)
        hip_roof(m,2.25,.35,w-2.25,d-.35,h,.72)
        door_arch_3d(m,w*.5,-.045,.22,1.4,1.95)
        door_pediment(m,w*.5,-.04,1.62,2.20,.48)
        for x in (3.18,5.42):
            m.face([(x-.17,-.12,1.10),(x+.17,-.12,1.10),
                    (x+.17,-.12,2.60),(x-.17,-.12,2.60)],"banner_crimson")
            for edge in (x-.17,x+.17):
                m.beam((edge,-.14,1.10),(edge,-.14,2.60),.025,"brass")
        dome_uv(m,w/2,d/2,h+.68,1.06,.95,1.28)
        for x in (1.28,w-1.28):
            cupola(m,x,d*.60,h+.50,.83)
        front_windows(m,w,.55,.85,(.12,.25,.75,.88),.66)
        front_windows(m,w,2.64,.70,(.12,.31,.50,.69,.88),.60)
        side_windows(m,w,d,.55,.85,(.20,.50,.80),.66)
        side_windows(m,w,d,2.14,.78,(.20,.50,.80),.60)
        string_course(m,w,d,1.75)
    elif idx==1:
        standard(m,w,d,h,"church","gable")
        # Cross at the exact front ridge apex, made from intersecting stone bars.
        box_uv(m,w/2-.065,-.27,h+1.05,w/2+.065,-.12,h+1.70,
               "stone","stone","stone")
        box_uv(m,w/2-.33,-.28,h+1.38,w/2+.33,-.11,h+1.51,
               "stone","stone","stone")
        cupola(m,w/2,d*.68,h+1.0,.68)
    elif idx==2:
        box_uv(m,-.12,.03,0,4.50,4.72,.28,
               "stone_strip","stone_strip","stone_strip")
        box_uv(m,4.38,-.10,0,6.90,2.90,.28,
               "stone_strip","stone_strip","stone_strip")
        timber_frame_3d(m,0,.15,4.4,4.6,2.48)
        ship_hull_frame_3d(m,2.15,2.34,.60)
        for x in (.35,.78,1.21):
            box_uv(m,x,.50,.30,x+.84,.69,.43,"wood","wood","wood")
        for x,y in ((.35,3.35),(3.55,3.45)):
            crate_3d(m,x,y,.30,.40)
        for x,y in ((.55,4.10),(3.80,.55)):
            barrel_3d(m,x,y,.30,.20,.50)
        gable_roof(m,0,.15,4.4,4.6,2.48,1.0)
        box_uv(m,4.48,0,0,6.78,2.8,2.65)
        hip_roof(m,4.48,0,6.78,2.8,2.65,.70)
        door_arch_3d(m,5.66,0,.28,.95,1.45)
        side_windows(m,6.78,2.8,.76,.88,(.33,.70),.64)
        crate_3d(m,5.05,-.38); crate_3d(m,4.60,-.38)
        barrel_3d(m,6.45,-.38)
    else:
        names={3:"bank",4:"inn",5:"shop",6:"office",7:"tavern",
               9:"residence_a",10:"residence_b",11:"residence_c"}
        standard(m,w,d,h,names[idx])
        if idx==3:
            string_course(m,w,d,2.05)
        elif idx==4:
            balcony_3d(m,-.12,-.42,w+.12,.10,1.90)
        elif idx==5:
            awning_3d(m,.08,w-.08,-.04,2.58,.82)
            side_awning_3d(m,w+.02,.08,d-.08,2.58,.68)
            for x in (.40,.85,w-.90):
                crate_3d(m,x,-.48)
            barrel_3d(m,1.50,-.48); barrel_3d(m,w-.35,-.48)
        elif idx==6:
            door_pediment(m,w*.5,0,1.40,2.15)
            box_uv(m,w*.39,-.08,h+.43,w*.61,.65,h+.95)
            window_3d(m,w*.50,-.10,h+.51,.31,.38)
            gable_roof(m,w*.39,-.08,w*.61,.65,h+.95,.46,.08)
        elif idx==7:
            for x in (0,w*.34,w*.66,w):
                m.beam((x,-.025,0),(x,-.025,h),.10,"wood")
            for y in (0,d*.34,d*.66,d):
                m.beam((w+.04,y,0),(w+.04,y,h),.10,"wood")
            for z in (1.95,):
                m.beam((0,-.025,z),(w,-.025,z),.10,"wood")
                m.beam((w,0,z),(w,d,z),.10,"wood")
            barrel_3d(m,.62,-.42); barrel_3d(m,1.12,-.42)
            barrel_3d(m,w-.48,-.42); crate_3d(m,w-.95,-.42)
        elif idx==9:
            for xa,xb in ((0,w*.39),(w*.61,w)):
                m.face([(xa,-.045,.26),(xb,-.045,.26),
                        (xb,-.045,.48),(xa,-.045,.48)],"cap_light")
            m.face([(w+.045,0,.26),(w+.045,d,.26),
                    (w+.045,d,.48),(w+.045,0,.48)],"cap_light")
        elif idx==10:
            string_course(m,w,d,1.92)
        elif idx==11:
            awning_3d(m,.08,w-.08,-.04,2.32)
            crate_3d(m,.30,-.40); crate_3d(m,.70,-.38,.02,.25)
            barrel_3d(m,w-.35,-.44)
    return m.faces,w,d,h


def verify_eaves(w,d,h,scale,offset):
    # The renderer calls its own verified check too. Its globals describe the
    # active slot so the assertion checks that building's four real eaves.
    engine.W,engine.D,engine.H=w,d,h
    engine.EAVE=h
    engine.E=.20
    engine.verify_eaves(scale,offset)


def main():
    total=time.perf_counter()
    tex=engine.textures()
    # engine.textures() has already cleaned the four source quadrants.
    front,side=tex["front"],tex["side"]
    tex.update(
        ivory_plain=front[20:105,65:145].copy(),
        slate_plain=side[20:140,90:520].copy(),
        door_single=front[75:555,130:495].copy(),
        window_single=side[180:385,220:395].copy(),
        stone_strip=front[550:620,40:580].copy(),
        banner_crimson=np.full((32,16,3),(168,56,40),dtype=np.uint8),
    )
    with Image.open(COLOR) as im:
        colors=im.convert("RGBA")
    with Image.open(NORMAL) as im:
        normals=im.convert("RGBA")
    if colors.size!=normals.size or colors.width<3804 or colors.height<1837:
        raise ValueError("Unexpected atlas dimensions")
    preserved=(colors.crop(PRESERVE).tobytes(),normals.crop(PRESERVE).tobytes())
    patches={}
    for idx,rect in SLOTS.items():
        start=time.perf_counter()
        x0,y0,x1,y1=rect
        final=(x1-x0,y1-y0)
        engine.FINAL=final
        engine.SIZE=(final[0]*2,final[1]*2)
        faces,w,d,h=build(idx)
        scale,offset=engine.camera(faces)
        verify_eaves(w,d,h,scale,offset)
        color,normal=engine.render(faces,tex)
        assert color.size==final and normal.size==final
        colors.paste((0,0,0,0),rect)
        normals.paste((0,0,0,0),rect)
        colors.paste(color,(x0,y0))
        normals.paste(normal,(x0,y0))
        patches[idx]=color
        print(f"bld_{idx:02d}: {time.perf_counter()-start:.3f}s")
    colors.paste((0,0,0,0),SLIVER)
    normals.paste((0,0,0,0),SLIVER)
    assert colors.crop(PRESERVE).tobytes()==preserved[0]
    assert normals.crop(PRESERVE).tobytes()==preserved[1]
    sheet=Image.new("RGB",(1280,580),PARCHMENT)
    # Four columns, three rows, aligned cells with generous breathing room.
    with Image.open(COLOR) as original:
        patches[8]=original.convert("RGBA").crop(PRESERVE)
    for n in range(12):
        tile=patches[n]
        thumb=tile.copy()
        thumb.thumbnail((292,170),Image.Resampling.LANCZOS)
        col,row=n%4,n//4
        px=col*320+(320-thumb.width)//2
        py=row*193+10+(170-thumb.height)//2
        sheet.paste(thumb,(px,py),thumb.getchannel("A"))
    colors.save(COLOR)
    normals.save(NORMAL)
    sheet.save(PREVIEW)
    for path in (COLOR,NORMAL,PREVIEW):
        if not path.is_file() or path.stat().st_size==0:
            raise RuntimeError(f"Missing output: {path}")
    print(f"all 12 preview: {PREVIEW}")
    print(f"total elapsed: {time.perf_counter()-total:.3f}s")


if __name__=="__main__":
    main()
