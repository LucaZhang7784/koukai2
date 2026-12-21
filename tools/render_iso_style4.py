"""Ming-inspired Chinese port buildings in the shared 2:1 orthographic renderer.

Run this file from the repository root to write the eleven Style 4 proofs.
The south (y = fh) wall is the entrance; east (x = fw) is the side wall.
"""
from __future__ import annotations

import math
import time
from pathlib import Path

from PIL import Image

from render_iso_bld import Scene, fit_scene, render, validate

OUT = Path(__file__).resolve().parents[1] / "_tmp_3d_s4"
VERMILION = (176, 46, 40)
CREAM = (232, 222, 198)
GRAYSTONE = (146, 146, 142)
JADE = (42, 118, 98)
GOLD = (218, 174, 62)
DARKWOOD = (82, 48, 34)
GLASS = (236, 168, 62)
WHITE = (225, 224, 214)
DEEP_JADE = (30, 88, 76)


def beam(s, a, b, width, color, material="wood"):
    s.rod(a, b, width, color, material)


def chinese_roof(s, x0, y0, x1, y1, eave, rise, overhang=0.45,
                 flare=0.42, color=JADE, converge_far=False):
    """Tiled concave hip-and-gable roof, lifted at four flying-eave tips."""
    xa, xb = x0 - overhang, x1 + overhang
    ya, yb = y0 - overhang, y1 + overhang
    cx, cy = (xa + xb) / 2, (ya + yb) / 2
    if converge_far:
        # Move only the elevated roof edges; the walls and ground footprint stay fixed.
        xa += (xb - xa) * .025
        ya += (yb - ya) * .025
    ridge_half = max(.2, (xb - xa) / 2 - (yb - ya) * .28)
    rx0, rx1 = cx - ridge_half, cx + ridge_half

    def roof_z(x, y):
        tx = max(0.0, rx0 - x, x - rx1) / max(
            0.01, (rx0 - xa) if x < rx0 else (xb - rx1))
        y_half = (cy - ya) if converge_far and y < cy else (yb - cy) if converge_far else (yb - ya) / 2
        ty = abs(y - cy) / max(0.01, y_half)
        t = min(1.0, max(tx, ty))
        corner = max(0.0, abs((x - cx) / ((xb - xa) / 2)) *
                     abs((y - cy) / ((yb - ya) / 2))) ** 2.2
        far_x = max(0.0, (cx - x) / max(0.01, cx - xa)) if converge_far else 0.0
        far_flare = (1.0 - .6 * max(0.0, (cy - y) / max(0.01, cy - ya))
                     if converge_far else 1.0)
        return (eave + rise * (max(0.0, 1.0 - t) ** 1.65) * (1.0 - .018 * far_x)
                + flare * far_flare * corner * (max(0.0, t) ** 1.2))

    # Each roof half curves inward: the low outer tiles sweep upward slowly,
    # then climb sharply toward the ridge. The ends form hipped gables.
    nx, ny = 22, 8
    for side in (-1, 1):
        for i in range(nx):
            x_a = xa + (xb - xa) * i / nx
            x_b = xa + (xb - xa) * (i + 1) / nx
            for j in range(ny):
                def p(x, k):
                    u = k / ny
                    y_span = (cy - ya) if converge_far and side < 0 else (yb - cy) if converge_far else (yb - ya) / 2
                    yy = cy + side * y_span * u
                    return (x, yy, roof_z(x, yy))
                a, b, c, d = p(x_a, j), p(x_b, j), p(x_b, j+1), p(x_a, j+1)
                shade = tuple(max(0, int(v * (.88 if (i+j) % 5 == 0 else 1))) for v in color)
                s.quad(a, b, c, d, shade, "tile")
        # Raised parallel ceramic courses follow the concavity.
        for j in range(1, ny):
            u = j / ny
            for i in range(nx):
                def course(k):
                    x = xa + (xb-xa)*k/nx
                    y_span = (cy - ya) if converge_far and side < 0 else (yb - cy) if converge_far else (yb - ya) / 2
                    yy = cy + side*y_span*u
                    return (x, yy, roof_z(x, yy) + .025)
                s.ribbon(course(i), course(i+1), .018, DEEP_JADE, "tile")

    # Dark carved fascia makes the lifted corners read against transparency.
    for yy in (ya, yb):
        for i in range(nx):
            a = xa+(xb-xa)*i/nx; b = xa+(xb-xa)*(i+1)/nx
            beam(s, (a, yy, roof_z(a, yy)),
                 (b, yy, roof_z(b, yy)), .027, DARKWOOD)
    for xx in (xa, xb):
        for i in range(8):
            a=ya+(yb-ya)*i/8; b=ya+(yb-ya)*(i+1)/8
            beam(s,(xx,a,roof_z(xx,a)),(xx,b,roof_z(xx,b)),.027,DARKWOOD)
    beam(s, (rx0,cy,eave+rise+.04), (rx1,cy,eave+rise+.04), .065, GOLD,"metal")
    # Golden chiwen: rising curled tails and projecting jaws at both ridge ends.
    for x, direction in ((rx0,-1),(rx1,1)):
        s.prism((x,cy),.13,.12,eave+rise,eave+rise+.22,GOLD,n=8,material="metal")
        beam(s,(x,cy,eave+rise+.18),(x+direction*.16,cy,eave+rise+.42),.055,GOLD,"metal")
        beam(s,(x+direction*.16,cy,eave+rise+.42),
             (x+direction*.31,cy,eave+rise+.34),.045,GOLD,"metal")
        beam(s,(x,cy,eave+rise+.20),(x+direction*.23,cy+.12,eave+rise+.13),.035,GOLD,"metal")


