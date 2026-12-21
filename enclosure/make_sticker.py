# Sticker for the lid top of the SeqGen16 case (field STICKER in make_enclosure.py).
#
# Run:  python enclosure\make_sticker.py      (Python 3, PDF needs Microsoft Edge)
# Output (scale 1:1): seqgen16_sticker.svg, seqgen16_sticker.pdf (one sticker, page = sticker)
# and seqgen16_sticker_a4.pdf (6 stickers with cut marks) - print at 100 %, no "fit to page".
#
# Coordinates = case coordinates of make_enclosure.py (X right, Y up, mm), so labels
# line up with the pins, LEDs and holes around the field. Positions come from
# seqgen16.kicad_pcb - after moving parts on the board update them here as well.

import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

FIELD = (11.0, 11.0, 79.0, 69.0)      # = STICKER in make_enclosure.py
CLEAR = 0.25                          # sticker smaller than the field, per side
X0, Y0, X1, Y1 = FIELD[0] + CLEAR, FIELD[1] + CLEAR, FIELD[2] - CLEAR, FIELD[3] - CLEAR
W, H = X1 - X0, Y1 - Y0               # 67.5 x 57.5 mm
R = 1.75
INK, ACCENT = "#111111", "#0b4f7d"

# connectors / LEDs, case X/Y
J3_Y0, PITCH = 70.0, 2.54             # CH0 pin; CH15 is the lowest one
J4_Y = (24.0, 21.46)                  # BASE_CLK, both pins the same signal
J5_Y = (15.0, 12.46)                  # SYNC, both pins the same signal
J6_X0 = 28.5                          # pin 1 column
# right-angle header: pads far from the board edge (odd pins) = upper pin row
J6_UP = ["PVCC", "SCK", "MOSI", "CS", "SDA", "TX"]
J6_LOW = ["GND", "GND", "MISO", "GND", "SCL", "RX"]
JP3_X = 48.82
# hole centre, label height on the sticker (TX, RX, PWR moved into the field)
LEFT = [("TX", 6.9, 70.2, 67.3), ("RX", 7.0, 67.3, 64.9), ("RESET", 6.92, 40.75, 40.75),
        ("LED1", 7.1, 27.4, 27.4), ("LED2", 7.1, 22.9, 22.9), ("PWR", 7.14, 9.6, 12.9)]
USB_Y = 60.0

# IXCOM logo = footprint LOGO1 silkscreen, KiCad coords (y down), stroke width
LOGO_LINES = [
    ((-6.84145, -1.331824), (-6.84145, 1.331823), 0.3171),
    ((-6.6829, -0.745187), (-4.574179, -0.745187), 0.22197),
    ((-6.6829, -0.079276), (-5.604757, -0.079276), 0.22197),
    ((-6.6829, 0.665911), (-4.574179, 0.665911), 0.22197),
    ((-6.429219, -1.744055), (-3.670442, -1.744055), 0.3171),
    ((-6.429219, 1.744054), (-3.670442, 1.744054), 0.3171),
    ((-3.258211, -1.331824), (-3.258211, 1.331823), 0.3171),
    ((-2.164213, -0.903738), (-2.164213, 0.776896), 0.412231),
    ((-1.450737, -0.903738), (0.134767, 0.776896), 0.412231),
    ((0.134767, -0.903738), (-1.450737, 0.776896), 0.412231),
    ((5.255945, -0.903738), (6.112117, 0.396375), 0.412231),
    ((5.255945, 0.776896), (5.255945, -0.903738), 0.412231),
    ((6.112117, 0.396375), (6.968289, -0.903738), 0.412231),
    ((6.968289, -0.903738), (6.968289, 0.776896), 0.412231),
]
LOGO_ARCS = [   # start, mid, end, width
    ((-6.84145, -1.331824), (-6.72071, -1.623315), (-6.429219, -1.744055), 0.3171),
    ((-6.429219, 1.744054), (-6.72071, 1.623314), (-6.84145, 1.331823), 0.3171),
    ((-3.670442, -1.744055), (-3.378951, -1.623315), (-3.258211, -1.331824), 0.3171),
    ((-3.258211, 1.331823), (-3.378951, 1.623314), (-3.670442, 1.744054), 0.3171),
    ((2.173731, 0.476725), (0.689694, -0.063421), (2.173731, -0.603566), 0.412231),
]
LOGO_CIRCLES = [  # centre, radius, width
    ((-5.255946, -0.079276), 0.237825, 0.206115),
    ((-4.225369, -0.745187), 0.237826, 0.206115),
    ((-4.225369, 0.665911), 0.237826, 0.206115),
    ((3.828992, -0.063421), 0.840317, 0.412231),
]


def sx(x):
    return x - X0


def sy(y):
    return Y1 - y


