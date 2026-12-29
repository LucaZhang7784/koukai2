"""Stage all twelve Northern European buildings without changing the game atlas.

Run: python -B tools/render_v5_bld1_all12.py
Requires numpy, Pillow, opencv-python and the approved bld0 renderer beside it.
"""
from pathlib import Path
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import render_v5_bld0_all12 as base

HERE = Path(__file__).resolve().parent
ATLAS = HERE / "tex_v5_bld1_ne_moontown_2x2.png"
SLOTS = [(365,52,995,761),(1522,81,2062,664),(2356,160,2970,568),
         (3245,39,3731,567),(71,817,713,1343),(884,851,1450,1343),
         (1661,853,2227,1344),(2438,850,3002,1344),(3190,817,3706,1345),
         (126,1392,563,1833),(809,1392,1239,1833),(1470,1467,1939,1834)]
base.MATS.update(slate=0, brick=1)


class Mesh(base.Mesh):
    def face(self, points, mat="brick", uv=None, tint=(1,1,1), ink=True):
        p = np.asarray(points, np.float64)
        if uv is not None:
            uv = np.asarray(uv, np.float64)
        for i in range(1, len(p)-1):
            v = p[[0,i,i+1]]
            n = base.unit(np.cross(v[1]-v[0], v[2]-v[0]))
            if uv is None:
                scale = {"slate":1.05,"tile":1.05,"brick":.95,"stone":.95,
                         "wood":1.05,"copper":.55,"frieze":.55}[mat]
                axis = int(np.argmax(np.abs(n)))
                t = v[:,((1,2),(0,2),(0,1))[axis]] * scale
            else:
                t = uv[[0,i,i+1]]
            self.faces.append((v,t,n,mat,np.array(tint),ink))

    def box(self,x0,y0,z0,x1,y1,z1,mat="brick",tint=(1,1,1)):
        return super().box(x0,y0,z0,x1,y1,z1,mat,tint)

    def cylinder(self,x,y,z0,z1,radius,mat="brick",sides=12,tint=(1,1,1)):
        return super().cylinder(x,y,z0,z1,radius,mat,sides,tint)

    def pitch(self,x0,y0,x1,y1,eave,rise,mat="slate"):
        """Steep transverse gable roof, ridge parallel with Y."""
        cx=(x0+x1)/2
        a=(x0-.09,y0-.09,eave); b=(x1+.09,y0-.09,eave)
        c=(x1+.09,y1+.09,eave); d=(x0-.09,y1+.09,eave)
        f=(cx,y0-.09,eave+rise); r=(cx,y1+.09,eave+rise)
        self.face([a,f,r,d],mat); self.face([f,b,c,r],mat)
        self.beam(f,r,.045,"wood")
        for v,w in ((a,f),(f,b),(d,r),(r,c)):
            self.beam(v,w,.035,"wood")


def step_gable(m,x0,x1,y,eave,rise,mat="brick",steps=4):
    """Solid stepped Dutch facade in front of the roof, with visible copings."""
    cx=(x0+x1)/2; half=(x1-x0)/2
    pts=[(x0,y,eave)]
    for k in range(steps):
        xx=x0+(k+1)*half/steps
        zz=eave+(k+1)*rise/steps
        pts.extend([(xx,y,eave+k*rise/steps),(xx,y,zz)])
    pts.append((cx,y,eave+rise+.08))
    for k in range(steps-1,-1,-1):
        xx=cx+(steps-k)*half/steps
        zz=eave+k*rise/steps
        pts.extend([(xx,y,zz+rise/steps),(xx,y,zz)])
    m.face(pts,mat)
    for a,b in zip(pts[1:-1],pts[2:]):
        if abs(a[2]-b[2])<.001:
            m.beam((a[0],y-.04,a[2]+.025),(b[0],y-.04,b[2]+.025),.045,"frieze")


def windows(m,xs,y,zs,width=.34,height=.47,mat="wood"):
    for x in xs:
        for z in zs:
            m.arch(x,y,z,width,height,mat=mat)
            m.beam((x,y-.065,z+.04),(x,y-.065,z+height-.07),.018,"frieze")


