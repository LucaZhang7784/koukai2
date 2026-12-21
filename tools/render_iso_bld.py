"""Self-contained 2:1 orthographic, supersampled painterly building proofs.

Only numpy and Pillow are required. Geometry is in footprint tile coordinates;
the visible south (y=h) elevation is the entrance elevation.
"""
from __future__ import annotations

import math
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "_tmp_3d_all"
SUN = np.array([0.12, 0.78, 0.62])
SUN /= np.linalg.norm(SUN)
CREAM = (216, 194, 149)
STONE = (232, 211, 169)
TERRA = (178, 78, 44)
WOOD = (91, 53, 36)
GLASS = (223, 143, 54)
RED = (170, 40, 42)


class Scene:
    def __init__(self, width, height, fw, fh, scale):
        self.width, self.height = width, height
        self.fw, self.fh, self.scale = fw, fh, scale
        self.cx = width / 2 - (fw - fh) * scale / 2
        self.cy = height - 8 - (fw + fh) * scale * .5
        self.tris = []

    def project(self, p):
        x, y, z = p
        return (self.cx + (x-y)*self.scale,
                self.cy + (x+y)*self.scale*.5-z*self.scale*1.04)

    def tri(self, a, b, c, color, material="stone"):
        self.tris.append((np.array([a,b,c], dtype=float), np.array(color,dtype=float), material))

    def quad(self, a,b,c,d,color,material="stone"):
        self.tri(a,b,c,color,material)
        self.tri(a,c,d,color,material)

    def box(self,x0,y0,z0,x1,y1,z1,color=CREAM,material="stone"):
        p=lambda x,y,z:(x,y,z)
        self.quad(p(x0,y1,z0),p(x1,y1,z0),p(x1,y1,z1),p(x0,y1,z1),color,material)
        self.quad(p(x1,y0,z0),p(x1,y1,z0),p(x1,y1,z1),p(x1,y0,z1),color,material)
        self.quad(p(x0,y0,z1),p(x1,y0,z1),p(x1,y1,z1),p(x0,y1,z1),color,material)
        self.quad(p(x0,y0,z0),p(x0,y1,z0),p(x0,y1,z1),p(x0,y0,z1),color,material)
        self.quad(p(x0,y0,z0),p(x1,y0,z0),p(x1,y0,z1),p(x0,y0,z1),color,material)

    def prism(self, center, rx, ry, z0,z1,color,n=8,material="stone",phase=math.pi/8):
        x,y=center
        points=[(x+rx*math.cos(2*math.pi*i/n+phase),y+ry*math.sin(2*math.pi*i/n+phase)) for i in range(n)]
        for i in range(n):
            a,b=points[i],points[(i+1)%n]
            self.quad((*a,z0),(*b,z0),(*b,z1),(*a,z1),color,material)
            self.tri((x,y,z1),(*a,z1),(*b,z1),color,material)

    def dome(self,center,rx,ry,z,height,color=TERRA,n=48,bands=14):
        x,y=center
        for j in range(bands):
            t0,t1=j/bands,(j+1)/bands
            r0,r1=math.cos(t0*math.pi/2),math.cos(t1*math.pi/2)
            zz0,zz1=z+height*math.sin(t0*math.pi/2),z+height*math.sin(t1*math.pi/2)
            for i in range(n):
                a,b=2*math.pi*i/n,2*math.pi*(i+1)/n
                p=lambda r,t,zz:(x+rx*r*math.cos(t),y+ry*r*math.sin(t),zz)
                col=tuple(np.clip(np.array(color)*(1+.075*math.sin(i*3.7+j*2)),0,255))
                self.quad(p(r0,a,zz0),p(r0,b,zz0),p(r1,b,zz1),p(r1,a,zz1),col,"tile")
        for i in range(0,n,6):
            a=2*math.pi*i/n
            for j in range(bands):
                t0,t1=j/bands,(j+1)/bands
                q=lambda t:(x+rx*1.015*math.cos(t*math.pi/2)*math.cos(a),y+ry*1.015*math.cos(t*math.pi/2)*math.sin(a),z+height*math.sin(t*math.pi/2)+.012)
                self.ribbon(q(t0),q(t1),.018,(211,111,61),"tile")

    def ribbon(self,a,b,r,color,material="tile"):
        # Narrow curved-surface strip, with no axis-aligned box silhouette.
        a=np.array(a); b=np.array(b)
        side=np.array([-(b-a)[1],(b-a)[0],0.0])
        side/=max(np.linalg.norm(side),1e-8)
        self.quad(tuple(a-side*r),tuple(b-side*r),tuple(b+side*r),tuple(a+side*r),color,material)

    def rod(self,a,b,r,color,material="wood"):
        # Small upright or sloped three-dimensional beam.
        self.box(min(a[0],b[0])-r,min(a[1],b[1])-r,min(a[2],b[2])-r,
                 max(a[0],b[0])+r,max(a[1],b[1])+r,max(a[2],b[2])+r,color,material)

    def roof(self,x0,y0,x1,y1,eave,rise):
        # Four hip planes with an actual raised ridge and barrel strips.
        inset=min(x1-x0,y1-y0)*.27
        a=(x0,y0,eave);b=(x1,y0,eave);c=(x1,y1,eave);d=(x0,y1,eave)
        if x1-x0>=y1-y0:
            r0=(x0+inset,(y0+y1)/2,eave+rise)
            r1=(x1-inset,(y0+y1)/2,eave+rise)
        else:
            r0=((x0+x1)/2,y0+inset,eave+rise)
            r1=((x0+x1)/2,y1-inset,eave+rise)
        self.quad(a,b,r1,r0,TERRA,"tile")
        self.quad(d,c,r1,r0,(193,88,49),"tile")
        self.tri(a,d,r0,(160,69,43),"tile")
        self.tri(b,c,r1,(184,78,45),"tile")
        self.rod(r0,r1,.055,(219,121,66),"tile")
        # Roof tile waves are real thin raised 3D strips across the planes.
        for k in range(1,12):
            t=k/12
            for edge,shade in [((a,b),(207,101,54)),((d,c),(226,115,61))]:
                p0=np.array(r0)*(1-t)+np.array(edge[0])*t
                p1=np.array(r1)*(1-t)+np.array(edge[1])*t
                self.ribbon(tuple(p0+(0,0,.015)),tuple(p1+(0,0,.015)),.018,shade,"tile")
        # Ridges on the two triangular hip slopes.
        for start,tip in ((a,r0),(d,r0),(b,r1),(c,r1)):
            for k in range(1,7):
                t=k/7
                p=np.array(start)*(1-t)+np.array(tip)*t
                self.ribbon(tuple(p+(0,0,.018)),tuple(np.array(p)*.88+np.array(tip)*.12+(0,0,.018)),.018,(213,105,56),"tile")

    def arch(self,wall,pos,z,width,height,depth,color,material="wood",segments=24,plane=None):
        # Recessed arch face on either visible elevation; arch top is polygonal.
        def p(u,zz):
            return (pos+u,(self.fh if plane is None else plane)+depth,zz) if wall=="left" else ((self.fw if plane is None else plane)+depth,pos+u,zz)
        half=width/2; spring=z+height-width*.48
        for i in range(segments):
            aa=math.pi*i/segments;bb=math.pi*(i+1)/segments
            u0=-half*math.cos(aa);u1=-half*math.cos(bb)
            h0=spring+half*.96*math.sin(aa);h1=spring+half*.96*math.sin(bb)
            self.quad(p(u0,spring),p(u1,spring),p(u1,h1),p(u0,h0),color,material)
        self.quad(p(-half,z),p(half,z),p(half,spring),p(-half,spring),color,material)
        frame=(119,86,57)
        for side in [-1,1]:
            self.rod(p(side*half,z),p(side*half,spring),.035,frame)
        for i in range(segments):
            aa=math.pi*i/segments;bb=math.pi*(i+1)/segments
            q=lambda t:p(-half*math.cos(t),spring+half*.96*math.sin(t))
            self.ribbon(q(aa),q(bb),.028,STONE,"stone")
        if material=="glass":
            self.rod(p(0,z),p(0,spring+half*.9),.025,WOOD)
            self.rod(p(-half,z+height*.48),p(half,z+height*.48),.022,WOOD)

    def awning(self,wall,pos,z,width,projection=.8,segments=10):
        # Projecting striped cloth: sloped strips and a scalloped hanging valance.
        for i in range(segments):
            u0=pos-width/2+width*i/segments;u1=pos-width/2+width*(i+1)/segments
            col=(181,48,43) if i%2==0 else (239,221,180)
            if wall=="left":
                self.quad((u0,self.fh-.08,z),(u1,self.fh-.08,z),(u1,self.fh+projection,z-.39),(u0,self.fh+projection,z-.39),col,"cloth")
                self.tri((u0,self.fh+projection,z-.39),(u1,self.fh+projection,z-.39),(u0+(u1-u0)/2,self.fh+projection,z-.48),col,"cloth")
            else:
                self.quad((self.fw-.08,u0,z),(self.fw-.08,u1,z),(self.fw+projection,u1,z-.39),(self.fw+projection,u0,z-.39),col,"cloth")
                self.tri((self.fw+projection,u0,z-.39),(self.fw+projection,u1,z-.39),(self.fw+projection,u0+(u1-u0)/2,z-.48),col,"cloth")
        for u in (pos-width/2,pos+width/2):
            a=(u,self.fh,z) if wall=="left" else (self.fw,u,z)
            b=(u,self.fh+projection,z-.39) if wall=="left" else (self.fw+projection,u,z-.39)
            self.ribbon(a,b,.025,(180,138,70),"metal")


