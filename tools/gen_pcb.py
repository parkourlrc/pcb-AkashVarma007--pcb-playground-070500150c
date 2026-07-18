"""
Generate hardware/psu_5v_flyback.kicad_pcb from tools/design.py.

The netlist is correct BY CONSTRUCTION: every footprint pad is stamped with the
net of the component pin it implements (from design.py).  Primary (mains) parts
are placed left of the isolation barrier, secondary parts to the right, with a
>= CREEPAGE_MIN gap and a milled slot + hazard silk on the barrier.  Primary and
secondary ground pours are added; signal/power tracks are left as ratsnest to be
finished in KiCad (blind mains routing is intentionally NOT auto-generated).
"""
import math, uuid, os
from kiutils.board import Board
from kiutils.footprint import Footprint, Pad, DrillDefinition
from kiutils.items.fpitems import FpText, FpLine
from kiutils.items.gritems import GrLine, GrText
from kiutils.items.zones import Zone, ZonePolygon, Hatch, FillSettings
from kiutils.items.common import Position, Net, Stroke, Effects, Font
import design as D

def _uuid():
    return str(uuid.uuid4())

# ---- net numbering ---------------------------------------------------------
_nets = D.all_nets()
NETNUM = {name: i + 1 for i, name in enumerate(sorted(_nets))}   # 0 reserved

def netobj(name):
    return Net(number=NETNUM[name], name=name)

# ---- pad helpers -----------------------------------------------------------
CU_TH = ["*.Cu", "*.Mask"]
CU_SMD = ["F.Cu", "F.Paste", "F.Mask"]

def th(num, x, y, drill=0.8, dia=1.6, shape="circle"):
    return Pad(number=str(num), type="thru_hole", shape=shape,
               position=Position(x, y), size=Position(dia, dia),
               drill=DrillDefinition(diameter=drill), layers=list(CU_TH))

def smd(num, x, y, w, h, rot=0):
    return Pad(number=str(num), type="smd", shape="roundrect",
               position=Position(x, y, rot), size=Position(w, h),
               layers=list(CU_SMD), roundrectRatio=0.25)

def _silk_rect(fp, w, h):
    hx, hy = w / 2, h / 2
    for a, b in [((-hx, -hy), (hx, -hy)), ((hx, -hy), (hx, hy)),
                 ((hx, hy), (-hx, hy)), ((-hx, hy), (-hx, -hy))]:
        fp.graphicItems.append(FpLine(start=Position(*a), end=Position(*b),
                                       layer="F.SilkS", width=0.15))

def _crtyd_rect(fp, w, h):
    hx, hy = w / 2, h / 2
    for a, b in [((-hx, -hy), (hx, -hy)), ((hx, -hy), (hx, hy)),
                 ((hx, hy), (-hx, hy)), ((-hx, hy), (-hx, -hy))]:
        fp.graphicItems.append(FpLine(start=Position(*a), end=Position(*b),
                                       layer="F.CrtYd", width=0.05))

# ---- footprint builders : fpkey -> (pads[], body_w, body_h) ----------------
def fp_chip(w=1.0, h=1.3, px=0.95):   # 0805 SMD 2-pad
    return [smd(1, -px, 0, w, h), smd(2, px, 0, w, h)], 3.0, 2.0

def fp_sma():
    return [smd(1, -2.3, 0, 1.6, 2.6), smd(2, 2.3, 0, 1.6, 2.6)], 6.0, 3.2

def fp_sod123():
    return [smd(1, -1.7, 0, 0.9, 1.2), smd(2, 1.7, 0, 0.9, 1.2)], 4.2, 1.8

def fp_sot23():
    return [smd(1, -0.95, 1.0, 1.0, 0.7), smd(2, 0.95, 1.0, 1.0, 0.7),
            smd(3, 0, -1.0, 1.0, 0.7)], 3.2, 3.2

def fp_axial(pitch):                   # THT axial resistor
    p = pitch / 2
    return [th(1, -p, 0, 0.9, 1.8, "rect"), th(2, p, 0, 0.9, 1.8)], pitch + 2, 3.0

def fp_disc(pitch=5.0):                # THT ceramic disc/box
    p = pitch / 2
    return [th(1, -p, 0, 0.8, 1.6, "rect"), th(2, p, 0, 0.8, 1.6)], pitch + 1, 4.0

def fp_elec(dia, pitch, drill=0.9):    # THT radial electrolytic (round body)
    p = pitch / 2
    pads = [th(1, -p, 0, drill, drill + 1.0, "rect"), th(2, p, 0, drill, drill + 1.0)]
    return pads, dia, dia

def fp_ind_radial(pitch=5.0):
    p = pitch / 2
    return [th(1, -p, 0, 0.9, 1.9, "rect"), th(2, p, 0, 0.9, 1.9)], 8.0, 8.0

def fp_screw2(pitch=5.08):
    p = pitch / 2
    return [th(1, -p, 0, 1.3, 2.6, "rect"), th(2, p, 0, 1.3, 2.6)], 12.0, 8.5

