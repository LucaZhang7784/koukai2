"""Edo and Sengoku coastal buildings in the shared 2:1 isometric renderer.

Run from the repository root. The south (y = fh) face is the entrance.
"""
from __future__ import annotations

import math
import time
from pathlib import Path

from PIL import Image

from render_iso_bld import Scene, fit_scene, render, validate

OUT = Path(__file__).resolve().parents[1] / "_tmp_3d_s5"
ROOF = (47, 57, 70)
ROOF_LIGHT = (60, 72, 88)
ROOF_DARK = (35, 43, 54)
CEDAR = (135, 92, 59)
HINOKI = (178, 135, 86)
DARK = (65, 51, 44)
CHARRED = (54, 55, 55)
PLASTER = (239, 234, 219)
STONE = (145, 148, 148)
STONE_LIGHT = (181, 181, 175)
INDIGO = (43, 64, 101)
AMBER = (246, 190, 109)
IRON = (39, 42, 47)
SAKE = (157, 102, 68)


def beam(s, a, b, radius=.045, color=DARK, material="wood"):
    s.rod(a, b, radius, color, material)


def foundation(s, height=.39):
    s.box(0, 0, 0, s.fw, s.fh, .20, STONE)
    s.box(.12, .12, .20, s.fw-.12, s.fh-.12, height, STONE_LIGHT)
    for x in range(s.fw):
        beam(s, (x, s.fh+.012, .11), (x, s.fh+.012, .20), .014, STONE)
    for y in range(s.fh):
        beam(s, (s.fw+.012, y, .11), (s.fw+.012, y, .20), .014, STONE)


def walls(s, top, lower=CEDAR, upper=PLASTER, front=True):
    s.box(.28, .28, .39, s.fw-.28, s.fh-.28, top, upper)
    s.box(.27, .27, .39, s.fw-.27, s.fh-.27, 1.15, lower, "wood")
    if front:
        for x in (s.fw*.25, s.fw*.75):
            beam(s, (x, s.fh-.25, .39), (x, s.fh-.25, top), .055)
        beam(s, (.27, s.fh-.25, top-.13), (s.fw-.27, s.fh-.25, top-.13), .055)
    for y in (s.fh*.3, s.fh*.7):
        beam(s, (s.fw-.25, y, .39), (s.fw-.25, y, top), .052)


def roof_office(s, x0, y0, x1, y1, eave, rise, hip=False, sweep=.12):
    """Clamped kawara roof with a straight x-axis ridge and tile courses.

    The optional hip tapers each ridge end into the gable slope. All plan
    edges remain parallel to the two exact isometric ground axes.
    """
    cx, cy = (x0+x1)/2, (y0+y1)/2
    half_y = (y1-y0)/2
    hip_len = min((x1-x0)*.18, half_y*.65) if hip else 0.0

    def height(x, y):
        ty = abs(y-cy)/half_y
        tx = max(0.0, x0+hip_len-x, x-(x1-hip_len))/max(hip_len, .001)
        t = min(1.0, max(tx, ty))
        # Clamping precedes the fractional powers, including at roof corners.
        return eave + rise*max(0.0, 1.0-t)**1.36 + sweep*t*t

    nx, ny = 26, 10
    for side in (-1, 1):
        for i in range(nx):
            xa = x0+(x1-x0)*i/nx
            xb = x0+(x1-x0)*(i+1)/nx
            for j in range(ny):
                ya = cy+side*half_y*j/ny
                yb = cy+side*half_y*(j+1)/ny
                color = ROOF_LIGHT if (i+2*j) % 7 == 0 else ROOF
                s.quad((xa,ya,height(xa,ya)), (xb,ya,height(xb,ya)),
                       (xb,yb,height(xb,yb)), (xa,yb,height(xa,yb)), color, "tile")
        for j in range(1, ny):
            y = cy+side*half_y*j/ny
            for i in range(nx):
                xa = x0+(x1-x0)*i/nx
                xb = x0+(x1-x0)*(i+1)/nx
                s.ribbon((xa,y,height(xa,y)+.025),
                         (xb,y,height(xb,y)+.025), .018, ROOF_DARK, "tile")
    for y in (y0,y1):
        for i in range(nx):
            xa=x0+(x1-x0)*i/nx
            xb=x0+(x1-x0)*(i+1)/nx
            beam(s,(xa,y,height(xa,y)),(xb,y,height(xb,y)),.035,DARK)
    for x in (x0,x1):
        for j in range(ny):
            ya=y0+(y1-y0)*j/ny
            yb=y0+(y1-y0)*(j+1)/ny
            beam(s,(x,ya,height(x,ya)),(x,yb,height(x,yb)),.035,DARK)
    rx0, rx1 = x0+hip_len, x1-hip_len
    beam(s,(rx0,cy,eave+rise+.045),(rx1,cy,eave+rise+.045),.07,ROOF_DARK,"tile")
    for x in (rx0,rx1):
        s.prism((x,cy),.15,.13,eave+rise,eave+rise+.14,ROOF_DARK,n=8,material="tile")
    if not hip:
        # Fill the gable below the same clamped curve as the roof tiles.
        # A narrow bargeboard follows the curve instead of a flat end board.
        gable_base = eave + sweep
        for x in (x0, x1):
            for j in range(2 * ny):
                ya = y0 + (y1-y0) * j / (2 * ny)
                yb = y0 + (y1-y0) * (j+1) / (2 * ny)
                za = height(x, ya)
                zb = height(x, yb)
                s.quad((x, ya, gable_base), (x, yb, gable_base),
                       (x, yb, zb), (x, ya, za), PLASTER)
                s.quad((x, ya, za-.09), (x, yb, zb-.09),
                       (x, yb, zb+.015), (x, ya, za+.015), DARK, "wood")


