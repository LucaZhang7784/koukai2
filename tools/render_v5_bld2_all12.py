"""Stage twelve Ottoman / Middle Eastern buildings for visual review.

Run: python -B tools/render_v5_bld2_all12.py
Requires numpy, Pillow, opencv-python, and render_v5_bld0_all12.py.
"""
from pathlib import Path
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import render_v5_bld0_all12 as base

HERE = Path(__file__).resolve().parent
TEXTURE = HERE / "tex_v5_bld2_me_moontown_2x2.png"
SLOTS = [(336,129,1024,761),(1479,55,2105,665),(2321,71,3007,570),
         (3218,39,3757,570),(122,815,662,1345),(826,838,1509,1341),
         (1660,815,2228,1345),(2394,833,3046,1346),(3165,826,3731,1346),
         (99,1392,589,1833),(769,1392,1279,1833),(1440,1392,1969,1834)]


class Mesh(base.Mesh):
    def dome(self, x, y, z, radius, rise, mat="tile"):
        """Faceted bulb dome, with explicit radial ribs and a finial."""
        sides = 16
        rings = []
        for t in (0, .30, .58, .81, .94, 1):
            r = radius * math.sqrt(max(0, 1-t*t)) * (1.12 if t == .30 else 1)
            rings.append([(x+r*math.cos(i*2*math.pi/sides),
                           y+r*math.sin(i*2*math.pi/sides), z+rise*t)
                          for i in range(sides)])
        for j in range(len(rings)-1):
            for i in range(sides):
                self.face([rings[j][i], rings[j][(i+1)%sides],
                           rings[j+1][(i+1)%sides], rings[j+1][i]], mat,
                          tint=(1.05,1.02,.98) if i%2 else (.95,.97,1.02))
        for i in range(0, sides, 4):
            for j in range(len(rings)-1):
                self.beam(rings[j][i], rings[j+1][i], .025, "copper")
        self.beam((x,y,z+rise),(x,y,z+rise+.24),.035,"copper")


def flat(m, x0,y0,x1,y1,z):
    m.box(x0-.09,y0-.09,z-.10,x1+.09,y1+.09,z,"stone")
    for x in np.arange(x0, x1+.01, .48):
        for y in (y0-.09,y1+.09): m.box(x-.13,y-.08,z,x+.13,y+.08,z+.28,"stone")
    for y in np.arange(y0, y1+.01, .48):
        for x in (x0-.09,x1+.09): m.box(x-.08,y-.13,z,x+.08,y+.13,z+.28,"stone")


def portal(m,x,y,z,w=1,h=1.5):
    m.box(x-w*.68,y-.13,z,x+w*.68,y+.12,z+h+.25,"frieze")
    m.arch(x,y-.15,z,w,h,mat="wood")
    m.beam((x-w*.6,y-.18,z+h+.23),(x+w*.6,y-.18,z+h+.23),.07,"tile")


def minaret(m,x,y,z,height=3.5,r=.28):
    m.cylinder(x,y,z,z+height*.75,r,"stone",12)
    for zz in (z+height*.28,z+height*.65):
        m.cylinder(x,y,zz,zz+.10,r*1.38,"frieze",12)
    m.cylinder(x,y,z+height*.75,z+height*.83,r*.78,"stone",12)
    m.pyramid(x,y,z+height*.83,r*1.38,height*.17,"copper",12)
    m.beam((x,y,z+height),(x,y,z+height+.18),.025,"copper")


def badgir(m,x,y,z,w=.65,h=1.05):
    m.box(x-w/2,y-w/2,z,x+w/2,y+w/2,z+h,"stone")
    for xx in (x-w*.24,x+w*.24): m.arch(xx,y-w/2-.015,z+h*.43,w*.30,h*.42)
    flat(m,x-w*.53,y-w*.53,x+w*.53,y+w*.53,z+h)


def balcony(m,x0,x1,y,z):
    m.box(x0,y-.48,z,x1,y,z+.11,"wood")
    for x in np.linspace(x0+.08,x1-.08,7):
        m.beam((x,y-.47,z+.10),(x,y-.47,z+.60),.045,"wood")
    m.beam((x0,y-.48,z+.60),(x1,y-.48,z+.60),.07,"wood")
    for x in (x0+.1,x1-.1): m.beam((x,y-.35,.15),(x,y-.35,z),.07,"wood")


