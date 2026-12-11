# SeqGen16 enclosure generator for FreeCAD 1.x (tested with 1.1.1).
#
# Run:  "C:\Program Files\FreeCAD 1.1\bin\freecadcmd.exe" enclosure\make_enclosure.py
#   or: FreeCAD GUI -> Macro -> Execute macro... (this file)
#
# Output (next to this script): seqgen16_case.FCStd, *_base/*_lid .step and .stl.
# Optional: put the board model exported by
#   kicad-cli pcb export step --subst-models -f -o enclosure\pcb.step pcb\seqgen16\seqgen16.kicad_pcb
# next to this script - it is then placed in the .FCStd and checked for collisions.
#
# Coordinates: X = board x (mm from left edge), Y = 80 - board y (board top edge
# = +Y, back of the case), Z = 0 at the bottom of the base. All board positions
# below are taken from seqgen16.kicad_pcb (mm from the top-left board corner).
#
# Two-part case split at the PCB top surface:
#   base - floor, walls up to the PCB top, 4 standoffs, screws from below,
#   lid  - walls with bottom-open notches for USB-C / J3 / J4 / J5 / J6 (the
#          right-angle header pins stick out through the walls), pillars that
#          clamp the PCB, M3 heat-set inserts, openings for JP3, RESET, TX/RX/PWR LEDs
#          and the user LEDs LED1/LED2 (D22/D23), opaque shrouds around the LED light
#          paths (no cross-talk between neighbouring LEDs),
#   inlays - "SeqGen16" title and the IXCOM logo (as on the PCB) for a second
#          print colour: pockets in the lid top, inlay pieces smaller by INLAY_CLEAR
#          per side, flush with the top when pressed in (glue if loose).
#   light pipes - 3 round rods (TX/RX/PWR) + 2 flat bars (LED1/LED2, only 1.9 mm
#          apart), print in clear PETG / resin; they carry the LED light to the lid
#          top; pushed in from inside, the step at the lid underside stops them, the
#          LED below keeps them in place.
#          JTAG (J2) and JP1/JP2 are reached with the lid off.

import os
import FreeCAD as App
import Part

V = App.Vector

# ---------------------------------------------------------------- parameters
BOARD = 80.0          # PCB is 80 x 80 mm
PCB_T = 1.6
GAP = 0.5             # PCB edge to inner wall
WALL = 2.0
FLOOR = 2.0
STANDOFF = 5.0        # PCB bottom above floor (THT pin tails ~3 mm)
LID_CLEAR = 11.0      # PCB top to lid underside (headers + jumper caps ~9 mm)
LID_T = 2.0
R_OUT = 3.0           # outer corner radius
R_IN = 1.0
R_EDGE = 1.5          # rounding of the top (lid) and bottom (base) outer edges

HOLES = [(4.0, 4.0), (76.0, 4.0), (4.0, 76.0), (76.0, 76.0)]   # M3, board coords
POST_D = 7.0          # base standoff diameter
PILLAR_D = 8.0        # lid pillar diameter (wall around the insert)
SCREW_D = 3.4         # M3 clearance
HEAD_D = 6.5          # counterbore for M3 DIN912 / ISO7380 head
HEAD_H = 3.2
INSERT_D = 4.0        # hole for an M3 heat-set insert (OD ~4.6-5, length <= 5.7)
INSERT_H = 8.0

ENGRAVE = 0.6         # label depth on the lid top
LINE_W = 0.8          # engraved CH0..CH15 line width
LINE_GAP = 1.2        # gap between the line ends and the labels
# recesses on the lid top for pin-out stickers, one per connector, case X/Y
# (x0, y0, x1, y1); J3/J4/J5 stickers line up with the header pins
STICKERS = [
    ("OUT J3", 56.0, 30.5, 69.0, 71.5),       # 13 x 41 mm, CH0 (top) .. CH15
    ("BASE_CLK J4", 56.0, 19.9, 69.0, 25.5),  # 13 x 5.6 mm
    ("SYNC J5", 56.0, 11.5, 69.0, 17.0),      # 13 x 5.5 mm (vents end at Y 9)
    ("PROTO J6", 25.5, 66.5, 44.5, 78.5),     # 19 x 12 mm
]
STICKER_DEPTH = 0.5
STICKER_R = 1.5
FONT = r"C:\Windows\Fonts\arialbd.ttf"

