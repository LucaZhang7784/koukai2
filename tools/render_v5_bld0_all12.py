"""Render all twelve bld_style_0 buildings into review-only staged atlases.

Run: python tools/render_v5_bld0_all12.py
Requires numpy, Pillow and opencv-python. Reads the approved Moontown texture.
"""
from pathlib import Path
import math
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ATLAS = HERE / "tex_v5_bld0_moontown_2x2.png"
SS = 2
SLOTS = [(213,56,1147,758),(1458,119,2126,662),(2357,83,2970,564),(3202,42,3774,565),(62,818,724,1341),(832,843,1505,1341),(1617,819,2271,1341),(2386,825,3052,1341),(3176,878,3716,1344),(86,1392,601,1829),(796,1393,1253,1828),(1447,1407,1962,1830)]
P2, P1 = 0.89442719, 0.44721360
VIEW = np.array([.5, .5, 1.], np.float64)
VIEW /= np.linalg.norm(VIEW)
SUN = np.array([-.55, -.35, .76], np.float64)
SUN /= np.linalg.norm(SUN)
INK = np.array([59, 46, 37], np.uint8)
PAPER = np.array([239, 227, 202], np.float64)
MATS = {"tile": 0, "stone": 1, "wood": 2, "copper": 3, "frieze": 4}


def unit(a):
    a = np.asarray(a, np.float64)
    return a / max(float(np.linalg.norm(a)), 1e-9)


class Mesh:
    def __init__(self):
        self.faces = []

    def face(self, points, mat="stone", uv=None, tint=(1, 1, 1), ink=True):
        p = np.asarray(points, np.float64)
        explicit_uv = uv is not None
        if explicit_uv:
            uv = np.asarray(uv, np.float64)
        for i in range(1, len(p) - 1):
            v = p[[0, i, i + 1]]
            n = unit(np.cross(v[1] - v[0], v[2] - v[0]))
            if explicit_uv:
                t = uv[[0, i, i + 1]]
            else:
                tile_s = {"stone": .90, "wood": 1.05, "tile": 1.00,
                          "copper": .55, "frieze": .55}[mat]
                axis = int(np.argmax(np.abs(n)))
                t = v[:, ((1, 2), (0, 2), (0, 1))[axis]] * tile_s
            self.faces.append((v, t, n, mat, np.array(tint), ink))

    def box(self, x0, y0, z0, x1, y1, z1, mat="stone", tint=(1, 1, 1)):
        a, b, c, d = (x0,y0,z0), (x1,y0,z0), (x1,y1,z0), (x0,y1,z0)
        e, f, g, h = (x0,y0,z1), (x1,y0,z1), (x1,y1,z1), (x0,y1,z1)
        for q in ((e,f,g,h),(a,e,h,d),(b,c,g,f),(a,b,f,e),(d,h,g,c)):
            self.face(q, mat, tint=tint)

    def beam(self, a, b, width=.09, mat="wood", tint=(1, 1, 1)):
        a, b = np.array(a, float), np.array(b, float)
        axis = unit(b - a)
        side = unit(np.cross(axis, [0, 0, 1]))
        if np.linalg.norm(side) < .01:
            side = np.array([1., 0, 0])
        up = unit(np.cross(axis, side))
        s, t = side * width/2, up * width/2
        q = [a-s-t, a+s-t, a+s+t, a-s+t]
        r = [b-s-t, b+s-t, b+s+t, b-s+t]
        for i in range(4):
            self.face([q[i], q[(i+1)%4], r[(i+1)%4], r[i]], mat, tint=tint)
        self.face(q[::-1], mat, tint=tint)
        self.face(r, mat, tint=tint)

    def cylinder(self, x, y, z0, z1, radius, mat="stone", sides=12, tint=(1,1,1)):
        rings = []
        for z in (z0, z1):
            rings.append([(x+radius*math.cos(i*2*math.pi/sides),
                           y+radius*math.sin(i*2*math.pi/sides), z)
                          for i in range(sides)])
        for i in range(sides):
            self.face([rings[0][i], rings[0][(i+1)%sides],
                       rings[1][(i+1)%sides], rings[1][i]], mat, tint=tint)
        self.face(rings[1], mat, tint=tint)

    def hip(self, x0, y0, x1, y1, eave, rise, mat="tile", inset=.18):
        # Four roof planes; a lengthwise ridge gives the Iberian hipped form.
        cx, cy = (x0+x1)/2, (y0+y1)/2
        if x1-x0 >= y1-y0:
            a=(x0+inset,cy,eave+rise); b=(x1-inset,cy,eave+rise)
        else:
            a=(cx,y0+inset,eave+rise); b=(cx,y1-inset,eave+rise)
        c=[(x0-.1,y0-.1,eave),(x1+.1,y0-.1,eave),
           (x1+.1,y1+.1,eave),(x0-.1,y1+.1,eave)]
        if x1-x0 >= y1-y0:
            planes=([c[0],c[1],b,a],[c[1],c[2],b],
                    [c[2],c[3],a,b],[c[3],c[0],a])
        else:
            planes=([c[0],c[1],a],[c[1],c[2],b,a],
                    [c[2],c[3],b],[c[3],c[0],a,b])
        for plane in planes: self.face(plane,mat)
        for i in range(4): self.beam(c[i],c[(i+1)%4],.045,"wood")

    def pyramid(self, x, y, z, rad, rise, mat="copper", sides=4):
        base=[(x+rad*math.cos(2*math.pi*i/sides+math.pi/4),
               y+rad*math.sin(2*math.pi*i/sides+math.pi/4),z) for i in range(sides)]
        tip=(x,y,z+rise)
        for i in range(sides): self.face([base[i],base[(i+1)%sides],tip],mat)

    def arch(self, x, y, z, width, height, depth=.05, mat="wood"):
        # Inset arch panel with a curved crown, plus radial voussoir edges.
        pts=[(x-width/2,y,z),(x+width/2,y,z),
             (x+width/2,y,z+height-width/2)]
        for k in range(1,10):
            a=math.pi*k/10
            pts.append((x+width/2*math.cos(a),y,z+height-width/2+width/2*math.sin(a)))
        pts.append((x-width/2,y,z+height-width/2))
        self.face(pts,mat,tint=(.65,.62,.60))
        for j in range(11):
            a=math.pi*j/10
            px=x+width/2*math.cos(a); pz=z+height-width/2+width/2*math.sin(a)
            self.beam((px,y-depth,pz),(x+(width/2+.075)*math.cos(a),y-depth,
                       z+height-width/2+(width/2+.075)*math.sin(a)),.022,"stone")
        self.beam((x-width/2,y-depth,z),(x-width/2,y-depth,z+height-width/2),.045,"stone")
        self.beam((x+width/2,y-depth,z),(x+width/2,y-depth,z+height-width/2),.045,"stone")

    def side_arch(self, x, y, z, width, height, mat="wood"):
        # Recessed opening on a constant-X outer wall, visible from +X.
        pts=[(x,y-width/2,z),(x,y+width/2,z),
             (x,y+width/2,z+height-width/2)]
        for k in range(1,10):
            a=math.pi*k/10
            pts.append((x,y+width/2*math.cos(a),
                        z+height-width/2+width/2*math.sin(a)))
        pts.append((x,y-width/2,z+height-width/2))
        self.face(pts,mat,tint=(.65,.62,.60))
        for yy in (y-width/2,y+width/2):
            self.beam((x+.018,yy,z),(x+.018,yy,z+height-width/2),.035,"stone")

    def dome(self,x,y,z,rad,rise):
        # Octagonal ring mesh with separately visible radial copper ribs.
        sides=16
        rings=[]
        for t in (0,.36,.68,.88,1):
            rr=rad*math.sqrt(max(0,1-t*t))
            rings.append([(x+rr*math.cos(i*2*math.pi/sides),
                           y+rr*math.sin(i*2*math.pi/sides),z+rise*t)
                          for i in range(sides)])
        for j in range(4):
            for i in range(sides):
                a,b=rings[j][i],rings[j][(i+1)%sides]
                c,d=rings[j+1][(i+1)%sides],rings[j+1][i]
                self.face([a,b,c,d],"copper",tint=(.95 if i%2 else 1.06,1,1))
        for i in range(0,sides,2):
            for j in range(4): self.beam(rings[j][i],rings[j+1][i],.035,"copper",(.72,.76,.70))