def roof(s, x0, y0, x1, y1, eave, rise, hip=False):
    """Symmetric kawara slopes with a small upper-roof far-edge taper."""
    cx, cy = (x0+x1)/2, (y0+y1)/2
    half_y = (y1-y0)/2
    hip_len = min((x1-x0)*.18, half_y*.65) if hip else 0.0

    def height(x, y):
        u = min(1.0, max(0.0, abs(y-cy)/half_y))
        hip_u = (max(0.0, x0+hip_len-x, x-(x1-hip_len))
                 / max(hip_len, .001)) if hip else 0.0
        u = min(1.0, max(u, hip_u))
        far_x = min(1.0, max(0.0, (cx-x)/(cx-x0)))
        return eave + rise*max(0.0, 1.0-u)**1.18 - rise*.018*far_x

    def point(x, y, z=None):
        # Only roof-height vertices move; wall and foundation coordinates do not.
        far_x = min(1.0, max(0.0, (cx-x)/(cx-x0)))
        far_y = min(1.0, max(0.0, (cy-y)/(cy-y0)))
        return (x + .025*(x1-x0)*far_x,
                y + .025*(y1-y0)*far_y,
                height(x, y) if z is None else z)

    nx, ny = 26, 10
    for side in (-1, 1):
        for i in range(nx):
            xa = x0+(x1-x0)*i/nx
            xb = x0+(x1-x0)*(i+1)/nx
            for j in range(ny):
                ya = cy+side*half_y*j/ny
                yb = cy+side*half_y*(j+1)/ny
                color = ROOF_LIGHT if (i+2*j) % 7 == 0 else ROOF
                s.quad(point(xa,ya), point(xb,ya),
                       point(xb,yb), point(xa,yb), color, "tile")
        for j in range(1, ny):
            y = cy+side*half_y*j/ny
            for i in range(nx):
                xa = x0+(x1-x0)*i/nx
                xb = x0+(x1-x0)*(i+1)/nx
                a, b = point(xa,y), point(xb,y)
                s.ribbon((a[0],a[1],a[2]+.025),
                         (b[0],b[1],b[2]+.025), .018, ROOF_DARK, "tile")
    for y in (y0,y1):
        for i in range(nx):
            xa = x0+(x1-x0)*i/nx
            xb = x0+(x1-x0)*(i+1)/nx
            beam(s,point(xa,y),point(xb,y),.035,DARK)
    for x in (x0,x1):
        for j in range(2*ny):
            ya = y0+(y1-y0)*j/(2*ny)
            yb = y0+(y1-y0)*(j+1)/(2*ny)
            beam(s,point(x,ya),point(x,yb),.035,DARK)
    rx0, rx1 = x0+hip_len, x1-hip_len
    a, b = point(rx0,cy), point(rx1,cy)
    beam(s,(a[0],a[1],a[2]+.045),(b[0],b[1],b[2]+.045),
         .07,ROOF_DARK,"tile")
    for x in (rx0,rx1):
        px, py, pz = point(x,cy)
        s.prism((px,py),.15,.13,pz,pz+.14,ROOF_DARK,n=8,material="tile")
    if not hip:
        for x in (x0,x1):
            base_z = eave-rise*.018 if x == x0 else eave
            for j in range(2*ny):
                ya = y0+(y1-y0)*j/(2*ny)
                yb = y0+(y1-y0)*(j+1)/(2*ny)
                a, b = point(x,ya), point(x,yb)
                base_a, base_b = point(x,ya,base_z), point(x,yb,base_z)
                s.quad(base_a,base_b,b,a,PLASTER)
                s.quad((a[0],a[1],a[2]-.09),
                       (b[0],b[1],b[2]-.09),
                       (b[0],b[1],b[2]+.015),
                       (a[0],a[1],a[2]+.015),DARK,"wood")