def side_windows(m,x,ys,zs,width=.32,height=.44):
    for y in ys:
        for z in zs:
            m.side_arch(x,y,z,width,height)


def courses(m,x0,x1,y,zs):
    for z in zs:
        m.beam((x0,y-.055,z),(x1,y-.055,z),.055,"frieze")


def chimney(m,x,y,z,h=.72):
    m.box(x-.14,y-.14,z,x+.14,y+.14,z+h,"brick")
    m.box(x-.19,y-.19,z+h-.07,x+.19,y+.19,z+h+.04,"frieze")


def half_timber(m,x0,x1,y,z0,z1,bays=3):
    for i in range(bays+1):
        x=x0+(x1-x0)*i/bays
        m.beam((x,y,z0),(x,y,z1),.085,"wood")
    for z in (z0,(z0+z1)/2,z1):
        m.beam((x0,y,z),(x1,y,z),.08,"wood")
    for i in range(bays):
        xa=x0+(x1-x0)*i/bays; xb=x0+(x1-x0)*(i+1)/bays
        m.beam((xa,y,z0),(xb,y,(z0+z1)/2),.055,"wood")
        m.beam((xb,y,(z0+z1)/2),(xa,y,z1),.055,"wood")


def oct_spire(m,x,y,z,radius,shaft=.65,point=1.05):
    m.cylinder(x,y,z,z+shaft,radius,"brick",8)
    m.cylinder(x,y,z+shaft,z+shaft+.09,radius*1.13,"frieze",8)
    m.pyramid(x,y,z+shaft+.09,radius*1.45,point,"copper",8)
    m.beam((x,y,z+shaft+point+.08),(x,y,z+shaft+point+.32),.035,"copper")


def dormer(m,x,y,z):
    m.box(x-.22,y-.23,z,x+.22,y+.23,z+.37,"brick")
    m.pitch(x-.24,y-.25,x+.24,y+.25,z+.37,.32)
    m.arch(x,y-.25,z+.08,.22,.28)


def town_hall():
    m=Mesh(); m.box(-2.65,-1.25,0,2.65,1.25,.13)
    m.box(-2.4,-1.0,.13,2.4,1.0,2.55)
    m.pitch(-2.44,-1.04,2.44,1.04,2.55,1.45)
    step_gable(m,-2.44,2.44,-1.11,2.55,1.44,steps=6)
    for x in (-1.9,-.95,0,.95,1.9): m.arch(x,-1.08,.13,.52,.98)
    windows(m,(-1.9,-.95,0,.95,1.9),-1.09,(1.42,2.05),.32,.45)
    courses(m,-2.42,2.42,-1.09,(1.20,2.48))
    m.box(-.43,.08,2.98,.43,.84,3.55)
    oct_spire(m,0,.45,3.55,.43,.56,1.15)
    chimney(m,1.82,.64,2.64,.67)
    return m


def church():
    m=Mesh(); m.box(-1.4,-2.15,0,1.4,2.15,.15,"frieze")
    m.box(-1.12,-1.92,.15,1.12,1.9,2.54,"brick")
    m.pitch(-1.18,-1.97,1.18,1.95,2.54,1.61)
    m.face([(-1.18,-1.98,2.54),(1.18,-1.98,2.54),(0,-1.98,4.15)],"brick")
    m.arch(0,-2.02,.15,.67,1.36)
    windows(m,(0,),-2.02,(1.90,),.48,.68,"frieze")
    for y in (-1.38,-.46,.46,1.38):
        for x in (-1.28,1.28):
            m.box(x-.12,y-.12,.15,x+.12,y+.12,1.65,"frieze")
        m.side_arch(1.14,y,.74,.34,.91)
    m.box(-.47,1.35,2.56,.47,2.08,3.44,"brick")
    oct_spire(m,0,1.72,3.44,.46,.53,1.46)
    return m