def barrel(m,x,y,z):
    m.cylinder(x,y,z,z+.36,.14,"wood",10)
    for zz in (z+.08,z+.29): m.cylinder(x,y,zz,zz+.018,.149,"copper",10)


def palace():
    m=Mesh()
    m.box(-2.9,-1.8,0,2.9,1.7,.22)
    for i in range(5): m.box(-.85,-2.42+i*.15,.015+i*.043,.85,-2.27+i*.15,.065+i*.043)
    # Main block and projecting wings create a U footprint.
    m.box(-2.65,.12,.22,2.65,1.38,1.55)
    for s in (-1,1):
        x0,x1=(-2.65,-1.48) if s<0 else (1.48,2.65)
        m.box(x0,-1.48,.22,x1,.35,1.72)
        m.hip(x0,-1.48,x1,.35,1.74,.52, inset=.35)
        for x in (x0+.07,x1-.07):
            m.box(x-.065,-1.51,.22,x+.065,-1.42,1.72)
            m.box(x-.065,.27,.22,x+.065,.39,1.72)
        for yy in (-1.12,-.45):
            for zz in (.45,1.08):
                m.side_arch(x0-.015 if s<0 else x1+.015, yy, zz, .31, .45)
    # The central roof stops at the wings, avoiding interpenetrating roof planes.
    m.hip(-1.48,.12,1.48,1.38,1.57,.43)
    # Portico: open arch bays between four stone columns.
    for x in (-1.22,-.41,.41,1.22):
        m.cylinder(x,-.62,.22,1.44,.095)
        m.box(x-.14,-.76,1.39,x+.14,-.48,1.49)
    m.box(-1.4,-.73,1.46,1.4,-.48,1.58)
    m.face([(-1.46,-.77,1.58),(1.46,-.77,1.58),(0,-.77,2.04)],"stone")
    m.arch(0,.095,.22,.7,1.17,mat="wood")
    m.beam((0,.035,.24),(0,.035,1.18),.03,"copper")
    for x in (-1.06,1.06):
        m.face([(x-.10,-1.02,1.35),(x+.10,-1.02,1.35),
                 (x+.09,-1.05,.74),(x-.09,-1.05,.70)],"tile",
               uv=[(0,0),(1,0),(1,1),(0,1)],tint=(.74,.22,.24))
    # Octagonal clerestory and central dome.
    m.cylinder(0,.75,1.85,2.7,.76,"stone",8)
    for i in range(8):
        a=2*math.pi*i/8; x=.79*math.cos(a); y=.75+.79*math.sin(a)
        m.arch(x,y,2.08,.22,.38,mat="wood")
    m.cylinder(0,.75,2.68,2.76,.82,"stone",16)
    m.dome(0,.75,2.76,.84,.69)
    m.beam((0,.75,3.45),(0,.75,3.85),.055,"copper",(.91,.76,.41))
    m.pyramid(0,.75,3.83,.11,.20,"copper",8)
    return m


