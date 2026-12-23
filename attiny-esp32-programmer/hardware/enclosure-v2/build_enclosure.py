"""Parametric two-piece enclosure for the ATtiny85 programmer perfboard (v2).

Run inside FreeCAD (Macro > Macros... > build_enclosure.py) or headless from
this directory with
``freecadcmd -c "import sys; sys.path.insert(0, '.'); import build_enclosure; build_enclosure.build()"``
(``freecadcmd build_enclosure.py`` does not run it as ``__main__``). It writes ``enclosure_v2.FCStd`` plus STEP and
STL exports next to this file.

The generated document is fully parametric: every dimension lives in the
``Params`` spreadsheet and every feature in the ``Base`` and ``Lid`` PartDesign
bodies is bound to it by expressions. Edit a spreadsheet cell, press Recompute,
and the model rebuilds; the feature tree shows each construction step.

Coordinates: X runs along the 54 mm board edge, Y along the 43 mm edge with the
USB-C edge at +Y, Z up. Origin is the outer corner of the box body (ears extend
into negative X/Y). Board-local offsets are measured looking at the component
side, from the left edge and from the USB edge.
"""

import os

import FreeCAD as App

try:
    OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))
except NameError:
    OUTPUT_DIR = os.getcwd()

DOC_NAME = "enclosure_v2"

# (alias, value or "=formula", unit/comment)
PARAMS = [
    ("Measured board", None, None),
    ("BoardW", 54.0, "Perfboard length along the USB edge"),
    ("BoardL", 43.0, "Perfboard depth, USB edge to far edge"),
    ("BoardT", 1.3, "Perfboard thickness"),
    ("EspW", 17.0, "ESP32-C3 board width"),
    ("EspL", 23.0, "ESP32-C3 board length"),
    ("EspLeft", 17.0, "Perfboard left edge to ESP32 (component side view)"),
    ("EspDrop", 2.9, "Perfboard underside to ESP32 underside"),
    ("UsbW", 9.0, "USB-C housing width"),
    ("UsbL", 3.4, "USB-C housing length on the ESP32"),
    ("UsbProj", 2.0, "USB-C projection past the perfboard edge"),
    ("UsbExtraDrop", 1.3, "USB-C extends below the ESP32 by this much"),
    ("ButtonH", 13.3, "Pushbutton height including perfboard"),
    ("Enclosure", None, None),
    ("Clearance", 0.4, "Board to wall clearance per side"),
    ("Wall", 2.0, "Wall thickness"),
    ("Floor", 2.8, "Floor thickness"),
    ("Roof", 1.6, "Lid roof thickness"),
    ("Bed", 3.0, "Solid bed height the perfboard rests on"),
    ("EspClr", 1.0, "ESP32 pocket clearance per side"),
    ("UsbClr", 0.5, "USB pocket clearance per side"),
    ("UsbPocketDepth", "=EspDrop + UsbExtraDrop + 0.3", "USB pocket depth below bed top"),
    ("NotchW", 12.5, "USB-C cable opening width"),
    ("NotchBottom", 0.8, "USB-C opening bottom height"),
    ("BaseAbove", 2.0, "Base wall height above the perfboard top"),
    ("HeadRoom", 1.0, "Space above the pushbutton"),
    ("LipDepth", 1.0, "Lid lip depth into the base"),
    ("LipT", 0.8, "Lid lip thickness"),
    ("LipClr", 0.2, "Lid lip clearance to the base wall"),
    ("LipBand", 2.0, "Lip root band height inside the lid"),
    ("RibW", 1.5, "Hold-down rib width over the board edge"),
    ("RibLen", 10.0, "Hold-down rib length"),
    ("Ears", None, None),
    ("EarR", 5.0, "Screw ear radius"),
    ("EarOff", 1.5, "Ear center offset outward from each box corner"),
    ("InsertD", 4.2, "Heat-set insert bore diameter (M3)"),
    ("InsertDepth", 5.7, "Heat-set insert bore depth"),
    ("ScrewD", 3.4, "M3 clearance hole"),
    ("HeadD", 6.2, "Screw head counterbore diameter"),
    ("LidEarSolid", 4.0, "Lid ear material left under the screw head"),
    ("Lid openings", None, None),
    ("SocketW", 16.0, "ATtiny socket opening, X"),
    ("SocketL", 18.0, "ATtiny socket opening, Y"),
    ("SocketX", 31.0, "Socket center from board left edge"),
    ("SocketY", 33.0, "Socket center from board USB edge"),
    ("ButtonD", 9.0, "Pushbutton opening diameter"),
    ("ButtonX", 15.0, "Button center from board left edge"),
    ("ButtonY", 36.0, "Button center from board USB edge"),
    ("Derived", None, None),
    ("CavW", "=BoardW + 2 * Clearance", "Inner cavity X"),
    ("CavL", "=BoardL + 2 * Clearance", "Inner cavity Y"),
    ("OutW", "=CavW + 2 * Wall", "Box body X"),
    ("OutL", "=CavL + 2 * Wall", "Box body Y"),
    ("BoardX", "=Wall + Clearance", "Board left edge X"),
    ("BoardY", "=Wall + Clearance", "Board far edge Y"),
    ("BoardBottom", "=Floor + Bed", "Board underside Z"),
    ("BoardTop", "=BoardBottom + BoardT", "Board top Z"),
    ("BaseH", "=BoardTop + BaseAbove", "Base height"),
    ("RoofUnder", "=BoardTop + ButtonH - BoardT + HeadRoom", "Roof underside Z"),
    ("LidH", "=RoofUnder + Roof - BaseH", "Lid height"),
    ("UsbEdgeY", "=BoardY + BoardL", "Board USB edge Y"),
    ("EspCx", "=BoardX + EspLeft + EspW / 2", "ESP32 / USB center X"),
]