def palace(s):
    s.box(0,0,0,14,8,.24,(184,157,115))
    s.box(.12,.12,.24,13.88,7.88,.43,STONE)
    s.box(.38,.35,.43,13.62,7.65,3.33,CREAM)
    for x0,x1 in ((.38,4.5),(9.5,13.62)):
        s.box(x0,.35,3.33,x1,7.67,3.47,STONE)
        s.roof(x0-.2,.15,x1+.2,7.85,3.5,.85)
        for x in np.linspace(x0+.55,x1-.55,3):
            for z in (1.1,2.35):
                s.arch("left",float(x),z,.62,.82,.025,GLASS,"glass")
        for y in (1.4,3,4.6,6.2):
            for z in (1.1,):
                if x1>10:s.arch("right",y,z,.55,.77,.025,GLASS,"glass")
    s.box(.37,7.64,1.92,13.63,7.77,2.04,STONE)
    s.box(.37,7.64,3.22,13.63,7.82,3.38,STONE)
    for x in (.42,4.36,9.58,13.55):
        s.box(x-.13,7.69,.45,x+.13,7.85,3.27,STONE)
    # Central entrance and portico.
    s.box(4.35,5.8,.43,9.65,7.7,3.87,(225,200,157))
    s.box(4.2,7.48,3.8,9.8,8.08,4.03,STONE)
    s.tri((4.2,8.08,4.02),(9.8,8.08,4.02),(7,8.08,4.77),STONE)
    s.tri((4.5,8.10,4.08),(9.5,8.10,4.08),(7,8.10,4.57),(190,155,112))
    for x in (4.7,5.55,8.45,9.3):
        s.box(x-.13,7.71,.55,x+.13,8.02,3.84,STONE)
        for off in (-.055,0,.055):
            s.rod((x+off,8.025,.69),(x+off,8.025,3.7),.011,(241,222,180))
        s.box(x-.23,7.66,3.7,x+.23,8.08,3.87,STONE)
    s.arch("left",7, .45,1.9,2.77,.055,WOOD)
    s.rod((7,8.01,.5),(7,8.01,2.45),.035,(143,90,47))
    for x in (6.75,7.25):s.box(x-.035,8.04,1.42,x+.035,8.1,1.58,(205,156,62),"metal")
    for x in (5.14,8.86):
        s.box(x-.24,8.05,1.85,x+.24,8.10,3.38,RED,"cloth")
        s.tri((x-.24,8.1,1.85),(x+.24,8.1,1.85),(x,8.1,1.61),RED,"cloth")
        s.box(x-.105,8.12,2.58,x+.105,8.16,2.72,(220,167,67),"metal")
    s.prism((7,3.6),1.58,1.58,3.49,4.82,STONE)
    for x in (6.1,7.9):s.arch("left",x,3.9,.46,.63,.025,GLASS,"glass")
    s.dome((7,3.6),1.68,1.68,4.82,1.65)
    s.prism((7,3.6),.46,.46,6.44,6.91,STONE)
    s.dome((7,3.6),.48,.48,6.91,.38)
    s.prism((7,3.6),.09,.09,7.27,7.55,(211,160,67),8,"metal")
    for x in (3.18,10.82):
        s.box(x-.64,2.56,3.48,x+.64,3.84,5.43,STONE)
        # True open arches on the tower's front face, with bells behind them.
        for dx in (-.29,.29):
            s.arch("left",x+dx,4.68,.36,.66,.025,(54,43,36),plane=3.84)
            s.dome((x+dx,3.35),.11,.11,4.78,.18,(177,116,44),16,5)
        s.dome((x,3.2),.76,.76,5.42,.75)
        for xx in (x-.55,x+.55):
            for yy in (2.66,3.74):s.prism((xx,yy),.07,.07,5.43,5.82,(214,167,74),8,"metal")
        s.prism((x,3.2),.08,.08,6.15,6.46,(213,163,66),8,"metal")


