"""
Emit hardware/psu_5v_flyback.kicad_pro (project + net classes) and
hardware/psu_5v_flyback.kicad_dru (custom design rules enforcing mains isolation).

Primary (mains) nets -> "Primary" class (wide, high-clearance).
Secondary nets       -> "Secondary" class.
A custom DRU rule then requires >= 6 mm between the two everywhere.
"""
import json, os
import design as D

HW = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "hardware"))
NAME = "psu_5v_flyback"

def netclass(name, clearance, tw, via_d=0.8, via_h=0.4, color="rgba(0,0,0,0.000)"):
    return {
        "name": name, "clearance": clearance, "track_width": tw,
        "via_diameter": via_d, "via_drill": via_h,
        "microvia_diameter": 0.3, "microvia_drill": 0.1,
        "diff_pair_gap": 0.25, "diff_pair_width": 0.2,
        "bus_width": 12.0, "line_style": 0, "pcb_color": color,
        "schematic_color": "rgba(0,0,0,0.000)", "wire_width": 6.0,
        "priority": 1 if name != "Default" else 2147483647,
    }

def build_pro():
    prim = sorted(D.PRIMARY_NETS)
    sec = sorted(D.SECONDARY_NETS)
    patterns = [{"netclass": "Primary", "pattern": n} for n in prim] + \
               [{"netclass": "Secondary", "pattern": n} for n in sec]
    pro = {
        "board": {
            "design_settings": {
                "rules": {
                    "min_clearance": 0.2,
                    "min_track_width": 0.2,
                    "min_through_hole_diameter": 0.3,
                    "min_via_diameter": 0.5,
                    "solder_mask_clearance": 0.0,
                    "solder_mask_min_width": 0.0,
                },
                "track_widths": [0.0, 0.3, 0.5, 0.8, 1.5],
                "via_dimensions": [{"diameter": 0.0, "drill": 0.0},
                                   {"diameter": 0.8, "drill": 0.4}],
            },
            "layer_presets": [], "viewports": [],
        },
        "boards": [],
        "cvpcb": {"equivalence_files": []},
        "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []},
        "meta": {"filename": f"{NAME}.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                netclass("Default", 0.25, 0.3),
                netclass("Primary", 0.5, 0.8, color="rgba(220,40,40,0.400)"),
                netclass("Secondary", 0.25, 0.5, color="rgba(40,120,220,0.400)"),
            ],
            "meta": {"version": 3},
            "netclass_assignments": {},
            "netclass_patterns": patterns,
        },
        "pcbnew": {"last_paths": {"gencad": "", "idf": "", "netlist": "",
                                  "specctra_dsn": "", "step": "", "vrml": ""},
                   "page_layout_descr_file": ""},
        "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
        "sheets": [], "text_variables": {},
    }
    with open(os.path.join(HW, f"{NAME}.kicad_pro"), "w") as f:
        json.dump(pro, f, indent=2)

def build_dru():
    txt = f"""(version 1)
# Custom design rules for the 230 VAC transformerless-style isolated flyback PSU.
# Mains isolation: reinforced insulation @ 250 VAC, PD2 (IEC 62368-1) -> >= 6 mm.
# KiCad 7/8/9 loads this automatically when the file sits next to the board.

(rule "Mains isolation (primary <-> secondary)"
    (condition "A.NetClass == 'Primary' && B.NetClass == 'Secondary'")
    (constraint clearance (min 6.0mm))
    (constraint physical_clearance (min 6.0mm)))

(rule "Mains isolation hole-to-hole across barrier"
    (condition "A.NetClass == 'Primary' && B.NetClass == 'Secondary'")
    (constraint hole_to_hole (min 6.0mm)))

# Extra spacing between high-voltage primary nets themselves (~325 VDC bus).
(rule "HV primary spacing"
    (condition "A.NetClass == 'Primary' && B.NetClass == 'Primary'")
    (constraint clearance (min 0.5mm)))

# Min annular ring / track for the HV bus.
(rule "HV track width"
    (condition "A.NetClass == 'Primary'")
    (constraint track_width (min 0.4mm)))
"""
    with open(os.path.join(HW, f"{NAME}.kicad_dru"), "w") as f:
        f.write(txt)

if __name__ == "__main__":
    build_pro()
    build_dru()
    print(f"wrote {NAME}.kicad_pro ({len(D.PRIMARY_NETS)} primary + {len(D.SECONDARY_NETS)} secondary nets)")
    print(f"wrote {NAME}.kicad_dru (>=6 mm primary<->secondary isolation rule)")
