"""
Generate hardware/psu_5v_flyback.kicad_sch from tools/design.py.

Connectivity model: each component is placed as a simple box symbol; every pin
gets a Global Label carrying its net name, positioned exactly at the pin's sheet
connection point.  KiCad connects all global labels of identical name, so the
netlist is correct by name-matching (no fragile inter-symbol wiring).

Pin sheet coordinate for an instance placed at (IX, IY, rot=0):
    sheet_x = IX + local_x
    sheet_y = IY - local_y      # KiCad symbol space is Y-up, sheet is Y-down
"""
import math, uuid
from kiutils.schematic import Schematic
from kiutils.symbol import Symbol, SymbolPin
from kiutils.items.schitems import SchematicSymbol, GlobalLabel, SymbolInstance
from kiutils.items.common import Position, Property, Effects, Font, Stroke, Justify
import design as D

LIB = "psu"
PROJECT = "psu_5v_flyback"

def _uuid():
    return str(uuid.uuid4())

# ---------------------------------------------------------------------------
# Symbol pin layouts:  sym -> { pin_number : (local_x, local_y, side) }
# side in L/R/U/Dn gives the pin orientation (angle points tip->body).
# Body drawn as a rectangle sized to enclose the pins.
# ---------------------------------------------------------------------------
def _h2():   # generic 2-pin horizontal
    return {"1": (-3.81, 0, "L"), "2": (3.81, 0, "R")}

SYM_PINS = {
    "R": _h2(), "C": _h2(), "CPOL": _h2(), "L": _h2(),
    "D": _h2(), "DS": _h2(), "DZ": _h2(), "FUSE": _h2(), "MOV": _h2(),
    "DBRIDGE": {"1": (-6.35, 2.54, "L"), "3": (-6.35, -2.54, "L"),
                "2": (6.35, 2.54, "R"), "4": (6.35, -2.54, "R")},
    "VIPER06": {"1": (-7.62, 5.08, "L"), "2": (-7.62, 2.54, "L"), "3": (-7.62, 0, "L"),
                "4": (-7.62, -2.54, "L"), "5": (-7.62, -5.08, "L"),
                "7": (7.62, 2.54, "R"), "8": (7.62, -2.54, "R")},
    "XFMR": {"6": (-7.62, 5.08, "L"), "4": (-7.62, 2.54, "L"),
             "2": (-7.62, -2.54, "L"), "1": (-7.62, -5.08, "L"),
             "9": (7.62, 2.54, "R"), "10": (7.62, -2.54, "R")},
    "TL431": {"1": (0, 6.35, "U"), "2": (0, -6.35, "Dn"), "3": (-6.35, 0, "L")},
    "OPTO": {"1": (-7.62, 2.54, "L"), "2": (-7.62, -2.54, "L"),
             "4": (7.62, 2.54, "R"), "3": (7.62, -2.54, "R")},
    "CONN2": {"1": (-5.08, 2.54, "L"), "2": (-5.08, -2.54, "L")},
}

# Per side: (pin_angle tip->body, global_label_angle, justify).
# The global label MUST be anchored exactly on the pin tip to connect, so there
# is no positional offset here -- only the read direction changes.
SIDE = {  # side : (pin_angle, label_angle, justify_horizontal)
    "L":  (0,   180, "right"),   # pin tip on left  -> label reads leftwards
    "R":  (180, 0,   "left"),    # pin tip on right -> label reads rightwards
    "U":  (270, 90,  "left"),
    "Dn": (90,  270, "right"),
}

ELEC = {  # nicer ERC types
    "VIPER06": {"7": "power_in", "8": "power_in", "1": "power_in", "2": "power_in"},
}


