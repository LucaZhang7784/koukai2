"""Stage twelve tropical/coastal buildings with the proven v5 mesh renderer.

Run: python -B tools/render_v5_bld3_all12.py
Requires numpy, Pillow, opencv-python and render_v5_bld0_all12.py.
Only writes review assets in tools/; the live art atlas is read-only.
"""
from pathlib import Path
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import render_v5_bld0_all12 as base

HERE = Path(__file__).resolve().parent
TEXTURE = HERE / "tex_v5_bld3_trop_moontown_2x2.png"
SLOTS = [(41,52,838,666), (947,80,1677,568), (1822,38,2449,570),
         (2588,38,3236,570), (3335,51,4041,569), (56,745,728,1250),
         (865,713,1471,1248), (1616,774,2176,1249),
         (2287,712,2865,1154), (2973,719,3539,1153),
         (54,1313,634,1738), (725,1329,1227,1737)]


class Mesh(base.Mesh):
    def cone_roof(self, x, y, z, radius, rise, sides=12):
        """Polygonal palm-thatch cone with a strong overhanging eave."""
        ring = [(x+radius*math.cos(i*2*math.pi/sides),
                 y+radius*math.sin(i*2*math.pi/sides),z) for i in range(sides)]
        tip = (x,y,z+rise)
        for i in range(sides):
            self.face([ring[i],ring[(i+1)%sides],tip], "tile",
                      tint=(.98,1,.94) if i%2 else (1.04,1.01,.94))
            self.beam(ring[i],ring[(i+1)%sides],.035,"wood")


def plinth(m,x0,y0,x1,y1,z=.14):
    m.box(x0,y0,0,x1,y1,z,"stone")


def door(m,x,y,z=.14,w=.58,h=1.08):
    m.box(x-w/2,y-.065,z,x+w/2,y-.015,z+h,"wood")
    m.beam((x-w/2-.05,y-.095,z+h),(x+w/2+.05,y-.095,z+h),.065,"frieze")


def shutters(m,xs,y,z=.95):
    for x in xs:
        m.box(x-.20,y-.085,z,x+.20,y-.025,z+.48,"wood")
        m.beam((x,y-.12,z),(x,y-.12,z+.48),.025,"frieze")


def porch(m,x0,x1,yfront,yback,z,roofrise=.75,roofmat="tile",rails=False):
    m.box(x0,yfront,z-.11,x1,yback,z,"wood")
    for x in (x0+.10,(x0+x1)/2,x1-.10):
        for y in (yfront+.08,yback-.08):
            m.beam((x,y,z),(x,y,z+1.55),.105,"wood")
    m.hip(x0-.18,yfront-.20,x1+.18,yback+.12,z+1.55,roofrise,roofmat)
    if rails:
        for x in np.linspace(x0+.1,x1-.1,9):
            m.beam((x,yfront+.04,z),(x,yfront+.04,z+.53),.047,"wood")
        m.beam((x0,yfront+.04,z+.53),(x1,yfront+.04,z+.53),.07,"wood")


def stilts(m,x0,x1,y0,y1,z=.68):
    for x in np.linspace(x0+.16,x1-.16,4):
        for y in (y0+.13,y1-.13):
            m.beam((x,y,0),(x,y,z),.13,"wood")
    m.box(x0,y0,z,x1,y1,z+.14,"wood")
    for x in np.linspace(x0+.15,x1-.15,7):
        m.beam((x,y0,z+.16),(x,y1,z+.16),.04,"wood")


def ladder(m,x,y0,y1,z0,z1):
    for xoff in (-.18,.18):
        m.beam((x+xoff,y0,z0),(x+xoff,y1,z1),.055,"wood")
    for t in np.linspace(.12,.88,5):
        y=y0+(y1-y0)*t; z=z0+(z1-z0)*t
        m.beam((x-.19,y,z),(x+.19,y,z),.055,"wood")