def shipyard():
    m=Mesh()
    m.box(-2.9,-1.85,0,2.9,1.55,.12,"stone")
    # Open, asymmetric industrial timber roof over stone pier footings.
    for x in (-2.55,-1.3,0,1.3,2.55):
        for y in (-1.35,1.15):
            m.box(x-.16,y-.16,.12,x+.16,y+.16,.47)
            m.beam((x,y,.47),(x,y,1.95 if y<0 else 2.13),.16)
        m.beam((x,-1.35,1.95),(x,.27,2.67),.12)
        m.beam((x,.27,2.67),(x,1.15,2.13),.12)
        m.beam((x,-1.35,1.95),(x,1.15,2.13),.08)
        m.beam((x,.27,2.67),(x,.27,1.97),.07)
    for y,z in ((-1.35,1.95),(.27,2.67),(1.15,2.13)):
        m.beam((-2.7,y,z),(2.7,y,z),.12)
    # Roof is split into panels; the front bay remains visibly open.
    for i in range(4):
        x0=-2.6+i*1.3; x1=x0+1.27
        m.face([(x0,-1.4,2.04),(x1,-1.4,2.04),(x1,.27,2.74),(x0,.27,2.74)],"tile")
        m.face([(x0,.27,2.74),(x1,.27,2.74),(x1,1.2,2.20),(x0,1.2,2.20)],"tile")
    # Hull skeleton: longitudinal keel plus exactly nine curved rib frames.
    m.beam((-2.15,-.15,.54),(2.15,-.15,.54),.16)
    for i in range(9):
        x=-1.95+i*.49
        # Arc in transverse section, bowed outward and rising above keel.
        pts=[]
        for k in range(13):
            t=k/12; yy=-.15+1.16*(t-.5)*2
            zz=.53+1.12*(1-(2*t-1)**2)
            pts.append((x,yy,zz))
        for a,b in zip(pts,pts[1:]): m.beam(a,b,.075)
    for x in (-1.55,-.55,.55,1.55):
        for y in (-.73,.43): m.box(x-.13,y-.18,.12,x+.13,y+.18,.44,"wood")
    # Angled gantry crane with real 3D bracing, rope, pulley and hook.
    m.box(2.47,-1.69,.12,2.76,-1.39,.46)
    m.beam((2.61,-1.55,.43),(2.61,-1.55,3.05),.22)
    m.beam((2.61,-1.55,2.97),(1.15,-1.34,3.58),.17)
    m.beam((2.61,-1.55,2.23),(1.63,-1.41,3.38),.10)
    m.beam((1.15,-1.34,3.58),(1.15,-1.34,2.34),.024,"copper")
    m.cylinder(1.15,-1.34,2.22,2.37,.105,"wood",8)
    m.beam((1.15,-1.34,2.22),(1.23,-1.34,2.04),.025,"copper")
    # Attached office, barrels and stacked lumber.
    m.box(-3.25,.65,.12,-2.25,1.6,1.34)
    m.hip(-3.25,.65,-2.25,1.6,1.34,.43)
    m.arch(-2.7,.61,.13,.42,.85)
    for x,y in ((-2.88,-1.55),(-2.47,-1.62),(2.08,1.36)): barrel(m,x,y,.13)
    for j in range(4):
        m.beam((-3.1,-1.72+j*.105,.23+j*.09),(-2.15,-1.72+j*.105,.23+j*.09),.085)
    return m