def market(s):
    s.box(0,0,0,8,6,.22,(182,151,108))
    s.box(.1,.1,.22,7.9,5.9,.43,STONE)
    s.box(.28,.28,.43,7.72,5.73,3.35,CREAM)
    s.box(.25,5.68,2.91,7.75,5.81,3.06,STONE)
    s.box(7.67,.25,2.91,7.81,5.75,3.06,STONE)
    s.box(.2,.2,3.27,7.8,5.8,3.52,STONE)
    for x in (.28,7.7):
        for z in np.arange(.5,3.26,.38):s.box(x-.12,5.68,z,x+.12,5.83,z+.22,STONE)
    for y in (.35,5.65):
        for z in np.arange(.5,3.26,.38):s.box(7.69,y-.13,z,7.85,y+.13,z+.22,STONE)
    s.roof(.08,.07,7.92,5.93,3.53,.97)
    s.prism((4,3),.14,.14,4.46,4.92,STONE)
    s.dome((4,3),.19,.19,4.9,.24,(195,145,75))
    s.arch("left",4,.47,2.15,2.38,.04,(77,48,33))
    s.box(3.08,5.79,.48,4.92,6.08,.63,(145,91,49))
    for x in (1.45,6.55):s.arch("left",x,1.27,.85,1.12,.025,GLASS,"glass")
    s.awning("left",4,3.02,3.2,.83,12)
    for y in (1.15,3.0,4.85):
        s.arch("right",y,1.31,.9,1.2,.025,GLASS,"glass")
        s.box(7.71,y-.55,1.23,8.12,y+.55,1.37,STONE)
        s.awning("right",y,2.8,1.22,.64,6)
        s.prism((8.03,y),.25,.29,1.39,1.57,(128,85,49),8,"wood")
        for i in range(7):
            angle=i*2.4
            col=[(225,117,35),(189,43,47),(79,126,63),(118,72,132)][(i+int(y))%4]
            s.dome((8.03+.15*math.cos(angle),y+.19*math.sin(angle)),.085,.085,1.55,.13,col,8,2)
        s.prism((8.22,y+.43),.12,.12,1.37,1.74,(172,105,64),8,"stone")
    for i,col in enumerate(((170,49,38),(223,168,43),(74,120,69),(204,104,32),(124,77,49))):
        x=1.5+i*.42
        s.dome((x,6.34),.22,.28,.43,.43,col,8,3)
    for x in (5.28,5.62):
        for yy,col in ((6.38,(129,66,53)),(6.62,(48,113,119))):
            s.prism((x+.16,yy),.16,.13,.43,.63,col,16,"cloth")
    for x,y,z in ((6.25,6.18,.43),(6.7,6.22,.43),(6.47,6.2,.97)):
        s.prism((x+.28,y+.235),.31,.27,z,z+.5,(145,92,51),16,"cloth")
        for t in (0,.5):s.rod((x+t*.56,y,z+.04),(x+t*.56,y+.47,z+.46),.018,(198,148,87))