def arcade(m,xs,y,z,w=.52,h=.90):
    for x in xs: m.arch(x,y,z,w,h)


def sultan_palace():
    m=Mesh(); m.box(-2.85,-1.7,0,2.85,1.7,.18,"frieze")
    m.box(-2.55,-1.25,.18,2.55,1.25,2.10)
    for x0,x1 in ((-2.55,-1.65),(1.65,2.55)):
        m.box(x0,-1.65,.18,x1,-.55,2.45); flat(m,x0,-1.65,x1,-.55,2.45)
        for z in (.75,1.55): m.arch((x0+x1)/2,-1.68,z,.38,.54)
    flat(m,-2.55,-1.25,2.55,1.25,2.10)
    m.cylinder(0,.22,2.1,2.63,.90,"stone",12); m.dome(0,.22,2.63,.96,.95,"tile")
    for x in (-2.22,2.22): m.cylinder(x,.76,2.1,2.42,.42,"stone",12); m.dome(x,.76,2.42,.45,.48,"copper")
    portal(m,0,-1.38,.18,1.12,1.62)
    arcade(m,(-1.42,1.42),-1.29,.52,.43,.65)
    for x in (-2.66,2.66): minaret(m,x,1.12,.18,2.85,.27)
    return m


def grand_mosque():
    m=Mesh(); m.box(-2.10,-1.85,0,2.15,1.8,.17,"frieze")
    m.box(-1.78,-1.48,.17,1.60,1.45,2.18); flat(m,-1.78,-1.48,1.60,1.45,2.18)
    m.cylinder(-.12,.23,2.18,2.72,1.08,"stone",16); m.dome(-.12,.23,2.72,1.15,1.19,"tile")
    for x,y in ((-1.35,-.9),(1.12,-.9),(-1.35,1.0),(1.12,1.0)):
        m.cylinder(x,y,2.18,2.40,.32,"stone",12); m.dome(x,y,2.40,.35,.42,"copper")
    portal(m,-.25,-1.63,.17,.90,1.55)
    for x in (-1.27,.77,1.32): m.arch(x,-1.51,.64,.30,.58)
    minaret(m,1.86,.87,.17,4.35,.27)
    return m


def dhow_shipyard():
    m=Mesh(); m.box(-2.80,-1.60,0,2.80,1.62,.13,"stone")
    m.box(-2.58,.72,.13,2.5,1.45,1.40); flat(m,-2.58,.72,2.5,1.45,1.40)
    for x in np.linspace(-2.35,2.35,6):
        for y in (-1.33,.30): m.beam((x,y,.13),(x,y,1.72),.12,"wood")
        m.beam((x,-1.33,1.72),(x,.30,1.72),.11,"wood")
    m.face([(-2.48,.30,1.77),(2.48,.30,1.77),(2.48,.70,1.64),(-2.48,.70,1.64)],"wood")
    # Curved dhow hull: keel, raised bow and paired transverse ribs.
    m.beam((-1.82,-.48,.37),(1.92,-.48,.37),.16,"wood")
    for x in np.linspace(-1.70,1.55,9):
        pts=[(x,-1.13+1.22*k/10,.39+.85*(1-(2*k/10-1)**2)) for k in range(11)]
        for a,b in zip(pts,pts[1:]): m.beam(a,b,.07,"wood")
    m.beam((1.82,-.48,.36),(2.55,-.35,1.55),.13,"wood")
    for x in (-2.20,-1.25,.2): m.box(x,-1.52,.13,x+.45,-1.30,.45,"wood")
    m.beam((2.45,-1.40,.13),(2.45,-1.40,2.45),.17,"wood")
    m.beam((2.45,-1.40,2.45),(1.0,-1.25,2.75),.13,"wood")
    return m


def caravanserai():
    m=Mesh(); m.box(-2.15,-1.65,0,2.15,1.65,.15,"frieze")
    for box in ((-2,-1.4,2, -.80),(-2,.80,2,1.4),(-2,-.8,-1.38,.8),(1.38,-.8,2,.8)):
        x0,y0,x1,y1=box; m.box(x0,y0,.15,x1,y1,2.15); flat(m,x0,y0,x1,y1,2.15)
    portal(m,0,-1.56,.15,.98,1.55)
    for x in (-1.55,-.80,.80,1.55): m.arch(x,-1.44,.53,.35,.63)
    for x in (-1.38,1.38): m.cylinder(x,.42,2.15,2.36,.37,"stone",12); m.dome(x,.42,2.36,.40,.45,"tile")
    badgir(m,1.45,1.03,2.15,.58,.92)
    return m


