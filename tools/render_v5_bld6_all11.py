"""Stage eleven Mughal and Rajput buildings using the approved v5 mesh renderer.
Run: python -B tools/render_v5_bld6_all11.py
"""
from pathlib import Path
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from render_v5_bld0_all12 import Mesh, render, fit, SS

HERE = Path(__file__).resolve().parent
SLOTS = [(140,45,740,665),(948,40,1676,567),(1865,39,2407,569),
         (2619,39,3204,569),(3339,101,4036,569),(89,719,695,1249),
         (834,716,1502,1247),(1618,752,2173,1248),(2339,702,2813,1154),
         (2994,718,3518,1152),(74,1314,613,1735)]


def load_atlas():
    image = Image.open(HERE / "tex_v5_bld6_in_moontown_2x2.png").convert("RGB")
    if image.size != (1254, 1254):
        raise ValueError(f"Material atlas must be 1254x1254, got {image.size}")
    a = np.asarray(image)
    br = a[627:1254, 627:1254]
    h, w = br.shape[:2]
    return [a[4:623,4:623], a[4:623,631:1250],
            a[631:1250,4:623], br[6:int(h*.60),6:w-6],
            br[int(h*.67):h-6,6:w-6]]


def plinth(m, x=2.5, y=1.6):
    m.box(-x,-y,0,x,y,.18,"stone")
    for i in range(3):
        m.box(-.95,-y-.45+i*.15,.02+i*.05,.95,-y-.30+i*.15,.07+i*.05,"frieze")


def chhajja(m,x0,y0,x1,y1,z,over=.20):
    m.box(x0-over,y0-over,z,x1+over,y1+over,z+.12,"frieze")
    for x in (x0,x1):
        for y in (y0,y1):
            m.beam((x,y,z-.32),(x+(over if x>0 else -over),y+(over if y>0 else -over),z),.06,"stone")


def onion(m,x,y,z,rad,rise,mat="tile"):
    sides=16
    profiles=[(0,.72),(.12,.91),(.33,1.03),(.57,.91),(.78,.61),(.94,.27),(1,0)]
    rings=[]
    for t,r in profiles:
        rings.append([(x+rad*r*math.cos(2*math.pi*i/sides),
                       y+rad*r*math.sin(2*math.pi*i/sides),z+rise*t)
                      for i in range(sides)])
    for j in range(len(rings)-1):
        for i in range(sides):
            m.face([rings[j][i],rings[j][(i+1)%sides],
                    rings[j+1][(i+1)%sides],rings[j+1][i]],mat,
                   tint=(1.04,1.02,.98) if i%2 else (.95,.96,1))
    m.beam((x,y,z+rise),(x,y,z+rise+.23),.035,"copper")


def chhatri(m,x,y,z,rad=.42,rose=False):
    m.cylinder(x,y,z,z+.10,rad*1.22,"frieze",8)
    for dx in (-rad*.65,rad*.65):
        for dy in (-rad*.65,rad*.65):
            m.cylinder(x+dx,y+dy,z+.10,z+.68,.045,"frieze",8)
    m.cylinder(x,y,z+.68,z+.79,rad*1.23,"frieze",8)
    onion(m,x,y,z+.79,rad,.43,"copper" if rose else "tile")


def arcade(m,xs,y,z,width=.52,height=.90):
    for x in xs:
        m.arch(x,y,z,width,height,mat="wood")
        m.face([(x-width*.36,y-.065,z+height*.70),
                (x,y-.065,z+height*.88),
                (x+width*.36,y-.065,z+height*.70)],"frieze")


def jali(m,x,y,z,w,h):
    m.box(x-w/2,y-.075,z,x+w/2,y+.01,z+h,"frieze")
    for k in range(1,4):
        xx=x-w/2+k*w/4
        m.beam((xx,y-.09,z+.03),(xx,y-.09,z+h-.03),.025,"wood")
    for k in range(1,3):
        zz=z+k*h/3
        m.beam((x-w/2,y-.09,zz),(x+w/2,y-.09,zz),.025,"wood")


