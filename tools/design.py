"""
Authoritative design definition for the 230 VAC -> 5 V / 500 mA isolated flyback PSU.

Single source of truth consumed by gen_sch.py, gen_pcb.py, gen_bom.py and validate.py.
Topology adapted from ST AN4410 (STEVAL-ISA136V1, VIPer06HN) with an off-the-shelf
Myrra 74001 E16 flyback transformer and added mains protection (fuse + MOV + bleeder).

Coordinate conventions
----------------------
* Schematic positions `sch`  : (x, y) in mm, KiCad sheet space (Y increases DOWN).
* Board positions      `at`  : (x, y, rot_deg) in mm, top-left origin, Y increases DOWN.
* Board is laid out mains-input(left) -> primary -> [isolation barrier] -> secondary -> output(right).
  Everything with x < BARRIER_X - GAP/2 is PRIMARY (mains referenced, lethal).
  Everything with x > BARRIER_X + GAP/2 is SECONDARY (isolated, touch-safe).
  T1, U3 (opto) and C11 (Y-cap) bridge the barrier by design.
"""

# ---------------------------------------------------------------------------
# Board / safety constants
# ---------------------------------------------------------------------------
BOARD_W = 56.0
BOARD_H = 40.0
BARRIER_X = 29.0          # x of the isolation barrier centre line
CREEPAGE_MIN = 6.0        # mm, IEC 62368-1 reinforced @ 230 VAC, PD2
EDGE = 1.5                # keep-away from board edge for copper

# Net names (primary side are mains-referenced / hazardous)
# Primary : ACL ACL_F ACN ACL_R HVDC HV PGND DRAIN CLAMP AUX VDDF VDD COMP COMPX LIM
# Bridge  : T1, U3, C11
# Second. : SEC VO_R VOUT SGND FBMID FBK OPTOA
PRIMARY_NETS = {
    "ACL", "ACL_F", "ACN", "ACL_R", "HVDC", "HV", "PGND",
    "DRAIN", "CLAMP", "AUX", "VDDF", "VDD", "COMP", "COMPX", "LIM",
}
SECONDARY_NETS = {"SEC", "VO_R", "VOUT", "SGND", "FBMID", "FBK", "OPTOA"}