# Shared architectural details; all coordinates are measured in footprint tiles.
def base(s, fw, fh, lower=CREAM, upper=None, z=3.05):
    s.box(0, 0, 0, fw, fh, .20, (180, 151, 111))
    s.box(.12, .12, .20, fw-.12, fh-.12, .38, STONE)
    s.box(.30, .30, .38, fw-.30, fh-.30, z, lower)
    if upper:
        s.box(.30, .30, 1.80, fw-.30, fh-.30, z, upper)
        s.box(.27, fh-.34, 1.77, fw-.27, fh-.20, 1.88, STONE)
        s.box(fw-.34, .27, 1.77, fw-.20, fh-.27, 1.88, STONE)
    s.box(.25, fh-.34, z-.12, fw-.25, fh-.18, z+.08, STONE)
    s.box(fw-.34, .25, z-.12, fw-.18, fh-.25, z+.08, STONE)


def door(s, x, height=1.75, width=1.12, z=.39):
    s.arch('left', x, z, width, height, .045, WOOD)
    s.rod((x,s.fh+.055,z),(x,s.fh+.055,z+height-.20),.025,(150,96,48))
    s.prism((x+.19,s.fh+.10),.045,.045,z+.8,z+.86,(209,159,68),12,'metal')
    for j in range(2):
        s.box(x-width*.65,s.fh+.05+j*.17,.24+j*.11,x+width*.65,s.fh+.37+j*.17,.35+j*.11,STONE)


def windows(s, front=(), side=(), levels=(1.10,)):
    for z in levels:
        for x in front:s.arch('left',x,z,.68,.90,.035,GLASS,'glass',32)
        for y in side:s.arch('right',y,z,.68,.90,.035,GLASS,'glass',32)


def cross(s, x, y, z, h=.65):
    s.rod((x,y,z),(x,y,z+h),.055,STONE)
    s.rod((x-.24,y,z+h*.65),(x+.24,y,z+h*.65),.055,STONE)


def pot(s, x, y, z=.38):
    s.prism((x,y),.19,.19,z,z+.30,(151,79,49),16,'tile')
    s.dome((x,y),.25,.25,z+.27,.20,(74,119,63),24,6)
    for dx,dy in ((-.13,0),(.10,.10),(.06,-.12)):
        s.dome((x+dx,y+dy),.075,.075,z+.44,.09,(196,71,57),16,4)


def crate(s,x,y,z=.38,w=.48):
    s.box(x,y,z,x+w,y+w,z+w,(145,96,57),'wood')
    for t in (.08,w-.08):
        s.ribbon((x+t,y+w+.01,z),(x+t,y+w+.01,z+w),.016,(208,155,90),'wood')


def barrel(s,x,y,z=.38):
    s.prism((x,y),.25,.25,z,z+.56,(132,78,48),24,'wood')
    for zz in (z+.10,z+.46):s.prism((x,y),.26,.26,zz,zz+.035,(84,83,75),24,'metal')


def lantern(s,wall,pos,z):
    x,y=(pos,s.fh+.16) if wall=='left' else (s.fw+.16,pos)
    s.prism((x,y),.11,.11,z,z+.24,(215,151,60),12,'metal')
    s.dome((x,y),.14,.14,z+.23,.14,(94,72,51),16,5)


def gable(s,x0,y0,x1,y1,eave,rise,converge=0.0,far_drop=0.0):
    # Taper only roof-height vertices; the building footprint stays fixed.
    x0+=converge*(x1-x0); y0+=converge*(y1-y0)
    ym=(y0+y1)/2
    far_z=eave+rise-far_drop*rise
    s.quad((x0,y0,eave),(x1,y0,eave),(x1,ym,eave+rise),(x0,ym,far_z),TERRA,'tile')
    s.quad((x0,ym,far_z),(x1,ym,eave+rise),(x1,y1,eave),(x0,y1,eave),(194,85,48),'tile')
    s.tri((x1,y0,eave),(x1,y1,eave),(x1,ym,eave+rise),STONE)
    for i in range(1,13):
        x=x0+(x1-x0)*i/13
        s.ribbon((x,y0,eave+.02),(x,ym,eave+rise+.02-far_drop*rise*(x1-x)/(x1-x0)),.025,(220,118,66),'tile')
        s.ribbon((x,ym,eave+rise+.02-far_drop*rise*(x1-x)/(x1-x0)),(x,y1,eave+.02),.025,(220,118,66),'tile')