def jharokha(m,x,y,z,w=.9):
    m.box(x-w/2,y-.48,z,x+w/2,y+.12,z+.12,"frieze")
    for xx in (x-w*.34,x+w*.34):
        m.cylinder(xx,y-.37,z+.12,z+.75,.045,"frieze",8)
    jali(m,x,y-.48,z+.13,w*.8,.42)
    m.box(x-w*.58,y-.56,z+.74,x+w*.58,y+.18,z+.86,"frieze")
    onion(m,x,y-.14,z+.86,w*.48,.32,"copper")


def palace():
    m=Mesh(); plinth(m,3.0,1.85)
    m.box(-2.8,.15,.18,2.8,1.62,2.12)
    for x0,x1 in ((-2.8,-1.65),(1.65,2.8)):
        m.box(x0,-1.44,.18,x1,.55,2.22)
        chhajja(m,x0,-1.44,x1,.55,2.22)
    arcade(m,[-1.32,-.44,.44,1.32],.12,.18,.64,1.17)
    chhajja(m,-1.65,-.03,1.65,1.45,2.13)
    m.cylinder(0,.80,2.20,2.59,.89,"frieze",12)
    onion(m,0,.80,2.59,.98,.93)
    for x in (-2.25,2.25): chhatri(m,x,-.85,2.35,.39,True)
    for x in (-2.18,2.18): jharokha(m,x,-1.46,1.05,.67)
    return m


def mausoleum():
    m=Mesh(); plinth(m,2.8,1.8)
    m.box(-2.14,-1.30,.18,2.14,1.3,2.02,"stone")
    chhajja(m,-2.14,-1.30,2.14,1.30,2.02)
    arcade(m,[-1.36,0,1.36],-1.33,.20,.74,1.34)
    m.cylinder(0,0,2.14,2.61,.90,"frieze",12)
    onion(m,0,0,2.61,1.08,1.15)
    for x in (-2.52,2.52):
        m.cylinder(x,-.9,.18,3.18,.21,"frieze",12)
        for z in (1.1,2.15,3.04): m.cylinder(x,-.9,z,z+.10,.31,"frieze",12)
        onion(m,x,-.9,3.18,.31,.51)
    for x in (-1.68,1.68): chhatri(m,x,.79,2.18,.27)
    return m


def gate():
    m=Mesh(); plinth(m,2.25,1.35)
    m.box(-2.0,-.85,.18,2.0,1.05,3.55)
    m.box(-.78,-.92,.18,.78,-.80,2.65,"wood")
    m.arch(0,-.97,.18,1.52,2.63,mat="wood")
    m.arch(0,-1.00,2.80,1.22,.60,mat="frieze")
    for x in (-1.48,1.48):
        for z in (.64,1.47,2.32): m.arch(x,-.91,z,.31,.53,mat="wood")
        chhatri(m,x,-.03,3.65,.34,True)
    chhajja(m,-2,-.85,2,1.05,3.56)
    for x in (-1.95,1.95): m.cylinder(x,-.78,3.62,4.2,.10,"frieze",8)
    return m


def haveli():
    m=Mesh(); plinth(m,2.35,1.50)
    m.box(-2.12,-1.10,.18,2.12,1.20,2.60)
    chhajja(m,-2.12,-1.1,2.12,1.2,1.42)
    chhajja(m,-2.12,-1.1,2.12,1.2,2.62)
    arcade(m,[-1.45,-.50,.50,1.45],-1.13,.20,.54,.91)
    for x in (-1.38,0,1.38): jharokha(m,x,-1.17,1.64,.73)
    for x in (-1.65,1.65): chhatri(m,x,.35,2.73,.31,True)
    return m