def red_pillar_row(s, x0, y0, x1, y1, z0, z1, step=1.4, color=VERMILION):
    count=max(1,math.ceil(math.hypot(x1-x0,y1-y0)/step))
    for i in range(count+1):
        t=i/count; x=x0+(x1-x0)*t; y=y0+(y1-y0)*t
        s.prism((x,y),.115,.115,z0,z1,color,n=8,material="wood")
        s.box(x-.17,y-.17,z0-.08,x+.17,y+.17,z0+.04,GRAYSTONE)
        s.box(x-.16,y-.16,z1-.07,x+.16,y+.16,z1+.04,GOLD,"wood")
    beam(s,(x0,y0,z1),(x1,y1,z1),.085,DARKWOOD)


def moon_window(s, wall, pos, z, r=0.55, color=GLASS):
    """Circular amber opening with stone rim and radial wood lattice."""
    def p(u,v,depth=.055):
        return (pos+u,s.fh+depth,z+v) if wall=="left" else (s.fw+depth,pos+u,z+v)
    n=24
    for i in range(n):
        a=2*math.pi*i/n; b=2*math.pi*(i+1)/n
        s.tri(p(0,0),p(r*.78*math.cos(a),r*.78*math.sin(a)),
              p(r*.78*math.cos(b),r*.78*math.sin(b)),color,"glass")
        s.quad(p(r*.78*math.cos(a),r*.78*math.sin(a)),
               p(r*.78*math.cos(b),r*.78*math.sin(b)),
               p(r*math.cos(b),r*math.sin(b)),p(r*math.cos(a),r*math.sin(a)),
               GRAYSTONE)
        if i%4==0:
            beam(s,p(0,0,.075),p(r*.76*math.cos(a),r*.76*math.sin(a),.075),.018,DARKWOOD)
    beam(s,p(-r*.77,0,.08),p(r*.77,0,.08),.018,DARKWOOD)
    beam(s,p(0,-r*.77,.08),p(0,r*.77,.08),.018,DARKWOOD)


def red_lantern(s, x, y, z):
    beam(s,(x,y,z+.28),(x,y,z+.05),.018,GOLD,"metal")
    s.prism((x,y),.19,.19,z-.38,z+.04,VERMILION,n=12,material="cloth")
    s.prism((x,y),.12,.12,z+.02,z+.10,GOLD,n=8,material="metal")
    s.prism((x,y),.12,.12,z-.42,z-.36,GOLD,n=8,material="metal")
    for dx,dy in ((.07,0),(-.07,0),(0,.07),(0,-.07)):
        beam(s,(x+dx,y+dy,z-.43),(x+dx*.6,y+dy*.6,z-.68),.012,GOLD,"cloth")