def church(s):
    base(s,9,7,z=3.65)
    s.box(1.0,.7,.39,8.0,6.7,4.20,(230,213,177))
    s.box(.75,6.62,.36,8.25,6.85,.57,STONE)
    door(s,4.5,2.35,1.55)
    # Rose window is a recessed radial stone-and-glass disc.
    s.arch('left',4.5,3.00,.84,.82,.05,(117,67,91),'glass',48,plane=6.88)
    for a in range(12):
        t=2*math.pi*a/12
        s.ribbon((4.5,6.9,3.24),(4.5+.39*math.cos(t),6.9,3.24+.39*math.sin(t)),.023,STONE)
    s.tri((1.0,6.84,4.20),(8.0,6.84,4.20),(4.5,6.84,5.50),STONE)
    cross(s,4.5,6.7,5.46,.55)
    for y in (1.6,3.3,5.0):s.arch('right',y,1.05,.65,2.1,.035,(143,106,96),'glass',40)
    gable(s,.78,.48,8.22,6.70,4.25,1.30,converge=.025,far_drop=.018)
    s.box(.35,.40,.38,2.25,2.20,5.42,STONE)
    for wall,pos,plane in (('left',1.3,2.20),('right',1.3,2.25)):
        s.arch(wall,pos,4.42,.64,.80,.055,(60,55,47),plane=plane,segments=40)
    s.dome((1.3,1.3),.19,.19,4.48,.30,(176,124,51),32,8)
    s.roof(.20,.23,2.40,2.38,5.45,.88)
    cross(s,1.3,1.3,6.32,.56)


def shipyard(s):
    s.box(0,0,0,9,6,.22,(170,159,132))
    s.box(.15,.15,.22,8.85,5.85,.39,STONE)
    # Open shed: corner posts and high gable leave the hull visible.
    for x in (.65,5.85):
        for y in (.55,5.70):s.rod((x,y,.39),(x,y,3.05),.11,WOOD)
    for y in (.55,5.70):
        s.rod((.65,y,3.05),(5.85,y,3.05),.10,WOOD)
        s.rod((.65,y,3.05),(3.25,y,4.02),.09,WOOD)
        s.rod((3.25,y,4.02),(5.85,y,3.05),.09,WOOD)
    gable(s,.40,.32,6.10,5.88,3.05,.85,converge=.025,far_drop=.018)
    # Curved hull ribs and keel blocks inside the bay.
    for y in (1.2,2.0,2.8,3.6,4.4):
        for i in range(16):
            a=math.pi*i/16;b=math.pi*(i+1)/16
            p=lambda t:(3.25+1.65*math.cos(t),y,.75+.68*math.sin(t))
            s.ribbon(p(a),p(b),.07,(132,77,42),'wood')
    s.rod((1.55,1.0,.76),(1.55,4.9,.76),.08,WOOD)
    s.rod((4.95,1.0,.76),(4.95,4.9,.76),.08,WOOD)
    for y in (1.6,3.2,4.8):crate(s,3.0,y,.39,.35)
    s.box(6.05,.35,.39,8.75,5.7,2.85,CREAM)
    s.arch('right',3.0,.40,1.30,1.95,.04,WOOD)
    s.roof(5.95,.20,8.90,5.85,2.88,.72)
    # Crane on workshop terrace, built as narrow timber spars.
    s.rod((8.28,1.05,3.5),(8.28,1.05,5.15),.09,WOOD)
    s.rod((8.28,1.05,5.10),(9.85,2.05,4.87),.09,WOOD)
    s.ribbon((9.85,2.05,4.87),(9.85,2.05,3.72),.024,(98,83,61),'metal')
    s.prism((9.85,2.05),.13,.13,3.62,3.74,(169,133,72),12,'metal')


def bank(s):
    base(s,8,6,z=4.25)
    for x in (.40,7.60):
        for z in (.5,1.12,1.74,2.36,2.98,3.6):s.box(x-.15,5.67,z,x+.15,5.94,z+.27,STONE)
    door(s,4,2.08,1.28)
    windows(s,(1.25,2.55,5.45,6.75),(1.25,3.0,4.75),(1.02,2.68))
    for x in (1.65,3.10,4.90,6.35):
        s.prism((x,5.88),.14,.12,.45,3.86,STONE,32)
        s.box(x-.23,5.69,3.76,x+.23,6.08,4.00,STONE)
    s.box(.20,5.62,4.1,7.80,5.96,4.37,STONE)
    s.box(7.61,.20,4.1,7.98,5.8,4.37,STONE)
    s.roof(.05,.05,7.95,5.95,4.39,1.03)
    s.prism((4,3),.24,.24,5.40,5.68,STONE,32)
    s.dome((4,3),.33,.33,5.65,.40,STONE)