def coffeehouse():
    m=Mesh(); m.box(-1.95,-1.38,0,1.95,1.36,.13)
    m.box(-1.75,-1.12,.13,1.75,1.08,1.84); flat(m,-1.75,-1.12,1.75,1.08,1.84)
    arcade(m,(-1.16,-.38,.40,1.18),-1.14,.13,.52,.99)
    balcony(m,-1.68,1.67,-1.13,1.12)
    badgir(m,1.08,.49,1.84,.70,1.42)
    m.cylinder(-.85,.35,1.84,2.03,.38,"stone",12); m.dome(-.85,.35,2.03,.43,.45,"copper")
    base.awning(m,-1.70,1.70,-1.16,.92,.55,12)
    return m


def bazaar():
    m=Mesh(); m.box(-2.65,-1.45,0,2.65,1.45,.12)
    m.box(-2.48,-1.07,.12,2.48,1.10,1.30); flat(m,-2.48,-1.07,2.48,1.10,1.30)
    arcade(m,(-2.02,-1.22,-.42,.42,1.22,2.02),-1.10,.12,.58,.96)
    for x in (-1.74,-.58,.58,1.74):
        for y in (-.50,.53):
            m.cylinder(x,y,1.30,1.52,.38,"stone",12); m.dome(x,y,1.52,.42,.43,"tile" if x<0 else "copper")
    base.awning(m,-2.47,2.47,-1.10,1.05,.68,18)
    return m


def madrasa():
    m=Mesh(); m.box(-2.02,-1.55,0,2.02,1.55,.13,"frieze")
    m.box(-1.83,-1.22,.13,1.83,1.22,2.05); flat(m,-1.83,-1.22,1.83,1.22,2.05)
    portal(m,0,-1.39,.13,1.18,1.65)
    for x in (-1.34,-.70,.70,1.34): m.arch(x,-1.25,.52,.30,.58)
    for x in (-1.40,1.40): m.cylinder(x,.56,2.05,2.28,.39,"stone",12); m.dome(x,.56,2.28,.43,.47,"tile")
    badgir(m,0,.49,2.05,.68,1.12)
    return m


def spice_warehouse():
    m=Mesh(); m.box(-2.48,-1.42,0,2.48,1.42,.13)
    m.box(-2.28,-1.06,.13,2.28,1.08,1.83); flat(m,-2.28,-1.06,2.28,1.08,1.83)
    for x in (-1.60,-.55,.55,1.60):
        m.box(x-.37,-1.12,.13,x+.37,-1.04,1.06,"wood")
        m.arch(x,-1.13,1.22,.28,.40)
    for x in (-1.55,1.55): badgir(m,x,.35,1.83,.59,.78)
    for x in (-2.38,-2.10,2.05,2.33):
        m.cylinder(x,-1.34,.13,.52,.14,"wood",10)
    base.awning(m,-2.24,2.24,-1.08,1.25,.42,14)
    return m


def harbor_minaret():
    m=Mesh(); m.box(-1.72,-1.24,0,1.72,1.24,.14,"frieze")
    m.box(-1.53,-1.02,.14,.45,1.03,1.55); flat(m,-1.53,-1.02,.45,1.03,1.55)
    m.box(.42,-.88,.14,1.48,.88,1.18); flat(m,.42,-.88,1.48,.88,1.18)
    portal(m,-.45,-1.15,.14,.58,1.13)
    minaret(m,-.54,.18,1.55,3.65,.39)
    m.dome(1.0,.2,1.18,.38,.43,"copper")
    return m


