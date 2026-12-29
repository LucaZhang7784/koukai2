"""Independent Middle East / North Africa Moon Town architectural atlas builder."""
from __future__ import annotations
import json
import math
from dataclasses import dataclass
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageFilter
from uv_render_bld08 import INK, VIEW, _paper_grain, camera, project, verify_eaves

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'tools/tex_style2_me_moontown_2x2.png'
MANIFEST=ROOT/'tools/bld_styles_1_6_slots.json'
COLOR=ROOT/'web/assets/art/buildings/bld_style_2.png'
NORMAL=ROOT/'web/assets/art/buildings/bld_style_2_nrm.png'
PREVIEW=ROOT/'tools/out_bld_style_2_preview.png'
SHADOW=np.array((.87,.85,.82),np.float32)

def textures():
    with Image.open(SOURCE) as image:
        if image.size!=(1024,1024):raise ValueError(f'Expected 1024×1024 texture, got {image.size}')
        a=np.asarray(image.convert('RGB'),dtype=np.uint8)
    tile_teal=a[2:508,2:508].copy()
    sandstone=a[2:508,516:1022].copy()
    mash_full=a[516:1022,2:508].copy()
    door_full=a[516:1022,516:1022].copy()
    result=dict(tile_teal=tile_teal, dome_band=tile_teal[95:405,8:498].copy(),
        sandstone=sandstone,mash_full=mash_full,door_full=door_full,
        plaster=mash_full[12:76,20:490].copy(),
        mash_win=mash_full[120:462,22:222].copy(),
        door_crop=door_full[72:498,72:442].copy(),
        cedar=door_full[250:420,210:258].copy(),
        sand_terrace=sandstone[40:440,40:440].copy())
    for source,target in (('sandstone','sandstone_shade'),('plaster','plaster_shade'),('mash_win','mash_shade')):
        result[target]=np.clip(result[source].astype(np.float32)*SHADOW,0,255).astype(np.uint8)
    for name,color in (('teal_light',(92,144,138)),('teal_dark',(66,108,104)),
                       ('brass',(186,148,74)),('ink',(59,46,37))):
        result[name]=np.array([[color]],np.uint8)
    return result

@dataclass
class Face:
    xyz:np.ndarray
    uv:np.ndarray
    texture:str
    repeat:bool=False

class Mesh:
    def __init__(self):self.faces=[]
    def polygon(self,points,texture,repeat=False,uv=None):
        p=np.asarray(points,np.float64)
        t=np.asarray(uv if uv is not None else [(0,1),(1,1),(1,0),(0,0)][:len(p)],np.float64)
        for i in range(1,len(p)-1):self.faces.append(Face(p[[0,i,i+1]],t[[0,i,i+1]],texture,repeat))
    def quad(self,points,texture,repeat=False):self.polygon(points,texture,repeat)
    def box(self,x0,y0,z0,x1,y1,z1,texture,top=None):
        side={'sandstone':'sandstone_shade','plaster':'plaster_shade'}.get(texture,texture)
        repeat=texture in ('sandstone','sand_terrace')
        self.quad([(x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)],texture,repeat)
        self.quad([(x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)],side,repeat)
        self.quad([(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)],top or texture,top=='sand_terrace' or repeat)
    def beam(self,a,b,thick,texture='cedar'):
        a,b=np.asarray(a,float),np.asarray(b,float);delta=b-a
        side=np.cross(delta,(0.,0.,1.))
        if np.linalg.norm(side)<1e-8:side=np.array((1.,0.,0.))
        side=side/np.linalg.norm(side)*thick/2;up=np.array((0.,0.,thick/2))
        self.quad([a-side-up,b-side-up,b-side+up,a-side+up],texture)
        self.quad([a+side-up,b+side-up,b+side+up,a+side+up],texture)
        self.quad([a-side+up,b-side+up,b+side+up,a+side+up],texture)

def flat_parapet_roof(m,x0,y0,x1,y1,z,merlons=True):
    m.box(x0,y0,z-.08,x1,y1,z,'sandstone',top='sand_terrace')
    t=.13;ph=.32
    for a,b,c,d in ((x0,y0,x1,y0+t),(x1-t,y0,x1,y1),(x0,y1-t,x1,y1)):
        m.box(a,b,z,c,d,z+ph,'sandstone')
    if merlons:
        for i in range(max(2,int((x1-x0)/.55))):
            a=x0+(x1-x0)*i/max(2,int((x1-x0)/.55))
            m.box(a,y0,z+ph,a+.25,y0+t,z+ph+.23,'sandstone')
        for i in range(max(2,int((y1-y0)/.55))):
            b=y0+(y1-y0)*i/max(2,int((y1-y0)/.55))
            m.box(x1-t,b,z+ph,x1,b+.25,z+ph+.23,'sandstone')