# ---------------------------------------------------------------------------
# Component list.  Each entry:
#   ref, value, desc, mpn, sym, fp, pins{pad:net}, sch(x,y), at(x,y,rot)
# sym  = schematic symbol key (see gen_sch.SYM_PINS)
# fp   = footprint key        (see gen_pcb.FP_BUILDERS)
# NOTE: the `sch=` and `at=` literals below are placeholders; compute_placement()
#       (called at import) overwrites them with the real computed positions.
# ---------------------------------------------------------------------------
COMPONENTS = [
    # ---- Mains input & protection (PRIMARY) -------------------------------
    dict(ref="J1", value="AC 230V IN", desc="Screw terminal 2p 5.08mm L/N input",
         mpn="Phoenix 1935161 / generic 5.08mm", sym="CONN2", fp="SCREW2",
         pins={"1": "ACL", "2": "ACN"}, sch=(20, 40), at=(5.5, 12, 180)),
    dict(ref="F1", value="500mA T", desc="Fuse, 500 mA slow-blow, 250 VAC, TE5/radial",
         mpn="Littelfuse 39215000000 (TE5) or 5x20 T500mA", sym="FUSE", fp="FUSE_TE5",
         pins={"1": "ACL", "2": "ACL_F"}, sch=(35, 30), at=(13, 8, 90)),
    dict(ref="RV1", value="S14K275", desc="MOV varistor 275 VAC, 14 mm disc",
         mpn="TDK B72214S0271K101 / Littelfuse V275LA4", sym="MOV", fp="MOV_D14",
         pins={"1": "ACL_F", "2": "ACN"}, sch=(35, 50), at=(13, 22, 90)),
    dict(ref="R1", value="10R 1W", desc="Inrush limiter / fusible, 10R 1W flameproof",
         mpn="Vishay ROX1SJ10R", sym="R", fp="AXIAL_10",
         pins={"1": "ACL_F", "2": "ACL_R"}, sch=(50, 30), at=(20, 8, 0)),
    dict(ref="BR1", value="MB6S 600V", desc="Bridge rectifier 0.5 A 600 V (RMB6S/MB6S)",
         mpn="Taiwan Semi RMB6S / Diodes MB6S", sym="DBRIDGE", fp="MBS",
         pins={"1": "ACL_R", "2": "HVDC", "3": "ACN", "4": "PGND"},  # ~,+,~,-
         sch=(65, 45), at=(20, 20, 0)),
    dict(ref="C1", value="3.3uF 400V", desc="Bulk electrolytic 3.3 uF 400 V",
         mpn="Rubycon 400LLE3R3M or Nichicon UCY2G3R3", sym="CPOL", fp="ELEC_D10_P5",
         pins={"1": "HVDC", "2": "PGND"}, sch=(60, 60), at=(16.5, 31, 0)),
    dict(ref="L1", value="1mH", desc="Common EMI filter inductor 1 mH radial",
         mpn="Bourns RLB0913-102KL / Fastron 09HCP-102", sym="L", fp="IND_RADIAL_P5",
         pins={"1": "HVDC", "2": "HV"}, sch=(72, 40), at=(24.5, 31, 0)),
    dict(ref="C2", value="3.3uF 400V", desc="Bulk electrolytic 3.3 uF 400 V (post-filter)",
         mpn="Rubycon 400LLE3R3M", sym="CPOL", fp="ELEC_D10_P5",
         pins={"1": "HV", "2": "PGND"}, sch=(84, 60), at=(21.5, 31, 0)),
    dict(ref="R3", value="220k 1W", desc="HV bleeder (discharges bulk caps on unplug)",
         mpn="Vishay CMF/PR01 220k 1W", sym="R", fp="AXIAL_10",
         pins={"1": "HVDC", "2": "PGND"}, sch=(60, 72), at=(9, 8, 0)),

    # ---- Transformer (bridges barrier) ------------------------------------
    # Myrra 74001 E16: pin6=Pri start(+E/HV), pin4=DRAIN, pin2=Aux+, pin1=Aux 0V(PGND),
    #                  pin9=Sec+, pin10=Sec 0V(SGND).  pins 3,5,7,8 = not present/NC.
    dict(ref="T1", value="Myrra 74001", desc="Flyback transformer E16, Lp=3.0mH, Np:Ns=17.25, aux 20T",
         mpn="Myrra 74001", sym="XFMR", fp="XFMR_E16_74001",
         pins={"6": "HV", "4": "DRAIN", "2": "AUX", "1": "PGND", "9": "SEC", "10": "SGND"},
         sch=(120, 45), at=(29, 18, 0)),

    # ---- Primary switch & clamp (PRIMARY) ---------------------------------
    dict(ref="U1", value="VIPer06HN", desc="Off-line PWM converter, 800V, DIP-7",
         mpn="STMicroelectronics VIPER06HN", sym="VIPER06", fp="DIP7",
         pins={"1": "PGND", "2": "VDD", "3": "LIM", "4": "PGND", "5": "COMP",
               "7": "DRAIN", "8": "DRAIN"}, sch=(96, 66), at=(20.5, 30, 0)),
    dict(ref="D1", value="STTH1L06", desc="RCD clamp diode, ultrafast 1 A 600 V, SMA",
         mpn="STMicroelectronics STTH1L06A", sym="D", fp="SMA",
         pins={"1": "CLAMP", "2": "DRAIN"}, sch=(108, 26), at=(26, 8, 90)),  # K=1,A=2
    dict(ref="R2", value="220k", desc="RCD clamp resistor 220k 1/2W",
         mpn="Panasonic ERJ or axial 220k 0.5W", sym="R", fp="AXIAL_7",
         pins={"1": "HV", "2": "CLAMP"}, sch=(108, 14), at=(26, 14, 0)),
    dict(ref="C3", value="220pF 630V", desc="RCD clamp capacitor 220 pF 630 V C0G",
         mpn="TDK C3216C0G2J221J / Vishay 630V disc", sym="C", fp="DISC_P5",
         pins={"1": "HV", "2": "CLAMP"}, sch=(114, 14), at=(26.5, 4.5, 0)),
    dict(ref="R4", value="15k", desc="LIM current-limit set resistor",
         mpn="0603/0805 15k 1%", sym="R", fp="R0805",
         pins={"1": "LIM", "2": "PGND"}, sch=(80, 74), at=(16, 30, 90)),
    dict(ref="R5", value="6.8k", desc="COMP loop compensation series R",
         mpn="0805 6.8k", sym="R", fp="R0805",
         pins={"1": "COMP", "2": "COMPX"}, sch=(96, 82), at=(24, 34, 90)),
    dict(ref="C6", value="15nF", desc="COMP loop compensation series C",
         mpn="0805 15nF 50V", sym="C", fp="C0805",
         pins={"1": "COMPX", "2": "PGND"}, sch=(96, 92), at=(24, 37, 90)),
    dict(ref="C7", value="2.2nF", desc="COMP high-freq compensation C",
         mpn="0805 2.2nF 50V", sym="C", fp="C0805",
         pins={"1": "COMP", "2": "PGND"}, sch=(88, 82), at=(18, 34, 90)),

    # ---- Auxiliary / VDD supply (PRIMARY) ---------------------------------
    dict(ref="D3", value="BAT46", desc="Aux rectifier, Schottky 100 V, SOD-123",
         mpn="STMicroelectronics BAT46JFILM / BAT46W", sym="DS", fp="SOD123",
         pins={"1": "VDDF", "2": "AUX"}, sch=(120, 66), at=(25, 22, 0)),  # K=1,A=2
    dict(ref="L2", value="4.7uH", desc="VDD ripple filter inductor",
         mpn="0805 4.7uH / CDRH2D", sym="L", fp="L0805",
         pins={"1": "VDDF", "2": "VDD"}, sch=(112, 66), at=(23, 25, 0)),
    dict(ref="C4", value="10uF 50V", desc="VDD reservoir electrolytic 10 uF 50 V",
         mpn="Rubycon 50YK10 / Panasonic", sym="CPOL", fp="ELEC_D5_P2",
         pins={"1": "VDD", "2": "PGND"}, sch=(112, 78), at=(20, 25, 0)),
    dict(ref="C5", value="100nF", desc="VDD decoupling 100 nF 50 V",
         mpn="0805 100nF 50V X7R", sym="C", fp="C0805",
         pins={"1": "VDD", "2": "PGND"}, sch=(104, 78), at=(17.5, 25, 90)),
    dict(ref="D4", value="18V 0.5W", desc="VDD clamp Zener 18 V 0.5 W, SOD-123",
         mpn="Vishay MMSZ5248B", sym="DZ", fp="SOD123",
         pins={"1": "VDD", "2": "PGND"}, sch=(120, 80), at=(23, 27.5, 90)),  # K=1,A=2

    # ---- Secondary rectifier & output filter (SECONDARY) ------------------
    dict(ref="D2", value="STPS2L60", desc="Output rectifier, Schottky 2 A 60 V, SMA",
         mpn="STMicroelectronics STPS2L60A", sym="DS", fp="SMA",
         pins={"1": "VO_R", "2": "SEC"}, sch=(140, 40), at=(36, 10, 90)),  # K=1,A=2
    dict(ref="C8", value="470uF 16V", desc="Output bulk electrolytic 470 uF 16 V low-ESR",
         mpn="Rubycon 16ZLH470 / Panasonic FR", sym="CPOL", fp="ELEC_D8_P3.5",
         pins={"1": "VO_R", "2": "SGND"}, sch=(150, 55), at=(40, 20, 0)),
    dict(ref="L3", value="4.7uH", desc="Output LC filter inductor (carries Iout)",
         mpn="Coilcraft MSS/ Bourns SRR 4.7uH >1A", sym="L", fp="IND_RADIAL_P5",
         pins={"1": "VO_R", "2": "VOUT"}, sch=(160, 40), at=(45, 12, 0)),
    dict(ref="C9", value="100uF 16V", desc="Output filter electrolytic 100 uF 16 V",
         mpn="Panasonic EEUFR1C101", sym="CPOL", fp="ELEC_D6.3_P2.5",
         pins={"1": "VOUT", "2": "SGND"}, sch=(170, 55), at=(48, 20, 0)),
    dict(ref="C10", value="4.7nF", desc="Output HF bypass 4.7 nF",
         mpn="0805 4.7nF 50V", sym="C", fp="C0805",
         pins={"1": "VOUT", "2": "SGND"}, sch=(178, 55), at=(51, 26, 90)),
    dict(ref="J2", value="5V OUT", desc="Screw terminal 2p 5.08mm 5V/GND output",
         mpn="generic 5.08mm 2p", sym="CONN2", fp="SCREW2",
         pins={"1": "VOUT", "2": "SGND"}, sch=(190, 45), at=(50.5, 12, 0)),

    # ---- Feedback network (SECONDARY + isolated opto) ---------------------
    dict(ref="U2", value="TS432 (TL431)", desc="Adjustable shunt reference 2.5 V, SOT-23",
         mpn="STMicroelectronics TS432AILT", sym="TL431", fp="SOT23",
         pins={"1": "FBK", "2": "SGND", "3": "FBMID"}, sch=(160, 78), at=(43, 33, 0)),  # K,A,REF
    dict(ref="R6", value="10k 1%", desc="Feedback divider top (VOUT->FBMID)",
         mpn="0805 10k 1%", sym="R", fp="R0805",
         pins={"1": "VOUT", "2": "FBMID"}, sch=(150, 70), at=(38, 30, 90)),
    dict(ref="R7", value="10k 1%", desc="Feedback divider bottom (FBMID->SGND) -> 4.99 V",
         mpn="0805 10k 1%", sym="R", fp="R0805",
         pins={"1": "FBMID", "2": "SGND"}, sch=(150, 88), at=(38, 34, 90)),
    dict(ref="R8", value="1k", desc="Opto LED series resistor (sets loop gain)",
         mpn="0805 1k", sym="R", fp="R0805",
         pins={"1": "VOUT", "2": "OPTOA"}, sch=(140, 70), at=(41, 30, 90)),
    dict(ref="R9", value="1k", desc="TL431 cathode bias resistor",
         mpn="0805 1k", sym="R", fp="R0805",
         pins={"1": "VOUT", "2": "FBK"}, sch=(172, 70), at=(46, 30, 90)),
    dict(ref="C12", value="10nF", desc="Feedback loop compensation cap (FBK->FBMID)",
         mpn="0805 10nF 50V", sym="C", fp="C0805",
         pins={"1": "FBK", "2": "FBMID"}, sch=(168, 86), at=(46, 34, 90)),
    dict(ref="U3", value="SFH6106", desc="Optocoupler, CTR 63-125%, DIP-4 (bridges barrier)",
         mpn="Vishay SFH6106-2T", sym="OPTO", fp="DIP4",
         pins={"1": "OPTOA", "2": "FBK", "3": "PGND", "4": "COMP"},  # A,K,E,C
         sch=(132, 74), at=(29, 30, 0)),
    dict(ref="C11", value="2.2nF Y2", desc="Y-class safety cap across isolation barrier",
         mpn="Murata DE2E3KY222MA2B / Vishay VY2", sym="C", fp="YCAP_P10",
         pins={"1": "PGND", "2": "SGND"}, sch=(132, 90), at=(29, 34, 0)),
]