def drydock():
    m=Mesh(); m.box(-2.85,-1.65,0,2.85,1.65,.13,"frieze")
    for x in (-2.5,-1.25,0,1.25,2.5):
        for y in (-1.30,1.30): m.beam((x,y,.13),(x,y,1.80),.16)
        m.beam((x,-1.34,1.8),(x,0,3.10),.12)
        m.beam((x,0,3.10),(x,1.34,1.8),.12)
        m.beam((x,-1.30,1.8),(x,1.30,1.8),.065)
    for y,z in ((-1.30,1.8),(0,3.1),(1.30,1.8)):
        m.beam((-2.65,y,z),(2.65,y,z),.12)
    # Leave the front half open to expose a timber hull skeleton.
    m.face([(-2.65,.05,3.15),(2.65,.05,3.15),(2.65,1.38,1.87),(-2.65,1.38,1.87)],"slate")
    m.beam((-2.12,0,.38),(2.12,0,.38),.15)
    for i in range(9):
        x=-1.96+i*.49
        pts=[(x,-1.06+2.12*k/10,.40+.93*(1-(2*k/10-1)**2)) for k in range(11)]
        for a,b in zip(pts,pts[1:]): m.beam(a,b,.07)
    m.beam((2.65,-1.44,.13),(2.65,-1.44,3.20),.19)
    m.beam((2.65,-1.44,3.20),(1.0,-1.28,3.65),.15)
    m.beam((1.0,-1.28,3.65),(1.0,-1.28,2.28),.025,"copper")
    m.box(-3.10,.68,.13,-2.15,1.57,1.24,"brick")
    m.pitch(-3.12,.67,-2.13,1.59,1.24,.61)
    return m


def stepped_guild():
    m=Mesh(); m.box(-1.65,-1.35,0,1.65,1.35,.14)
    m.box(-1.46,-1.06,.14,1.46,1.06,2.94)
    m.pitch(-1.49,-1.09,1.49,1.09,2.94,1.57)
    step_gable(m,-1.50,1.50,-1.14,2.94,1.58,steps=5)
    m.arch(0,-1.13,.14,.64,1.22)
    windows(m,(-.92,0,.92),-1.14,(1.48,2.34),.31,.48)
    courses(m,-1.47,1.47,-1.14,(1.35,2.17,2.9))
    m.beam((0,-1.17,4.36),(0,-1.62,4.36),.09,"wood")
    return m


def inn():
    m=Mesh(); m.box(-2.25,-1.45,0,2.25,1.45,.13)
    m.box(-2.0,-1.05,.13,2.0,1.10,1.45,"brick")
    m.box(-2.17,-1.22,1.42,2.17,1.12,2.48,"frieze")
    m.pitch(-2.21,-1.25,2.21,1.15,2.48,1.45)
    half_timber(m,-2.17,2.17,-1.25,1.42,2.47,4)
    m.arch(0,-1.09,.13,.68,1.12)
    windows(m,(-1.42,1.42),-1.24,(1.72,),.43,.49)
    m.box(-1.76,-1.68,1.32,1.68,-1.18,1.43,"wood")
    for x in (-1.65,-.8,0,.8,1.57):
        m.beam((x,-1.65,1.43),(x,-1.65,1.84),.055)
    m.beam((-1.73,-1.65,1.84),(1.65,-1.65,1.84),.07)
    chimney(m,1.57,.73,2.53,.86)
    return m


def cloth_hall():
    m=Mesh(); m.box(-2.55,-1.30,0,2.55,1.30,.13)
    m.box(-2.37,-.96,.13,2.37,.97,1.82)
    m.pitch(-2.42,-1.01,2.42,1.02,1.82,1.12)
    for x in (-1.82,-.91,0,.91,1.82): m.arch(x,-1.03,.13,.57,1.17)
    windows(m,(-1.78,-.89,0,.89,1.78),-1.03,(1.36,),.32,.39)
    courses(m,-2.40,2.40,-1.03,(1.31,1.77))
    for x in (-1.35,0,1.35): dormer(m,x,-.42,2.38)
    return m