def text(s, x, y, size, anchor="start", weight=700, fill=INK, rot=0):
    """text with its cap height centred on y (Arial: cap height 0.716 em)"""
    px, py = sx(x), sy(y)
    tr = f' transform="rotate({-rot} {px:.3f} {py:.3f})"' if rot else ""
    return (f'<text x="{px:.3f}" y="{py + 0.358 * size:.3f}" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{anchor}" fill="{fill}"{tr}>{s}</text>')


def line(pts, w=0.2, color=INK):
    p = " ".join(f"{sx(x):.3f},{sy(y):.3f}" for x, y in pts)
    return f'<polyline points="{p}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'


def tag(s, x, y, w, h, size, rot=0):
    """filled label, x/y = centre"""
    return (f'<rect x="{sx(x) - w / 2:.3f}" y="{sy(y) - h / 2:.3f}" width="{w}" height="{h}" rx="0.7" fill="{ACCENT}"/>'
            + text(s, x, y, size, "middle", 700, "#ffffff", rot))


def leader(x, y, tx, ty):
    """thin line from a label towards a target outside the sticker, ending 0.3 mm from the edge"""
    m = 0.3
    t = 1.0
    if tx < X0 + m:
        t = min(t, (X0 + m - x) / (tx - x))
    if tx > X1 - m:
        t = min(t, (X1 - m - x) / (tx - x))
    if ty > Y1 - m:
        t = min(t, (Y1 - m - y) / (ty - y))
    if ty < Y0 + m:
        t = min(t, (Y0 + m - y) / (ty - y))
    return line([(x, y), (x + t * (tx - x), y + t * (ty - y))])


def logo(cx, cy, k):
    out = [f'<g transform="translate({sx(cx):.3f} {sy(cy):.3f}) scale({k})" fill="none" stroke="{INK}" stroke-linecap="round">']
    for a, b, w in LOGO_LINES:
        out.append(f'<path d="M{a[0]} {a[1]}L{b[0]} {b[1]}" stroke-width="{w}"/>')
    for a, m, b, w in LOGO_ARCS:
        # circle through three points
        (ax, ay), (bx, by), (cx_, cy_) = a, m, b
        d = 2 * (ax * (by - cy_) + bx * (cy_ - ay) + cx_ * (ay - by))
        ux = ((ax**2 + ay**2) * (by - cy_) + (bx**2 + by**2) * (cy_ - ay) + (cx_**2 + cy_**2) * (ay - by)) / d
        uy = ((ax**2 + ay**2) * (cx_ - bx) + (bx**2 + by**2) * (ax - cx_) + (cx_**2 + cy_**2) * (bx - ax)) / d
        r = ((ax - ux)**2 + (ay - uy)**2) ** 0.5
        sweep = 1 if (bx - ax) * (cy_ - by) - (by - ay) * (cx_ - bx) > 0 else 0
        # two arcs through the middle point: no large-arc ambiguity
        out.append(f'<path d="M{ax} {ay}A{r} {r} 0 0 {sweep} {bx} {by}A{r} {r} 0 0 {sweep} {cx_} {cy_}" stroke-width="{w}"/>')
    for c, r, w in LOGO_CIRCLES:
        out.append(f'<circle cx="{c[0]}" cy="{c[1]}" r="{r}" stroke-width="{w}"/>')
    return "".join(out) + "</g>"