def clocktower():
    m=Mesh()
    m.box(-1.9,-1.35,0,2.3,1.35,.17)
    m.box(-1.55,-.98,.17,.12,.96,1.25)
    # Ground arcade: arch panels recessed behind thick square pier fronts.
    for x in (-1.12,-.29): m.arch(x,-1.002,.18,.57,.91,mat="wood")
    for x in (-1.55,-.7,.12): m.box(x-.09,-1.08,.17,x+.09,-.93,1.31)
    m.box(-1.62,-1.12,1.23,.18,1.06,1.39)
    # Scalloped striped market awning on projecting timber spars.
    for x in (-1.55,-.72,.12): m.beam((x,-1.05,1.27),(x,-1.70,1.05),.045)
    for i in range(12):
        x=-1.56+i*.145
        m.face([(x,-1.12,1.28),(x+.145,-1.12,1.28),
                (x+.145,-1.72,1.04),(x,-1.72,1.04)],
               "tile" if i%2 else "stone",tint=(.85,.71,.63) if i%2 else (1.1,1.03,.89))
        m.face([(x,-1.72,1.04),(x+.145,-1.72,1.04),
                (x+.11,-1.76,.96),(x+.035,-1.76,.96)],
               "tile" if i%2 else "stone")
    # Exchange annex slopes away from tower.
    m.box(.17,-.73,.17,2.05,1.03,1.22)
    m.hip(.15,-.75,2.08,1.05,1.22,.46)
    m.arch(1.05,-.755,.18,.50,.88)
    m.arch(2.06,.15,.43,.31,.49)
    # Tall campanile shaft, stone belt courses, second-floor loggia.
    m.box(-1.37,-.75,1.39,-.02,.73,3.58)
    for z in (1.4,2.10,2.83,3.48):
        m.box(-1.48,-.86,z,-.0,.84,z+.095)
    m.arch(-.7,-.866,1.67,.47,.48)
    m.arch(-.7,-.866,3.00,.40,.44)
    # Recessed clock dial: vertical facade disc with explicit ticks/hands.
    cx,cy,cz=-.7,-.873,2.78
    for ring,r,mat in ((0,.33,"stone"),(1,.285,"wood"),(2,.263,"stone")):
        pts=[(cx+r*math.cos(2*math.pi*i/24),cy-ring*.012,
              cz+r*math.sin(2*math.pi*i/24)) for i in range(24)]
        m.face(pts,mat,uv=[((p[0]-cx)/(2*r)+.5, (p[2]-cz)/(2*r)+.5) for p in pts],
               tint=(.94,.91,.83) if ring==2 else (1,1,1))
    for i in range(12):
        a=i*math.pi/6
        r0=.20 if i%3 else .175
        m.beam((cx+r0*math.sin(a),cy-.050,cz+.0+r0*math.cos(a)),
               (cx+.238*math.sin(a),cy-.050,cz+.238*math.cos(a)),.012,"wood")
    m.beam((cx,cy-.06,cz),(cx+.14,cy-.06,cz+.10),.025,"copper",(.95,.79,.44))
    m.beam((cx,cy-.065,cz),(cx-.055,cy-.065,cz+.20),.022,"copper",(.95,.79,.44))
    # Belfry cap with overhanging eaves and brass finial.
    m.box(-1.52,-.91,3.59,.15,.90,3.76)
    m.pyramid(-.685,0,3.76,1.28,.83,"copper")
    m.beam((-.685,0,4.57),(-.685,0,4.88),.055,"copper",(.92,.75,.40))
    m.pyramid(-.685,0,4.86,.10,.18,"copper",8)
    for x,y in ((1.6,-1.07),(1.95,-.97)): barrel(m,x,y,.18)
    return m



def windows(m, xs, ys, zs, width=.34, height=.48):
    for x in xs:
        for y in ys:
            for z in zs:
                m.arch(x, y, z, width, height)


def gable(m, x0, y0, x1, y1, eave, rise, mat="tile"):
    mid=(x0+x1)/2
    m.face([(x0-.10,y0-.10,eave),(x1+.10,y0-.10,eave),(mid,y0-.10,eave+rise)],"stone")
    m.face([(x0-.10,y0-.10,eave),(mid,y0-.10,eave+rise),
            (mid,y1+.10,eave+rise),(x0-.10,y1+.10,eave)],mat)
    m.face([(mid,y0-.10,eave+rise),(x1+.10,y0-.10,eave),
            (x1+.10,y1+.10,eave),(mid,y1+.10,eave+rise)],mat)
    m.beam((mid,y0-.15,eave+rise),(mid,y1+.15,eave+rise),.045,"wood")


def chimney(m,x,y,z,h=.7):
    m.box(x-.16,y-.16,z,x+.16,y+.16,z+h,"stone")
    m.box(x-.21,y-.21,z+h-.08,x+.21,y+.21,z+h+.04,"stone")