def exchange():
    m=Mesh(); m.box(-2.34,-1.39,0,2.34,1.39,.14,"frieze")
    m.box(-2.12,-1.02,.14,2.12,1.06,2.24)
    m.pitch(-2.16,-1.06,2.16,1.10,2.24,1.30)
    for x in (-1.52,-.51,.51,1.52):
        m.cylinder(x,-1.36,.14,1.52,.095,"frieze",8)
        m.box(x-.16,-1.50,1.47,x+.16,-1.20,1.58,"frieze")
    m.box(-1.87,-1.49,1.57,1.87,-1.20,1.70,"frieze")
    m.arch(0,-1.05,.14,.70,1.10)
    windows(m,(-1.47,-.49,.49,1.47),-1.08,(1.48,),.37,.50)
    m.box(-.54,-.60,3.04,.54,.58,3.49)
    oct_spire(m,0,0,3.49,.40,.36,.75)
    return m


def grain_warehouse():
    m=Mesh(); m.box(-2.38,-1.35,0,2.38,1.35,.13)
    m.box(-2.20,-1.05,.13,2.20,1.08,2.77)
    m.pitch(-2.24,-1.10,2.24,1.12,2.77,1.30)
    step_gable(m,-2.24,2.24,-1.16,2.77,1.30,steps=5)
    for z in (.24,1.11,1.98):
        m.box(-.48,-1.13,z,.48,-1.065,z+.66,"wood")
        m.beam((0,-1.16,z),(0,-1.16,z+.66),.04,"copper")
    for x in (-1.55,1.55): windows(m,(x,),-1.13,(.49,1.38,2.22),.29,.38)
    m.beam((0,-1.17,3.91),(0,-1.79,3.91),.12,"wood")
    m.beam((0,-1.79,3.91),(0,-1.79,3.11),.026,"copper")
    return m


def belfry():
    m=Mesh(); m.box(-1.70,-1.24,0,1.70,1.24,.14)
    m.box(-1.46,-.95,.14,.42,.95,3.30)
    m.box(.43,-.82,.14,1.50,.85,1.50)
    m.pitch(.40,-.86,1.54,.89,1.50,.67)
    for z in (1.08,2.04,3.20):
        m.box(-1.52,-1.02,z,.48,1.02,z+.10,"frieze")
    m.arch(-.53,-1.03,.14,.67,1.02)
    windows(m,(-.53,),-1.03,(1.44,2.35),.39,.54)
    # Clock face is a faceted sandstone disk with two dark hands.
    cx,cy,cz=-.53,-1.08,2.83
    pts=[(cx+.32*math.cos(i*math.pi/12),cy,cz+.32*math.sin(i*math.pi/12)) for i in range(24)]
    m.face(pts,"frieze",uv=[((p[0]-cx)/.64+.5,(p[2]-cz)/.64+.5) for p in pts])
    m.beam((cx,cy-.04,cz),(cx+.14,cy-.04,cz+.09),.027,"wood")
    m.beam((cx,cy-.05,cz),(cx-.06,cy-.05,cz+.21),.025,"wood")
    oct_spire(m,-.52,0,3.31,.64,.56,1.40)
    return m


def watchhouse():
    m=Mesh(); m.box(-1.46,-1.23,0,1.46,1.23,.13)
    m.box(-1.28,-1.02,.13,1.28,1.03,1.72)
    m.pitch(-1.30,-1.05,1.30,1.06,1.72,.98)
    m.arch(0,-1.10,.13,.62,1.04)
    windows(m,(-.88,.88),-1.10,(1.14,),.30,.37)
    for x in (-1.34,-.95,-.56,.56,.95,1.34):
        m.box(x-.055,-1.13,.13,x+.055,-1.03,.75,"wood")
    m.cylinder(1.24,-.80,1.37,2.78,.43,"brick",8)
    m.pyramid(1.24,-.80,2.78,.64,.96,"copper",8)
    return m


def canal_house():
    m=Mesh(); m.box(-1.22,-1.05,0,1.22,1.05,.12)
    m.box(-1.05,-.88,.12,1.05,.88,3.05)
    m.pitch(-1.08,-.91,1.08,.92,3.05,1.13)
    step_gable(m,-1.08,1.08,-.98,3.05,1.13,steps=4)
    m.arch(0,-.96,.12,.60,.96)
    windows(m,(-.53,.53),-.97,(1.37,2.26),.35,.46)
    m.arch(0,-.99,3.22,.29,.43)
    m.beam((0,-1.00,4.12),(0,-1.47,4.12),.08,"wood")
    return m


