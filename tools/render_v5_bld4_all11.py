"""Render eleven Ming Chinese buildings into review-only staged atlases.

Run: python -B tools/render_v5_bld4_all11.py
Uses the camera, mesh rasterizer and supersampling of render_v5_bld0_all12.
"""
from pathlib import Path
import math
from PIL import Image, ImageDraw, ImageFont
from render_v5_bld0_all12 import Mesh, render, fit, SS

HERE = Path(__file__).resolve().parent
TEXTURE = HERE / "tex_v5_bld4_cn_moontown_2x2.png"
SLOTS = [
    (64, 83, 816, 664), (945, 37, 1677, 567),
    (1815, 43, 2457, 567), (2628, 41, 3195, 567),
    (3337, 78, 4039, 567), (84, 721, 700, 1246),
    (858, 719, 1478, 1247), (1606, 759, 2186, 1249),
    (2294, 712, 2856, 1151), (2979, 712, 3533, 1152),
    (66, 1297, 620, 1735),
]


def load_atlas():
    im = Image.open(TEXTURE).convert("RGB")
    if im.size != (1254, 1254):
        raise ValueError(f"Texture atlas must be 1254x1254, got {im.size}")
    import numpy as np
    a = np.asarray(im)
    br = a[627:1254, 627:1254]
    h, w = br.shape[:2]
    return [a[4:623, 4:623], a[4:623, 631:1250],
            a[631:1250, 4:623], br[6:int(h*.60), 6:w-6],
            br[int(h*.67):h-6, 6:w-6]]


def flying_eaves(m, x0, y0, x1, y1, z, rise, mat="tile", over=.23):
    """Swept gable roof with a raised ridge and visibly lifted flying corners."""
    xa, xb = x0-over, x1+over
    ya, yb = y0-over, y1+over
    yc = (ya+yb)/2
    ridge = z+rise
    # A center strip and rising corner strips bend each roof plane upward.
    xs = [xa, xa+(xb-xa)*.14, xb-(xb-xa)*.14, xb]
    for left, right in zip(xs, xs[1:]):
        for front in (True, False):
            edge_y = ya if front else yb
            shoulder_y = yc-(yc-ya)*.33 if front else yc+(yb-yc)*.33
            def height(x):
                t = min(abs(x-xa), abs(x-xb))/(xb-xa)
                return z + .19*max(0, 1-5*t)**2
            m.face([(left,edge_y,height(left)), (right,edge_y,height(right)),
                    (right,shoulder_y,z+rise*.55),
                    (left,shoulder_y,z+rise*.55)], mat)
            m.face([(left,shoulder_y,z+rise*.55),
                    (right,shoulder_y,z+rise*.55),
                    (right,yc,ridge), (left,yc,ridge)], mat)
    for x in xs:
        for edge_y in (ya,yb):
            t = min(abs(x-xa), abs(x-xb))/(xb-xa)
            lift = .19*max(0,1-5*t)**2
            m.beam((x,edge_y,z+lift),(x,yc,ridge),.035,"wood")
    for edge_y in (ya,yb):
        for a,b in zip(xs,xs[1:]):
            ta=min(abs(a-xa),abs(a-xb))/(xb-xa)
            tb=min(abs(b-xa),abs(b-xb))/(xb-xa)
            m.beam((a,edge_y,z+.19*max(0,1-5*ta)**2),
                   (b,edge_y,z+.19*max(0,1-5*tb)**2),.065,"wood")
    m.beam((xa,yc,ridge),(xb,yc,ridge),.05,"copper" if mat=="copper" else "wood")


def lattice(m, x0, x1, y, z0, z1, count=3):
    m.face([(x0,y,z0),(x1,y,z0),(x1,y,z1),(x0,y,z1)],
           "wood", tint=(.55,.47,.39))
    for x in (x0,x1): m.beam((x,y-.015,z0),(x,y-.015,z1),.055)
    for z in (z0,z1): m.beam((x0,y-.015,z),(x1,y-.015,z),.055)
    for i in range(1,count):
        x=x0+(x1-x0)*i/count
        m.beam((x,y-.02,z0),(x,y-.02,z1),.023)
    m.beam((x0,y-.02,(z0+z1)/2),(x1,y-.02,(z0+z1)/2),.023)


