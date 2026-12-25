"""Render nine Japanese buildings into review-only bld_style_5 atlases.

Run: python -B tools/render_v5_bld5_all9.py
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from render_v5_bld0_all12 import Mesh, fit, render, SS

HERE = Path(__file__).resolve().parent
SLOTS = [
    (88, 41, 792, 566), (948, 23, 1580, 569),
    (1734, 40, 2345, 567), (2477, 50, 3155, 569),
    (3293, 41, 3893, 567), (66, 658, 718, 1152),
    (839, 686, 1400, 1155), (1525, 614, 2075, 1056),
    (2193, 616, 2764, 1057),
]


def base(m, x0, y0, x1, y1, height=.35):
    """Broad, sloping ishigaki with a smaller level upper platform."""
    m.face([(x0,y0,0),(x1,y0,0),(x1-.22,y0+.20,height),(x0+.22,y0+.20,height)], 'frieze')
    m.face([(x1,y0,0),(x1,y1,0),(x1-.22,y1-.20,height),(x1-.22,y0+.20,height)], 'frieze')
    m.face([(x1,y1,0),(x0,y1,0),(x0+.22,y1-.20,height),(x1-.22,y1-.20,height)], 'frieze')
    m.face([(x0,y1,0),(x0,y0,0),(x0+.22,y0+.20,height),(x0+.22,y1-.20,height)], 'frieze')
    m.face([(x0+.22,y0+.20,height),(x1-.22,y0+.20,height),
            (x1-.22,y1-.20,height),(x0+.22,y1-.20,height)], 'frieze')


def roof(m, x0, y0, x1, y1, z, rise=.55, mat='tile'):
    m.hip(x0,y0,x1,y1,z,rise,mat,inset=.42)
    # Raised kawara ridge and clipped eave corners distinguish the roof profile.
    m.beam((x0+.40,(y0+y1)/2,z+rise+.02),
           (x1-.40,(y0+y1)/2,z+rise+.02),.075,mat)


def lattice(m, x0, x1, y, z0, z1, bars=5, paper=True):
    if paper:
        m.face([(x0,y,z0),(x1,y,z0),(x1,y,z1),(x0,y,z1)],'stone',
               tint=(.91,.88,.81))
    for i in range(bars+1):
        x=x0+(x1-x0)*i/bars
        m.beam((x,y-.012,z0),(x,y-.012,z1),.035,'wood')
    for z in (z0,(z0+z1)/2,z1):
        m.beam((x0,y-.015,z),(x1,y-.015,z),.035,'wood')


def door(m, x0, x1, y, z0, z1):
    m.face([(x0,y,z0),(x1,y,z0),(x1,y,z1),(x0,y,z1)],'wood')
    for x in (x0,x1,(x0+x1)/2):
        m.beam((x,y-.025,z0),(x,y-.025,z1),.04,'wood')
    m.beam((x0,y-.025,z1),(x1,y-.025,z1),.05,'wood')


def castle():
    m=Mesh(); base(m,-2.55,-1.75,2.55,1.65,.65)
    for x0,y0,x1,y1,z0,z1 in [(-2,-1.36,2,1.25,.65,2.02),
                               (-1.58,-1.09,1.58,1.02,2.05,3.18),
                               (-1.13,-.80,1.13,.78,3.22,4.20)]:
        m.box(x0,y0,z0,x1,y1,z1,'stone')
        roof(m,x0-.20,y0-.18,x1+.20,y1+.18,z1,.55)
        for x in np.linspace(x0+.25,x1-.25,4):
            lattice(m,x-.14,x+.14,y0-.015,z0+.36,min(z0+.70,z1-.15),2,False)
    roof(m,-.83,-.58,.83,.58,4.24,.65)
    door(m,-.38,.38,-1.38,.65,1.50)
    return m


def shrine():
    m=Mesh(); base(m,-2.35,-1.80,2.35,1.65,.20)
    m.box(-1.98,-1.25,.54,1.98,1.18,1.94,'stone')
    m.box(-2.28,-1.57,.40,2.28,-1.20,.54,'wood')
    for x in (-2,-1,0,1,2):
        m.beam((x,-1.50,.20),(x,-1.50,1.92),.11,'wood')
    m.beam((-2.25,-1.52,1.94),(2.25,-1.52,1.94),.13,'wood')
    roof(m,-2.35,-1.45,2.35,1.45,2.00,.82,'copper')
    for x in (-1.35,0,1.35): lattice(m,x-.35,x+.35,-1.26,.70,1.71,5)
    for i in range(4):
        m.box(-.62,-2.09+i*.15,.03+i*.10,.62,-1.94+i*.15,.12+i*.10,'frieze')
    return m


def boatyard():
    m=Mesh(); base(m,-2.70,-1.62,2.70,1.42,.17)
    for x in (-2.35,-1.15,0,1.15,2.35):
        for y in (-1.25,1.10):
            m.beam((x,y,.17),(x,y,2.15),.13,'wood')
        m.beam((x,-1.25,2.15),(x,1.10,2.15),.10,'wood')
    roof(m,-2.48,-1.37,2.48,1.20,2.18,.48)
    m.beam((-1.85,-.25,.42),(1.85,-.25,.42),.12,'wood')
    for x in np.linspace(-1.7,1.7,9):
        pts=[(x,-.25+(t-.5)*1.85,.45+.80*(1-(2*t-1)**2)) for t in np.linspace(0,1,13)]
        for a,b in zip(pts,pts[1:]): m.beam(a,b,.065,'wood')
    for y in (-1.10,.60):
        m.beam((-1.8,y,.76),(1.8,y,.76),.06,'wood')
    return m


def machiya():
    m=Mesh(); base(m,-2.15,-1.45,2.15,1.43,.14)
    m.box(-1.92,-1.12,.14,1.92,1.12,2.58,'stone')
    for x in (-1.52,-.70,.70,1.52):
        lattice(m,x-.32,x+.32,-1.13,1.55,2.25,5)
    door(m,-.38,.38,-1.14,.14,1.36)
    for x in (-1.45,1.45): lattice(m,x-.34,x+.34,-1.13,.38,1.32,5)
    m.face([(-2.10,-1.19,1.48),(2.10,-1.19,1.48),
            (2.10,-1.91,1.19),(-2.10,-1.91,1.19)],'tile')
    m.beam((-2.11,-1.92,1.19),(2.11,-1.92,1.19),.07,'wood')
    roof(m,-2.06,-1.24,2.06,1.24,2.60,.60)
    return m


def kura():
    m=Mesh(); base(m,-1.85,-1.35,1.85,1.35,.32)
    m.box(-1.57,-1.06,.32,1.57,1.06,2.48,'stone')
    m.box(-1.64,-1.12,2.36,1.64,1.12,2.48,'stone')
    roof(m,-1.72,-1.19,1.72,1.19,2.50,.57)
    door(m,-.52,.52,-1.075,.32,1.67)
    lattice(m,-.25,.25,-1.08,1.89,2.20,3,False)
    for x in (-1.39,1.39): m.beam((x,-1.10,.35),(x,-1.10,2.34),.10,'stone')
    return m


def market():
    m=Mesh(); base(m,-2.60,-1.35,2.60,1.30,.13)
    m.box(-2.38,-.84,.13,2.38,.98,1.55,'wood')
    roof(m,-2.49,-.97,2.49,1.09,1.58,.42)
    for i in range(5):
        x=-2.25+i*1.10
        m.beam((x,-1.23,.13),(x,-1.23,1.48),.075,'wood')
        if i<4:
            for j in range(3):
                a=x+j*.35+.05
                m.face([(a,-1.27,1.37),(a+.34,-1.27,1.37),
                        (a+.31,-1.28,.91),(a+.03,-1.28,.91)],
                       'stone',tint=(.91,.83,.74))
    m.face([(-2.38,-.99,1.42),(2.38,-.99,1.42),
            (2.38,-1.58,1.16),(-2.38,-1.58,1.16)],'tile')
    return m


def yagura():
    m=Mesh(); base(m,-1.75,-1.75,1.75,1.75,1.20)
    m.box(-1.22,-1.20,1.20,1.22,1.20,2.85,'stone')
    roof(m,-1.40,-1.40,1.40,1.40,2.88,.70)
    for x in (-.75,0,.75): lattice(m,x-.15,x+.15,-1.21,1.70,2.10,2,False)
    door(m,-.36,.36,-1.22,1.20,1.68)
    return m


def gate():
    m=Mesh(); base(m,-2.45,-1.18,2.45,1.18,.16)
    for x0,x1 in ((-2.27,-.77),(.77,2.27)):
        m.box(x0,-.45,.16,x1,.81,1.42,'stone')
        roof(m,x0-.08,-.58,x1+.08,.93,1.44,.30)
    for x in (-.72,.72): m.beam((x,-.69,.16),(x,-.69,1.99),.17,'wood')
    m.beam((-.93,-.69,1.91),(.93,-.69,1.91),.18,'wood')
    roof(m,-1.07,-.93,1.07,.27,2.04,.50)
    door(m,-.70,.70,-.49,.16,1.70)
    return m


def cottage():
    m=Mesh(); base(m,-1.75,-1.25,1.75,1.25,.13)
    m.box(-1.52,-.98,.13,1.52,.98,1.57,'wood')
    roof(m,-1.65,-1.10,1.65,1.10,1.61,.55)
    door(m,-.37,.32,-1.0,.13,1.32)
    for x in (-1.07,.99): lattice(m,x-.24,x+.24,-1.01,.57,1.23,4)
    m.box(-1.31,-1.42,.13,1.31,-1.0,.23,'wood')
    return m


def load_atlas():
    path=HERE/'tex_v5_bld5_jp_moontown_2x2.png'
    image=Image.open(path).convert('RGB')
    if image.size!=(1254,1254): raise ValueError(f'Unexpected texture size: {image.size}')
    a=np.asarray(image)
    return [a[4:623,4:623],a[4:623,631:1250],
            a[631:1250,4:623],a[631:1000,631:1250],
            a[1045:1250,631:1250]]


def main():
    atlas=load_atlas()
    source=Image.open(HERE.parent/'web/assets/art/buildings/bld_style_5.png').convert('RGBA')
    if source.size!=(4096,1176): raise ValueError(f'Unexpected source size: {source.size}')
    staged=source.copy()
    normals=Image.new('RGBA',source.size,(0,0,0,0))
    jobs=[('CASTLE KEEP / TENSHUKAKU',castle),('SHRINE / TEMPLE HALL',shrine),
          ('WASEN BOATYARD SHED',boatyard),('MACHIYA INN / TEAHOUSE',machiya),
          ('KURA STOREHOUSE',kura),('HARBOR MARKET / NOREN',market),
          ('CORNER YAGURA WATCHTOWER',yagura),('SAMURAI GATE / COMPOUND',gate),
          ('FISHERMAN CEDAR COTTAGE',cottage)]
    cell_w,cell_h=760,630
    sheet=Image.new('RGB',(cell_w*3,cell_h*3),'#EFE3CA')
    draw=ImageDraw.Draw(sheet)
    try: font=ImageFont.truetype('C:/Windows/Fonts/georgia.ttf',24)
    except OSError: font=ImageFont.load_default()
    for i,((title,make),bbox) in enumerate(zip(jobs,SLOTS)):
        x0,y0,x1,y1=bbox; size=(x1-x0,y1-y0)
        mesh=make(); high=(size[0]*SS,size[1]*SS)
        scale,center=fit(mesh,high)
        im,nrm=render(mesh,atlas,high,scale,center)
        im=im.resize(size,Image.Resampling.LANCZOS)
        nrm=nrm.resize(size,Image.Resampling.LANCZOS)
        staged.paste((0,0,0,0),bbox)
        staged.paste(im,(x0,y0))
        normals.paste(nrm,(x0,y0))
        cx=i%3*cell_w; cy=i//3*cell_h
        draw.text((cx+24,cy+16),f'{i:02d}  {title}',fill='#3B2E25',font=font)
        thumb=im.copy(); thumb.thumbnail((cell_w-44,cell_h-72),Image.Resampling.LANCZOS)
        sheet.paste(thumb,(cx+(cell_w-thumb.width)//2,cy+57+(cell_h-72-thumb.height)//2),thumb)
        print(f'{i:02d} {title}: {len(mesh.faces)} triangles, {size}',flush=True)
    staged.save(HERE/'out_v5_bld5_atlas_staged.png')
    normals.save(HERE/'out_v5_bld5_atlas_nrm_staged.png')
    sheet.save(HERE/'out_v5_bld5_all9_preview.png')


if __name__=='__main__':
    main()