def roof_full(s, eave, rise=1.0, hip=False):
    roof(s,.05,.05,s.fw-.05,s.fh-.05,eave,rise,hip)


def shoji(s, x, z, width=.85, height=1.03, y=None):
    y=s.fh+.025 if y is None else y
    s.box(x-width/2,y,z,x+width/2,y+.035,z+height,AMBER,"glass")
    for i in range(5):
        xx=x-width/2+width*i/4
        beam(s,(xx,y+.055,z),(xx,y+.055,z+height),.018,DARK)
    for i in range(4):
        zz=z+height*i/3
        beam(s,(x-width/2,y+.055,zz),(x+width/2,y+.055,zz),.018,DARK)


def door(s, x, width=1.25, height=2.1, iron=False):
    y=s.fh+.035
    color=IRON if iron else DARK
    s.box(x-width/2,y,.40,x+width/2,y+.07,.40+height,color,"wood")
    beam(s,(x,y+.085,.43),(x,y+.085,.40+height),.025,STONE if iron else HINOKI)
    for xx in (x-width*.23,x+width*.23):
        s.prism((xx,y+.11),.035,.035,1.25,1.37,HINOKI,n=8,material="metal")
    for xx in (x-width/2,x+width/2):
        beam(s,(xx,y+.09,.40),(xx,y+.09,.40+height),.045,DARK)


def lattice(s,x,z,width=.85,height=1.2,y=None):
    y=s.fh+.045 if y is None else y
    s.box(x-width/2,y,z,x+width/2,y+.05,z+height,CHARRED,"wood")
    for i in range(8):
        xx=x-width/2+width*i/7
        beam(s,(xx,y+.065,z),(xx,y+.065,z+height),.016,HINOKI)


def noren(s,x,width,z=2.40,count=4,color=INDIGO,y=None):
    y=s.fh+.12 if y is None else y
    beam(s,(x-width/2-.06,y,z+.06),(x+width/2+.06,y,z+.06),.025,DARK)
    gap=.055
    flap=(width-gap*(count-1))/count
    for i in range(count):
        xa=x-width/2+i*(flap+gap)
        s.quad((xa,y,z),(xa+flap,y,z),(xa+flap-.025,y,z-.75),
               (xa+.025,y,z-.75),color,"cloth")
        beam(s,(xa+.07,y+.015,z-.63),(xa+flap-.07,y+.015,z-.63),.009,HINOKI,"cloth")


def lantern(s,x,y,z,color=AMBER):
    beam(s,(x,y,z+.28),(x,y,z+.08),.012,DARK)
    s.prism((x,y),.18,.18,z-.34,z+.07,color,n=12,material="cloth")
    for zz in (z-.36,z+.06):
        s.prism((x,y),.115,.115,zz,zz+.055,DARK,n=12,material="wood")
    beam(s,(x,y,z-.37),(x,y,z-.53),.012,DARK)


def steps(s,x,width=1.65):
    for i in range(3):
        y=s.fh+.52-i*.16
        z=.08+i*.10
        s.box(x-width/2,y,z-.07,x+width/2,s.fh+.61-i*.16,z,STONE_LIGHT)


def crate(s,x,y,z=.40):
    s.box(x-.25,y-.23,z,x+.25,y+.23,z+.42,CEDAR,"wood")
    for zz in (z+.07,z+.35):
        beam(s,(x-.26,y+.24,zz),(x+.26,y+.24,zz),.018,DARK)


def barrel(s,x,y,z=.40,color=CEDAR):
    s.prism((x,y),.24,.24,z,z+.53,color,n=14,material="wood")
    for zz in (z+.09,z+.42):
        s.prism((x,y),.252,.252,zz,zz+.035,IRON,n=14,material="metal")