def make_symbol(sym):
    """Build a kiutils Symbol for a sym key.

    KiCad structure: a parent library symbol holding only properties, with a
    child unit symbol "<sym>_1_1" that carries the body rectangle and the pins.
    """
    from kiutils.items.syitems import SyRect
    pins = SYM_PINS[sym]
    s = Symbol.create_new(id=f"{LIB}:{sym}", reference="U", value=sym)
    s.libraryNickname = LIB
    s.entryName = sym
    s.pinNames = True
    s.pinNamesHide = True
    for p in s.properties:
        if p.key == "Reference":
            p.position = Position(0, 9.0, 0)
        elif p.key == "Value":
            p.position = Position(0, -9.0, 0)
        p.effects = Effects(font=Font(width=1.27, height=1.27))

    # child unit "<sym>_1_1" carries graphics + pins
    unit = Symbol(libraryNickname=None, entryName=f"{sym}_1_1",
                  inBom=None, onBoard=None)
    xs = [v[0] for v in pins.values()]; ys = [v[1] for v in pins.values()]
    bx = max(2.54, max(abs(min(xs)), abs(max(xs))) - 2.54)
    by = max(2.54, max(abs(min(ys)), abs(max(ys))) - 1.0)
    unit.graphicItems.append(SyRect(start=Position(-bx, -by), end=Position(bx, by),
                                    stroke=Stroke(width=0.254)))
    for num, (lx, ly, side) in pins.items():
        ang = SIDE[side][0]
        etype = ELEC.get(sym, {}).get(num, "passive")
        unit.pins.append(SymbolPin(
            electricalType=etype, graphicalStyle="line",
            position=Position(lx, ly, ang), length=1.27,
            name="~", number=str(num),
            nameEffects=Effects(hide=True, font=Font(width=1.0, height=1.0)),
            numberEffects=Effects(font=Font(width=1.0, height=1.0)),
        ))
    s.units.append(unit)
    return s


def sheet_pin_xy(inst_x, inst_y, lx, ly):
    """Sheet coordinate of a pin for an instance at rot=0 (Y-negate)."""
    return (round(inst_x + lx, 3), round(inst_y - ly, 3))


def build():
    sch = Schematic.create_new()
    sch.uuid = _uuid()
    sch.paper.paperSize = "A3"

    # 1) library symbols (one per unique sym key)
    used = sorted({c["sym"] for c in D.COMPONENTS})
    sym_objs = {k: make_symbol(k) for k in used}
    sch.libSymbols = list(sym_objs.values())

    # 2) instances + global labels
    for c in D.COMPONENTS:
        ix, iy = c["sch"]
        sym = c["sym"]
        inst = SchematicSymbol(
            libraryNickname=LIB, entryName=sym,
            position=Position(ix, iy, 0), unit=1, inBom=True, onBoard=True,
            uuid=_uuid(),
        )
        # properties
        inst.properties = [
            Property(key="Reference", value=c["ref"], id=0,
                     position=Position(ix, iy - 11, 0),
                     effects=Effects(font=Font(width=1.27, height=1.27))),
            Property(key="Value", value=c["value"], id=1,
                     position=Position(ix, iy + 11, 0),
                     effects=Effects(font=Font(width=1.27, height=1.27))),
            Property(key="Footprint", value=f'{LIB}:{c["fp"]}', id=2,
                     position=Position(ix, iy, 0),
                     effects=Effects(hide=True, font=Font(width=1.0, height=1.0))),
            Property(key="MPN", value=c["mpn"], id=3, position=Position(ix, iy, 0),
                     effects=Effects(hide=True, font=Font(width=1.0, height=1.0))),
        ]
        sch.schematicSymbols.append(inst)

        # net label anchored EXACTLY on each pin tip (this is what connects it)
        for pad, net in c["pins"].items():
            lx, ly, side = SYM_PINS[sym][pad]
            px, py = sheet_pin_xy(ix, iy, lx, ly)
            lang, just = SIDE[side][1], SIDE[side][2]
            gl = GlobalLabel(
                text=net, shape="bidirectional",
                position=Position(px, py, lang),
                effects=Effects(font=Font(width=1.27, height=1.27),
                                justify=Justify(horizontally=just)),
                uuid=_uuid(),
            )
            sch.globalLabels.append(gl)

    # top-level symbol_instances block (KiCad 6 / v20211014 format)
    for c, inst in zip(D.COMPONENTS, sch.schematicSymbols):
        sch.symbolInstances.append(SymbolInstance(
            path="/" + inst.uuid, reference=c["ref"], unit=1,
            value=c["value"], footprint=f'{LIB}:{c["fp"]}'))

    return sch


if __name__ == "__main__":
    import os
    out = os.path.join(os.path.dirname(__file__), "..", "hardware", "psu_5v_flyback.kicad_sch")
    out = os.path.abspath(out)
    sch = build()
    sch.to_file(out)
    # round-trip validate
    re = Schematic.from_file(out)
    print(f"wrote {out}")
    print(f"  libSymbols={len(re.libSymbols)} instances={len(re.schematicSymbols)} "
          f"globalLabels={len(re.globalLabels)}")
