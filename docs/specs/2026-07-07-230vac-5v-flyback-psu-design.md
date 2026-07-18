# 230 VAC → 5 V / 500 mA Isolated Flyback PSU — Design Spec

**Date:** 2026-07-07
**Status:** Design complete, KiCad files generated & structurally validated (not yet opened in KiCad — see §10)

---

## 1. Requirement

| Parameter | Value |
|---|---|
| Input | 230 VAC, 50 Hz (design works 85–265 VAC) |
| Output | 5 V DC, 500 mA (2.5 W) |
| Size | Compact |
| Constraint (original) | "no transformer" → understood as **no bulky 50 Hz iron transformer** |
| Revised constraint | User chose an **isolated** design → a small high-frequency flyback transformer |

### Why not truly transformerless?
A transformerless supply (capacitive dropper or non-isolated off-line buck) shares a direct
connection between the 5 V output and the mains. The output floats at up to ~325 V vs earth and is
**lethal to touch**. A capacitive dropper is also impractical at 500 mA (needs a ~7 µF X2 cap and
dissipates several watts). The user therefore chose an **isolated flyback**, which is touch-safe on
the 5 V side and stays compact by switching at 115 kHz (the transformer is an E16 core, ~18 mm).

---

## 2. Topology & reference

Isolated **flyback**, secondary-side regulated, built around the **STMicroelectronics VIPer06HN**
off-line converter. Based on ST application note **AN4410 / STEVAL-ISA136V1** (a proven, published,
EN55022-Class-B pre-compliant 5 V / 0.6 A design), adapted to use an **off-the-shelf Myrra 74001
E16 flyback transformer** and with **added mains protection** (fuse + MOV + HV bleeder).

```
 L ─[F1 fuse]─┬─[R1 10Ω/1W inrush]─[BR1 bridge]──┬─HVDC─[L1 1mH]─┬─HV──● T1.6 (pri)
              │                                    │              │
 N ──────[RV1 MOV]──────────────────────[BR1]──────┴─┬────────────┴─[C2] ══ RCD clamp: D1+R2‖C3
              [C1 3.3µF/400V]  [R3 220k bleeder]      PGND                    across T1.6↔DRAIN
                                                                              │
   T1 Myrra 74001 (E16, Lp=3.0mH, Np:Ns=17.25, aux 20T)          ● T1.4 ── DRAIN ── U1(7,8)
      pri 4-6 │ aux 1-2 │ sec 9-10                                U1 VIPer06HN DIP-7
        aux(1-2)→[D3]→[L2]→[C4/C5]→VDD(U1.2), [D4 18V] clamp      GND FB→GND  LIM→[R4]  COMP
                                                                              │
   sec(9-10) ──[D2 STPS2L60]──VO_R──[C8 470µF]──[L3 4.7µH]──VOUT──[C9][C10]──● J2 (+5V / GND)
                                                                    │
   feedback (isolated): VOUT─[R6]─FBMID─[R7]─SGND ; U2 TL431 ref=FBMID, A=SGND, K=FBK
                        VOUT─[R8]─optoLED(U3)─FBK ; VOUT─[R9]─FBK ; C12 comp
                        opto U3 transistor: C→COMP(U1.5), E→PGND
   C11 2.2 nF Y2 across PGND↔SGND barrier.
```

---

## 3. Key part selection (from datasheets)

### Controller — VIPer06HN (DIP-7), `datasheets/viper06.pdf`
- 800 V avalanche-rugged MOSFET, 115 kHz (H variant) fixed freq with jitter for EMI.
- HV start-up from DRAIN → no bias needed to start; aux winding used to lower run-time consumption.
- Secondary-regulation mode: **FB pin tied to GND**, loop closed via opto into **COMP** pin.
- Pinout: 1=GND, 2=VDD, 3=LIM, 4=FB, 5=COMP, 7/8=DRAIN (pin 6 absent for creepage).
- Idlim ≈ 0.35 A (set lower via R4 on LIM). Our peak primary current ≈ 0.14 A → wide margin.

### Transformer — Myrra 74001, E16 (`datasheets/myrra_serie74.pdf`, p.32)
Chosen off-the-shelf, **explicitly cross-referenced by Myrra to the "ST Viper series"** and carrying an
auxiliary winding (many off-shelf flybacks lack one).

| Winding | Pins | Turns | Value |
|---|---|---|---|
| Primary | 4–6 | 138 | Lp = **3.0 mH** ±10%, Ip 0.35 A, VOR 60–120 V |
| Aux | 1–2 | 20 | 8–16 V |
| Secondary (5 V) | 9–10 | 8 | 1.2 A |

- Np:Ns = 138/8 = **17.25**; Np:Naux = 138/20 = 6.9.
- Reinforced insulation, **creepage ≥ 6 mm**, 4 kV dielectric, UL Class-B system. 230 VAC-safe.

### Aux/VDD sanity check (why 74001 fits the VIPer06)
Vaux ≈ (Naux/Ns)·Vout = (20/8)·5 = 12.5 V; minus D3 (BAT46, ~0.3 V) → **VDD ≈ 12.2 V**.

| VIPer06 VDD threshold | Spec | 12.2 V verdict |
|---|---|---|
| VDDon (startup) | 12–14 V | started by HV source; aux then holds it |
| VDDCSon (HV-gen shuts off above) | 9.5–11.5 V | 12.2 > 11.5 → HV gen off (efficient) ✓ |
| VDDoff (UVLO) | 7–9 V | 12.2 ≫ 9 → no dropout ✓ |
| VDDclamp | 23.5 V | 12.2 ≪ 23.5 ✓ |