def boatyard():
    m=Mesh(); plinth(m,3.25,1.80)
    for x in (-2.85,-1.40,0,1.40,2.85):
        for y in (-1.3,1.25):
            m.box(x-.16,y-.16,.18,x+.16,y+.16,.42)
            m.beam((x,y,.42),(x,y,2.20),.16,"wood")
        m.beam((x,-1.45,2.19),(x,.05,2.86),.11,"wood")
        m.beam((x,.05,2.86),(x,1.38,2.19),.11,"wood")
    for y,z in ((-1.45,2.19),(.05,2.86),(1.38,2.19)):
        m.beam((-3,y,z),(3,y,z),.12,"wood")
    for i in range(4):
        x0=-2.95+i*1.48; x1=x0+1.44
        m.face([(x0,.05,2.87),(x1,.05,2.87),(x1,1.40,2.22),(x0,1.40,2.22)],"wood")
    m.beam((-2.25,-.16,.50),(2.25,-.16,.50),.13,"wood")
    for i in range(9):
        x=-2.06+i*.51
        pts=[(x,-.16+1.14*(k/6-1),.51+1.08*(1-(k/6-1)**2)) for k in range(13)]
        for a,b in zip(pts,pts[1:]): m.beam(a,b,.07,"wood")
    for x in (-2.52,2.52): m.box(x-.25,1.1,.18,x+.25,1.58,.78,"stone")
    return m


def bazaar():
    m=Mesh(); plinth(m,2.75,1.50)
    m.box(-2.5,-.85,.18,2.5,1.12,1.65)
    arcade(m,[-1.96,-.98,0,.98,1.96],-.89,.19,.64,1.12)
    chhajja(m,-2.5,-.85,2.5,1.12,1.67)
    for x in (-1.68,0,1.68): chhatri(m,x,.22,1.80,.34,True)
    for x in (-1.98,-.98,.98,1.98):
        m.box(x-.20,-1.40,.18,x+.20,-1.05,.58,"wood")
    return m


def caravanserai():
    m=Mesh(); plinth(m,2.8,1.55)
    m.box(-2.55,-1.05,.18,2.55,1.32,2.08)
    arcade(m,[-1.95,-.98,0,.98,1.95],-1.08,.18,.61,1.18)
    chhajja(m,-2.55,-1.05,2.55,1.32,2.10)
    m.box(-.75,.20,2.18,.75,1.12,2.65,"frieze")
    onion(m,0,.68,2.65,.71,.64,"copper")
    for x in (-2.05,2.05): chhatri(m,x,.58,2.22,.29)
    return m


def warehouse():
    m=Mesh(); plinth(m,2.60,1.35)
    m.box(-2.35,-.98,.18,2.35,1.10,2.22)
    chhajja(m,-2.35,-.98,2.35,1.10,2.24)
    for x in (-1.55,0,1.55):
        m.box(x-.40,-1.08,.18,x+.40,-.98,1.38,"wood")
        m.arch(x,-1.10,1.56,.40,.43,mat="frieze")
    for x in (-2.2,-1.1,1.1,2.2):
        m.box(x-.12,-1.11,.18,x+.12,-.97,2.2,"stone")
    for x in (-1.6,0,1.6): m.box(x-.20,-1.10,2.24,x+.20,-.96,2.50,"stone")
    return m


def watchtower():
    m=Mesh(); plinth(m,1.60,1.30)
    m.box(-.78,-.70,.18,.78,.70,3.25)
    for z in (1.08,2.03,3.16): chhajja(m,-.78,-.70,.78,.70,z,.12)
    for z in (.46,1.4,2.38):
        m.arch(0,-.73,z,.36,.53)
        m.side_arch(.80,0,z,.35,.49)
    chhatri(m,0,0,3.31,.64,True)
    for x in (-1.12,1.12): m.cylinder(x,-.24,.18,1.04,.13,"stone",8)
    return m