def bale(s,x,y,z=.40):
    s.prism((x,y),.32,.23,z,z+.43,(181,156,110),n=10,material="cloth")
    for xx in (x-.15,x+.15):
        beam(s,(xx,y-.24,z+.04),(xx,y+.24,z+.37),.018,HINOKI)


def bonsai(s,x,y,z=.40):
    s.prism((x,y),.23,.23,z,z+.28,CEDAR,n=10,material="stone")
    beam(s,(x,y,z+.27),(x+.05,y,z+.85),.045,DARK)
    for dx,dy,zz in ((-.28,0,.75),(.24,.05,.9),(.05,-.2,1.05)):
        beam(s,(x+.05,y,z+.70),(x+dx,y+dy,z+zz),.025,DARK)
        s.dome((x+dx,y+dy),.24,.17,z+zz-.03,.16,(58,94,66),n=16,bands=4)


def hisashi(s,x0,x1,z=2.85,projection=.68):
    ya=s.fh-.22
    yb=s.fh+projection
    s.quad((x0,ya,z),(x1,ya,z),(x1,yb,z-.38),(x0,yb,z-.38),ROOF,"tile")
    for i in range(1,9):
        x=x0+(x1-x0)*i/9
        s.ribbon((x,ya,z+.02),(x,yb,z-.36),.018,ROOF_DARK,"tile")
    beam(s,(x0,yb,z-.38),(x1,yb,z-.38),.045,DARK)
    for x in (x0+.08,x1-.08):
        beam(s,(x,yb,.42),(x,yb,z-.38),.055,CEDAR)


def shipyard(s):
    foundation(s)
    # Rear yakisugi boards; the south and west post bays stay truly open.
    s.box(.4,.38,.39,6.55,.55,3.38,CHARRED,"wood")
    for x in range(1,7):
        beam(s,(x,.56,.42),(x,.56,3.28),.023,DARK)
    for x in (.55,2.5,4.45,6.4):
        for y in (.55,5.48):
            s.box(x-.15,y-.15,.39,x+.15,y+.15,.53,STONE)
            beam(s,(x,y,.51),(x,y,3.42),.11,CEDAR)
    for y in (.55,5.48):
        beam(s,(.55,y,3.38),(6.4,y,3.38),.09,CEDAR)
    for x in (.55,6.4):
        beam(s,(x,.55,3.38),(x,5.48,3.38),.07,CEDAR)
    roof(s,.32,.25,6.68,5.78,3.43,1.03)
    # Ribbed hull on grounded keel blocks.
    for y in (1.25,4.75):
        s.box(2.7,y-.20,.39,3.2,y+.20,.71,STONE)
    beam(s,(3,1.05,.78),(3,5.0,.78),.095,DARK)
    for y in (1.15,1.65,2.15,2.65,3.15,3.65,4.15,4.65):
        for i in range(10):
            a=math.pi*i/10
            b=math.pi*(i+1)/10
            point=lambda angle:(3+1.42*math.cos(angle),y,.82+.72*math.sin(angle))
            s.ribbon(point(a),point(b),.055,HINOKI,"wood")
    # Right carpentry shed and supported timber stack/hoist.
    s.box(6.76,.60,.39,8.65,3.10,2.50,CEDAR,"wood")
    roof(s,6.65,.48,8.77,3.22,2.55,.68)
    for z in (.54,.72,.90):
        beam(s,(7.03,3.72,z),(8.33,3.72,z),.065,HINOKI)
    for x in (7.02,8.32):
        beam(s,(x,3.67,.39),(x,3.67,1.05),.075,DARK)
    for x in (7.12,8.35):
        beam(s,(x,4.75,.39),(x,4.75,3.35),.075,CEDAR)
    beam(s,(7.12,4.75,3.35),(8.35,4.75,3.35),.075,CEDAR)
    beam(s,(7.73,4.75,3.35),(7.73,4.75,1.25),.013,IRON,"metal")