def gatehouse():
    m=Mesh(); m.box(-1.84,-1.20,0,1.84,1.20,.14)
    m.box(-1.60,-.94,.14,1.60,.95,1.75); flat(m,-1.60,-.94,1.60,.95,1.75)
    portal(m,0,-1.09,.14,.90,1.44)
    for x in (-1.52,1.52):
        m.cylinder(x,-.49,.14,2.28,.55,"stone",12)
        m.cylinder(x,-.49,2.28,2.39,.64,"frieze",12)
        for a in range(8):
            xx=x+.57*math.cos(a*math.pi/4); yy=-.49+.57*math.sin(a*math.pi/4)
            m.box(xx-.10,yy-.10,2.39,xx+.10,yy+.10,2.63,"stone")
    return m


def townhouse():
    m=Mesh(); m.box(-1.54,-1.15,0,1.54,1.15,.12)
    m.box(-1.35,-.94,.12,1.35,.95,2.25); flat(m,-1.35,-.94,1.35,.95,2.25)
    portal(m,-.60,-1.08,.12,.53,1.08)
    arcade(m,(-.80,.18,.83),-.97,1.28,.33,.54)
    balcony(m,-1.18,1.22,-.98,1.12)
    badgir(m,.73,.36,2.25,.74,1.23)
    m.dome(-.75,.43,2.25,.39,.48,"tile")
    return m


def tea_artisan_shop():
    m=Mesh(); m.box(-1.80,-1.25,0,1.80,1.25,.12)
    m.box(-1.60,-1.01,.12,1.60,.98,1.72); flat(m,-1.60,-1.01,1.60,.98,1.72)
    portal(m,-.80,-1.15,.12,.53,1.05)
    m.box(.05,-1.07,.12,1.25,-1.00,1.13,"wood")
    balcony(m,-1.47,1.48,-1.02,1.09)
    base.awning(m,-1.56,1.55,-1.05,1.02,.55,12)
    m.cylinder(-.98,.40,1.72,1.92,.38,"stone",12); m.dome(-.98,.40,1.92,.41,.43,"copper")
    badgir(m,.95,.38,1.72,.52,.82)
    return m


def load_texture():
    image=Image.open(TEXTURE).convert("RGB")
    if image.size != (1254,1254): raise ValueError(f"Expected 1254x1254, got {image.size}")
    a=np.asarray(image); br=a[627:1254,627:1254]; h,w=br.shape[:2]
    return [a[4:623,4:623],a[4:623,631:1250],a[631:1250,4:623],
            br[6:int(h*.60),6:w-6],br[int(h*.67):h-6,6:w-6]]


def main():
    texture=load_texture()
    source=Image.open(HERE.parent/"web/assets/art/buildings/bld_style_2.png").convert("RGBA")
    if source.size != (4096,1856): raise ValueError(f"Unexpected source size {source.size}")
    staged=source.copy(); normals=source.copy()
    jobs=[("SULTAN PALACE / CITADEL",sultan_palace),("GRAND MOSQUE + MINARET",grand_mosque),
          ("DHOW SHIPYARD",dhow_shipyard),("VIZIER CARAVANSERAI",caravanserai),
          ("COFFEEHOUSE + WINDCATCHER",coffeehouse),("COVERED BAZAAR / SOUK",bazaar),
          ("MADRASA / SCHOLAR HALL",madrasa),("SPICE WAREHOUSE",spice_warehouse),
          ("MINARET / HARBOR TOWER",harbor_minaret),("GATEHOUSE / BASTION",gatehouse),
          ("TOWNHOUSE + BADGIR",townhouse),("TEA HOUSE / ARTISAN SHOP",tea_artisan_shop)]
    cell_w,cell_h=760,630
    sheet=Image.new("RGB",(cell_w*4,cell_h*3),"#EFE3CA"); draw=ImageDraw.Draw(sheet)
    try: font=ImageFont.truetype("C:/Windows/Fonts/georgia.ttf",24)
    except OSError: font=ImageFont.load_default()
    for i,((title,make),bbox) in enumerate(zip(jobs,SLOTS)):
        x0,y0,x1,y1=bbox; size=(x1-x0,y1-y0)
        mesh=make(); hi=(size[0]*base.SS,size[1]*base.SS)
        scale,center=base.fit(mesh,hi)
        im,nrm=base.render(mesh,texture,hi,scale,center)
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
    staged.save(HERE/"out_v5_bld2_atlas_staged.png")
    normals.save(HERE/"out_v5_bld2_atlas_nrm_staged.png")
    sheet.save(HERE/"out_v5_bld2_all12_preview.png")


if __name__ == "__main__": main()