def matou(m, x, y0, y1, z, height=.90):
    """White stepped horse-head fire wall on a building's end."""
    ym=(y0+y1)/2
    span=(y1-y0)/2
    outline=[(y0,z),(y0,z+.23),(y0+.22*span,z+.23),
             (y0+.22*span,z+.53),(y0+.55*span,z+.53),
             (y0+.55*span,z+height),(ym,z+height),
             (y1-.55*span,z+height),(y1-.55*span,z+.53),
             (y1-.22*span,z+.53),(y1-.22*span,z+.23),
             (y1,z+.23),(y1,z)]
    m.face([(x,y,zz) for y,zz in outline],"stone")
    for (a,za),(b,zb) in zip(outline,outline[1:]):
        m.beam((x+.025,a,za),(x+.025,b,zb),.045,"tile")


def terrace(m, x0,y0,x1,y1, height=.28):
    m.box(x0,y0,0,x1,y1,height,"frieze")
    for j in range(3):
        m.box(-.68,y0-.48+j*.15,.015+j*.07,
              .68,y0-.32+j*.15,.08+j*.07,"frieze")
    for y in (y0+.08,y1-.08):
        for x in (x0+.22,x1-.22):
            m.beam((x,y,height),(x,y,height+.35),.075,"frieze")
        m.beam((x0+.22,y,height+.34),(x1-.22,y,height+.34),.095,"frieze")
    for x in (x0+.16,x1-.16):
        for y in (y0+.55,y1-.55):
            m.beam((x,y,height),(x,y,height+.35),.07,"frieze")
        m.beam((x,y0+.55,height+.34),(x,y1-.55,height+.34),.09,"frieze")


def colonnade(m,xs,y,z0,z1):
    for x in xs:
        m.cylinder(x,y,z0,z1,.095,"wood",8)
        m.box(x-.15,y-.15,z1-.07,x+.15,y+.15,z1+.09,"wood")
    m.beam((xs[0]-.16,y,z1+.07),(xs[-1]+.16,y,z1+.07),.14)


def palace():
    m=Mesh(); terrace(m,-2.8,-1.85,2.8,1.8,.32)
    m.box(-2.4,-.88,.32,2.4,1.42,1.52,"stone")
    colonnade(m,[-2.1,-1.05,0,1.05,2.1],-1.12,.32,1.60)
    for a,b in [(-1.87,-1.18),(-.84,-.24),(.24,.84),(1.18,1.87)]:
        lattice(m,a,b,-.895,.53,1.32)
    flying_eaves(m,-2.55,-1.28,2.55,1.52,1.66,.74,"copper")
    m.box(-1.95,-.55,2.16,1.95,1.1,2.69,"stone")
    colonnade(m,[-1.70,-.85,0,.85,1.70],-.73,2.16,2.72)
    flying_eaves(m,-2.06,-.82,2.06,1.2,2.79,.65,"copper")
    return m


def pagoda():
    m=Mesh(); terrace(m,-2.15,-1.67,2.15,1.67,.20)
    for level,(half,z,top) in enumerate([(1.68,.20,1.55),(1.30,1.64,2.72),(.94,2.83,3.72)]):
        m.box(-half,-half*.79,z,half,half*.79,top,"stone")
        colonnade(m,[-half*.80,0,half*.80],-half*.85,z,top)
        lattice(m,-half*.57,half*.57,-half*.795,z+.27,top-.16)
        flying_eaves(m,-half-.14,-half*.86,half+.14,half*.86,top+.08,.55,"copper")
    m.beam((0,0,4.27),(0,0,4.67),.08,"copper")
    return m


def shipyard():
    m=Mesh(); m.box(-2.65,-1.5,0,2.65,1.45,.12,"stone")
    for x in (-2.35,-1.15,.05,1.25,2.35):
        for y in (-1.2,1.08): m.beam((x,y,.12),(x,y,1.75),.13)
        m.beam((x,-1.2,1.75),(x,0,2.35),.10)
        m.beam((x,0,2.35),(x,1.08,1.75),.10)
    flying_eaves(m,-2.48,-1.22,2.48,1.10,1.73,.60,"tile",.05)
    # Exposed keel and nine arced transverse junk hull ribs sit forward.
    m.beam((-2.17,-.43,.32),(2.18,-.43,.32),.16)
    for i in range(9):
        x=-1.95+i*.48
        points=[]
        for k in range(11):
            t=k/10
            points.append((x,-.43+(t-.5)*1.85,.37+1.07*(1-(2*t-1)**2)))
        for a,b in zip(points,points[1:]): m.beam(a,b,.075)
    for x in (-2.4,2.35):
        m.beam((x,-1.45,.12),(x,-1.45,2.13),.10)
    return m