# coloured inlays (second print): title + IXCOM logo
INLAY_DEPTH = 1.0     # pocket depth = inlay thickness (flush with the lid top)
INLAY_CLEAR = 0.1     # gap per side between pocket and inlay
TITLE = ("SeqGen16", 33.0, 35.5, 7.5, 90.0)   # text, case X, Y, font size, rotation CCW
LOGO_POS = (47.5, 35.5)                        # case X, Y of the logo centre
LOGO_SCALE = 2.8                               # PCB logo is 14 x 3.5 mm
LOGO_ROT = 90.0                                # degrees CCW (reads bottom to top, like the title)
LOGO_MIN_W = 1.0                               # minimum stroke width on the lid
# IXCOM logo = footprint LOGO1 (seqgen16:IXCOM_Logo) silkscreen, KiCad coords (y down), stroke width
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
LOGO_CIRCLES = [  # centre, radius, width; small ones become filled dots
    ((-5.255946, -0.079276), 0.237825, 0.206115),
    ((-4.225369, -0.745187), 0.237826, 0.206115),
    ((-4.225369, 0.665911), 0.237826, 0.206115),
    ((3.828992, -0.063421), 0.840317, 0.412231),
]

# derived Z levels
Z_PCB_BOT = FLOOR + STANDOFF
Z_PCB_TOP = Z_PCB_BOT + PCB_T          # split plane base / lid
Z_LID_IN = Z_PCB_TOP + LID_CLEAR
Z_TOP = Z_LID_IN + LID_T

LO = -GAP - WALL                       # outer extent
HI = BOARD + GAP + WALL
IN_LO = -GAP
IN_HI = BOARD + GAP


def fy(by):
    """board y (down) -> case Y (up)"""
    return BOARD - by