def stone_lion(s, x, y, z=0.4):
    s.box(x-.28,y-.28,z-.38,x+.28,y+.28,z-.22,GRAYSTONE)
    s.prism((x,y),.22,.22,z-.22,z+.14,WHITE,n=8)
    s.prism((x,y+.10),.19,.17,z+.10,z+.42,GRAYSTONE,n=8)
    s.prism((x+.11,y+.22),.095,.09,z+.18,z+.30,WHITE,n=8)
    for dx in (-.14,.14):
        s.prism((x+dx,y+.22),.065,.07,z+.10,z+.18,DARKWOOD,n=8)


def foundation(s, height=.38, stone=GRAYSTONE):
    s.box(0,0,0,s.fw,s.fh,.20,stone)
    s.box(.10,.10,.20,s.fw-.10,s.fh-.10,height,WHITE)
    for z in (.11,height-.07):
        beam(s,(.05,s.fh+.015,z),(s.fw-.05,s.fh+.015,z),.025,stone)
        beam(s,(s.fw+.015,.05,z),(s.fw+.015,s.fh-.05,z),.025,stone)


def stairs(s, center=None, width=2.1):
    center=s.fw/2 if center is None else center
    for i in range(3):
        z=.08+i*.085; y=s.fh+.58-i*.20
        s.box(center-width/2,y,z-.08,center+width/2,s.fh+.67-i*.18,z,WHITE)


def wall(s, top=3.1, color=CREAM, inset=.28):
    s.box(inset,inset,.38,s.fw-inset,s.fh-inset,top,color)
    for z in (1.15,2.05,top-.12):
        beam(s,(inset,s.fh-inset+.025,z),(s.fw-inset,s.fh-inset+.025,z),.035,DARKWOOD)
        beam(s,(s.fw-inset+.025,inset,z),(s.fw-inset+.025,s.fh-inset,z),.035,DARKWOOD)


def doorway(s, width=1.55, height=2.3, center=None, arched=False):
    x=s.fw/2 if center is None else center
    if arched:
        s.arch("left",x,.38,width,height,.09,DARKWOOD,"wood")
    else:
        s.box(x-width/2,s.fh-.22,.38,x+width/2,s.fh+.10,.38+height,DARKWOOD,"wood")
        s.box(x-.045,s.fh+.11,.40,x+.045,s.fh+.15,.38+height,VERMILION,"wood")
        for dx in (-.22,.22):
            s.prism((x+dx,s.fh+.16),.045,.04,1.25,1.34,GOLD,n=8,material="metal")
    beam(s,(x-width/2-.12,s.fh+.12,.38+height+.12),
         (x+width/2+.12,s.fh+.12,.38+height+.12),.065,VERMILION)


def lattice_window(s, wall, pos, z, width=.78, height=1.05):
    s.arch(wall,pos,z,width,height,.08,GLASS,"glass",segments=12)


def side_windows(s, z=.9, count=3):
    for i in range(count):
        lattice_window(s,"right",(i+1)*s.fh/(count+1),z)


def roof(s, eave, rise=1.35, **kwargs):
    chinese_roof(s,.13,.13,s.fw-.13,s.fh-.13,eave,rise,**kwargs)


def lantern_pair(s, z=3.2, spread=1.6):
    for x in (s.fw/2-spread,s.fw/2+spread):
        red_lantern(s,x,s.fh+.22,z)


def pot(s,x,y,z=.38,plant=True):
    s.prism((x,y),.20,.20,z,z+.37,(118,78,57),n=10,material="stone")
    if plant:
        for dx in (-.14,0,.14):
            beam(s,(x,y,z+.32),(x+dx,y+.04,z+.82+abs(dx)),.021,(62,112,63))


def crate(s,x,y,z=.38):
    s.box(x-.28,y-.25,z,x+.28,y+.25,z+.43,(143,96,54),"wood")
    for zz in (z+.06,z+.36):
        beam(s,(x-.29,y+.26,zz),(x+.29,y+.26,zz),.025,DARKWOOD)


def wine_jar(s,x,y,z=.38):
    s.prism((x,y),.19,.19,z,z+.39,(128,61,45),n=10,material="stone")
    s.prism((x,y),.12,.12,z+.39,z+.44,VERMILION,n=10,material="cloth")