def inn(s):
    base(s,8,6,(204,174,130),(236,216,177),3.75)
    door(s,4,1.75,1.18)
    windows(s,(1.25,6.75),(1.2,3,4.8),(1.05,2.72))
    windows(s,(1.25,4,6.75),(1.2,3,4.8),(2.46,))
    # Two visible continuous balconies with slender balusters.
    s.box(.26,5.60,1.95,7.74,6.48,2.08,WOOD,'wood')
    s.box(7.60,.26,1.95,8.45,5.74,2.08,WOOD,'wood')
    for x in np.arange(.55,7.7,.43):
        s.rod((float(x),6.40,2.08),(float(x),6.40,2.78),.035,WOOD)
    for y in np.arange(.5,5.6,.43):
        s.rod((8.38,float(y),2.08),(8.38,float(y),2.78),.035,WOOD)
    s.rod((.4,6.40,2.78),(7.65,6.40,2.78),.045,WOOD)
    s.rod((8.38,.4,2.78),(8.38,5.65,2.78),.045,WOOD)
    for x in (1.25,4,6.75):pot(s,x,6.38,2.80)
    s.roof(.08,.08,7.92,5.92,3.79,.94)
    s.prism((4,3),.10,.10,4.71,4.98,STONE,12)


def office(s):
    base(s,8,6,z=3.62)
    door(s,4,1.94,1.28)
    for x in (3.05,4.95):s.prism((x,5.84),.17,.14,.42,2.60,STONE,32)
    s.box(2.76,5.72,2.58,5.24,6.08,2.79,STONE)
    s.tri((2.70,6.09,2.80),(5.30,6.09,2.80),(4,6.09,3.30),STONE)
    for x in (2.55,5.45):lantern(s,'left',x,1.9)
    windows(s,(1.28,6.72),(1.2,3,4.8),(1.2,2.40))
    s.roof(.08,.08,7.92,5.92,3.68,1.32)
    # Front dormer rises above the lower roof plane.
    s.box(3.52,4.50,4.10,4.48,5.28,4.83,STONE)
    s.arch('left',4,4.24,.46,.49,.035,GLASS,'glass',32,plane=5.28)
    gable(s,3.40,4.38,4.60,5.36,4.86,.33)


def tavern(s):
    base(s,8,6,(224,195,151),None,3.48)
    door(s,3.9,1.85,1.35)
    windows(s,(1.3,6.5),(1.35,3.15,4.95),(1.15,2.45))
    for x in (.35,2.35,5.48,7.64):s.rod((x,5.74,.4),(x,5.74,3.42),.09,WOOD)
    for y in (.35,2.2,4.15,5.65):s.rod((7.73,y,.4),(7.73,y,3.42),.08,WOOD)
    for z in (1.72,3.35):
        s.rod((.38,5.79,z),(7.62,5.79,z),.075,WOOD)
        s.rod((7.78,.38,z),(7.78,5.66,z),.075,WOOD)
    for x in (1.9,6.1):barrel(s,x,6.45)
    pot(s,1.3,6.08,1.9)
    for y in (1.5,4.8):lantern(s,'right',y,2.25)
    # Ship's wheel: smooth hub and radial spokes on side facade.
    s.prism((7.88,3.15),.32,.035,2.55,2.58,(155,96,51),32,'wood')
    for i in range(10):
        a=2*math.pi*i/10
        s.ribbon((7.90,3.15,2.65),(7.90,3.15+.38*math.cos(a),2.65+.38*math.sin(a)),.025,WOOD)
    s.roof(.06,.06,7.94,5.94,3.53,1.02)


def wharf(s):
    base(s,7,6,(197,176,140),None,3.38)
    door(s,3.5,2.22,2.25)
    for x,y in ((.5,6.35),(1.05,6.55),(5.7,6.32)):
        crate(s,x,y)
    for x in (1.15,5.95):barrel(s,x,6.30)
    for y in (1.2,3.1,4.9):
        s.box(6.80,y-.28,1.62,6.86,y+.28,2.10,GLASS,'glass')
        for yy in (y-.15,y+.15):s.rod((6.88,yy,1.62),(6.88,yy,2.10),.026,WOOD)
    for y in (1.4,4.5):crate(s,7.05,y)
    s.roof(.06,.06,6.94,5.94,3.42,.89)
    s.box(2.72,2.23,4.26,4.28,3.77,5.46,STONE)
    # Round clock face on the forward-facing cupola wall.
    s.arch('left',3.5,4.57,.76,.76,.05,(241,222,175),'stone',48,plane=3.80)
    s.ribbon((3.5,3.84,4.91),(3.72,3.84,4.91),.023,WOOD)
    s.ribbon((3.5,3.84,4.91),(3.5,3.84,5.11),.023,WOOD)
    s.roof(2.56,2.06,4.44,3.94,5.48,.72)
    s.prism((3.5,3),.07,.07,6.18,6.52,(190,148,66),16,'metal')