def baker_cooper():
    m=Mesh(); m.box(-1.83,-1.30,0,1.83,1.30,.12)
    m.box(-1.63,-1.00,.12,1.63,1.02,1.77,"brick")
    m.box(-1.73,-1.07,1.76,1.73,1.02,2.43,"frieze")
    m.pitch(-1.76,-1.10,1.76,1.06,2.43,1.22)
    half_timber(m,-1.72,1.72,-1.10,1.77,2.41,3)
    m.arch(-.60,-1.08,.12,.58,1.10)
    m.box(.60,-1.09,.12,1.35,-1.00,1.20,"wood")
    windows(m,(0,),-1.12,(1.91,),.38,.40)
    chimney(m,1.29,.64,2.43,.94)
    for x,y in ((1.64,-1.17),(1.92,-.95)):
        m.cylinder(x,y,.12,.55,.17,"wood",10)
    return m


def load_atlas():
    im=Image.open(ATLAS).convert("RGB")
    if im.size!=(1254,1254): raise ValueError(f"Expected 1254 square, got {im.size}")
    a=np.asarray(im)
    br=a[627:1254,627:1254]; h,w=br.shape[:2]
    return [a[4:623,4:623],a[4:623,631:1250],a[631:1250,4:623],
            br[6:int(h*.60),6:w-6],br[int(h*.67):h-6,6:w-6]]


def main():
    atlas=load_atlas()
    source=Image.open(HERE.parent/"web/assets/art/buildings/bld_style_1.png").convert("RGBA")
    if source.size!=(4096,1856): raise ValueError(f"Unexpected source size {source.size}")
    staged=source.copy(); normals=source.copy()
    jobs=[("HANSEATIC TOWN HALL",town_hall),("GOTHIC CHURCH",church),
          ("TIMBER DRYDOCK",drydock),("STEPPED-GABLE GUILD",stepped_guild),
          ("HALF-TIMBERED INN",inn),("MARKET CLOTH HALL",cloth_hall),
          ("MERCHANT EXCHANGE",exchange),("GRAIN WAREHOUSE",grain_warehouse),
          ("BELFRY CLOCK TOWER",belfry),("HARBOR WATCHHOUSE",watchhouse),
          ("NARROW CANAL HOUSE",canal_house),("BAKER / COOPER HOUSE",baker_cooper)]
    cell_w,cell_h=760,630
    sheet=Image.new("RGB",(cell_w*4,cell_h*3),"#EFE3CA")
    draw=ImageDraw.Draw(sheet)
    try: font=ImageFont.truetype("C:/Windows/Fonts/georgia.ttf",24)
    except OSError: font=ImageFont.load_default()
    for i,((title,make),bbox) in enumerate(zip(jobs,SLOTS)):
        x0,y0,x1,y1=bbox; size=(x1-x0,y1-y0)
        mesh=make(); hi=(size[0]*base.SS,size[1]*base.SS)
        scale,center=base.fit(mesh,hi)
        im,nrm=base.render(mesh,atlas,hi,scale,center)
        im=im.resize(size,Image.Resampling.LANCZOS)
        nrm=nrm.resize(size,Image.Resampling.LANCZOS)
        staged.paste((0,0,0,0),bbox); normals.paste((0,0,0,0),bbox)
        staged.paste(im,(x0,y0)); normals.paste(nrm,(x0,y0))
        cx=i%4*cell_w; cy=i//4*cell_h
        draw.text((cx+25,cy+16),f"{i:02d}  {title}",fill="#3B2E25",font=font)
        thumb=im.copy(); thumb.thumbnail((cell_w-44,cell_h-72),Image.Resampling.LANCZOS)
        sheet.paste(thumb,(cx+(cell_w-thumb.width)//2,
                           cy+57+(cell_h-72-thumb.height)//2),thumb)
        print(f"{i:02d} {title}: {len(mesh.faces)} triangles, {size}",flush=True)
    staged.save(HERE/"out_v5_bld1_atlas_staged.png")
    normals.save(HERE/"out_v5_bld1_atlas_nrm_staged.png")
    sheet.save(HERE/"out_v5_bld1_all12_preview.png")


if __name__=="__main__": main()