def signboard(s,z,text_width=2.1):
    x=s.fw/2
    s.box(x-text_width/2,s.fh+.12,z,x+text_width/2,s.fh+.24,z+.43,DARKWOOD,"wood")
    for i in range(3):
        xx=x+(i-1)*text_width*.23
        beam(s,(xx-.09,s.fh+.255,z+.12),(xx+.09,s.fh+.255,z+.12),.025,GOLD,"metal")


def church(s):
    foundation(s,.52); stairs(s,width=3.0)
    wall(s,3.62,CREAM,.72)
    red_pillar_row(s,.55,s.fh-.13,s.fw-.55,s.fh-.13,.55,3.55,1.35)
    red_pillar_row(s,s.fw-.13,.55,s.fw-.13,s.fh-.55,.55,3.55,1.3)
    doorway(s,2.05,2.75); lantern_pair(s,3.55,2.55)
    # Lower encircling veranda eave, then recessed upper hall and high roof.
    chinese_roof(s,.35,.35,s.fw-.35,s.fh-.35,3.55,.54,.48,.35)
    s.box(1.08,1.04,3.80,s.fw-1.08,s.fh-1.04,5.05,CREAM)
    red_pillar_row(s,1.15,s.fh-1.02,s.fw-1.15,s.fh-1.02,3.84,5.05,1.1)
    for x in (2.35,s.fw-2.35):
        lattice_window(s,"left",x,4.10,.8,.75)
    chinese_roof(s,1.0,.95,s.fw-1.0,s.fh-.95,5.12,1.55,.58,.56)
    for x in (1.35,s.fw-1.35):stone_lion(s,x,s.fh+.20,.48)
    s.prism((s.fw/2,s.fh+.95),.31,.27,.17,.61,GRAYSTONE,n=10)
    s.prism((s.fw/2,s.fh+.95),.43,.38,.61,.68,GOLD,n=10,material="metal")


def shipyard(s):
    foundation(s,.39)
    # Opaque dark rear wall is essential behind the open shed and hull.
    s.box(.25,.30,.39,s.fw-.25,.54,3.30,DARKWOOD,"wood")
    s.box(.25,.30,.39,.46,s.fh-.22,3.30,DARKWOOD,"wood")
    red_pillar_row(s,.34,s.fh-.16,s.fw-.36,s.fh-.16,.42,3.36,1.55,DARKWOOD)
    red_pillar_row(s,s.fw-.18,.45,s.fw-.18,s.fh-.18,.42,3.36,1.3,DARKWOOD)
    # Sampan hull: longitudinal keel, curved ribs, raised bow and stern.
    beam(s,(1.45,3.60,.78),(7.35,3.60,.78),.13,DARKWOOD)
    for i in range(9):
        x=1.55+i*.70
        lift=.55+(.35 if i in (0,8) else 0)
        beam(s,(x,2.56,1.48+lift),(x,3.60,.82),.065,(131,85,49))
        beam(s,(x,3.60,.82),(x,4.64,1.48+lift),.065,(131,85,49))
        beam(s,(x,2.56,1.48+lift),(x,4.64,1.48+lift),.04,(168,109,57))
    for x in (2.1,5.9):s.box(x-.22,3.2,.39,x+.22,4.0,.77,GRAYSTONE)
    chinese_roof(s,.13,.12,s.fw-.13,s.fh-.13,3.42,1.35,.48,.56,converge_far=True)
    # Attached east-side workshop and a visibly angled timber crane.
    s.box(s.fw-.20,.75,.4,s.fw+.95,3.12,2.65,CREAM)
    chinese_roof(s,s.fw-.29,.65,s.fw+1.04,3.20,2.72,.72,.27,.42,converge_far=True)
    beam(s,(s.fw+.75,3.45,.42),(s.fw+.75,3.45,3.5),.095,DARKWOOD)
    beam(s,(s.fw+.75,3.45,3.5),(s.fw+1.20,4.15,4.15),.075,DARKWOOD)
    beam(s,(s.fw+1.20,4.15,4.15),(s.fw+1.20,4.15,2.72),.019,GOLD,"metal")