def setup_params(doc):
    sheet = doc.addObject("Spreadsheet::Sheet", "Params")
    sheet.set("A1", "Name")
    sheet.set("B1", "Value")
    sheet.set("C1", "Note")
    row = 2
    for alias, value, note in PARAMS:
        if value is None:
            sheet.set("A{}".format(row), alias)
            row += 1
            continue
        sheet.set("A{}".format(row), alias)
        sheet.set("B{}".format(row), value if isinstance(value, str) else repr(value))
        sheet.set("C{}".format(row), note)
        sheet.setAlias("B{}".format(row), alias)
        row += 1
    doc.recompute()
    return sheet


def bind(feature, **expressions):
    for prop, expr in expressions.items():
        path = "." + prop.replace("__", ".") if "__" in prop else prop
        feature.setExpression(path, expr)


def feature(body, kind, name, **expressions):
    f = body.newObject("PartDesign::" + kind, name)
    f.Refine = True
    bind(f, **expressions)
    return f


def box(body, name, subtract, x, y, z, length, width, height):
    return feature(
        body, ("Subtractive" if subtract else "Additive") + "Box", name,
        Length="Params." + length if not length.startswith("(") else length,
        Width="Params." + width if not width.startswith("(") else width,
        Height="Params." + height if not height.startswith("(") else height,
        Placement__Base__x=x, Placement__Base__y=y, Placement__Base__z=z,
    )


def cylinder(body, name, subtract, x, y, z, radius, height):
    return feature(
        body, ("Subtractive" if subtract else "Additive") + "Cylinder", name,
        Radius=radius, Height=height,
        Placement__Base__x=x, Placement__Base__y=y, Placement__Base__z=z,
    )


CORNERS = [
    ("FrontLeft", "-Params.EarOff", "-Params.EarOff"),
    ("FrontRight", "Params.OutW + Params.EarOff", "-Params.EarOff"),
    ("BackLeft", "-Params.EarOff", "Params.OutL + Params.EarOff"),
    ("BackRight", "Params.OutW + Params.EarOff", "Params.OutL + Params.EarOff"),
]


def build_base(doc):
    body = doc.addObject("PartDesign::Body", "Base")
    body.Label = "Base"
    box(body, "S01_Shell", False, "0", "0", "0", "OutW", "OutL", "BaseH")
    for name, x, y in CORNERS:
        cylinder(body, "S02_Ear" + name, False, x, y, "0", "Params.EarR", "Params.BaseH")
    box(body, "S03_Cavity", True, "Params.Wall", "Params.Wall", "Params.Floor",
        "CavW", "CavL", "(Params.BaseH - Params.Floor + 1)")
    box(body, "S04_Bed", False, "Params.Wall", "Params.Wall", "Params.Floor",
        "CavW", "CavL", "Bed")
    feature(
        body, "SubtractiveBox", "S05_Esp32Pocket",
        Length="Params.EspW + 2 * Params.EspClr",
        Width="Params.EspL + Params.EspClr + Params.Clearance + 0.1",
        Height="Params.Bed + 0.1",
        Placement__Base__x="Params.EspCx - Params.EspW / 2 - Params.EspClr",
        Placement__Base__y="Params.UsbEdgeY - Params.EspL - Params.EspClr",
        Placement__Base__z="Params.Floor",
    )
    feature(
        body, "SubtractiveBox", "S06_UsbPocket",
        Length="Params.UsbW + 2 * Params.UsbClr",
        Width="Params.UsbL + Params.UsbClr + Params.Clearance + 0.1",
        Height="Params.UsbPocketDepth + 0.1",
        Placement__Base__x="Params.EspCx - Params.UsbW / 2 - Params.UsbClr",
        Placement__Base__y="Params.UsbEdgeY - Params.UsbL - Params.UsbClr",
        Placement__Base__z="Params.BoardBottom - Params.UsbPocketDepth",
    )
    feature(
        body, "SubtractiveBox", "S07_UsbNotch",
        Length="Params.NotchW",
        Width="Params.Wall + Params.Clearance + 1",
        Height="Params.BaseH - Params.NotchBottom + 1",
        Placement__Base__x="Params.EspCx - Params.NotchW / 2",
        Placement__Base__y="Params.UsbEdgeY",
        Placement__Base__z="Params.NotchBottom",
    )
    for name, x, y in CORNERS:
        cylinder(body, "S08_InsertBore" + name, True, x, y,
                 "Params.BaseH - Params.InsertDepth", "Params.InsertD / 2",
                 "Params.InsertDepth + 0.1")
    return body