def ring(m,cx,cy,z,r,texture,n=12,h=.1):
    for i in range(n):
        a=2*math.pi*i/n;b=2*math.pi*(i+1)/n
        m.quad([(cx+r*math.cos(a),cy+r*math.sin(a),z),
                (cx+r*math.cos(b),cy+r*math.sin(b),z),
                (cx+r*math.cos(b),cy+r*math.sin(b),z+h),
                (cx+r*math.cos(a),cy+r*math.sin(a),z+h)],texture)

def finial(m,cx,cy,z):
    m.beam((cx,cy,z),(cx,cy,z+.33),.038,'brass')
    for i in range(8):
        a=2*math.pi*i/8;b=2*math.pi*(i+1)/8
        m.quad([(cx+.11*math.cos(a),cy+.11*math.sin(a),z+.27),
                (cx+.11*math.cos(b),cy+.11*math.sin(b),z+.27),
                (cx+.11*math.cos(b),cy+.11*math.sin(b),z+.30),
                (cx+.11*math.cos(a),cy+.11*math.sin(a),z+.30)],'brass')

def dome_me(m,cx,cy,z_base,rx,ry,h,drum_h):
    n=16;steps=6
    for i in range(n):
        a=2*math.pi*i/n;b=2*math.pi*(i+1)/n
        for z0,z1 in ((z_base,z_base+drum_h),):
            m.quad([(cx+rx*math.cos(a),cy+ry*math.sin(a),z0),
                    (cx+rx*math.cos(b),cy+ry*math.sin(b),z0),
                    (cx+rx*math.cos(b),cy+ry*math.sin(b),z1),
                    (cx+rx*math.cos(a),cy+ry*math.sin(a),z1)],'sandstone',True)
        for j in range(steps):
            def point(angle,k):
                theta=(k/steps)*math.pi/2
                swell=1+.09*math.sin(math.pi*k/steps)
                return (cx+rx*math.cos(theta)*swell*math.cos(angle),
                        cy+ry*math.cos(theta)*swell*math.sin(angle),
                        z_base+drum_h+h*math.sin(theta))
            m.quad([point(a,j),point(b,j),point(b,j+1),point(a,j+1)],
                   'teal_light' if i%2==0 else 'teal_dark')
    ring(m,cx,cy,z_base+drum_h-.04,max(rx,ry)*1.02,'brass',n,.06)
    finial(m,cx,cy,z_base+drum_h+h)

def minaret(m,cx,cy,z_base,r,height):
    n=12
    for i in range(n):
        a=2*math.pi*i/n;b=2*math.pi*(i+1)/n
        m.quad([(cx+r*math.cos(a),cy+r*math.sin(a),z_base),
                (cx+r*math.cos(b),cy+r*math.sin(b),z_base),
                (cx+r*.82*math.cos(b),cy+r*.82*math.sin(b),z_base+height),
                (cx+r*.82*math.cos(a),cy+r*.82*math.sin(a),z_base+height)],'sandstone',True)
    for level in (.52,.78):ring(m,cx,cy,z_base+height*level,r*1.22,'brass',n,.08)
    for i in range(n):
        a=2*math.pi*i/n;b=2*math.pi*(i+1)/n
        m.polygon([(cx+r*.9*math.cos(a),cy+r*.9*math.sin(a),z_base+height),
                   (cx+r*.9*math.cos(b),cy+r*.9*math.sin(b),z_base+height),
                   (cx,cy,z_base+height+r*1.8)],'teal_light' if i%2==0 else 'teal_dark')
    finial(m,cx,cy,z_base+height+r*1.8)