def small_house(s,kind):
    base(s,7,5,(201,139,83),(238,217,177),3.52)
    door(s,3.5,1.68,1.08)
    windows(s,(1.3,5.7),(1.1,3.85),(1.10,2.47))
    # Dark timber shutters on either side of the amber upper windows.
    for x in (1.3,5.7):
        for dx in (-.52,.52):s.box(x+dx-.10,4.73,2.46,x+dx+.10,4.82,3.34,WOOD,'wood')
    for y in (1.1,3.85):
        for dy in (-.52,.52):s.box(6.73,y+dy-.10,2.46,6.82,y+dy+.10,3.34,WOOD,'wood')
    if kind=='fortune':
        for x in (2.25,4.75):pot(s,x,5.45)
        lantern(s,'left',4.65,2.10)
        s.box(4.65,5.16,2.25,5.30,5.22,2.70,(166,89,58),'wood')
    elif kind=='itemshop':
        s.awning('left',3.5,2.38,2.06,.70,12)
        for x in (1.55,5.23):crate(s,x,5.50)
        for x in (1.15,5.85):pot(s,x,5.45)
        s.dome((5.65,5.78),.26,.23,.39,.34,(220,200,152),24,8)
    else:
        for x in (2.15,4.85):pot(s,x,5.40)
    s.roof(.06,.06,6.94,4.94,3.57,.91)


def fortune(s):small_house(s,'fortune')
def house_res(s):small_house(s,'house_res')
def itemshop(s):small_house(s,'itemshop')


def fit_scene(scene, margin=12, fill=.93):
    # Fit every triangle, including crosses, crane rigging, and roof finials.
    points=np.concatenate([v for v,_,_ in scene.tris],axis=0)
    x=points[:,0]-points[:,1]
    y=(points[:,0]+points[:,1])*.5-points[:,2]*1.04
    span_x=float(x.max()-x.min());span_y=float(y.max()-y.min())
    usable_w=scene.width-2*margin;usable_h=scene.height-2*margin
    scene.scale=min(usable_w/span_x,usable_h/span_y,
                    scene.width*fill/span_x,scene.height*fill/span_y)
    scene.cx=(scene.width-scene.scale*(x.min()+x.max()))*.5
    # Anchor the bottommost projected corner close to the lower safe margin.
    scene.cy=scene.height-margin-scene.scale*float(y.max())
    if scene.cy+scene.scale*float(y.min())<margin:
        scene.cy=(scene.height-scene.scale*(y.min()+y.max()))*.5
    px=scene.cx+scene.scale*x;py=scene.cy+scene.scale*y
    assert px.min()>=margin-1e-5 and px.max()<=scene.width-margin+1e-5
    assert py.min()>=margin-1e-5 and py.max()<=scene.height-margin+1e-5

def render(scene):
    w,h=scene.width*2,scene.height*2
    rgb=np.zeros((h,w,3),np.float32); alpha=np.zeros((h,w),np.uint8)
    depth=np.full((h,w),-np.inf,np.float32)
    yy_cache={}
    for vertices,base,material in scene.tris:
        xy=np.array([scene.project(p) for p in vertices])*2
        x0=max(0,int(np.floor(xy[:,0].min())));x1=min(w,int(np.ceil(xy[:,0].max()))+1)
        y0=max(0,int(np.floor(xy[:,1].min())));y1=min(h,int(np.ceil(xy[:,1].max()))+1)
        if x1<=x0 or y1<=y0:continue
        ax,ay=xy[0];bx,by=xy[1];cx,cy=xy[2]
        den=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
        if abs(den)<1e-7:continue
        X,Y=np.meshgrid(np.arange(x0,x1,dtype=np.float32)+.5,np.arange(y0,y1,dtype=np.float32)+.5)
        u=((by-cy)*(X-cx)+(cx-bx)*(Y-cy))/den
        v=((cy-ay)*(X-cx)+(ax-cx)*(Y-cy))/den
        q=1-u-v
        inside=(u>=0)&(v>=0)&(q>=0)
        if not inside.any():continue
        xyz=u[...,None]*vertices[0]+v[...,None]*vertices[1]+q[...,None]*vertices[2]
        # Camera direction toward the eye is (+x,+y,+z); exact Z-buffer.
        zz=xyz[...,0]+xyz[...,1]+xyz[...,2]*1.35
        sub=depth[y0:y1,x0:x1];mask=inside&(zz>sub)
        if not mask.any():continue
        normal=np.cross(vertices[1]-vertices[0],vertices[2]-vertices[0]);normal/=max(np.linalg.norm(normal),1e-9)
        if np.dot(normal,[1,1,1])<0:normal=-normal
        warm=max(0,float(np.dot(normal,SUN)))
        shade=.69+.38*warm+.16*max(0,normal[2])
        tint=np.array([1.0,1.0,1.0])
        if normal[0]>.5:tint=np.array([.82,.88,1.04])
        if normal[1]>.5:tint=np.array([1.07,1.015,.91])
        if normal[2]<.2:shade+=.10*np.exp(-xyz[...,2]/.8)
        # Analytic multiscale pigment, stone pores and downward weathering.
        xw,yw,zw=xyz[...,0],xyz[...,1],xyz[...,2]
        grain=(np.sin(xw*17+yw*11+zw*7)*np.sin(xw*29-yw*13+zw*9)*.025
              +np.sin(xw*3.7+yw*5.1+zw*2.3)*.032)
        if material=="stone":
            grain+=.018*np.sin(xw*76+yw*43+zw*89)
            grain-=.045*np.exp(-zw/.38)
        elif material=="tile":
            grain+=.06*np.sin(xw*10.5+yw*8.2)+.025*np.sin(xw*34-yw*22)
        elif material=="cloth":
            grain+=.018*np.sin(xw*47+yw*41+zw*13)
        c=base[None,None,:]*tint[None,None,:]*(shade+grain)[...,None]
        target=rgb[y0:y1,x0:x1]
        target[mask]=np.clip(c[mask],0,255)
        sub[mask]=zz[mask];alpha[y0:y1,x0:x1][mask]=255
    # Exact depth buffer neighborhood cavity response, weighted and softened.
    occupied=alpha>0
    cavity=np.zeros((h,w),np.float32)
    for dy,dx in ((-7,0),(7,0),(0,-7),(0,7),(-15,-8),(-15,8)):
        shifted=np.roll(depth,(dy,dx),(0,1))
        delta=np.maximum(np.where(np.isfinite(shifted),shifted,0)-np.where(occupied,depth,0),0)
        delta*=occupied & np.isfinite(shifted)
        cavity+=np.clip(delta/3.5,0,1)
    cavity=np.clip(cavity/6,0,.36)
    rgb*=1-cavity[...,None]*np.array([.33,.38,.46])
    rgba=np.concatenate((np.clip(rgb,0,255).astype(np.uint8),alpha[...,None]),axis=2)
    image=Image.fromarray(rgba,"RGBA").resize((scene.width,scene.height),Image.Resampling.LANCZOS)
    pixels=np.array(image)
    binary=Image.fromarray(np.where(pixels[:,:,3]>0,255,0).astype(np.uint8),"L").copy()
    ImageDraw.floodfill(binary,(0,0),128)
    holes=np.asarray(binary)==0
    # Fill only enclosed raster pinholes; exterior transparency stays transparent.
    for _ in range(64):
        if not holes.any():break
        opaque=pixels[:,:,3]>0
        found=np.zeros_like(holes)
        for dy,dx in ((-1,0),(1,0),(0,-1),(0,1)):
            neighbor=np.roll(pixels,(dy,dx),(0,1))
            take=holes & ~found & (neighbor[:,:,3]>0)
            pixels[take]=neighbor[take]
            found|=take
        holes&=~found
    return Image.fromarray(pixels,"RGBA")