def bank(s):
    foundation(s,.52)
    walls(s,3.87,IRON,PLASTER)
    s.box(.27,s.fh-.29,.52,s.fw-.27,s.fh-.17,1.52,IRON)
    s.box(s.fw-.29,.27,.52,s.fw-.17,s.fh-.27,1.52,IRON)
    # Diagonal namako seams are shallow rods on the dark lower plaster.
    for x in (i*.42 for i in range(1,19)):
        for z in (.68,1.12):
            if x < s.fw-.45:
                beam(s,(x,s.fh-.15,z),(x+.36,s.fh-.15,z+.36),.013,STONE_LIGHT)
    door(s,4,1.65,2.48,iron=True)
    steps(s,4)
    for x in (1.35,6.65):
        s.box(x-.39,s.fh+.025,2.65,x+.39,s.fh+.09,3.32,IRON,"wood")
        for i in range(5):
            xx=x-.32+i*.16
            beam(s,(xx,s.fh+.12,2.69),(xx,s.fh+.12,3.29),.022,STONE)
    roof_full(s,3.96,1.00)


def inn(s):
    foundation(s)
    walls(s,4.62,CEDAR,PLASTER)
    door(s,4,1.30,2.12)
    steps(s,4)
    for x in (1.25,2.48,5.52,6.75):
        shoji(s,x,1.43,.82,.98)
    for x in (1.18,2.55,4.0,5.45,6.82):
        shoji(s,x,3.20,.85,1.00)
    s.box(.28,5.60,2.87,7.72,6.40,3.01,CEDAR,"wood")
    for i in range(19):
        x=.40+i*7.2/18
        beam(s,(x,6.34,3.01),(x,6.34,3.65),.024,DARK)
    beam(s,(.38,6.34,3.65),(7.62,6.34,3.65),.048,DARK)
    for x in (1.28,6.72):
        lantern(s,x,6.46,2.72)
    hisashi(s,3.1,4.9,2.83,.58)
    roof_full(s,4.72,1.05,hip=True)
    bonsai(s,7.25,5.75)


def market(s):
    foundation(s)
    walls(s,3.43,CEDAR,PLASTER)
    s.box(.70,s.fh-.06,.41,5.12,s.fh+.06,2.33,DARK,"wood")
    s.box(.76,s.fh+.27,.69,5.07,s.fh+.60,1.08,HINOKI,"wood")
    for x in (1.22,2.35,3.48,4.55):
        crate(s,x,5.36)
    for x in (1.65,3.95):
        bale(s,x,5.12,1.12)
    door(s,6.32,1.35,2.08)
    noren(s,6.32,1.80,2.53,4,y=s.fh+.76)
    hisashi(s,.48,7.46,2.99,.72)
    roof_full(s,3.48,1.00)


def office(s):
    foundation(s,.58)
    walls(s,3.60,DARK,PLASTER)
    for x in (.55,1.75,3.00,5.00,6.25,7.45):
        beam(s,(x,5.76,.58),(x,5.76,3.61),.09,DARK)
    door(s,4,1.65,2.49)
    steps(s,4,2.25)
    for x in (1.3,6.7):
        shoji(s,x,1.64,.70,.98)
    roof_office(s,.16,.16,7.84,5.84,3.67,.43,hip=True)
    s.box(1.06,.92,3.91,6.94,5.08,4.68,PLASTER)
    roof_office(s,.92,.77,7.08,5.25,4.76,1.18,hip=True)
    # Karahafu entrance: twin curved gable shoulders and raised center.
    y0,y1=5.44,6.51
    s.quad((2.77,y0,3.15),(5.23,y0,3.15),(5.23,y1,2.86),(2.77,y1,2.86),ROOF,"tile")
    for i in range(16):
        xa=2.77+2.46*i/16
        xb=2.77+2.46*(i+1)/16
        def crest(x):
            u=abs(x-4)/1.23
            t=min(1.0,max(u,0.0))
            return 3.18+.55*max(0.0,1.0-t)**1.45+.16*t*t
        s.quad((xa,y0,3.15),(xb,y0,3.15),
               (xb,y1,crest(xb)),(xa,y1,crest(xa)),ROOF_LIGHT,"tile")
        beam(s,(xa,y1,crest(xa)),(xb,y1,crest(xb)),.025,ROOF_DARK,"tile")
    for x in (3.03,4.97):
        beam(s,(x,6.37,.58),(x,6.37,2.95),.09,DARK)
        lantern(s,x,6.48,2.83,PLASTER)
    for x in (1.10,6.90):
        s.box(x-.23,6.27,.40,x+.23,6.73,.58,STONE)
        s.prism((x,6.5),.15,.15,.58,1.13,STONE_LIGHT,n=8)
        s.box(x-.23,6.27,1.13,x+.23,6.73,1.28,STONE)
        s.prism((x,6.5),.12,.12,1.28,1.65,STONE_LIGHT,n=8)