def badgir_tower(m,cx,cy,z_base,w,d,h):
    m.box(cx-w/2,cy-d/2,z_base,cx+w/2,cy+d/2,z_base+h,'plaster')
    for side in (-1,1):
        x=cx+side*w/2+(side*.02)
        for i in range(3):
            y=cy-d*.34+i*d*.29
            m.quad([(x,y,z_base+h*.40),(x,y+d*.18,z_base+h*.40),
                    (x,y+d*.18,z_base+h*.83),(x,y,z_base+h*.83)],'ink')
    m.box(cx-w*.58,cy-d*.58,z_base+h,cx+w*.58,cy+d*.58,z_base+h+.12,'sandstone')

def mash_window(m,x,y,z,w,h,wall='front'):
    if wall=='front':
        m.quad([(x,y-.04,z),(x+w,y-.04,z),(x+w,y-.04,z+h),(x,y-.04,z+h)],'mash_win')
        m.beam((x,y-.06,z+h),(x+w,y-.06,z+h),.045,'brass')
    else:
        m.quad([(x+.04,y,z),(x+.04,y+w,z),(x+.04,y+w,z+h),(x+.04,y,z+h)],'mash_shade')
        m.beam((x+.06,y,z+h),(x+.06,y+w,z+h),.045,'brass')

def horseshoe_door(m,x,y,z,w,h):
    m.quad([(x,y-.05,z),(x+w,y-.05,z),(x+w,y-.05,z+h),(x,y-.05,z+h)],'door_crop')
    for xx in (x-.05,x+w+.05):m.beam((xx,y-.07,z),(xx,y-.07,z+h),.065,'sandstone')

def striped_awning(m,x0,x1,y,z,depth):
    count=max(4,round((x1-x0)/.44))
    for i in range(count):
        a=x0+(x1-x0)*i/count;b=x0+(x1-x0)*(i+1)/count
        m.quad([(a,y,z),(b,y,z),(b,y-depth,z-.48),(a,y-depth,z-.48)],
               'teal_light' if i%2 else 'brass')
    for x in (x0,x1):m.beam((x,y-depth,z-.48),(x,y-depth,0),.07,'cedar')

def barrel(m,x,y):
    for i in range(10):
        a=2*math.pi*i/10;b=2*math.pi*(i+1)/10
        m.quad([(x+.18*math.cos(a),y+.18*math.sin(a),0),
                (x+.18*math.cos(b),y+.18*math.sin(b),0),
                (x+.18*math.cos(b),y+.18*math.sin(b),.45),
                (x+.18*math.cos(a),y+.18*math.sin(a),.45)],'cedar')
    for z in (.08,.37):ring(m,x,y,z,.19,'brass',10,.025)

def crate(m,x,y,s=.38):m.box(x,y,0,x+s,y+s,s,'cedar')

def windows(m,w,d,h,rows=2,front=3,side=3):
    for row in range(rows):
        z=.54+row*(h-.8)/rows
        for i in range(front):
            x=(i+.5)*w/front-.24
            if row==0 and abs(x-w/2)<.6:continue
            mash_window(m,x,0,z,.48,.73)
        for i in range(side):mash_window(m,w,(i+.5)*d/side-.24,z,.48,.73,'side')

def low_wall(m,x0,y0,x1,y1,z,merlons=False):
    m.box(x0,y0,0,x1,y1,z,'sandstone')
    if merlons:
        length=max(x1-x0,y1-y0)
        for i in range(max(1,int(length/.55))):
            t=i/max(1,int(length/.55))
            if x1-x0>y1-y0:
                x=x0+(x1-x0)*t
                m.box(x,y0,z,min(x+.24,x1),y1,z+.2,'sandstone')
            else:
                y=y0+(y1-y0)*t
                m.box(x0,y,z,x1,min(y+.24,y1),z+.2,'sandstone')

def terrace_railing(m,x0,y0,x1,y1,z):
    for x in (x0,x1):
        for y in (y0,y1):
            m.beam((x,y,z),(x,y,z+.55),.07,'cedar')
    for y in (y0,y1):
        m.beam((x0,y,z+.55),(x1,y,z+.55),.065,'cedar')
    m.beam((x1,y0,z+.55),(x1,y1,z+.55),.065,'cedar')