def bank(s):
    foundation(s,.53); stairs(s,width=2.1)
    wall(s,3.55,GRAYSTONE,.22)
    for x in (.34,s.fw-.34):
        s.box(x-.18,s.fh-.23,.53,x+.18,s.fh+.14,3.62,WHITE)
    doorway(s,1.6,2.45); signboard(s,3.05)
    for x in (1.18,s.fw-1.18):
        moon_window(s,"left",x,2.13,.47)
        stone_lion(s,x,s.fh+.45,.47)
    side_windows(s,1.45,2); lantern_pair(s,3.25,1.35)
    roof(s,3.68,1.42,flare=.55,converge_far=True)


def inn(s):
    foundation(s); wall(s,2.75,CREAM)
    doorway(s,1.45,2.1,arched=True)
    for x in (1.32,s.fw-1.32):lattice_window(s,"left",x,1.05)
    side_windows(s,1.0,2)
    chinese_roof(s,.18,.18,s.fw-.18,s.fh-.18,2.83,.46,.35,.37)
    s.box(.40,.40,3.05,s.fw-.40,s.fh-.40,4.70,CREAM)
    red_pillar_row(s,.42,s.fh+.23,s.fw-.42,s.fh+.23,2.95,4.72,1.3)
    s.box(.36,s.fh-.32,2.95,s.fw-.36,s.fh+.45,3.09,DARKWOOD,"wood")
    for x in (1.45,3.05,4.95,6.55):
        lattice_window(s,"left",x,3.30,.7,.98)
        red_lantern(s,x,s.fh+.33,3.10)
    for z in (3.35,3.78):
        beam(s,(.42,s.fh+.43,z),(s.fw-.42,s.fh+.43,z),.035,VERMILION)
    roof(s,4.81,1.30,flare=.50)


def market(s):
    foundation(s); wall(s,3.35,CREAM)
    doorway(s,1.35,2.25,center=5.85)
    s.box(.57,s.fh-.03,.43,4.72,s.fh+.53,1.10,DARKWOOD,"wood")
    s.awning("left",2.65,2.80,4.35,.88,12)
    for x in (1.1,2.2,3.3):
        s.prism((x,s.fh+.35),.17,.17,1.10,1.45,WHITE,n=10)
        s.prism((x+.38,s.fh+.32),.13,.13,1.10,1.35,GLASS,n=10)
    for x in (1.65,3.8):crate(s,x,s.fh+.70)
    for y in (1.2,3.0,4.8):
        lattice_window(s,"right",y,1.3,.85,1.25)
        s.awning("right",y,2.65,1.0,.50,6)
    lantern_pair(s,3.2,2.8); roof(s,3.48,1.24)


def office(s):
    foundation(s,.60); stairs(s,width=2.8)
    wall(s,3.60,CREAM,.70)
    red_pillar_row(s,.52,s.fh-.05,s.fw-.52,s.fh-.05,.61,3.62,1.35)
    doorway(s,2.1,2.65); signboard(s,3.22,2.7)
    lantern_pair(s,3.38,2.25)
    for y in (1.45,3.15,4.85):lattice_window(s,"right",y,1.55,.72,1.0)
    chinese_roof(s,.30,.30,s.fw-.30,s.fh-.30,3.68,.52,.42,.38)
    s.box(1.10,.92,3.94,s.fw-1.10,s.fh-.92,4.70,VERMILION,"wood")
    chinese_roof(s,1.02,.84,s.fw-1.02,s.fh-.84,4.79,1.25,.47,.54)


def tavern(s):
    foundation(s); wall(s,2.73,CREAM)
    doorway(s,1.48,2.14,arched=True)
    for x in (1.2,1.62,s.fw-1.6,s.fw-1.18):wine_jar(s,x,s.fh+.30)
    for x in (2.0,s.fw-2.0):red_lantern(s,x,s.fh+.25,2.8)
    side_windows(s,1.03,2)
    chinese_roof(s,.15,.15,s.fw-.15,s.fh-.15,2.88,.43,.35,.38)
    s.box(.36,.36,3.07,s.fw-.36,s.fh-.36,4.73,(156,72,47),"wood")
    s.box(.30,s.fh-.29,3.03,s.fw-.30,s.fh+.48,3.16,DARKWOOD,"wood")
    for x in (1.25,3.1,4.9,6.75):lattice_window(s,"left",x,3.38,.84,1.02)
    red_pillar_row(s,.38,s.fh+.36,s.fw-.38,s.fh+.36,3.14,4.75,1.4)
    for z in (3.52,3.94):
        beam(s,(.35,s.fh+.50,z),(s.fw-.35,s.fh+.50,z),.035,VERMILION)
    roof(s,4.84,1.32,flare=.58)
    chinese_roof(s,2.8,1.10,5.2,4.95,5.55,.53,.23,.32)