def tavern(s):
    foundation(s)
    walls(s,4.58,CEDAR,PLASTER)
    door(s,4.05,1.52,2.05)
    for x in (1.15,2.45,5.67,6.90):
        shoji(s,x,1.28,.82,1.06)
    for x in (1.20,2.65,4.08,5.50,6.86):
        shoji(s,x,3.13,.87,1.00)
    noren(s,4.05,1.90,2.50,5,(109,55,51))
    for x,y in ((1.22,5.30),(1.74,5.26),(6.53,5.31),(6.96,5.23)):
        barrel(s,x,y,.40,SAKE)
    for x in (2.75,5.32):
        lantern(s,x,s.fh+.80,2.20,(202,91,59))
    hisashi(s,.36,7.64,2.88,.62)
    roof_full(s,4.67,1.03,hip=True)


def wharf(s):
    foundation(s,.59)
    walls(s,3.34,CHARRED,PLASTER)
    # Cargo opening is modeled as a dark recess framed by posts.
    s.box(1.17,5.42,.59,5.83,5.49,2.69,DARK,"wood")
    for x in (1.14,5.86):
        beam(s,(x,5.84,.59),(x,5.84,2.77),.10,CEDAR)
    beam(s,(1.12,5.84,2.76),(5.88,5.84,2.76),.09,CEDAR)
    for x,y in ((1.82,5.75),(2.54,5.73),(4.55,5.73)):
        bale(s,x,y,.60)
    for x,y in ((3.25,5.72),(5.18,5.72)):
        barrel(s,x,y,.60)
    noren(s,3.5,3.90,2.77,7)
    hisashi(s,.72,6.28,3.05,.64)
    roof_full(s,3.38,1.03)


def house_res(s):
    foundation(s)
    walls(s,3.18,CHARRED,PLASTER)
    door(s,3.45,1.22,2.14)
    for x in (1.22,5.78):
        lattice(s,x,1.20,.94,1.34)
    shoji(s,5.78,2.49,.76,.43)
    for x in (.52,6.48):
        beam(s,(x,4.76,1.16),(x,4.76,3.08),.058,DARK)
    roof_full(s,3.27,1.05)
    bonsai(s,6.28,5.30)
    s.box(5.70,5.04,.39,6.85,5.57,.48,STONE)


def itemshop(s):
    foundation(s)
    walls(s,3.22,CEDAR,PLASTER)
    s.box(.80,4.73,.40,3.35,4.88,2.34,DARK,"wood")
    s.box(.85,4.91,.77,3.31,5.13,.87,HINOKI,"wood")
    for x in (1.13,1.62,2.15,2.78):
        s.prism((x,4.92),.14,.14,.89,1.25,SAKE,n=10,material="stone")
    for x in (1.33,2.42):
        crate(s,x,4.56,1.39)
    door(s,4.52,1.18,2.04)
    noren(s,4.52,1.77,2.51,4)
    shoji(s,6.04,1.32,.76,1.02)
    hisashi(s,.60,6.40,2.85,.65)
    roof_full(s,3.31,1.04)


BUILDINGS = (
    ("shipyard", (864,576), 9,6, shipyard),
    ("bank", (768,576), 8,6, bank),
    ("inn", (768,576), 8,6, inn),
    ("market", (768,576), 8,6, market),
    ("office", (768,576), 8,6, office),
    ("tavern", (768,576), 8,6, tavern),
    ("wharf", (672,576), 7,6, wharf),
    ("house_res", (672,480), 7,5, house_res),
    ("itemshop", (672,480), 7,5, itemshop),
)


def main():
    OUT.mkdir(exist_ok=True)
    for name, size, fw, fh, build in BUILDINGS:
        start = time.perf_counter()
        scene = Scene(*size, fw, fh, 50)
        build(scene)
        fit_scene(scene, margin=12)
        rgba = render(scene)
        path = OUT / f"{name}_3d_rgba.png"
        rgba.save(path)
        white = Image.new("RGB", size, "#FFFFFF")
        white.paste(rgba, mask=rgba.getchannel("A"))
        white.save(OUT / f"{name}_3d.png")
        validate(path, size, fw, fh, scene.scale)
        print(f"{name}: {len(scene.tris)} triangles; {time.perf_counter()-start:.2f}s")


if __name__ == "__main__":
    main()
