# FreeCAD GUI macro: renders enclosure/preview_*.png from the STEP outputs of make_enclosure.py.
# Run: freecad.exe enclosure\make_previews.py   (ENC_DIR / OUT_DIR default to this folder;
# needs pcb.step for the board; closes FreeCAD when done)
import os
import FreeCAD as App
import FreeCADGui as Gui
import Part
import ImportGui
from PySide import QtCore

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = os.getcwd()
D = os.environ.get("ENC_DIR", HERE)
OUT = os.environ.get("OUT_DIR", HERE)
GREY = (0.33, 0.35, 0.39)
W, H = 1400, 1000


def load(doc, name, color=None, dz=0.0, flip=False):
    sh = Part.read(os.path.join(D, name))
    if flip:
        sh.rotate(App.Vector(42.5, 40, 0), App.Vector(1, 0, 0), 180)
    sh.translate(App.Vector(0, 0, dz))
    o = doc.addObject("Part::Feature", name.split(".")[0])
    o.Shape = sh
    if color:
        o.ViewObject.ShapeColor = color
    return o


def pcb(doc, dz=0.0):
    n0 = len(doc.Objects)
    ImportGui.insert(os.path.join(D, "pcb.step"), doc.Name)
    for o in doc.Objects[n0:]:
        if hasattr(o, "Placement") and o.InList == []:
            # kicad-cli: board on page (108.5, 65)..(188.5, 145), Y = -page y
            o.Placement = App.Placement(App.Vector(-108.5, 145.0, 2.0 + 5.0 + dz), App.Rotation()).multiply(o.Placement)


def shot(fname, view):
    v = Gui.ActiveDocument.ActiveView
    view(v)
    v.fitAll()
    Gui.updateGui()
    v.saveImage(os.path.join(OUT, fname), W, H, "White")


def scene(objs):
    doc = App.newDocument()
    objs(doc)
    doc.recompute()
    Gui.activeDocument().activeView().setAnimationEnabled(False)
    return doc


def run():
    # closed
    d = scene(lambda doc: (load(doc, "seqgen16_case_base.step", GREY), load(doc, "seqgen16_case_lid.step", GREY),
                           load(doc, "seqgen16_case_lightpipes.step", (0.80, 0.88, 0.95)),
                           load(doc, "seqgen16_case_inlays.step", (0.85, 0.85, 0.82)), pcb(doc)))
    shot("preview_closed.png", lambda v: v.viewIsometric())
    App.closeDocument(d.Name)
    # exploded: lid + pipes + inlays raised
    d = scene(lambda doc: (load(doc, "seqgen16_case_base.step", GREY), load(doc, "seqgen16_case_lid.step", GREY, 14.0),
                           load(doc, "seqgen16_case_lightpipes.step", (0.80, 0.88, 0.95), 14.0),
                           load(doc, "seqgen16_case_inlays.step", (0.85, 0.85, 0.82), 14.0), pcb(doc)))
    shot("preview_exploded.png", lambda v: v.viewIsometric())
    App.closeDocument(d.Name)
    # lid inside (lid upside down, light pipes in place)
    d = scene(lambda doc: (load(doc, "seqgen16_case_lid.step", GREY, flip=True),
                           load(doc, "seqgen16_case_lightpipes.step", (0.80, 0.88, 0.95), flip=True)))
    shot("preview_lid_inside.png", lambda v: v.viewIsometric())
    App.closeDocument(d.Name)
    Gui.getMainWindow().close()
    QtCore.QTimer.singleShot(500, lambda: os._exit(0))


QtCore.QTimer.singleShot(1500, run)