def build_lid(doc):
    body = doc.addObject("PartDesign::Body", "Lid")
    body.Label = "Lid"
    body.setExpression(".Placement.Base.z", "Params.BaseH")
    box(body, "L01_Shell", False, "0", "0", "0", "OutW", "OutL", "LidH")
    for name, x, y in CORNERS:
        cylinder(body, "L02_Ear" + name, False, x, y, "0", "Params.EarR", "Params.LidH")
    box(body, "L03_Cavity", True, "Params.Wall", "Params.Wall", "-1",
        "CavW", "CavL", "(Params.LidH - Params.Roof + 1)")
    box(body, "L04_LipRoot", False, "Params.Wall", "Params.Wall", "0",
        "CavW", "CavL", "LipBand")
    feature(
        body, "AdditiveBox", "L05_LipOuter",
        Length="Params.CavW - 2 * Params.LipClr",
        Width="Params.CavL - 2 * Params.LipClr",
        Height="Params.LipDepth + Params.LipBand",
        Placement__Base__x="Params.Wall + Params.LipClr",
        Placement__Base__y="Params.Wall + Params.LipClr",
        Placement__Base__z="-Params.LipDepth",
    )
    feature(
        body, "SubtractiveBox", "L06_LipInner",
        Length="Params.CavW - 2 * (Params.LipClr + Params.LipT)",
        Width="Params.CavL - 2 * (Params.LipClr + Params.LipT)",
        Height="Params.LipDepth + Params.LipBand + 1",
        Placement__Base__x="Params.Wall + Params.LipClr + Params.LipT",
        Placement__Base__y="Params.Wall + Params.LipClr + Params.LipT",
        Placement__Base__z="-Params.LipDepth - 0.5",
    )
    for name, x in (("Left", "Params.BoardX"),
                    ("Right", "Params.BoardX + Params.BoardW - Params.RibW")):
        feature(
            body, "AdditiveBox", "L07_Rib" + name,
            Length="Params.RibW",
            Width="Params.RibLen",
            Height="Params.RoofUnder - Params.BoardTop + 0.1",
            Placement__Base__x=x,
            Placement__Base__y="Params.BoardY + Params.BoardL / 2 - Params.RibLen / 2",
            Placement__Base__z="Params.BoardTop - Params.BaseH",
        )
    feature(
        body, "SubtractiveBox", "L08_AttinyOpening",
        Length="Params.SocketW", Width="Params.SocketL", Height="Params.Roof + 2",
        Placement__Base__x="Params.BoardX + Params.SocketX - Params.SocketW / 2",
        Placement__Base__y="Params.UsbEdgeY - Params.SocketY - Params.SocketL / 2",
        Placement__Base__z="Params.LidH - Params.Roof - 1",
    )
    cylinder(body, "L09_ButtonOpening", True,
             "Params.BoardX + Params.ButtonX", "Params.UsbEdgeY - Params.ButtonY",
             "Params.LidH - Params.Roof - 1", "Params.ButtonD / 2", "Params.Roof + 2")
    for name, x, y in CORNERS:
        cylinder(body, "L10_ScrewHole" + name, True, x, y, "-0.1",
                 "Params.ScrewD / 2", "Params.LidH + 0.2")
        cylinder(body, "L11_Counterbore" + name, True, x, y, "Params.LidEarSolid",
                 "Params.HeadD / 2", "Params.LidH")
    return body


def export(doc):
    import Mesh

    base = doc.getObject("Base").Shape
    lid = doc.getObject("Lid").Shape
    import Part

    Part.Compound([base, lid]).exportStep(os.path.join(OUTPUT_DIR, "enclosure_v2.step"))
    Mesh.Mesh(base.tessellate(0.05)).write(os.path.join(OUTPUT_DIR, "enclosure_v2_base.stl"))
    printable = lid.copy()
    printable.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 180)
    printable.translate(App.Vector(0, 0, -printable.BoundBox.ZMin))
    Mesh.Mesh(printable.tessellate(0.05)).write(os.path.join(OUTPUT_DIR, "enclosure_v2_lid.stl"))


def build(save=True):
    if DOC_NAME in App.listDocuments():
        App.closeDocument(DOC_NAME)
    doc = App.newDocument(DOC_NAME)
    setup_params(doc)
    build_base(doc)
    lid = build_lid(doc)
    doc.recompute()
    if App.GuiUp:
        lid.ViewObject.Transparency = 60
        lid.ViewObject.ShapeColor = (0.7, 0.85, 1.0)
    for obj in doc.Objects:
        if obj.isDerivedFrom("PartDesign::Feature") and not obj.isValid():
            raise RuntimeError("Feature {} failed to recompute".format(obj.Name))
    if save:
        doc.saveAs(os.path.join(OUTPUT_DIR, DOC_NAME + ".FCStd"))
        export(doc)
    return doc


if __name__ == "__main__":
    build()