def hacienda():
    m=Mesh(); plinth(m,-3.05,-1.85,3.05,1.85)
    m.box(-2.75,-1.24,.14,2.75,1.47,2.25,"stone")
    m.box(-2.90,-1.40,2.12,2.90,1.57,2.34,"frieze")
    m.hip(-2.95,-1.45,2.95,1.62,2.34,1.05,"copper")
    porch(m,-2.85,2.85,-1.97,-1.28,.14,.44,"copper")
    door(m,0,-1.34,w=.78,h=1.45)
    shutters(m,(-2.08,-1.18,1.18,2.08),-1.34,.74)
    for x in (-2.18,-1.12,1.12,2.18):
        m.box(x-.24,-1.36,1.52,x+.24,-1.31,2.03,"wood")
    for x in (-2.28,2.28):
        m.box(x-.46,.75,2.35,x+.46,1.57,2.95,"stone")
        m.hip(x-.53,.67,x+.53,1.64,2.95,.47,"tile")
    return m


def boatyard():
    m=Mesh(); plinth(m,-2.75,-1.52,2.75,1.52,.09)
    for x in np.linspace(-2.5,2.5,6):
        for y in (-1.28,.92): m.beam((x,y,.09),(x,y,2.05),.13,"wood")
        m.beam((x,-1.28,2.05),(x,.92,2.05),.10,"wood")
    m.hip(-2.72,-1.45,2.72,1.08,2.05,1.32,"tile")
    m.box(-2.43,.99,.09,2.43,1.43,1.50,"wood")
    # Dugout canoe hull and transverse bamboo ribs under the open shelter.
    m.beam((-1.86,-.48,.38),(1.75,-.48,.38),.18,"wood")
    for x in np.linspace(-1.68,1.55,8):
        pts=[(x,-1.07+1.2*k/8,.4+.60*(1-(k/4-1)**2)) for k in range(9)]
        for a,b in zip(pts,pts[1:]): m.beam(a,b,.06,"wood")
    for x in (-2.25,1.95): m.box(x,-1.63,.09,x+.42,-1.33,.42,"wood")
    return m


def fort():
    m=Mesh(); plinth(m,-2.05,-1.55,2.05,1.55,.18)
    m.box(-1.78,-1.27,.18,1.78,1.27,2.12,"stone")
    m.box(-1.90,-1.38,2.10,1.90,1.38,2.29,"frieze")
    for x in np.linspace(-1.68,1.68,7):
        for y in (-1.32,1.32): m.box(x-.12,y-.14,2.29,x+.12,y+.14,2.58,"stone")
    for y in np.linspace(-1.15,1.15,5):
        for x in (-1.83,1.83): m.box(x-.13,y-.12,2.29,x+.13,y+.12,2.56,"stone")
    m.cylinder(.95,.53,2.29,3.16,.52,"stone",12)
    m.cone_roof(.95,.53,3.16,.68,.78)
    door(m,0,-1.34,w=.68,h=1.31)
    for x in (-1.31,1.31): m.box(x-.09,-1.35,1.42,x+.09,-1.27,1.78,"wood")
    return m


def chapel():
    m=Mesh(); plinth(m,-1.54,-2.02,1.54,2.02,.16)
    m.box(-1.30,-1.76,.16,1.30,1.73,2.22,"stone")
    m.hip(-1.40,-1.84,1.40,1.82,2.22,1.04,"copper")
    m.box(-1.37,-2.18,2.05,1.37,-1.93,2.38,"frieze")
    # Mission espadaña: paired bell openings and curved stepped crown.
    for x in (-.55,.55):
        m.box(x-.36,-2.18,2.38,x+.36,-1.93,3.18,"stone")
        m.arch(x,-2.23,2.55,.42,.57,mat="wood")
    m.box(-1.18,-2.19,3.18,1.18,-1.91,3.30,"frieze")
    m.box(-.26,-2.17,3.30,.26,-1.91,3.71,"stone")
    m.pyramid(0,-2.04,3.71,.29,.30,"frieze")
    door(m,0,-1.90,w=.72,h=1.40)
    for y in (-.85,.25,1.18): m.side_arch(1.34,y,.83,.31,.58)
    return m