def make_building(slot):
    m=Mesh()
    if slot==0:
        w,d,h=8.4,5.2,3.7
        m.box(0,0,0,1.7,d,h+.55,'sandstone',top='sand_terrace')
        m.box(1.7,.45,0,w-1.5,d,h,'sandstone',top='sand_terrace')
        m.box(w-1.5,0,0,w,d,h-.30,'sandstone',top='sand_terrace')
        flat_parapet_roof(m,0,0,1.7,d,h+.55)
        flat_parapet_roof(m,1.7,.45,w-1.5,d,h)
        flat_parapet_roof(m,w-1.5,0,w,d,h-.30)
        dome_me(m,w/2,d/2,h-.08,1.15,1.05,1.28,.48)
        minaret(m,.65,.7,h+.40,.24,2.48)
        minaret(m,w-.65,.7,h-.45,.22,1.85)
        windows(m,w,d,h,2,7,4);horseshoe_door(m,w/2-.58,0,0,1.16,2.0)
    elif slot==1:
        w,d,h=5.6,4.8,3.6
        m.box(0,0,0,w,d,h,'sandstone',top='sand_terrace')
        flat_parapet_roof(m,0,0,w,d,h)
        dome_me(m,w/2,d/2,h-.08,1.15,1.05,1.27,.42)
        for x in (1.0,w-1.0):dome_me(m,x,3.8,h-.08,.43,.42,.48,.20)
        minaret(m,.65,.65,h-.15,.25,2.65)
        m.box(w,1.2,0,w+1.25,4.0,2.25,'sandstone',top='sand_terrace')
        flat_parapet_roof(m,w,1.2,w+1.25,4.0,2.25,False)
        dome_me(m,w+.62,2.7,2.17,.42,.42,.48,.18)
        windows(m,w,d,h,1,4,3);horseshoe_door(m,w/2-.55,0,0,1.1,1.95)
    elif slot==2:
        w,d,h=6.8,4.6,2.7
        for x in (.12,1.45,2.8,4.15,5.5):
            m.box(x,0,0,x+.25,d,h,'sandstone')
            m.beam((x,0,h),(x,d,h),.15,'cedar')
        flat_parapet_roof(m,0,0,w,d,h)
        for i in range(7):
            y=.35+i*.55
            m.beam((.55,y,1.12),(1.5,y,.34),.09,'cedar')
            m.beam((1.5,y,.34),(4.3,y,.34),.09,'cedar')
            m.beam((4.3,y,.34),(5.35,y,1.12),.09,'cedar')
        m.box(w-.05,2.35,0,w+1.35,d,2.3,'sandstone',top='sand_terrace')
        flat_parapet_roof(m,w-.05,2.35,w+1.35,d,2.3,False)
        dome_me(m,w+.65,3.45,2.22,.42,.42,.46,.16)
        mash_window(m,w+1.35,3.1,.85,.45,.72,'side')
        low_wall(m,w,1.0,w+1.35,1.15,1.1,True)
        low_wall(m,w+1.2,1.0,w+1.35,2.35,1.1,True)
        for y in (.5,1.0,1.5,2.0):
            m.beam((-.35,y,.24),(-.35,y+1.25,.24),.13,'cedar')
    elif slot==3:
        w,d,h=6.,4.8,4.
        m.box(0,0,0,w,d,h,'sandstone',top='sand_terrace');flat_parapet_roof(m,0,0,w,d,h)
        dome_me(m,.72,3.92,h-.08,.46,.46,.55,.22)
        m.box(2.4,1.8,h,3.6,3.,h+.55,'sandstone')
        m.box(w-.1,.5,0,w+1.3,3.1,2.35,'sandstone',top='sand_terrace')
        flat_parapet_roof(m,w-.1,.5,w+1.3,3.1,2.35,True)
        horseshoe_door(m,w+.12,.5,0,.9,1.7)
        windows(m,w,d,h,2,5,3);horseshoe_door(m,2.5,0,0,1.,1.75)
    elif slot==4:
        w,d,h=6.2,4.8,3.9
        m.box(0,0,0,w,d,h,'plaster',top='sand_terrace');flat_parapet_roof(m,0,0,w,d,h,False)
        badgir_tower(m,1.15,3.95,h-.12,1.15,1.05,2.05)
        m.box(w,1.6,0,w+1.2,4.4,2.2,'plaster',top='sand_terrace')
        flat_parapet_roof(m,w,1.6,w+1.2,4.4,2.2,False)
        terrace_railing(m,w+.12,1.75,w+1.08,4.22,2.52)
        m.box(.55,-.18,2.02,2.1,.02,2.13,'cedar')
        windows(m,w,d,h,2,5,3);horseshoe_door(m,2.55,0,0,1.1,1.78)
        barrel(m,.48,-.5);crate(m,5.45,-.5)
    elif slot==5:
        w,d,h=6.,4.8,2.9
        m.box(0,0,0,w,d,h,'sandstone',top='sand_terrace');flat_parapet_roof(m,0,0,w,d,h,False)
        for x,y,r in ((1.15,3.45,.59),(3.05,2.25,.39),(4.8,3.0,.43)):
            dome_me(m,x,y,h-.08,r,r,.56,.18)
        low_wall(m,w,3.5,w+1.2,3.65,1.25)
        low_wall(m,w+1.05,3.5,w+1.2,d,1.25)
        crate(m,w+.3,3.8,.35)
        striped_awning(m,.2,5.8,0,2.24,.76)
        for i in range(6):
            y=i*d/6
            m.quad([(w,y,2.22),(w,y+d/6,2.22),(w+.65,y+d/6,1.72),(w+.65,y,1.72)],'brass' if i%2 else 'teal_light')
        windows(m,w,d,h,1,4,3);horseshoe_door(m,2.54,0,0,.92,1.55)
        for x,y in ((.3,-.55),(5.3,-.6)):crate(m,x,y)
        barrel(m,4.7,-.58)
    elif slot==6:
        w,d,h=5.8,4.8,3.6
        m.box(0,0,0,w,d,h,'sandstone',top='sand_terrace');flat_parapet_roof(m,0,0,w,d,h)
        dome_me(m,1.9,d/2,h-.08,.95,.9,1.03,.4)
        m.box(w,.8,0,w+1.2,3.4,2.2,'sandstone',top='sand_terrace')
        flat_parapet_roof(m,w,.8,w+1.2,3.4,2.2,False)
        windows(m,w,d,h,2,5,3);horseshoe_door(m,2.42,0,0,.96,1.7)
    elif slot==7:
        w,d,h=6.,4.8,3.2
        m.box(0,0,0,w,d,h,'plaster',top='sand_terrace');flat_parapet_roof(m,0,0,w,d,h,False)
        for x in (.55,1.95,3.35):
            m.beam((x,-.6,h),(x,-.6,h+.95),.11,'cedar')
            m.beam((x,-.6,h+1.0),(x,2.3,h+1.0),.09,'cedar')
        for y in (-.6,.15,.9,1.65,2.3):m.beam((.5,y,h+1.0),(3.4,y,h+1.0),.07,'cedar')
        m.box(w-.25,2.6,0,w+1.25,d,2.2,'sandstone',top='sand_terrace')
        flat_parapet_roof(m,w-.25,2.6,w+1.25,d,2.2,False)
        low_wall(m,w,.4,w+1.25,.55,1.35)
        low_wall(m,w+1.1,.4,w+1.25,3.6,1.35)
        crate(m,w+.35,1.0,.36)
        barrel(m,w+.6,2.0)
        windows(m,w,d,h,1,4,3);horseshoe_door(m,2.54,0,0,.92,1.6)
        for x in (.4,5.45):barrel(m,x,-.5)
    elif slot==8:
        w,d,h=5.6,4.8,3.5
        m.box(0,0,0,w,d,h,'sandstone',top='sand_terrace');flat_parapet_roof(m,0,0,w,d,h)
        for i in range(8):
            a=2*math.pi*i/8;b=2*math.pi*(i+1)/8
            m.quad([(.65+.52*math.cos(a),.65+.52*math.sin(a),h-.25),
                    (.65+.52*math.cos(b),.65+.52*math.sin(b),h-.25),
                    (.65+.52*math.cos(b),.65+.52*math.sin(b),h+.87),
                    (.65+.52*math.cos(a),.65+.52*math.sin(a),h+.87)],'sandstone',True)
        dome_me(m,.65,.65,h+.79,.55,.55,.52,.12)
        m.box(w,.4,0,w+1.2,2.8,2.15,'sandstone',top='sand_terrace')
        flat_parapet_roof(m,w,.4,w+1.2,2.8,2.15,False)
        for x in (.65,3.0):horseshoe_door(m,x,0,0,1.45,2.05)
        windows(m,w,d,h,1,2,3)
        for x,y in ((.15,-.5),(4.95,-.5),(4.35,-.85)):crate(m,x,y)
        barrel(m,.7,-.65)
    elif slot==9:
        w,d,h=5.6,4.6,3.5
        m.box(0,0,0,w,d,h,'plaster',top='sand_terrace');flat_parapet_roof(m,0,0,w,d,h)
        dome_me(m,3.9,3.2,h-.08,.58,.55,.65,.22)
        m.box(w,.8,0,w+1.3,3.8,2.15,'plaster',top='sand_terrace')
        flat_parapet_roof(m,w,.8,w+1.3,3.8,2.15,False)
        windows(m,w,d,h,2,4,3);horseshoe_door(m,2.35,0,0,.9,1.6)
    elif slot==10:
        w,d,h=5.6,4.6,3.8
        m.box(0,1.85,0,w,d,h,'sandstone',top='sand_terrace')
        m.box(0,0,0,w,1.85,2.45,'sandstone',top='sand_terrace')
        flat_parapet_roof(m,0,0,w,1.85,2.45,False)
        flat_parapet_roof(m,0,1.85,w,d,h)
        m.box(w*.2,2.75,h,w*.45,3.95,h+.72,'sandstone',top='sand_terrace')
        flat_parapet_roof(m,w*.2,2.75,w*.45,3.95,h+.72,False)
        low_wall(m,-.95,-.05,0,.10,1.15)
        windows(m,w,d,h,1,4,3)
        for x in (.75,2.2,3.75):mash_window(m,x,1.85,2.8,.48,.7)
        horseshoe_door(m,2.35,0,0,.9,1.6)
    elif slot==11:
        w,d,h=5.6,4.6,3.3
        m.box(0,0,0,w,d,h,'sandstone',top='sand_terrace');flat_parapet_roof(m,0,0,w,d,h,False)
        striped_awning(m,.35,4.4,0,2.45,.8)
        m.box(w,1.6,0,w+1.15,4.0,2.05,'sandstone',top='sand_terrace')
        flat_parapet_roof(m,w,1.6,w+1.15,4.0,2.05,False)
        for x in (.55,2.05):
            m.beam((x,.2,h),(x,.2,h+.8),.08,'cedar')
            m.beam((x,2.1,h),(x,2.1,h+.8),.08,'cedar')
        for y in (.2,.8,1.4,2.1):m.beam((.55,y,h+.8),(2.05,y,h+.8),.07,'cedar')
        windows(m,w,d,h,1,4,3);horseshoe_door(m,2.35,0,0,.9,1.6)
        barrel(m,5.3,-.55)
    else:raise ValueError(slot)
    return m.faces