def tea_pavilion():
    m=Mesh(); terrace(m,-2.10,-1.52,2.10,1.52,.15)
    colonnade(m,[-1.62,-.55,.55,1.62],-1.00,.15,1.50)
    for x in (-1.62,1.62): m.cylinder(x,.90,.15,1.50,.09,"wood",8)
    m.box(-1.55,-.79,1.14,1.55,.90,1.55,"wood")
    flying_eaves(m,-1.95,-1.2,1.95,1.18,1.56,.62,"copper")
    m.box(-1.11,-.51,2.06,1.11,.65,2.37,"wood")
    flying_eaves(m,-1.24,-.67,1.24,.79,2.41,.44,"copper")
    return m


def tavern():
    m=Mesh(); m.box(-2.25,-1.38,0,2.25,1.38,.12,"stone")
    m.box(-1.91,-1.04,.12,1.91,1.05,2.12,"stone")
    for x in (-1.48,-.53,.53,1.48):
        lattice(m,x-.31,x+.31,-1.055,1.28,1.82)
    lattice(m,-.44,.44,-1.07,.12,.94)
    colonnade(m,[-1.67,-.57,.57,1.67],-1.34,.12,1.24)
    m.box(-1.85,-1.49,1.20,1.85,-1.02,1.31,"wood")
    flying_eaves(m,-1.98,-1.13,1.98,1.13,2.15,.59)
    matou(m,-2.12,-1.13,1.13,2.10,.97)
    matou(m,2.12,-1.13,1.13,2.10,.97)
    return m


def market():
    m=Mesh(); m.box(-2.45,-1.48,0,2.45,1.48,.11,"stone")
    m.box(-2.08,-.92,.11,2.08,1.04,1.53,"stone")
    for x in (-1.55,-.52,.52,1.55):
        lattice(m,x-.30,x+.30,-.94,.40,1.25)
    colonnade(m,[-2.12,-1.06,0,1.06,2.12],-1.34,.11,1.40)
    flying_eaves(m,-2.25,-1.18,2.25,1.18,1.62,.58)
    for x in (-1.45,-.50,.5,1.45):
        m.box(x-.28,-1.53,.11,x+.28,-1.27,.36,"wood")
    return m


def compound():
    m=Mesh(); m.box(-2.43,-1.75,0,2.43,1.75,.13,"stone")
    # Four wings enclose a visibly open court.
    for x0,y0,x1,y1 in [(-2.14,.53,2.14,1.48),(-2.14,-1.48,-1.11,.53),
                         (1.11,-1.48,2.14,.53),(-.9,-1.48,.9,-.88)]:
        m.box(x0,y0,.13,x1,y1,1.43,"stone")
        flying_eaves(m,x0,y0,x1,y1,1.46,.42)
    for x in (-1.75,-.60,.60,1.75):
        lattice(m,x-.28,x+.28,.51,.35,1.15)
    m.box(-.55,-.35,.13,.55,.35,.21,"frieze")
    return m


def warehouse():
    m=Mesh(); m.box(-2.38,-1.42,0,2.38,1.42,.13,"stone")
    m.box(-2.02,-1.02,.13,2.02,1.04,2.02,"stone")
    for x in (-1.34,0,1.34):
        lattice(m,x-.38,x+.38,-1.045,.42,1.47)
    flying_eaves(m,-2.04,-1.10,2.04,1.12,2.03,.54)
    for x in (-2.17,2.17): matou(m,x,-1.15,1.14,2.00,.92)
    for x in (-1.72,1.72):
        m.beam((x,-1.09,.13),(x,-1.09,2.02),.11)
    return m


def gate_tower():
    m=Mesh(); terrace(m,-2.13,-1.57,2.13,1.57,.20)
    m.box(-1.84,-1.15,.20,1.84,1.17,1.56,"stone")
    # Rectangular through gate, with red timber doors and lintel.
    m.box(-.60,-1.18,.20,.60,-1.11,1.35,"wood")
    for x in (-1.53,-.91,.91,1.53):
        lattice(m,x-.16,x+.16,-1.19,.75,1.24)
    flying_eaves(m,-2.04,-1.35,2.04,1.34,1.65,.55,"copper")
    m.box(-1.41,-.79,2.07,1.41,.82,2.70,"stone")
    colonnade(m,[-1.22,-.42,.42,1.22],-.95,2.07,2.72)
    flying_eaves(m,-1.63,-1.01,1.63,1.02,2.78,.52,"copper")
    return m