def tavern():
    m=Mesh(); stilts(m,-2.12,2.12,-1.52,1.42,.78)
    m.box(-1.86,-.74,.92,1.86,1.20,2.47,"wood")
    porch(m,-2.12,2.12,-1.52,-.72,.92,.80,"tile",True)
    m.hip(-2.10,-.88,2.10,1.38,2.48,1.20,"tile")
    door(m,-.75,-.82,.92,.55,1.05)
    shutters(m,(0,.95),-.82,1.32)
    ladder(m,0,-2.20,-1.40,.08,.92)
    return m


def market():
    m=Mesh(); plinth(m,-2.70,-1.57,2.70,1.57,.10)
    for x0,x1 in ((-2.58,-.13),(.13,2.58)):
        for x in (x0+.10,(x0+x1)/2,x1-.10):
            for y in (-1.35,1.25): m.beam((x,y,.10),(x,y,1.72),.11,"wood")
        m.hip(x0,-1.48,x1,1.38,1.72,1.11,"tile")
        m.box(x0+.12,-.91,.10,x1-.12,-.65,.68,"wood")
        m.box(x0+.12,.46,.10,x1-.12,.72,.68,"wood")
    for x in (-2.35,-1.55,.55,1.46): m.box(x,-1.63,.10,x+.36,-1.34,.43,"wood")
    return m


def trading_post():
    m=Mesh(); plinth(m,-2.17,-1.55,2.17,1.55,.14)
    m.box(-1.96,-1.03,.14,1.96,1.31,2.08,"stone")
    m.hip(-2.09,-1.15,2.09,1.43,2.08,1.01,"copper")
    porch(m,-2.14,2.14,-1.58,-1.02,.14,.52,"tile")
    door(m,-.85,-1.11,w=.56)
    m.box(.10,-1.12,.14,1.47,-1.05,1.17,"wood")
    shutters(m,(-1.42,1.52),-1.11,1.31)
    m.beam((-.04,-1.70,1.37),(1.61,-1.70,1.37),.10,"frieze")
    return m


def warehouse():
    m=Mesh(); plinth(m,-2.24,-1.32,2.24,1.32,.16)
    m.box(-2.01,-1.10,.16,2.01,1.12,2.10,"stone")
    m.hip(-2.16,-1.23,2.16,1.26,2.10,1.20,"tile")
    for x in (-1.56,0,1.56): m.beam((x,-1.18,.16),(x,-1.18,2.10),.10,"wood")
    m.box(-.56,-1.21,.16,.56,-1.13,1.45,"wood")
    for x in (-1.38,1.38): m.box(x-.23,-1.21,1.20,x+.23,-1.13,1.72,"wood")
    for x in (-1.93,1.60): m.box(x,-1.72,.16,x+.36,-1.38,.58,"wood")
    return m


def hut_cluster():
    m=Mesh(); plinth(m,-2.27,-1.43,2.27,1.43,.09)
    for x,y,r,h in ((-.88,-.36,.86,1.17),(.99,.16,.74,1.02),(-.10,1.00,.54,.78)):
        m.cylinder(x,y,.09,h,r,"stone",12)
        m.cone_roof(x,y,h,r*1.31,r*.95)
        m.box(x-.22,y-r-.05,.09,x+.22,y-r+.01,.82,"wood")
        m.beam((x-r*.72,y-r*.72,.23),(x-r*.72,y-r*.72,h),.07,"wood")
    return m