def awning(m,x0,x1,y,z,depth=.55,n=12):
    for i in range(n):
        xa=x0+(x1-x0)*i/n; xb=x0+(x1-x0)*(i+1)/n
        mat="tile" if i%2 else "stone"
        tint=(.88,.68,.56) if i%2 else (1.13,1.07,.96)
        m.face([(xa,y,z),(xb,y,z),(xb,y-depth,z-.22),(xa,y-depth,z-.22)],mat,tint=tint)
        m.face([(xa,y-depth,z-.22),(xb,y-depth,z-.22),
                (xb-.03,y-depth-.035,z-.31),(xa+.03,y-depth-.035,z-.31)],mat,tint=tint)
    for x in (x0,(x0+x1)/2,x1): m.beam((x,y,z),(x,y-depth,z-.22),.035)


def church():
    m=Mesh(); m.box(-1.75,-2.15,0,1.75,2.15,.17)
    m.box(-1.35,-1.75,.17,1.35,1.8,2.35)
    gable(m,-1.42,-1.82,1.42,1.88,2.35,1.15)
    m.arch(0,-1.765,.17,.72,1.32)
    # Round stone rose with a radial spoke pattern.
    cy=-1.94; cz=2.35
    pts=[(.45*math.cos(i*math.pi/12),cy,cz+.45*math.sin(i*math.pi/12)) for i in range(24)]
    m.face(pts,"frieze",tint=(1.04,1.01,.94))
    for i in range(12):
        a=i*math.pi/6
        m.beam((0,cy-.03,cz),(.40*math.cos(a),cy-.03,cz+.40*math.sin(a)),.025,"stone")
    for y in (-1.20,-.25,.70,1.55):
        for x in (-1.46,1.46):
            m.box(x-.16,y-.14,.17,x+.16,y+.14,1.67)
            m.box(x-.23,y-.19,1.62,x+.23,y+.19,1.78)
    for y in (-.95,.05,1.05):
        m.arch(1.37,y,.73,.28,.78)
    m.box(-.38,1.45,2.35,.38,2.12,3.26)
    m.arch(0,1.42,2.60,.35,.54)
    m.pyramid(0,1.78,3.26,.47,.61,"copper")
    m.beam((0,-1.78,3.50),(0,-1.78,3.92),.05,"copper")
    m.beam((-.18,-1.78,3.72),(.18,-1.78,3.72),.05,"copper")
    return m


def palazzo():
    m=Mesh(); m.box(-1.7,-1.4,0,1.7,1.4,.17)
    m.box(-1.47,-1.12,.17,1.47,1.10,3.45)
    for z in (.17,1.04,2.13,3.36):
        m.box(-1.54,-1.20,z,1.54,1.18,z+.12,"frieze" if z>1 else "stone")
    for x in (-1.37,-.50,.50,1.37):
        m.box(x-.075,-1.27,1.08,x+.075,-1.12,3.36,"stone")
    m.arch(0,-1.27,.18,.61,.82)
    for x in (-.96,0,.96):
        for z in (1.30,2.40): m.arch(x,-1.275,z,.42,.60)
    for y in (-.55,.42):
        for z in (1.30,2.40): m.arch(1.49,y,z,.38,.60)
    m.hip(-1.53,-1.18,1.53,1.16,3.48,.40,"copper")
    m.box(-.71,-.55,3.74,.71,.55,4.15,"stone")
    m.arch(0,-.57,3.80,.36,.28)
    m.hip(-.80,-.64,.80,.64,4.15,.25,"copper")
    return m


def inn():
    m=Mesh(); m.box(-2.1,-1.65,0,1.95,1.65,.14)
    m.box(-1.85,-1.15,.14,1.75,.95,1.95)
    m.box(-1.85,-1.15,.14,-.80,1.43,1.95)
    m.hip(-1.90,-1.20,1.80,1.0,1.95,.59)
    m.hip(-1.90,.84,-.77,1.48,1.95,.42)
    m.arch(.55,-1.18,.14,.55,1.03)
    for x in (-1.4,1.30): m.arch(x,-1.18,.62,.34,.54)
    # Open, projecting oak balcony and its slender posts.
    m.box(-.47,-1.80,1.23,1.63,-1.04,1.33,"wood")
    for x in (-.36,.58,1.53):
        m.beam((x,-1.67,.14),(x,-1.67,1.28),.085)
        m.beam((x,-1.80,1.30),(x,-1.80,1.73),.055)
    m.beam((-.47,-1.80,1.72),(1.63,-1.80,1.72),.065)
    for x in (-.28,.10,.48,.86,1.24): m.beam((x,-1.80,1.30),(x,-1.80,1.72),.035)
    m.arch(.57,-1.18,1.40,.39,.48)
    chimney(m,-1.28,1.0,1.92,1.10)
    return m


