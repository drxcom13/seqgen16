# SeqGen16 enclosure generator for FreeCAD 1.x (tested with 1.1.1).
#
# Run:  "C:\Program Files\FreeCAD 1.1\bin\freecadcmd.exe" enclosure\make_enclosure.py
#   or: FreeCAD GUI -> Macro -> Execute macro... (this file)
#
# Output (next to this script): seqgen16_case.FCStd, *.step (assembled position) and
# *.stl (print position: on the bed, lid top face down).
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
#          paths (no cross-talk between neighbouring LEDs); the top has no lettering, only
#          a thin frame groove marking the field for one printed sticker,
#   light pipes - 5 round rods (TX/RX/PWR/LED1/LED2), print in clear PETG / resin;
#          they carry the LED light to the lid top; pushed in from inside, the step at
#          the lid underside stops them, the LED below keeps them in place.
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
FOOT_D = 9.6          # wider standoff foot around the counterbore (1.55 mm wall; POST_D alone
FOOT_H = 4.4          # would leave 0.25 mm - not printable); foot top above the case bottom
INSERT_D = 4.0        # hole for an M3 heat-set insert (OD ~4.6-5, length <= 5.7)
INSERT_H = 8.0

# field for one sticker on the lid top (all labels are printed on the sticker):
# flat surface inside a thin frame groove. No deep recess: the lid is printed top
# face down, a 60 mm wide recess would be an unsupported bridge 0.5 mm above the bed.
STICKER = (11.0, 11.0, 79.0, 69.0)    # flat field, case X/Y (x0, y0, x1, y1): 68 x 58 mm
STICKER_R = 2.0       # field corner radius
FRAME_W = 0.8         # frame groove width (runs around the field)
FRAME_D = 0.4         # frame groove depth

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


def cyl(x, y, z0, z1, d):
    return Part.makeCylinder(d / 2.0, z1 - z0, V(x, y, z0))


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
LED_HOLES = [(6.9, 9.8), (7.0, 12.7), (7.14, 70.4),  # TX (D1), RX (D2), PWR (D21), 0603
             (7.1, 52.6), (7.1, 57.1)]                # LED1 (D22, pin 132), LED2 (D23, pin 134)
LED_HOLE_D = 2.0       # hole in the lid skin (light pipe tip)
LED_H = 0.8            # 0603 LED height above the PCB
PIPE_TIP_D = 1.9       # light pipe tip through the lid skin, flush with the top
PIPE_D = 2.2           # light pipe body (step under the lid skin = stop)
PIPE_GAP = 0.3         # light pipe bottom above the LED
BORE_D = 2.4           # shroud bore
SHROUD_D = 3.4         # shroud outer diameter (TX/RX 2.9 mm apart -> one block, 0.5 mm wall)
SHROUD_GAP = 0.4       # shroud bottom above the LED top

VENT_X = [32 + 4 * i for i in range(9)]   # vents over the VCCB/PVCC LDOs
VENT_Y = (fy(79.0), fy(71.0))
VENT_W = 1.6


def make_base():
    s = round_face_edges(rbox(LO, LO, 0, HI, HI, Z_PCB_TOP, R_OUT), 0.0, R_EDGE)
    s = s.cut(rbox(IN_LO, IN_LO, FLOOR, IN_HI, IN_HI, Z_TOP, R_IN))
    for bx, by in HOLES:
        s = s.fuse(cyl(bx, fy(by), FLOOR - 0.1, Z_PCB_BOT, POST_D))
        s = s.fuse(cyl(bx, fy(by), FLOOR - 0.1, FOOT_H, FOOT_D))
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
    for x in VENT_X:
        s = s.cut(rbox(x - VENT_W / 2, VENT_Y[0], Z_LID_IN - 1, x + VENT_W / 2,
                       VENT_Y[1], Z_TOP + 1, VENT_W / 2 - 0.01))
    # frame groove around the sticker field
    x0, y0, x1, y1 = STICKER
    w, z0 = FRAME_W, Z_TOP - FRAME_D
    frame = rbox(x0 - w, y0 - w, z0, x1 + w, y1 + w, Z_TOP + 1, STICKER_R + w)
    frame = frame.cut(rbox(x0, y0, z0 - 1, x1, y1, Z_TOP + 2, STICKER_R))
    s = s.cut(frame)
    return s.removeSplitter()


def make_lightpipes():
    """5 light pipes in their assembled position (print upright, tip up)"""
    out = []
    for bx, by in LED_HOLES:
        x, y = bx, fy(by)
        body = cyl(x, y, Z_PCB_TOP + LED_H + PIPE_GAP, Z_LID_IN, PIPE_D)
        tip = cyl(x, y, Z_LID_IN - 0.01, Z_TOP, PIPE_TIP_D)
        out.append(body.fuse(tip).removeSplitter())
    return Part.makeCompound(out)


def print_pose(name, shape):
    """copy of a part as it lies on the print bed (Z = 0) - used for the STL files.
    The lid is turned top face down: with the lid the other way up the LED
    shrouds and the reset tube would start in mid-air (slicer: "floating regions")."""
    sh = shape.copy()
    if name == "lid":
        sh.rotate(V(BOARD / 2, BOARD / 2, 0), V(1, 0, 0), 180)
    sh.translate(V(0, 0, -sh.BoundBox.ZMin))
    return sh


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

    doc = App.newDocument("seqgen16_case")
    ob = doc.addObject("Part::Feature", "Base")
    ob.Shape = base
    ol = doc.addObject("Part::Feature", "Lid")
    ol.Shape = lid
    oq = doc.addObject("Part::Feature", "LightPipes")
    oq.Shape = pipes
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
    for name, sh in (("base", base), ("lid", lid), ("lightpipes", pipes)):
        sh.exportStep(os.path.join(here, "seqgen16_case_%s.step" % name))
        mesh = print_pose(name, sh).tessellate(0.02)
        import Mesh
        Mesh.Mesh(mesh).write(os.path.join(here, "seqgen16_case_%s.stl" % name))
        print("%s: valid=%s volume=%.1f cm3 bbox Z %.1f..%.1f"
              % (name, sh.isValid(), sh.Volume / 1000.0, sh.BoundBox.ZMin, sh.BoundBox.ZMax))
    print("outer size %.1f x %.1f x %.1f mm" % (HI - LO, HI - LO, Z_TOP))


main()