def box(x0, y0, z0, x1, y1, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def rbox(x0, y0, z0, x1, y1, z1, r):
    """box with rounded vertical edges"""
    b = box(x0, y0, z0, x1, y1, z1)
    edges = [e for e in b.Edges
             if abs(e.Vertexes[0].Point.z - e.Vertexes[1].Point.z) > 1e-6]
    return b.makeFillet(r, edges)


def round_face_edges(shape, z, r):
    """fillet all edges lying in the plane z (outer perimeter of a block)"""
    edges = [e for e in shape.Edges
             if abs(e.BoundBox.ZMin - z) < 1e-6 and abs(e.BoundBox.ZMax - z) < 1e-6]
    return shape.makeFillet(r, edges)


def cbox(x, y, z0, z1, size):
    """box centred on (x, y) with size (dx, dy)"""
    return box(x - size[0] / 2, y - size[1] / 2, z0, x + size[0] / 2, y + size[1] / 2, z1)


def cyl(x, y, z0, z1, d):
    return Part.makeCylinder(d / 2.0, z1 - z0, V(x, y, z0))


def text_faces(s, x, y, size, align="center", rot=0.0, z=0.0, poly=False):
    """planar faces of a text at height z; None if the font is missing"""
    if not os.path.exists(FONT):
        return None
    chars = Part.makeWireString(s, FONT, size, 0)
    faces = []
    for wires in chars:
        if wires:
            if poly:                      # outlines as fine polygons: fast, robust 2D offset
                wires = [Part.makePolygon(w.discretize(Deflection=0.02) + [w.discretize(Deflection=0.02)[0]])
                         for w in wires]
            faces.append(Part.makeFace(wires, "Part::FaceMakerBullseye"))
    sh = Part.makeCompound(faces)
    if rot:
        sh.rotate(V(0, 0, 0), V(0, 0, 1), rot)   # degrees, counter-clockwise
    bb = sh.BoundBox
    dx = {"left": -bb.XMin, "center": -(bb.XMin + bb.XMax) / 2,
          "right": -bb.XMax}[align]
    sh.translate(V(x + dx, y - (bb.YMin + bb.YMax) / 2, z))
    return sh


def text(s, x, y, size, align="center", rot=0.0):
    """engraving tool for a label on the lid top; None if the font is missing"""
    sh = text_faces(s, x, y, size, align, rot, Z_TOP - ENGRAVE)
    return None if sh is None else sh.extrude(V(0, 0, ENGRAVE + 1.0))


def line_stroke(a, b, w, z0, h):
    """solid of a straight stroke a-b, width w, round caps, from z0 up by h"""
    a, b = V(a.x, a.y, z0), V(b.x, b.y, z0)
    d = b - a
    n = V(-d.y, d.x, 0).normalize() * (w / 2.0)
    rect = Part.Face(Part.makePolygon([a + n, b + n, b - n, a - n, a + n])).extrude(V(0, 0, h))
    return [rect, Part.makeCylinder(w / 2.0, h, a), Part.makeCylinder(w / 2.0, h, b)]


def logo_solid(shrink, z0, h):
    """IXCOM logo as one solid (several lumps) from z0 up by h, strokes narrowed by 2 * shrink"""
    k = LOGO_SCALE

    def p(pt):          # KiCad (y down) -> logo plane (y up), scaled
        return V(pt[0] * k, -pt[1] * k, 0)

    def w(width):
        return max(width * k, LOGO_MIN_W) - 2 * shrink
    parts = []
    for a, b, width in LOGO_LINES:
        parts += line_stroke(p(a), p(b), w(width), z0, h)
    for a, m, b, width in LOGO_ARCS:
        pts = Part.Arc(p(a), p(m), p(b)).toShape().discretize(13)
        for i in range(12):
            parts += line_stroke(pts[i], pts[i + 1], w(width), z0, h)
    for c, r, width in LOGO_CIRCLES:
        ww = w(width)
        ro, ri = r * k + ww / 2, r * k - ww / 2
        cc = V(p(c).x, p(c).y, z0)
        ring = Part.makeCylinder(ro, h, cc)
        if ri > 0.4:                      # ring; small circles -> filled dots
            ring = ring.cut(Part.makeCylinder(ri, h + 2, cc - V(0, 0, 1)))
        parts.append(ring)
    sh = parts[0].fuse(parts[1:]).removeSplitter()
    sh.rotate(V(0, 0, 0), V(0, 0, 1), LOGO_ROT)
    bb = sh.BoundBox
    sh.translate(V(LOGO_POS[0] - (bb.XMin + bb.XMax) / 2, LOGO_POS[1] - (bb.YMin + bb.YMax) / 2, 0))
    return sh


def inlay_solids(shrink, z0, h):
    """title letters + logo as solids from z0 up by h (shrink > 0: inlay pieces, 0: pockets)"""
    t, x, y, size, rot = TITLE
    title = text_faces(t, x, y, size, "center", rot, z0, poly=True)
    out = []
    if title is not None:
        for f in title.Faces:
            if shrink:
                f = f.makeOffset2D(-shrink)
            out.append(f.extrude(V(0, 0, h)))
    out += list(logo_solid(shrink, z0, h).Solids)
    return out


# ---------------------------------------------------------------- features
# USB-C J1 (USB4105, top mount): centre board y 20.0, mouth centre ~1.6 mm above PCB.
USB_Y = fy(20.0)
USB_ZC = Z_PCB_TOP + 1.63
USB_W, USB_H = 13.0, 7.0               # room for the cable overmold

# right-angle header notches: housing + mating female housing + clearance
NOTCH_H = 5.9                          # 2-row housing is 5.08 mm tall
J3_Y = (fy(50.3), fy(7.8))             # CH0..15, board y 7.8..50.3
J45_Y = (fy(69.75), fy(53.8))          # J4 CLK + J5 SYNC (one notch)
J6_X = (26.3, 43.4)                    # tester connector, top edge

# lid openings (board coords)
JP3 = (48.82, 5.27, 5.0, 7.6)          # I2C pull-up jumper
RESET = (6.92, 39.25)                  # SW1 PTS645, actuator 4.3 mm above PCB
RESET_HOLE = 3.0
LED_HOLES = [(6.9, 9.8), (7.0, 12.7), (7.14, 70.4)]   # TX (D1), RX (D2), PWR (D21), 0603
LED_HOLE_D = 2.0       # hole in the lid skin (light pipe tip)
LED_H = 0.8            # 0603 LED height above the PCB
PIPE_TIP_D = 1.9       # light pipe tip through the lid skin, flush with the top
PIPE_D = 2.2           # light pipe body (step under the lid skin = stop)
PIPE_GAP = 0.3         # light pipe bottom above the LED
BORE_D = 2.4           # shroud bore
SHROUD_D = 3.4         # shroud outer diameter (TX/RX 2.9 mm apart -> one block, 0.5 mm wall)
SHROUD_GAP = 0.4       # shroud bottom above the LED top
# user LEDs LED1 (D22, FPGA pin 132) / LED2 (D23, pin 134): 0603 lying along X,
# only 1.9 mm apart in Y -> flat rectangular light pipes, one shroud block
USER_LEDS = [(7.1, 52.6), (7.1, 54.5)]
UPIPE = (1.8, 1.1)     # pipe body X x Y (step under the lid skin = stop)
UTIP = (1.5, 0.8)      # pipe tip through the lid skin, flush with the top
UHOLE = (1.6, 0.9)     # opening in the lid skin
UBORE = (2.0, 1.3)     # shroud bores, wall between them 1.9 - 1.3 = 0.6 mm
USHROUD_WALL = 0.5     # outer wall of the shroud block

VENT_X = [32 + 4 * i for i in range(9)]   # vents over the VCCB/PVCC LDOs
VENT_Y = (fy(79.0), fy(71.0))
VENT_W = 1.6


def make_base():
    s = round_face_edges(rbox(LO, LO, 0, HI, HI, Z_PCB_TOP, R_OUT), 0.0, R_EDGE)
    s = s.cut(rbox(IN_LO, IN_LO, FLOOR, IN_HI, IN_HI, Z_TOP, R_IN))
    for bx, by in HOLES:
        s = s.fuse(cyl(bx, fy(by), FLOOR - 0.1, Z_PCB_BOT, POST_D))
    for bx, by in HOLES:
        x, y = bx, fy(by)
        s = s.cut(cyl(x, y, -1, Z_PCB_BOT + 1, SCREW_D))
        s = s.cut(cyl(x, y, -1, HEAD_H, HEAD_D))
    # USB-C notch (lower half)
    s = s.cut(box(LO - 1, USB_Y - USB_W / 2, USB_ZC - USB_H / 2,
                  IN_LO + 0.1, USB_Y + USB_W / 2, Z_TOP))
    for x in VENT_X:
        s = s.cut(rbox(x - VENT_W / 2, VENT_Y[0], -1, x + VENT_W / 2, VENT_Y[1],
                       FLOOR + 1, VENT_W / 2 - 0.01))
    return s.removeSplitter()


def make_lid():
    s = round_face_edges(rbox(LO, LO, Z_PCB_TOP, HI, HI, Z_TOP, R_OUT), Z_TOP, R_EDGE)
    s = s.cut(rbox(IN_LO, IN_LO, Z_PCB_TOP - 1, IN_HI, IN_HI, Z_LID_IN, R_IN))
    # pillars clamp the PCB around the mounting holes
    for bx, by in HOLES:
        s = s.fuse(cyl(bx, fy(by), Z_PCB_TOP, Z_LID_IN + 0.1, PILLAR_D))
    # reset guide tube
    rx, ry = RESET[0], fy(RESET[1])
    s = s.fuse(cyl(rx, ry, Z_PCB_TOP + 4.3 + 1.0, Z_LID_IN + 0.1, RESET_HOLE + 2.5))
    # LED light-pipe shrouds (opaque tubes down to just above the LEDs)
    z_sh = Z_PCB_TOP + LED_H + SHROUD_GAP
    for bx, by in LED_HOLES:
        s = s.fuse(cyl(bx, fy(by), z_sh, Z_LID_IN + 0.1, SHROUD_D))
    for bx, by in LED_HOLES:
        s = s.cut(cyl(bx, fy(by), Z_PCB_TOP, Z_LID_IN, BORE_D))
    ux = [x for x, _ in USER_LEDS]
    uy = [fy(y) for _, y in USER_LEDS]
    s = s.fuse(rbox(min(ux) - UBORE[0] / 2 - USHROUD_WALL, min(uy) - UBORE[1] / 2 - USHROUD_WALL, z_sh,
                    max(ux) + UBORE[0] / 2 + USHROUD_WALL, max(uy) + UBORE[1] / 2 + USHROUD_WALL,
                    Z_LID_IN + 0.1, 0.5))
    for bx, by in USER_LEDS:
        s = s.cut(cbox(bx, fy(by), Z_PCB_TOP, Z_LID_IN, UBORE))
    for bx, by in HOLES:
        s = s.cut(cyl(bx, fy(by), Z_PCB_TOP - 1, Z_PCB_TOP + INSERT_H, INSERT_D))
    zb = Z_PCB_TOP - 1
    # wall notches, open at the bottom
    s = s.cut(box(LO - 1, USB_Y - USB_W / 2, zb, IN_LO + 0.2,
                  USB_Y + USB_W / 2, USB_ZC + USB_H / 2))
    for y0, y1 in (J3_Y, J45_Y):
        s = s.cut(box(IN_HI - 0.2, y0, zb, HI + 1, y1, Z_PCB_TOP + NOTCH_H))
    s = s.cut(box(J6_X[0], IN_HI - 0.2, zb, J6_X[1], HI + 1, Z_PCB_TOP + NOTCH_H))
    # top openings
    cx, cy, w, h = JP3
    s = s.cut(rbox(cx - w / 2, fy(cy) - h / 2, Z_LID_IN - 1,
                   cx + w / 2, fy(cy) + h / 2, Z_TOP + 1, 0.8))
    s = s.cut(cyl(rx, ry, Z_PCB_TOP + 1, Z_TOP + 1, RESET_HOLE))
    for bx, by in LED_HOLES:
        s = s.cut(cyl(bx, fy(by), Z_LID_IN - 1, Z_TOP + 1, LED_HOLE_D))
    for bx, by in USER_LEDS:
        s = s.cut(cbox(bx, fy(by), Z_LID_IN - 1, Z_TOP + 1, UHOLE))
    for x in VENT_X:
        s = s.cut(rbox(x - VENT_W / 2, VENT_Y[0], Z_LID_IN - 1, x + VENT_W / 2,
                       VENT_Y[1], Z_TOP + 1, VENT_W / 2 - 0.01))
    # pockets for the coloured inlays (title + logo)
    tools = inlay_solids(0.0, Z_TOP - INLAY_DEPTH, INLAY_DEPTH + 1.0)
    s = s.cut(Part.makeCompound(tools))                 # one boolean for all pockets
    # sticker recesses
    for _, x0, y0, x1, y1 in STICKERS:
        s = s.cut(rbox(x0, y0, Z_TOP - STICKER_DEPTH, x1, y1, Z_TOP + 1, STICKER_R))
    # labels
    labels = [
        ("TX", 10.0, fy(9.8), 2.2, "left"),
        ("RX", 10.0, fy(12.7), 2.2, "left"),
        ("RESET", 10.0, ry, 2.5, "left"),
        ("PWR", 10.0, fy(70.4), 2.5, "left"),
        ("LED1/2", 10.0, fy((USER_LEDS[0][1] + USER_LEDS[1][1]) / 2), 2.2, "left"),  # LED1 = rear hole
        ("I2C PU", JP3[0] + 4.0, fy(JP3[1]), 2.5, "left"),
        ("PROTO", sum(J6_X) / 2, 63.5, 3.0, "center"),
        ("CH0", 78.5, fy(10.0), 2.5, "right"),
        ("CH15", 78.5, fy(48.1), 2.5, "right"),
        ("CLK", 78.5, fy(57.3), 2.5, "right"),
        ("SYNC", 78.5, fy(66.3), 2.5, "right"),
    ]
    tools = {}
    for t, x, y, size, al in labels:
        tool = text(t, x, y, size, al)
        if tool is not None:
            tools[t] = tool
            s = s.cut(tool)
    # J3 bracket: engraved line from below "CH0" to above "CH15",
    # centred under the "CH0" label
    if "CH0" in tools and "CH15" in tools:
        b0, b15 = tools["CH0"].BoundBox, tools["CH15"].BoundBox
        lx = (b0.XMin + b0.XMax) / 2
        y_top, y_bot = b0.YMin - LINE_GAP, b15.YMax + LINE_GAP
        s = s.cut(rbox(lx - LINE_W / 2, y_bot, Z_TOP - ENGRAVE,
                       lx + LINE_W / 2, y_top, Z_TOP + 1, LINE_W / 2 - 0.01))
    return s.removeSplitter()


def make_inlays():
    """title and logo pieces in their assembled position (print top face down)"""
    out = inlay_solids(INLAY_CLEAR, Z_TOP - INLAY_DEPTH, INLAY_DEPTH)
    for k, sol in enumerate(out):
        if not sol.isValid():
            print("  inlay piece %d invalid, volume %.2f" % (k, sol.Volume))
    return Part.makeCompound(out)


def make_lightpipes():
    """5 light pipes in their assembled position (print upright, tip up)"""
    out = []
    for bx, by in LED_HOLES:
        x, y = bx, fy(by)
        body = cyl(x, y, Z_PCB_TOP + LED_H + PIPE_GAP, Z_LID_IN, PIPE_D)
        tip = cyl(x, y, Z_LID_IN - 0.01, Z_TOP, PIPE_TIP_D)
        out.append(body.fuse(tip).removeSplitter())
    for bx, by in USER_LEDS:
        x, y = bx, fy(by)
        body = cbox(x, y, Z_PCB_TOP + LED_H + PIPE_GAP, Z_LID_IN, UPIPE)
        tip = cbox(x, y, Z_LID_IN - 0.01, Z_TOP, UTIP)
        out.append(body.fuse(tip).removeSplitter())
    return Part.makeCompound(out)


def load_pcb(here):
    """board STEP from kicad-cli, moved into case coordinates"""
    path = os.path.join(here, "pcb.step")
    if not os.path.exists(path):
        return None
    sh = Part.read(path)
    # kicad-cli: X = page x, Y = -page y, Z = 0 at the PCB bottom
    # board outline: page (108.5, 65.0) .. (188.5, 145.0)
    sh.translate(V(-108.5, 145.0, Z_PCB_BOT))
    return sh


def main():
    import time
    t0 = time.time()
    try:
        here = os.path.dirname(os.path.abspath(__file__))
    except NameError:
        here = os.getcwd()
    base = make_base()
    print("base %.1f s" % (time.time() - t0))
    lid = make_lid()
    print("lid %.1f s" % (time.time() - t0))
    pipes = make_lightpipes()
    inlays = make_inlays()
    print("inlays %.1f s" % (time.time() - t0))

    doc = App.newDocument("seqgen16_case")
    ob = doc.addObject("Part::Feature", "Base")
    ob.Shape = base
    ol = doc.addObject("Part::Feature", "Lid")
    ol.Shape = lid
    oq = doc.addObject("Part::Feature", "LightPipes")
    oq.Shape = pipes
    oi = doc.addObject("Part::Feature", "Inlays")
    oi.Shape = inlays
    pcb = load_pcb(here)
    if pcb is not None:
        op = doc.addObject("Part::Feature", "PCB")
        op.Shape = pcb
        bb = pcb.BoundBox
        print("PCB bbox: X %.2f..%.2f  Y %.2f..%.2f  Z %.2f..%.2f"
              % (bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax))
        for name, part in (("base", base), ("lid", lid), ("lightpipes", pipes)):
            vol = 0.0
            for sol in pcb.Solids:
                if sol.BoundBox.intersect(part.BoundBox):
                    c = part.common(sol)
                    if c.Volume > 1e-3:
                        vol += c.Volume
                        cb = c.BoundBox
                        print("  collision %s: %.3f mm3 at X %.1f..%.1f Y %.1f..%.1f Z %.1f..%.1f"
                              % (name, c.Volume, cb.XMin, cb.XMax, cb.YMin, cb.YMax,
                                 cb.ZMin, cb.ZMax))
            print("collision volume PCB / %s: %.3f mm3" % (name, vol))
    doc.recompute()
    doc.saveAs(os.path.join(here, "seqgen16_case.FCStd"))
    print("light pipes / lid overlap: %.3f mm3" % pipes.common(lid).Volume)
    print("inlays / lid overlap: %.3f mm3, inlay pieces: %d" % (inlays.common(lid).Volume, len(inlays.Solids)))
    for name, sh in (("base", base), ("lid", lid), ("lightpipes", pipes), ("inlays", inlays)):
        sh.exportStep(os.path.join(here, "seqgen16_case_%s.step" % name))
        mesh = sh.tessellate(0.02)
        import Mesh
        Mesh.Mesh(mesh).write(os.path.join(here, "seqgen16_case_%s.stl" % name))
        print("%s: valid=%s volume=%.1f cm3 bbox Z %.1f..%.1f"
              % (name, sh.isValid(), sh.Volume / 1000.0, sh.BoundBox.ZMin, sh.BoundBox.ZMax))
    print("outer size %.1f x %.1f x %.1f mm" % (HI - LO, HI - LO, Z_TOP))


main()