def market():
    m=Mesh(); m.box(-2.5,-1.44,0,2.5,1.44,.12)
    m.box(-2.30,-.93,.12,2.27,.95,1.38)
    m.hip(-2.38,-1.00,2.35,1.02,1.38,.36)
    for x in (-1.8,-.75,.32,1.38): m.arch(x,-.955,.12,.57,.95)
    for y in (-.50,.35): m.arch(2.29,y,.18,.40,.70)
    awning(m,-2.30,2.27,-1.01,1.30,.65,20)
    # Second awning on the visible right side, oriented around the corner.
    for i in range(8):
        ya=-.94+1.89*i/8; yb=-.94+1.89*(i+1)/8
        mat="tile" if i%2 else "stone"
        m.face([(2.28,ya,1.30),(2.28,yb,1.30),(2.85,yb,1.08),(2.85,ya,1.08)],mat,
               tint=(.88,.68,.56) if i%2 else (1.13,1.07,.96))
        m.face([(2.85,ya,1.08),(2.85,yb,1.08),(2.90,yb-.03,1.0),(2.90,ya+.03,1.0)],mat)
    for x in (-2.2,-.8,.8,2.18): m.beam((x,-1.57,.12),(x,-1.57,1.10),.05)
    return m


def guildhall():
    m=Mesh(); m.box(-2.1,-1.55,0,2.1,1.55,.18)
    m.box(-1.83,-1.0,.18,1.84,1.05,1.93)
    m.hip(-1.89,-1.07,1.89,1.12,1.93,.48)
    m.box(-.75,-1.22,1.94,.75,.98,2.40)
    gable(m,-.82,-1.25,.82,1.05,2.40,.70)
    m.face([(-.72,-1.27,2.40),(.72,-1.27,2.40),(0,-1.27,3.10)],"frieze")
    for x in (-1.25,-.42,.42,1.25):
        m.cylinder(x,-1.48,.18,1.27,.085,"stone",10)
        m.box(x-.13,-1.58,1.23,x+.13,-1.37,1.33)
    m.box(-1.48,-1.58,1.30,1.48,-1.29,1.43,"stone")
    m.arch(0,-1.02,.18,.62,1.10)
    for x in (-1.22,1.22): m.arch(x,-1.02,.70,.34,.50)
    chimney(m,1.40,.65,1.90,.68)
    return m


def warehouse():
    m=Mesh(); m.box(-2.55,-1.40,0,2.55,1.40,.12)
    m.box(-2.35,-.98,.12,2.32,.98,1.90)
    gable(m,-2.43,-1.08,2.42,1.08,1.90,.73)
    for x in (-2.3,-1.18,0,1.18,2.3):
        m.beam((x,-1.03,.12),(x,-1.03,1.91),.12)
        m.beam((x,1.02,.12),(x,1.02,1.91),.10)
    # Corner braces ONLY on the outer bays so center bays stay open for doors & windows!
    for x0,x1 in ((-2.22,-1.2),(1.2,2.26)):
        m.beam((x0,-1.05,.24),(x1,-1.05,0.92),.065)
        m.beam((x0,1.04,.24),(x1,1.04,0.92),.065)
    # Clear arched windows on BOTH long walls (upper bays, completely unobstructed!)
    for x in (-1.72, -0.58, 0.58, 1.72):
        m.arch(x, -1.01, 1.15, .36, .52)
        m.arch(x, 1.01, 1.15, .36, .52)
    # Clear arched windows on the right & left gable walls
    for y in (-0.42, 0.42):
        m.arch(2.35, y, 0.85, .34, .52)
        m.arch(-2.38, y, 0.85, .34, .52)
    for x in (-.73,.73):
        m.box(x-.48,-1.06,.12,x+.48,-1.015,1.02,"wood")
        m.beam((x,-1.085,.14),(x,-1.085,1.00),.055,"copper")
    m.beam((0,-1.08,2.51),(0,-1.76,2.51),.12)
    m.beam((0,-1.72,2.5),(0,-1.72,1.88),.025,"copper")
    m.cylinder(0,-1.72,1.84,1.96,.10,"wood",8)
    return m


def guardhouse():
    m=Mesh(); m.box(-1.65,-1.35,0,1.65,1.35,.16)
    m.box(-1.42,-1.10,.16,1.42,1.08,1.91)
    m.hip(-1.48,-1.15,1.48,1.15,1.91,.37)
    for x in (-1.48,-1.1,-.72,-.34,.34,.72,1.1,1.48):
        m.box(x-.055,-1.17,.16,x+.055,-1.075,.88,"wood")
    m.box(-1.45,-1.22,.82,1.45,-1.07,.90,"wood")
    m.box(-.46,-1.24,.16,.46,-1.155,1.40,"wood")
    m.arch(0,-1.26,.16,.76,1.34,mat="wood")
    for x in (-1.26,1.26): m.arch(x,-1.17,1.16,.20,.30)
    for x in (-1.38,-.83,0,.83,1.38):
        m.box(x-.13,-1.19,1.81,x+.13,-1.04,2.02,"stone")
    return m