def wharf(s):
    foundation(s,.52); wall(s,2.74,GRAYSTONE,.24)
    doorway(s,2.4,2.05)
    for x in (1.05,s.fw-1.05):
        crate(s,x,s.fh+.42)
        wine_jar(s,x+.38,s.fh+.55)
    side_windows(s,1.12,2)
    chinese_roof(s,.12,.12,s.fw-.12,s.fh-.12,2.84,.57,.34,.43)
    # Open-sided watch pavilion crowns the quay gatehouse.
    s.box(1.70,1.28,3.08,5.30,4.72,3.28,WHITE)
    red_pillar_row(s,1.88,4.47,5.12,4.47,3.30,4.72,1.1)
    red_pillar_row(s,5.10,1.47,5.10,4.47,3.30,4.72,1.1)
    s.box(1.90,1.50,3.28,5.10,4.45,4.58,CREAM)
    moon_window(s,"left",3.5,3.95,.43)
    chinese_roof(s,1.58,1.17,5.42,4.83,4.80,1.03,.36,.60)
    s.prism((3.5,3.0),.11,.11,5.82,6.22,GOLD,n=8,material="metal")


def fortune(s):
    foundation(s); wall(s,3.15,CREAM)
    doorway(s,1.42,2.38,arched=True)
    moon_window(s,"left",1.28,2.10,.51)
    side_windows(s,1.15,2)
    lantern_pair(s,3.10,1.10)
    for x in (.65,s.fw-.65):pot(s,x,s.fh+.32)
    signboard(s,2.85,1.7)
    roof(s,3.28,1.32,flare=.55,converge_far=True)


def house_res(s):
    foundation(s); wall(s,3.12,WHITE)
    s.box(.28,.28,.39,s.fw-.28,s.fh-.28,1.18,GRAYSTONE)
    doorway(s,1.35,2.18)
    for x in (1.24,s.fw-1.24):
        lattice_window(s,"left",x,1.42,.78,1.00)
        red_lantern(s,x+.48,s.fh+.18,3.03)
    side_windows(s,1.40,2)
    for x in (.62,s.fw-.62):pot(s,x,s.fh+.25)
    roof(s,3.25,1.26,color=(39,95,83),flare=.51,converge_far=True)


def itemshop(s):
    foundation(s); wall(s,3.14,WHITE)
    doorway(s,1.38,2.24,center=3.65)
    s.awning("left",3.65,2.82,2.18,.62,8)
    for x in (1.12,s.fw-1.08):lattice_window(s,"left",x,1.35,.76,1.05)
    side_windows(s,1.20,2)
    for x in (.95,1.43,s.fw-1.35,s.fw-.85):
        s.prism((x,s.fh+.35),.15,.15,.39,.76,WHITE,n=10)
        s.prism((x,s.fh+.35),.105,.105,.76,.81,JADE,n=10)
    crate(s,2.05,s.fh+.48); pot(s,s.fw-.48,s.fh+.25)
    roof(s,3.27,1.31,flare=.54,converge_far=True)


BUILDINGS = (
    ("church", (864, 672), 9, 7, church),
    ("shipyard", (864, 576), 9, 6, shipyard),
    ("bank", (768, 576), 8, 6, bank),
    ("inn", (768, 576), 8, 6, inn),
    ("market", (768, 576), 8, 6, market),
    ("office", (768, 576), 8, 6, office),
    ("tavern", (768, 576), 8, 6, tavern),
    ("wharf", (672, 576), 7, 6, wharf),
    ("fortune", (672, 480), 7, 5, fortune),
    ("house_res", (672, 480), 7, 5, house_res),
    ("itemshop", (672, 480), 7, 5, itemshop),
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