def guard():
    m=Mesh(); m.box(-1.90,-1.43,0,1.90,1.43,.15,"stone")
    m.box(-1.62,-1.05,.15,1.62,1.05,1.66,"stone")
    colonnade(m,[-1.38,-.46,.46,1.38],-1.19,.15,1.53)
    for x in (-1.10,0,1.10): lattice(m,x-.30,x+.30,-1.065,.55,1.35)
    flying_eaves(m,-1.78,-1.16,1.78,1.17,1.72,.54)
    m.box(1.32,.50,.15,1.92,1.15,2.08,"stone")
    flying_eaves(m,1.24,.43,2.0,1.22,2.11,.34)
    return m


def canal_house():
    m=Mesh(); m.box(-1.77,-1.35,0,1.77,1.35,.13,"stone")
    m.box(-1.51,-1.03,.13,1.51,1.04,2.22,"stone")
    for z in (.48,1.42):
        for x in (-.92,.04,.92): lattice(m,x-.25,x+.25,-1.05,z,z+.49)
    m.box(-1.51,-1.34,1.16,1.51,-1.04,1.26,"wood")
    for x in (-1.35,-.72,0,.72,1.35):
        m.beam((x,-1.37,1.24),(x,-1.37,1.66),.045)
    m.beam((-1.47,-1.37,1.65),(1.47,-1.37,1.65),.07)
    flying_eaves(m,-1.57,-1.10,1.57,1.12,2.25,.60)
    for x in (-1.69,1.69): matou(m,x,-1.13,1.15,2.20,.90)
    return m


JOBS = [("IMPERIAL YAMEN / PALACE",palace),
        ("THREE-TIER PAGODA",pagoda),
        ("JUNK SHIPYARD",shipyard),
        ("TEA PAVILION / GUILD",tea_pavilion),
        ("CANAL TAVERN",tavern),
        ("SILK & TEA MARKET",market),
        ("COURTYARD COMPOUND",compound),
        ("PORCELAIN WAREHOUSE",warehouse),
        ("BELL / DRUM GATE",gate_tower),
        ("HARBOR GUARD",guard),
        ("JIANGNAN CANAL HOUSE",canal_house)]


def main():
    if len(JOBS)!=len(SLOTS)!=11: raise AssertionError("Expected eleven slots")
    atlas=load_atlas()
    source=Image.open(HERE.parent/"web/assets/art/buildings/bld_style_4.png").convert("RGBA")
    if source.size!=(4096,1760): raise ValueError(f"Unexpected source size: {source.size}")
    staged=source.copy(); normals=source.copy()
    cw,ch=760,630
    sheet=Image.new("RGB",(cw*4,ch*3),"#EFE3CA")
    draw=ImageDraw.Draw(sheet)
    try: font=ImageFont.truetype("C:/Windows/Fonts/georgia.ttf",24)
    except OSError: font=ImageFont.load_default()
    for i,((title,make),bbox) in enumerate(zip(JOBS,SLOTS)):
        x0,y0,x1,y1=bbox; out_size=(x1-x0,y1-y0)
        mesh=make(); high=(out_size[0]*SS,out_size[1]*SS)
        scale,center=fit(mesh,high)
        im,nrm=render(mesh,atlas,high,scale,center)
        im=im.resize(out_size,Image.Resampling.LANCZOS)
        nrm=nrm.resize(out_size,Image.Resampling.LANCZOS)
        staged.paste((0,0,0,0),bbox); normals.paste((0,0,0,0),bbox)
        staged.paste(im,(x0,y0)); normals.paste(nrm,(x0,y0))
        cx=i%4*cw; cy=i//4*ch
        draw.text((cx+25,cy+16),f"{i:02d}  {title}",fill="#3B2E25",font=font)
        thumb=im.copy(); thumb.thumbnail((cw-44,ch-72),Image.Resampling.LANCZOS)
        sheet.paste(thumb,(cx+(cw-thumb.width)//2,cy+57+(ch-72-thumb.height)//2),thumb)
        print(f"{i:02d} {title}: {len(mesh.faces)} triangles, {out_size}",flush=True)
    staged.save(HERE/"out_v5_bld4_atlas_staged.png")
    normals.save(HERE/"out_v5_bld4_atlas_nrm_staged.png")
    sheet.save(HERE/"out_v5_bld4_all11_preview.png")


if __name__=="__main__": main()