# Quick index
BY_REF = {c["ref"]: c for c in COMPONENTS}

# Footprint body sizes (bw, bh) in mm -- MUST match gen_pcb builder outputs.
FP_SIZE = {
    "R0805": (3.0, 2.0), "C0805": (3.0, 2.0), "L0805": (3.0, 2.0),
    "SMA": (6.0, 3.2), "SOD123": (4.2, 1.8), "SOT23": (3.2, 3.2),
    "AXIAL_10": (12.0, 3.0), "AXIAL_7": (9.5, 3.0),
    "DISC_P5": (6.0, 4.0), "YCAP_P10": (13.0, 7.0),
    "ELEC_D10_P5": (10.0, 10.0), "ELEC_D8_P3.5": (8.0, 8.0),
    "ELEC_D6.3_P2.5": (6.3, 6.3), "ELEC_D5_P2": (5.0, 5.0),
    "IND_RADIAL_P5": (8.0, 8.0),
    "SCREW2": (12.0, 8.5), "FUSE_TE5": (8.08, 5.0), "MOV_D14": (15.0, 5.0),
    "DIP7": (10.62, 10.62), "DIP4": (10.62, 5.54),
    "XFMR_E16_74001": (17.0, 18.0), "MBS": (6.4, 4.6),
}

def _size(ref):
    return FP_SIZE[BY_REF[ref]["fp"]]

