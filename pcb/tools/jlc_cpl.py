"""Convert a KiCad position file (CSV) to the JLCPCB CPL format.

KiCad header:  Ref,Val,Package,PosX,PosY,Rot,Side
JLCPCB header: Designator,Val,Package,Mid X,Mid Y,Rotation,Layer

Usage (from pcb/seqgen16, after running out.kicad_jobset):
    python ../tools/jlc_cpl.py
    python ../tools/jlc_cpl.py <kicad-pos.csv> <jlcpcb-cpl.csv>

Rotations are copied unchanged; check the part orientation in the JLCPCB
assembly preview before ordering.
"""
import csv
import sys

DEFAULT_IN = "production/jlcpcb/seqgen16-cpl-all-pos.csv"
DEFAULT_OUT = "production/jlcpcb/seqgen16-cpl.csv"


def convert(src, dst):
    with open(src, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    with open(dst, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Val", "Package", "Mid X", "Mid Y", "Rotation", "Layer"])
        for r in rows:
            side = r["Side"].strip().lower()
            w.writerow([
                r["Ref"], r["Val"], r["Package"],
                "%.4fmm" % float(r["PosX"]), "%.4fmm" % float(r["PosY"]),
                "%g" % (float(r["Rot"]) % 360),
                "Top" if side == "top" else "Bottom",
            ])
    return len(rows)


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_IN
    dst = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_OUT
    n = convert(src, dst)
    print("%d parts: %s -> %s" % (n, src, dst))