def townhouse():
    m=Mesh(); m.box(-1.42,-1.28,0,1.53,1.27,.14)
    m.box(-1.28,-.95,.14,1.15,.95,2.18)
    m.hip(-1.35,-1.02,1.22,1.02,2.18,.53)
    m.arch(-.25,-.97,.14,.56,1.03)
    for x in (-.88,.58): m.arch(x,-.98,1.21,.35,.55)
    for y in (-.47,.39): m.arch(1.18,y,1.20,.28,.52)
    # Projecting corner stair/watch turret with its own pyramid roof.
    m.box(.94,-1.28,.14,1.62,-.50,3.02,"stone")
    for z in (.65,1.35,2.05,2.64): m.arch(1.63,-.91,z,.20,.31)
    m.pyramid(1.28,-.89,3.02,.58,.64,"tile")
    return m


def merchant():
    m=Mesh(); m.box(-1.55,-1.23,0,1.55,1.23,.13)
    m.box(-1.34,-.88,.13,1.32,.91,1.96)
    m.hip(-1.42,-.96,1.40,.99,1.96,.53)
    m.arch(-.52,-.91,.13,.52,.98)
    for x in (.30,.92): m.arch(x,-.92,.62,.29,.47)
    for x in (-.87,.10,.90): m.arch(x,-.92,1.31,.28,.41)
    awning(m,.32,1.32,-.96,1.14,.56,6)
    chimney(m,-.98,.57,1.91,.79)
    for x,y in ((1.46,-1.15),(1.72,-.92),(-1.43,-1.07)): barrel(m,x,y,.13)
    return m


def load_atlas():
    im=Image.open(ATLAS).convert("RGB")
    if im.size != (1254,1254):
        raise ValueError(f"Atlas must be 1254x1254, got {im.size}")
    a=np.asarray(im)
    # Keep the copper dome panels separate from the carved stone frieze.
    br = a[627:1254, 627:1254]
    h, w = br.shape[:2]
    return [a[4:623,4:623], a[4:623,631:1250],
            a[631:1250,4:623], br[6:int(h*.60),6:w-6],
            br[int(h*.67):h-6,6:w-6]]


def project(v,scale,origin):
    return np.stack(((v[:,0]-v[:,1])*P2*scale+origin[0],
                     (v[:,0]+v[:,1])*P1*scale-v[:,2]*scale+origin[1]),axis=-1)


def render(mesh, atlas, size, camera_scale, center):
    w, h = size
    depth=np.full((h,w),-np.inf,np.float32)
    normal=np.zeros((h,w,3),np.float32)
    coverage=np.zeros((h,w),np.uint8)
    img=np.zeros((h,w,3),np.uint8)
    for source_verts,uv,source_n,mat,tint,ink in mesh.faces:
        # Preserve the approved fixed camera: authored -Y fronts and +X sides.
        verts=source_verts*np.array([1.,-1.,1.])
        n=source_n*np.array([1.,-1.,1.])
        q=project(verts,camera_scale,center)
        dx1,dy1=q[1]-q[0]; dx2,dy2=q[2]-q[0]
        area=dx1*dy2-dy1*dx2
        if abs(area)<.03: continue
        xmin=max(0,int(np.floor(q[:,0].min()))); xmax=min(w,int(np.ceil(q[:,0].max()))+1)
        ymin=max(0,int(np.floor(q[:,1].min()))); ymax=min(h,int(np.ceil(q[:,1].max()))+1)
        if xmin>=xmax or ymin>=ymax: continue
        x,y=np.meshgrid(np.arange(xmin,xmax),np.arange(ymin,ymax))
        px=x+.5; py=y+.5
        den=(q[1,1]-q[2,1])*(q[0,0]-q[2,0])+(q[2,0]-q[1,0])*(q[0,1]-q[2,1])
        if abs(den)<1e-8: continue
        b0=((q[1,1]-q[2,1])*(px-q[2,0])+(q[2,0]-q[1,0])*(py-q[2,1]))/den
        b1=((q[2,1]-q[0,1])*(px-q[2,0])+(q[0,0]-q[2,0])*(py-q[2,1]))/den
        b2=1-b0-b1
        inside=(b0>=-1e-5)&(b1>=-1e-5)&(b2>=-1e-5)
        if not inside.any(): continue
        worldz=b0*verts[0,2]+b1*verts[1,2]+b2*verts[2,2]
        zd=b0*np.dot(verts[0],VIEW)+b1*np.dot(verts[1],VIEW)+b2*np.dot(verts[2],VIEW)
        region=depth[ymin:ymax,xmin:xmax]
        take=inside&(zd>region)
        if not take.any(): continue
        u=b0*uv[0,0]+b1*uv[1,0]+b2*uv[2,0]
        v=b0*uv[0,1]+b1*uv[1,1]+b2*uv[2,1]
        tex=atlas[MATS[mat]]
        tu=np.floor((u%1)*tex.shape[1]).astype(np.int32)%tex.shape[1]
        tv=np.floor((v%1)*tex.shape[0]).astype(np.int32)%tex.shape[0]
        sample=tex[tv,tu].astype(np.float32)
        nd=max(0,float(np.dot(n,SUN)))
        light=.68+.38*nd
        cool=np.array([.88,.93,1.04]) if nd<.3 else np.ones(3)
        ao=1-.075*np.exp(-np.maximum(worldz,0)/.23)
        color=np.clip(sample*light*cool*tint*ao[...,None],0,255).astype(np.uint8)
        img[ymin:ymax,xmin:xmax][take]=color[take]
        region[take]=zd[take]
        normal[ymin:ymax,xmin:xmax][take]=n
        coverage[ymin:ymax,xmin:xmax][take]=255
    edge=np.zeros((h,w),np.uint8)
    valid=coverage>0
    for dy,dx in ((0,1),(1,0)):
        a=valid[:h-dy,:w-dx]; b=valid[dy:,dx:]
        na=normal[:h-dy,:w-dx]; nb=normal[dy:,dx:]
        za=depth[:h-dy,:w-dx]; zb=depth[dy:,dx:]
        depth_delta=np.zeros_like(za)
        np.subtract(za,zb,out=depth_delta,where=(a&b))
        change=(a^b)|(a&b&((np.sum(na*nb,axis=2)<.78)|(np.abs(depth_delta)>.14)))
        edge[:h-dy,:w-dx][change]=255
    img[edge>0]=(img[edge>0].astype(float)*.16+INK*.84).astype(np.uint8)
    # One pixel of ink at 2x is a fine creased edge after LANCZOS reduction.
    rgba=np.dstack((img,coverage))
    normal_rgb=np.uint8(np.clip((normal+1)*127.5,0,255))
    normal_rgba=np.dstack((normal_rgb,coverage))
    return (Image.fromarray(rgba,"RGBA"),Image.fromarray(normal_rgba,"RGBA"))