def render_me(faces, tex, final):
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
        if f.repeat and f.texture in ("sandstone","sandstone_shade","sand_terrace"):
            edge=f.xyz[1]-f.xyz[0]
            u=(world[...,0] if abs(edge[0])>=abs(edge[1]) else world[...,1])*.26
            v=(world[...,1] if abs(np.cross(f.xyz[1]-f.xyz[0], f.xyz[2]-f.xyz[0])[2])>.5 else -world[...,2])*.26
        else:
            uv=a[...,None]*f.uv[0]+b[...,None]*f.uv[1]+c[...,None]*f.uv[2]
            u,v=uv[...,0],uv[...,1]
        if f.repeat:u=np.mod(u,1);v=np.mod(v,1)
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
        edge=finite&((np.sum(normals[sl1]*normals[sl2],axis=-1)<.72)|
                     (np.abs(np.subtract(depth[sl1],depth[sl2],out=np.zeros_like(depth[sl1]),where=finite))>.18))
        crease[sl1]|=edge
    crease &= inside
    rgb[crease]=np.clip(rgb[crease].astype(np.float32)*.26+np.array(INK)*.72,0,255).astype(np.uint8)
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
    manifest=json.loads(MANIFEST.read_text(encoding="utf-8"))["2"]
    assert manifest["size"]==[4096,1856]
    assert set(manifest["slots"])=={str(i) for i in range(12)}
    tex=textures()
    color=Image.new("RGBA",tuple(manifest["size"]),(0,0,0,0))
    normal=Image.new("RGBA",tuple(manifest["size"]),(0,0,0,0))
    preview=Image.new("RGB",(1280,580),(239,227,202))
    cell_w,cell_h=1280//4,580//3
    for slot in range(12):
        x0,y0,x1,y1=manifest["slots"][str(slot)]
        patch,nrm=render_me(make_building(slot),tex,(x1-x0,y1-y0))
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