def fp_fuse_te5(pitch=5.08):
    p = pitch / 2
    return [th(1, -p, 0, 0.9, 1.8, "rect"), th(2, p, 0, 0.9, 1.8)], pitch + 3, 5.0

def fp_mov(pitch=7.5):
    p = pitch / 2
    return [th(1, -p, 0, 1.0, 2.0, "rect"), th(2, p, 0, 1.0, 2.0)], 15.0, 5.0

def fp_ycap(pitch=10.0):
    p = pitch / 2
    return [th(1, -p, 0, 1.0, 2.0, "rect"), th(2, p, 0, 1.0, 2.0)], pitch + 3, 7.0

def fp_dip(npins_side, pitch=2.54, row=7.62, missing=()):
    """Generic DIP. Returns pads for a 2*npins_side DIP minus `missing` numbers."""
    pads = []
    hx = row / 2
    n = npins_side
    span = (n - 1) * pitch
    for i in range(n):                       # left column, top->bottom, pins 1..n
        num = i + 1
        if num in missing:
            continue
        pads.append(th(num, -hx, -span / 2 + i * pitch, 0.8, 1.6,
                       "rect" if num == 1 else "circle"))
    for i in range(n):                       # right column, bottom->top, pins n+1..2n
        num = 2 * n - i
        if num in missing:
            continue
        pads.append(th(num, hx, -span / 2 + i * pitch, 0.8, 1.6))
    return pads, row + 3, span + 3

def fp_xfmr_e16():
    """Myrra 74001 E16: 12.2 mm between the two pin rows, pin 3 removed.
    Left row (pins 6,5,4,3,2,1) 2.7 mm pitch; right row (7,8,9,10) 3.5 mm pitch.
    Drill 1.1 mm (datasheet).  Pads for all present pins; nets set only on used ones.
    """
    pads = []
    lx, rx = -6.1, 6.1
    left_order = [6, 5, 4, 3, 2, 1]          # top -> bottom
    for i, num in enumerate(left_order):
        if num == 3:                         # pin 3 removed
            continue
        y = -6.75 + i * 2.7
        pads.append(th(num, lx, y, 1.1, 1.9, "rect" if num == 1 else "circle"))
    right_order = [7, 8, 9, 10]
    for i, num in enumerate(right_order):
        y = -5.25 + i * 3.5
        pads.append(th(num, rx, y, 1.1, 1.9))
    return pads, 17.0, 18.0

def fp_mbs():
    """RMB6S / MB6S mini-bridge (SO-4 / MBS), 4 gull-wing SMD leads.
    Pin order 1=~,2=+,3=~,4=- (verify against RMB6S drawing before fab)."""
    pads = [smd(1, -2.3, -1.27, 1.0, 1.6), smd(2, -2.3, 1.27, 1.0, 1.6),
            smd(3, 2.3, 1.27, 1.0, 1.6), smd(4, 2.3, -1.27, 1.0, 1.6)]
    return pads, 6.4, 4.6

FP_BUILDERS = {
    "R0805": lambda: fp_chip(), "C0805": lambda: fp_chip(), "L0805": lambda: fp_chip(1.2, 1.5, 1.1),
    "SMA": fp_sma, "SOD123": fp_sod123, "SOT23": fp_sot23,
    "AXIAL_10": lambda: fp_axial(10.0), "AXIAL_7": lambda: fp_axial(7.5),
    "DISC_P5": lambda: fp_disc(5.0), "YCAP_P10": lambda: fp_ycap(10.0),
    "ELEC_D10_P5": lambda: fp_elec(10.0, 5.0), "ELEC_D8_P3.5": lambda: fp_elec(8.0, 3.5),
    "ELEC_D6.3_P2.5": lambda: fp_elec(6.3, 2.5, 0.8), "ELEC_D5_P2": lambda: fp_elec(5.0, 2.0, 0.7),
    "IND_RADIAL_P5": lambda: fp_ind_radial(5.0),
    "SCREW2": lambda: fp_screw2(5.08), "FUSE_TE5": lambda: fp_fuse_te5(5.08),
    "MOV_D14": lambda: fp_mov(7.5),
    "DIP7": lambda: fp_dip(4, missing=(6,)), "DIP4": lambda: fp_dip(2),
    "XFMR_E16_74001": fp_xfmr_e16, "MBS": fp_mbs,
}

# ---------------------------------------------------------------------------
def place_component(c):
    x, y, rot = c["at"]
    fp = Footprint.create_new(library_id=f'psu:{c["fp"]}', value=c["value"],
                              reference=c["ref"])
    fp.layer = "F.Cu"
    fp.position = Position(x, y, rot)
    fp.attributes.allowMissingCourtyard = True
    pads, bw, bh = FP_BUILDERS[c["fp"]]()
    want = c["pins"]
    for p in pads:
        if p.number in want:
            p.net = netobj(want[p.number])
        p.tstamp = _uuid()
    fp.pads = pads
    _silk_rect(fp, bw, bh)
    _crtyd_rect(fp, bw + 0.5, bh + 0.5)
    # update the reference/value texts that create_new() already added
    for t in fp.graphicItems:
        if isinstance(t, FpText) and t.type == "reference":
            t.text = c["ref"]; t.position = Position(0, -bh / 2 - 1.2, 0); t.layer = "F.SilkS"
            t.effects = Effects(font=Font(width=0.8, height=0.8, thickness=0.15))
        elif isinstance(t, FpText) and t.type == "value":
            t.text = c["value"]; t.position = Position(0, bh / 2 + 1.2, 0); t.layer = "F.Fab"
            t.hide = True
            t.effects = Effects(font=Font(width=0.8, height=0.8, thickness=0.15))
    fp.tstamp = _uuid()
    return fp