def validate(path,size,fw,fh,scale):
    im=Image.open(path)
    assert im.size==size and im.mode=="RGBA",(im.size,im.mode)
    a=np.asarray(im)[:,:,3]
    # Flood the exterior transparency; concave roof and tower gaps remain exterior.
    binary=Image.fromarray(np.where(a>0,255,0).astype(np.uint8),"L").copy()
    for seed in ((0,0),(size[0]-1,0),(0,size[1]-1),(size[0]-1,size[1]-1)):
        if binary.getpixel(seed)==0:ImageDraw.floodfill(binary,seed,128)
    holes=int(np.count_nonzero(np.asarray(binary)==0))
    # The mathematical bottom edges are horizontal in z and have exact rise/run 1/2.
    left_a=np.array([0,fh,0.0]);left_b=np.array([fw,fh,0.0])
    right_a=np.array([fw,0,0.0]);right_b=np.array([fw,fh,0.0])
    s=Scene(*size,fw,fh,scale)
    angles=[]
    for a0,b0 in ((left_a,left_b),(right_a,right_b)):
        p=np.array(s.project(a0*.8+b0*.2));q=np.array(s.project(a0*.2+b0*.8))
        angles.append(math.degrees(math.atan(abs((q[1]-p[1])/(q[0]-p[0])))))
    assert holes==0, f"{path}: {holes} internal alpha holes"
    assert all(26.5<=v<=26.6 for v in angles),angles
    print(f"{path.name}: {im.size[0]}x{im.size[1]} {im.mode}; alpha holes={holes}; L/R bottom slope={angles[0]:.6f}/{angles[1]:.6f} deg")


def main():
    OUT.mkdir(exist_ok=True)
    for name,size,fw,fh,scale,build in (
        ("palace",(1344,768),14,8,50,palace),
        ("church",(864,672),9,7,50,church),
        ("shipyard",(864,576),9,6,50,shipyard),
        ("bank",(768,576),8,6,50,bank),
        ("inn",(768,576),8,6,50,inn),
        ("market",(768,576),8,6,52,market),
        ("office",(768,576),8,6,50,office),
        ("tavern",(768,576),8,6,50,tavern),
        ("wharf",(672,576),7,6,50,wharf),
        ("fortune",(672,480),7,5,50,fortune),
        ("house_res",(672,480),7,5,50,house_res),
        ("itemshop",(672,480),7,5,50,itemshop),
    ):
        start=time.perf_counter()
        scene=Scene(*size,fw,fh,scale);build(scene);fit_scene(scene)
        path=OUT/(name+"_3d_rgba.png")
        rgba=render(scene)
        rgba.save(path)
        white=Image.new("RGB",size,"#FFFFFF")
        white.paste(rgba,mask=rgba.getchannel("A"))
        white.save(OUT/(name+"_3d.png"))
        validate(path,size,fw,fh,scale)
        print(f"{name}: {len(scene.tris)} triangles; elapsed={time.perf_counter()-start:.3f}s")


if __name__=="__main__":main()