def guardhouse():
    m=Mesh(); plinth(m,-2.14,-1.38,2.14,1.38,.12)
    for x in np.linspace(-2.03,2.03,14):
        m.beam((x,1.16,.12),(x,1.16,1.60),.12,"wood")
    for y in np.linspace(-1.25,1.08,9):
        m.beam((-2.02,y,.12),(-2.02,y,1.55),.12,"wood")
        m.beam((2.02,y,.12),(2.02,y,1.55),.12,"wood")
    m.box(-1.24,-.76,.12,1.24,.74,1.78,"stone")
    m.hip(-1.39,-.91,1.39,.89,1.78,1.12,"tile")
    door(m,0,-.85,w=.54)
    for x in (-1.84,1.84): m.beam((x,-1.36,.12),(x,-1.36,1.87),.16,"wood")
    m.beam((-1.89,-1.36,1.76),(1.89,-1.36,1.76),.13,"wood")
    return m


def veranda_house():
    m=Mesh(); plinth(m,-1.93,-1.48,1.93,1.48,.12)
    m.box(-1.68,-.72,.12,1.68,1.26,1.91,"stone")
    m.hip(-1.80,-.84,1.80,1.38,1.91,1.02,"copper")
    porch(m,-1.85,1.85,-1.53,-.71,.12,.53,"tile",True)
    door(m,0,-.83,w=.55)
    shutters(m,(-1.12,1.12),-.83,.77)
    return m


def fisherman_shack():
    m=Mesh(); stilts(m,-1.72,1.72,-1.27,1.18,.87)
    m.box(-1.47,-.67,1.01,1.47,.97,2.27,"wood")
    m.hip(-1.63,-.85,1.63,1.13,2.27,1.15,"tile")
    porch(m,-1.72,1.72,-1.27,-.66,1.01,.40,"tile",True)
    door(m,-.59,-.77,1.01,.47,.97)
    m.box(.55,-.77,1.34,1.12,-.70,1.78,"wood")
    ladder(m,0,-1.96,-1.20,.10,1.01)
    m.beam((1.62,.90,1.00),(2.18,1.12,1.00),.11,"wood")
    return m


def load_texture():
    image=Image.open(TEXTURE).convert("RGB")
    if image.size != (1254,1254): raise ValueError(f"Expected 1254x1254, got {image.size}")
    a=np.asarray(image); br=a[627:1254,627:1254]; h,w=br.shape[:2]
    return [a[4:623,4:623],a[4:623,631:1250],a[631:1250,4:623],
            br[6:int(h*.60),6:w-6],br[int(h*.67):h-6,6:w-6]]


def main():
    texture=load_texture()
    source=Image.open(HERE.parent/"web/assets/art/buildings/bld_style_3.png").convert("RGBA")
    if source.size != (4096,1760): raise ValueError(f"Unexpected source size {source.size}")
    staged=source.copy(); normals=source.copy()
    jobs=[("GOVERNOR HACIENDA / PALACE",hacienda),
          ("BOATYARD / CANOE SHED",boatyard),
          ("ADOBE WATCHTOWER / FORT",fort),
          ("MISSION BELL-GABLE CHAPEL",chapel),
          ("STILT HARBOR TAVERN / LODGE",tavern),
          ("OPEN MARKET / THATCH BAZAAR",market),
          ("COLONIAL TRADING POST",trading_post),
          ("COASTAL SPICE WAREHOUSE",warehouse),
          ("ROUND ADOBE HUT CLUSTER",hut_cluster),
          ("PORT GUARDHOUSE / PALISADE",guardhouse),
          ("VERANDA COASTAL HOUSE",veranda_house),
          ("FISHERMAN STILT SHACK",fisherman_shack)]
    cell_w,cell_h=760,630
    sheet=Image.new("RGB",(cell_w*4,cell_h*3),"#EFE3CA")
    draw=ImageDraw.Draw(sheet)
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
    staged.save(HERE/"out_v5_bld3_atlas_staged.png")
    normals.save(HERE/"out_v5_bld3_atlas_nrm_staged.png")
    sheet.save(HERE/"out_v5_bld3_all12_preview.png")


if __name__ == "__main__": main()