def guardhouse():
    m=Mesh(); plinth(m,2.0,1.28)
    m.box(-1.78,-.91,.18,1.78,1.0,1.95)
    m.arch(0,-.98,.18,.91,1.42,mat="wood")
    for x in (-1.28,1.28): m.arch(x,-.96,.63,.31,.50,mat="wood")
    chhajja(m,-1.78,-.91,1.78,1.0,1.97)
    for x in (-1.28,1.28): chhatri(m,x,.15,2.08,.33,True)
    for x in (-1.6,-.82,0,.82,1.6):
        m.box(x-.14,-1.02,1.99,x+.14,-.88,2.22,"stone")
    return m


def merchant():
    m=Mesh(); plinth(m,1.9,1.35)
    m.box(-1.72,-.97,.18,1.72,1.08,2.28)
    arcade(m,[-1.12,0,1.12],-1.0,.18,.52,.86)
    chhajja(m,-1.72,-.97,1.72,1.08,1.31)
    chhajja(m,-1.72,-.97,1.72,1.08,2.30)
    jharokha(m,0,-1.10,1.49,1.12)
    for x in (-1.24,1.24): jali(m,x,-1.02,1.53,.55,.49)
    chhatri(m,1.14,.30,2.43,.30,True)
    return m


def main():
    atlas=load_atlas()
    source=Image.open(HERE.parent / "web/assets/art/buildings/bld_style_6.png").convert("RGBA")
    if source.size != (4096,1760): raise ValueError(f"Unexpected source size: {source.size}")
    staged=source.copy(); normals=source.copy()
    jobs=[("MUGHAL PALACE / DIWAN",palace),("GRAND MOSQUE / MAUSOLEUM",mausoleum),
          ("BULAND MONUMENTAL GATE",gate),("RAJPUT HAVELI MANSION",haveli),
          ("COASTAL BOATYARD SHED",boatyard),("SPICE BAZAAR / ARCADE",bazaar),
          ("CARAVANSERAI / SCHOLAR HALL",caravanserai),("SANDSTONE WAREHOUSE",warehouse),
          ("CHHATRI WATCHTOWER",watchtower),("GUARDHOUSE / GATE PAVILION",guardhouse),
          ("MERCHANT HOUSE + JHAROKHA",merchant)]
    cell_w,cell_h=760,630
    sheet=Image.new("RGB",(cell_w*4,cell_h*3),"#EFE3CA")
    draw=ImageDraw.Draw(sheet)
    try: font=ImageFont.truetype("C:/Windows/Fonts/georgia.ttf",24)
    except OSError: font=ImageFont.load_default()
    for i,((title,make),bbox) in enumerate(zip(jobs,SLOTS)):
        x0,y0,x1,y1=bbox; size=(x1-x0,y1-y0)
        mesh=make(); high=(size[0]*SS,size[1]*SS)
        scale,center=fit(mesh,high)
        image,nrm=render(mesh,atlas,high,scale,center)
        image=image.resize(size,Image.Resampling.LANCZOS)
        nrm=nrm.resize(size,Image.Resampling.LANCZOS)
        staged.paste((0,0,0,0),bbox); normals.paste((0,0,0,0),bbox)
        staged.paste(image,(x0,y0)); normals.paste(nrm,(x0,y0))
        cx=i%4*cell_w; cy=i//4*cell_h
        draw.text((cx+25,cy+16),f"{i:02d}  {title}",fill="#3B2E25",font=font)
        thumb=image.copy(); thumb.thumbnail((cell_w-44,cell_h-72),Image.Resampling.LANCZOS)
        sheet.paste(thumb,(cx+(cell_w-thumb.width)//2,cy+57+(cell_h-72-thumb.height)//2),thumb)
        print(f"{i:02d} {title}: {len(mesh.faces)} triangles, {size}",flush=True)
    staged.save(HERE/"out_v5_bld6_atlas_staged.png")
    normals.save(HERE/"out_v5_bld6_atlas_nrm_staged.png")
    sheet.save(HERE/"out_v5_bld6_all11_preview.png")

if __name__ == "__main__": main()