# Board layout order (mains-input -> ... signal flow). Bridging parts placed separately.
_PRIMARY_ORDER = ["J1", "F1", "RV1", "R1", "BR1", "R3", "C1", "L1", "C2",
                  "U1", "R4", "C7", "R5", "C6", "D1", "R2", "C3",
                  "D3", "L2", "C4", "C5", "D4"]
_SECONDARY_ORDER = ["D2", "C8", "L3", "C9", "C10", "R8", "R6", "U2", "R9", "R7", "C12", "J2"]
_BRIDGE_ORDER = ["T1", "U3", "C11"]          # stacked on the barrier, top->bottom
_BRIDGE_ROT = {"U3": 180}                    # opto: primary pins to the left

def _shelf(refs, x0, y0, maxw, hgap=1.8, vgap=1.8):
    """Left->right, wrap to a new row when exceeding maxw. Returns (placements, bottom_y)."""
    place = {}
    x, y, rowh = x0, y0, 0.0
    for ref in refs:
        bw, bh = _size(ref)
        if x > x0 and (x - x0) + bw > maxw:
            y += rowh + vgap; x = x0; rowh = 0.0
        place[ref] = (round(x + bw / 2, 3), round(y + bh / 2, 3), 0)
        x += bw + hgap
        rowh = max(rowh, bh)
    return place, y + rowh