def outline(board):
    W, H = D.BOARD_W, D.BOARD_H
    pts = [(0, 0), (W, 0), (W, H), (0, H), (0, 0)]
    for a, b in zip(pts, pts[1:]):
        board.graphicItems.append(GrLine(start=Position(*a), end=Position(*b),
                                          layer="Edge.Cuts", width=0.15, tstamp=_uuid()))

def barrier_slots(board):
    """Interior milled slots + hazard silk along the isolation barrier.
    Slots go in the vertical gaps between the barrier-bridging parts (T1/U3/C11)
    to lengthen surface creepage without splitting the board."""
    bx = D.BARRIER_X
    # y-extents occupied by bridging parts
    occ = []
    for ref in D._BRIDGE_ORDER:
        _, cy, _ = D.BY_REF[ref]["at"]
        bh = D.FP_SIZE[D.BY_REF[ref]["fp"]][1]
        occ.append((cy - bh / 2, cy + bh / 2))
    occ.sort()
    # candidate gaps: top margin..first, between parts, last..bottom margin
    edges = [2.5] + [v for pair in occ for v in pair] + [D.BOARD_H - 2.5]
    gaps = [(edges[i], edges[i + 1]) for i in range(0, len(edges) - 1, 2)]
    for y0, y1 in gaps:
        if y1 - y0 < 3.0:
            continue
        s = [(bx - 0.8, y0), (bx + 0.8, y0), (bx + 0.8, y1), (bx - 0.8, y1), (bx - 0.8, y0)]
        for a, b in zip(s, s[1:]):
            board.graphicItems.append(GrLine(start=Position(*a), end=Position(*b),
                                              layer="Edge.Cuts", width=0.15, tstamp=_uuid()))
    # dashed hazard line + text on silk (both sides)
    board.graphicItems.append(GrText(text="!! MAINS - ISOLATION BARRIER !!",
        position=Position(bx, 1.6, 90), layer="F.SilkS",
        effects=Effects(font=Font(width=0.9, height=0.9, thickness=0.15)), tstamp=_uuid()))
    board.graphicItems.append(GrText(text="PRIMARY / LIVE",
        position=Position(9, D.BOARD_H - 1.2, 0), layer="F.SilkS",
        effects=Effects(font=Font(width=0.9, height=0.9, thickness=0.15)), tstamp=_uuid()))
    board.graphicItems.append(GrText(text="SECONDARY / SAFE 5V",
        position=Position(45, D.BOARD_H - 1.2, 0), layer="F.SilkS",
        effects=Effects(font=Font(width=0.9, height=0.9, thickness=0.15)), tstamp=_uuid()))

def gnd_zone(net, x0, x1, layer):
    coords = [Position(x0, D.EDGE), Position(x1, D.EDGE),
              Position(x1, D.BOARD_H - D.EDGE), Position(x0, D.BOARD_H - D.EDGE)]
    z = Zone(net=NETNUM[net], netName=net, layers=[layer],
             hatch=Hatch(style="edge", pitch=0.5), priority=0,
             connectPads=None, minThickness=0.25,
             fillSettings=FillSettings(yes=True, thermalGap=0.5, thermalBridgeWidth=0.5),
             polygons=[ZonePolygon(coordinates=coords)], tstamp=_uuid())
    return z

def build():
    b = Board.create_new()
    b.nets = [Net(number=0, name="")] + [Net(number=i, name=n)
                                         for n, i in sorted(NETNUM.items(), key=lambda kv: kv[1])]
    for c in D.COMPONENTS:
        b.footprints.append(place_component(c))
    outline(b)
    barrier_slots(b)
    # primary GND pour left of barrier, secondary GND pour right; both layers
    for lay in ("F.Cu", "B.Cu"):
        b.zones.append(gnd_zone("PGND", D.EDGE, D.BARRIER_X - 3.0, lay))
        b.zones.append(gnd_zone("SGND", D.BARRIER_X + 3.0, D.BOARD_W - D.EDGE, lay))
    return b

if __name__ == "__main__":
    out = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "hardware",
                                       "psu_5v_flyback.kicad_pcb"))
    b = build()
    b.to_file(out)
    re = Board.from_file(out)
    print(f"wrote {out}")
    print(f"  nets={len(re.nets)} footprints={len(re.footprints)} zones={len(re.zones)} "
          f"gfx={len(re.graphicItems)}")