def artwork():
    o = [f'<rect x="0" y="0" width="{W}" height="{H}" rx="{R}" fill="#ffffff"/>']
    # left: LEDs, RESET, USB
    for s, hx, hy, ly in LEFT:
        o.append(leader(13.0, ly, hx, hy))
        o.append(text(s, 13.5, ly, 2.5))
    o.append(leader(13.0, USB_Y, 0.0, USB_Y))
    o.append(text("USB", 13.5, USB_Y, 2.5))
    # right: OUT; upper labels are squeezed because the CH0 pin lies above the field
    for i in range(16):
        pin = J3_Y0 - i * PITCH
        ly = min(pin, 67.4 - 2.107 * i) if i < 6 else pin
        o.append(text(f"CH{i}", 76.2, ly, 2.2, "end"))
        o.append(leader(76.6, ly, 81.0, pin))
    ya, yb = 68.2, J3_Y0 - 15 * PITCH - 0.8
    o.append(tag("OUT", 68.4, (ya + yb) / 2, 3.4, ya - yb, 2.6, 90))
    for s, ys, w in (("BASE CLK", J4_Y, 14.2), ("SYNC", J5_Y, 9.0)):
        ym = sum(ys) / 2
        o.append(tag(s, 76.2 - w / 2, ym, w, 3.4, 2.5))
        o.append(line([(78.4, ys[0]), (77.2, ys[0]), (77.2, ys[1]), (78.4, ys[1])]))
        o.append(line([(76.2, ym), (77.2, ym)]))
    # top: PROTO (J6), one column per pin pair
    for i, (u, l) in enumerate(zip(J6_UP, J6_LOW)):
        x = J6_X0 + i * PITCH
        o.append(line([(x, Y1 - 0.3), (x, Y1 - 0.8)]))
        o.append(text(u, x, 64.6, 1.8, "middle", rot=90))
        o.append(text(l, x, 58.6, 1.8, "middle", 400, rot=90))
    xa, xb = J6_X0 - 1.3, J6_X0 + 5 * PITCH + 1.3
    o.append(line([(xa, 61.6), (xb, 61.6)], 0.15))
    o.append(text("upper", xa - 0.5, 64.6, 1.7, "end", 400))
    o.append(text("lower", xa - 0.5, 58.6, 1.7, "end", 400))
    o.append(tag("PROTO", (xa + xb) / 2, 53.8, xb - xa, 3.2, 2.5))
    # JP3
    o.append(line([(JP3_X, Y1 - 0.3), (JP3_X, Y1 - 1.6)]))
    o.append(text("I2C PU", JP3_X, 65.6, 2.2, "middle"))
    o.append(text("jumper on =", JP3_X, 62.9, 1.6, "middle", 400))
    o.append(text("pull-ups 2k2", JP3_X, 60.9, 1.6, "middle", 400))
    # centre
    cx = 43.5
    o.append(text("SeqGen16", cx, 43.6, 7.4, "middle"))
    o.append(text("16-channel digital sequence generator", cx, 37.8, 2.05, "middle", 400))
    o.append(line([(26.0, 35.4), (61.0, 35.4)], 0.25, ACCENT))
    o.append(text("Outputs 1.8 – 5 V   |   Step 1 µs – 1 s", cx, 33.0, 2.05, "middle", 400))
    o.append(text("OUT, BASE CLK, SYNC:", cx, 28.6, 1.8, "middle", 700))
    o.append(text("upper pins = signal, lower pins = GND", cx, 26.2, 1.8, "middle", 400))
    o.append(logo(cx, 17.6, 1.75))
    return "\n".join(o)


STYLE = 'font-family="Arial, Helvetica, sans-serif"'


def svg_one():
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}" {STYLE}>\n'
            f'<title>SeqGen16 case sticker {W} x {H} mm</title>\n{artwork()}\n</svg>\n')


def svg_a4():
    """2 x 3 stickers with cut marks and a 50 mm check ruler"""
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297" {STYLE}>',
         f'<defs><g id="s">{artwork()}</g></defs>']
    gx, gy = 15.0, 18.0
    mx, my = (210 - 2 * W - gx) / 2, 30.0
    for j in range(3):
        for i in range(2):
            x, y = mx + i * (W + gx), my + j * (H + gy)
            o.append(f'<use href="#s" x="{x}" y="{y}"/>')
            for ex, dx in ((x, -1), (x + W, 1)):
                for ey, dy in ((y, -1), (y + H, 1)):
                    o.append(f'<path d="M{ex + dx} {ey}h{4 * dx}M{ex} {ey + dy}v{4 * dy}" stroke="#000" stroke-width="0.1"/>')
    y = 265
    o.append(f'<path d="M80 {y}h50M80 {y - 2}v4M130 {y - 2}v4" stroke="#000" stroke-width="0.2" fill="none"/>')
    o.append(f'<text x="105" y="{y + 6}" font-size="3" text-anchor="middle">50 mm - print at 100 % (no "fit to page")</text></svg>')
    return "\n".join(o)


def pdf(svg, w, h, path):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        page = Path(t) / "s.html"
        page.write_text(f'<!DOCTYPE html><meta charset="utf-8"><title>SeqGen16 sticker</title><style>@page{{size:{w}mm {h}mm;margin:0}}'
                        f'html,body{{margin:0}}svg{{display:block}}body{{height:{h - 0.1}mm;overflow:hidden}}</style>{svg}', encoding="utf-8")
        out = Path(t) / "s.pdf"
        subprocess.run([EDGE, "--headless", "--disable-gpu", f"--user-data-dir={t}\\p", "--no-pdf-header-footer",
                        f"--print-to-pdf={out}", page.as_uri()], check=True, capture_output=True, timeout=60)
        # msedge.exe returns before the PDF is written: wait until the file is complete
        for _ in range(150):
            if out.exists() and out.read_bytes().rstrip().endswith(b"%%EOF"):
                break
            time.sleep(0.2)
        path.write_bytes(out.read_bytes())


def main():
    (HERE / "seqgen16_sticker.svg").write_text(svg_one(), encoding="utf-8")
    if not os.path.exists(EDGE):
        sys.exit("Microsoft Edge not found - only the SVG was written")
    pdf(svg_one(), W, H, HERE / "seqgen16_sticker.pdf")
    pdf(svg_a4(), 210, 297, HERE / "seqgen16_sticker_a4.pdf")
    print(f"sticker {W} x {H} mm written")


if __name__ == "__main__":
    main()