def compute_placement():
    """Assign every component's board `at` and schematic `sch` positions.
    Sets module globals BARRIER_X, BOARD_W, BOARD_H. Overwrites seed values."""
    global BARRIER_X, BOARD_W, BOARD_H
    M, Wp, Ws, G = 3.0, 44.0, 24.0, 1.3
    t_half = FP_SIZE["XFMR_E16_74001"][0] / 2          # 8.5

    prim, pbot = _shelf(_PRIMARY_ORDER, M, M, Wp, G, G)
    BARRIER_X = round(M + Wp + 1.0 + t_half, 3)
    sx0 = round(BARRIER_X + t_half + 1.0, 3)
    sec, sbot = _shelf(_SECONDARY_ORDER, sx0, M, Ws, G, G)

    # bridging parts stacked vertically centred on the barrier
    y, bbot = M, M
    for ref in _BRIDGE_ORDER:
        bw, bh = _size(ref)
        y += bh / 2
        BY_REF[ref]["at"] = (BARRIER_X, round(y, 3), _BRIDGE_ROT.get(ref, 0))
        y += bh / 2 + 4.0
        bbot = y
    for ref, at in {**prim, **sec}.items():
        BY_REF[ref]["at"] = at

    BOARD_W = round(sx0 + Ws + M, 1)
    BOARD_H = round(max(pbot, sbot, bbot) + M, 1)

    # simple schematic grid (connectivity is by net label, so layout is cosmetic)
    for i, c in enumerate(COMPONENTS):
        c["sch"] = (30 + (i % 8) * 32, 30 + (i // 8) * 30)

compute_placement()


def all_nets():
    """Return {net: [(ref, pad), ...]} built from COMPONENTS."""
    nets = {}
    for c in COMPONENTS:
        for pad, net in c["pins"].items():
            nets.setdefault(net, []).append((c["ref"], pad))
    return nets


def net_side(net):
    if net in PRIMARY_NETS:
        return "primary"
    if net in SECONDARY_NETS:
        return "secondary"
    return "bridge"


if __name__ == "__main__":
    nets = all_nets()
    print(f"{len(COMPONENTS)} components, {len(nets)} nets")
    for n in sorted(nets):
        print(f"  {n:8s} [{net_side(n):9s}] : " + ", ".join(f"{r}.{p}" for r, p in nets[n]))