---

## 4. Design calculations (230 VAC nominal, Pout 2.5 W, η≈0.7 → Pin≈3.6 W)

- HV bus: 230·√2 ≈ **325 V** (max 265·√2 ≈ 375 V).
- Reflected voltage VOR = 17.25·(5 + 0.45) ≈ **94 V** (within the transformer's 60–120 V spec).
- Peak drain V ≈ 375 + 94 + clamp spike ≈ 550 V ≪ 800 V rating ✓.
- Peak primary current (DCM): Ipk = √(2·Pin/(Lp·fsw)) = √(2·3.6 / (3.0e-3·115e3)) ≈ **0.14 A**
  (< 0.35 A saturation, < 0.35 A Idlim) ✓. On-time ≈ 1.3 µs, reset ≈ 4.6 µs → DCM with dead-time.
- Output divider (TS432, Vref 2.495 V): R6=R7=10 kΩ → Vout = 2·2.495 = **4.99 V** ✓.
- HV bleeder R3 220 k across 6.6 µF bulk → τ ≈ 1.45 s (caps safe a few seconds after unplug).

*The passive values for the RCD clamp (R2/C3), compensation (R5/C6/C7, C12) and current limit (R4)
are taken from the proven AN4410 reference; because Lp/turns differ slightly, minor bench tuning of
the clamp and loop compensation may be needed on first prototypes.*

---

## 5. Netlist (22 nets)

Primary (mains-referenced / **hazardous**): `ACL ACL_F ACL_R ACN HVDC HV PGND DRAIN CLAMP AUX VDDF VDD COMP COMPX LIM`
Secondary (isolated / safe): `SEC VO_R VOUT SGND FBMID FBK OPTOA`

Full pin-level netlist is generated from `tools/design.py`; run `./venv/bin/python tools/design.py`.

---

## 6. Protection & safety features

- **F1** 500 mA slow-blow fuse — fault current interruption.
- **RV1** S14K275 MOV — mains surge clamp.
- **R1** 10 Ω 1 W flameproof — inrush limit + fusible backup.
- **R3** 220 k bleeder — discharges 325 V bulk caps on unplug.
- **T1** reinforced isolation (≥6 mm, 4 kV) + **C11** Y2 cap across the barrier.
- **Isolation barrier**: all primary copper ≥ 6 mm from all secondary copper; milled slots in the
  barrier gaps; hazard silkscreen; enforced by `psu_5v_flyback.kicad_dru`.
- VIPer06 internal: cycle-by-cycle current limit, soft-start, thermal shutdown, auto-restart,
  overload & open-loop-failure protection.

---

## 7. PCB

- 2-layer FR-4, **93 × 48.5 mm** (functional placement; can be compacted in KiCad — a hand-optimised
  double-sided layout like the eval board reaches ~40 × 30 mm).
- Primary (mains) parts left of barrier, secondary right, T1 / opto / Y-cap bridging.
- Ground pours: **PGND** (primary) and **SGND** (secondary), both layers.
- Screw terminals for AC-in (J1) and 5 V-out (J2).
- **Routing is intentionally left as ratsnest** (unrouted power/signal). Blind auto-routing of a mains
  board without visual DRC feedback is unsafe; routing is to be completed in KiCad where DRC + the
  6 mm rule guard every track.

---

## 8. Files

```
hardware/psu_5v_flyback.kicad_pro   project + Primary/Secondary net classes
hardware/psu_5v_flyback.kicad_sch   schematic (37 symbols, net-label connectivity)
hardware/psu_5v_flyback.kicad_pcb   board (37 footprints placed + net-assigned + 2 GND pours)
hardware/psu_5v_flyback.kicad_dru   custom DRC: ≥6 mm primary↔secondary isolation
hardware/bom.csv                    bill of materials
tools/design.py                     single source of truth (netlist + placement)
tools/gen_*.py, validate.py         generators + validator
build.sh                            regenerate everything and validate
datasheets/                         AN4410, VIPer06, Myrra series
```

## 9. Verification done (no KiCad available here)

`tools/validate.py` (run via `build.sh`) confirms, without KiCad:
1. both files parse through kiutils (⇒ KiCad-loadable format, v20211014);
2. no single-pin nets;
3. a net label sits **exactly** on every one of the 88 schematic pin tips (connectivity);
4. every PCB pad net matches `design.py`;
5. **min primary↔secondary copper gap = 6.02 mm ≥ 6 mm**;
6. no footprint courtyard overlaps; all parts inside the board.

## 10. Limitations / what the user must still do

- **Open in KiCad 7/8/9 and run ERC + DRC.** KiCad could not be installed here (no sudo), so the
  files were validated structurally, not opened. Report any load errors — they'll be fixed.
- **Finish routing** (power + signal) in KiCad; GND pours + ratsnest + the 6 mm DRU rule are in place.
- **Verify these against datasheets before ordering the PCB:** the Myrra 74001 footprint pin geometry
  (row spacing taken as 12.2 mm; drill 1.1 mm) and the RMB6S bridge (MBS) pad layout/pin order.
- **Bench-tune** clamp (R2/C3) and loop compensation on first prototypes.
- This is a **non-earth-referenced SMPS**: keep it fully enclosed; treat the whole primary side as live
  during test (use an isolation transformer on the bench).