def fit(mesh, size):
    points=np.concatenate([v*np.array([1.,-1.,1.]) for v,*_ in mesh.faces])
    bounds=project(points,1,(0,0))
    low=bounds.min(axis=0); high=bounds.max(axis=0)
    extent=high-low
    scale=min(size[0]*.92/extent[0],size[1]*.92/extent[1])
    center=tuple(np.array(size)/2-(low+high)*scale/2)
    return scale,center


def main():
    atlas=load_atlas()
    source=Image.open(HERE.parent/"web/assets/art/buildings/bld_style_0.png").convert("RGBA")
    if source.size!=(4096,1856): raise ValueError(f"Unexpected source atlas size: {source.size}")
    staged=source.copy()
    normals=source.copy()
    jobs=[("ROYAL PALACE",palace),("CATHEDRAL / CHURCH",church),
          ("SHIPYARD & DRYDOCK",shipyard),("RENAISSANCE PALAZZO",palazzo),
          ("HARBOR INN / BALCONY",inn),("MARKET / BAZAAR",market),
          ("GUILD / CIVIC HALL",guildhall),("TIMBER WAREHOUSE",warehouse),
          ("HARBOR CLOCK TOWER",clocktower),("PORT GUARDHOUSE",guardhouse),
          ("TOWNHOUSE + TURRET",townhouse),("MERCHANT HOUSE",merchant)]
    cell_w,cell_h=760,630
    sheet=Image.new("RGB",(cell_w*4,cell_h*3),"#EFE3CA")
    draw=ImageDraw.Draw(sheet)
    try: font=ImageFont.truetype("C:/Windows/Fonts/georgia.ttf",24)
    except OSError: font=ImageFont.load_default()
    for i,((title,make),bbox) in enumerate(zip(jobs,SLOTS)):
        x0,y0,x1,y1=bbox; out_size=(x1-x0,y1-y0)
        mesh=make(); high_size=(out_size[0]*SS,out_size[1]*SS)
        scale,center=fit(mesh,high_size)
        im,nrm=render(mesh,atlas,high_size,scale,center)
        im=im.resize(out_size,Image.Resampling.LANCZOS)
        nrm=nrm.resize(out_size,Image.Resampling.LANCZOS)
        # Clear only the measured main rectangle; detached pixels elsewhere survive.
        staged.paste((0,0,0,0),bbox)
        normals.paste((0,0,0,0),bbox)
        staged.paste(im,(x0,y0))
        normals.paste(nrm,(x0,y0))
        cx=i%4*cell_w; cy=i//4*cell_h
        draw.text((cx+25,cy+16),f"{i:02d}  {title}",fill="#3B2E25",font=font)
        thumb=im.copy(); thumb.thumbnail((cell_w-44,cell_h-72),Image.Resampling.LANCZOS)
        sheet.paste(thumb,(cx+(cell_w-thumb.width)//2,cy+57+(cell_h-72-thumb.height)//2),thumb)
        print(f"{i:02d} {title}: {len(mesh.faces)} triangles, {out_size}",flush=True)
    staged.save(HERE/"out_v5_bld0_atlas_staged.png")
    normals.save(HERE/"out_v5_bld0_atlas_nrm_staged.png")
    sheet.save(HERE/"out_v5_bld0_all12_preview.png")


if __name__=="__main__":
    main()
