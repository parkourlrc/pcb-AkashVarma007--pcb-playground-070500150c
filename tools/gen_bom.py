"""Emit hardware/bom.csv grouped by identical (value, MPN, footprint)."""
import csv, os
from collections import defaultdict
import design as D

HW = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "hardware"))

def natural(ref):
    import re
    m = re.match(r"([A-Za-z]+)(\d+)", ref)
    return (m.group(1), int(m.group(2))) if m else (ref, 0)

def build():
    groups = defaultdict(list)
    meta = {}
    for c in D.COMPONENTS:
        key = (c["value"], c["mpn"], c["fp"], c["desc"])
        groups[key].append(c["ref"])
        meta[key] = c
    rows = []
    for key, refs in groups.items():
        value, mpn, fp, desc = key
        refs_sorted = sorted(refs, key=natural)
        side = "primary/MAINS" if any(D.net_side(n) == "primary"
                                      for n in meta[key]["pins"].values()) else "secondary"
        rows.append([len(refs), " ".join(refs_sorted), value, desc, mpn, fp, side])
    rows.sort(key=lambda r: natural(r[1].split()[0]))
    out = os.path.join(HW, "bom.csv")
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Qty", "References", "Value", "Description", "MPN", "Footprint", "Side"])
        w.writerows(rows)
    return len(rows), sum(r[0] for r in rows)

if __name__ == "__main__":
    lines, total = build()
    print(f"wrote bom.csv: {lines} line items, {total} components")
