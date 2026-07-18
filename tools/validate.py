"""
Validate the generated KiCad files WITHOUT KiCad (which cannot be installed here).

Checks:
  1. Both files load through kiutils (=> parseable by KiCad).
  2. No single-pin nets (every net has >= 2 pads).
  3. Schematic connectivity: a global label of the correct net sits EXACTLY on
     every component pin tip (this is what makes the netlist connect in KiCad).
  4. PCB netlist matches design.py pad-by-pad.
  5. Isolation: >= CREEPAGE_MIN mm between every primary-net copper pad and every
     secondary-net copper pad; bridging parts keep primary/secondary pads apart.
  6. Placement sanity: component courtyards do not overlap.
Exit code 0 = all pass, 1 = any failure.
"""
import math, sys
from kiutils.schematic import Schematic
from kiutils.board import Board
from kiutils.items.fpitems import FpText
import design as D
import gen_sch, gen_pcb

def fp_ref(f):
    for t in f.graphicItems:
        if isinstance(t, FpText) and t.type == "reference":
            return t.text
    return None

FAIL = []
def check(cond, msg):
    print(("  ok  " if cond else " FAIL ") + msg)
    if not cond:
        FAIL.append(msg)

def rot(px, py, deg):
    r = math.radians(deg)
    return (px * math.cos(r) - py * math.sin(r), px * math.sin(r) + py * math.cos(r))

# ---------------------------------------------------------------------------
print("== 1. files parse through kiutils ==")
sch = Schematic.from_file("../hardware/psu_5v_flyback.kicad_sch")
pcb = Board.from_file("../hardware/psu_5v_flyback.kicad_pcb")
check(len(sch.schematicSymbols) == len(D.COMPONENTS), f"schematic has {len(D.COMPONENTS)} symbols")
check(len(pcb.footprints) == len(D.COMPONENTS), f"pcb has {len(D.COMPONENTS)} footprints")

print("== 2. no single-pin nets ==")
nets = D.all_nets()
for n, pins in sorted(nets.items()):
    check(len(pins) >= 2, f"net {n} has {len(pins)} pins")

print("== 3. schematic: a net label lands on every pin tip ==")
# index global labels by rounded (x,y)
lab = {}
for gl in sch.globalLabels:
    lab.setdefault((round(gl.position.X, 2), round(gl.position.Y, 2)), []).append(gl.text)
miss = 0
for c in D.COMPONENTS:
    ix, iy = c["sch"]
    for pad, net in c["pins"].items():
        lx, ly, _ = gen_sch.SYM_PINS[c["sym"]][pad]
        key = (round(ix + lx, 2), round(iy - ly, 2))
        if net not in lab.get(key, []):
            miss += 1
            print(f"      pin {c['ref']}.{pad} net {net} has NO label at {key}")
check(miss == 0, f"all {sum(len(c['pins']) for c in D.COMPONENTS)} pins carry their net label")

print("== 4. pcb pad nets match design.py ==")
bad = 0
byref = {fp_ref(f): f for f in pcb.footprints}
for c in D.COMPONENTS:
    fp = byref[c["ref"]]
    padnet = {p.number: (p.net.name if p.net else None) for p in fp.pads}
    for pad, net in c["pins"].items():
        if padnet.get(pad) != net:
            bad += 1
            print(f"      {c['ref']}.{pad}: pcb={padnet.get(pad)} expected={net}")
check(bad == 0, "every design pin maps to the right pad net on the PCB")

print("== 5. isolation: primary<->secondary copper >= %.1f mm ==" % D.CREEPAGE_MIN)
# absolute pad rectangles per footprint, tagged with side
pads_abs = []            # (side, x, y, hw, hh, ref, num)
for f in pcb.footprints:
    fx, fy, frot = f.position.X, f.position.Y, (f.position.angle or 0)
    for p in f.pads:
        if not p.net or not p.net.name:
            continue
        side = D.net_side(p.net.name)
        rx, ry = rot(p.position.X, p.position.Y, frot)
        w, h = p.size.X, p.size.Y
        if frot in (90, 270):
            w, h = h, w
        pads_abs.append((side, fx + rx, fy + ry, w / 2, h / 2, fp_ref(f), p.number))
prim = [q for q in pads_abs if q[0] == "primary"]
sec = [q for q in pads_abs if q[0] == "secondary"]
worst = 1e9; wpair = None
for a in prim:
    for b in sec:
        dx = max(0, abs(a[1] - b[1]) - a[3] - b[3])
        dy = max(0, abs(a[2] - b[2]) - a[4] - b[4])
        d = math.hypot(dx, dy)
        if d < worst:
            worst = d; wpair = (a[5], a[6], b[5], b[6])
check(worst >= D.CREEPAGE_MIN,
      f"min primary->secondary copper gap = {worst:.2f} mm "
      f"({wpair[0]}.{wpair[1]} <-> {wpair[2]}.{wpair[3]})" if wpair else "n/a")

print("== 6. placement: courtyards do not overlap ==")
boxes = []
for c in D.COMPONENTS:
    x, y, r = c["at"]
    bw, bh = D.FP_SIZE[c["fp"]]
    if r in (90, 270):
        bw, bh = bh, bw
    boxes.append((c["ref"], x - bw / 2, y - bh / 2, x + bw / 2, y + bh / 2))
ov = 0
for i in range(len(boxes)):
    for j in range(i + 1, len(boxes)):
        a, b = boxes[i], boxes[j]
        if a[1] < b[3] and b[1] < a[3] and a[2] < b[4] and b[2] < a[4]:
            ov += 1
            print(f"      overlap: {a[0]} <-> {b[0]}")
check(ov == 0, "no courtyard overlaps")

print("== 7. board fits & parts inside edge ==")
inside = all(0 <= bx1 and bx2 <= D.BOARD_W and 0 <= by1 and by2 <= D.BOARD_H
             for _, bx1, by1, bx2, by2 in boxes)
check(inside, f"all footprints inside {D.BOARD_W}x{D.BOARD_H} mm board")

print()
if FAIL:
    print(f"RESULT: {len(FAIL)} FAILURE(S)")
    sys.exit(1)
print("RESULT: ALL CHECKS PASSED")
