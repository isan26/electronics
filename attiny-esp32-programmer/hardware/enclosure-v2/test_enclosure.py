"""Geometry checks for the v2 enclosure. Run with:

    freecadcmd hardware/enclosure-v2/test_enclosure.py
"""

import os
import sys

import FreeCAD as App
import Part

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import build_enclosure  # noqa: E402

failures = []


def check(condition, message):
    print(("PASS " if condition else "FAIL ") + message)
    if not condition:
        failures.append(message)


def p(doc, alias):
    return float(doc.Params.get(alias))


def overlap(a, b):
    return a.common(b).Volume


doc = build_enclosure.build(save=False)
base = doc.getObject("Base").Shape
lid = doc.getObject("Lid").Shape

check(base.isValid() and len(base.Solids) == 1, "base is one valid solid")
check(lid.isValid() and len(lid.Solids) == 1, "lid is one valid solid")
check(overlap(base, lid) < 1e-3, "lid and base do not intersect")

bx = p(doc, "BoardX")
by = p(doc, "BoardY")
bz = p(doc, "BoardBottom")
board = Part.makeBox(p(doc, "BoardW"), p(doc, "BoardL"), p(doc, "BoardT"),
                     App.Vector(bx, by, bz))
check(overlap(board, base) < 1e-3, "perfboard sits in the base without collision")
check(overlap(board, lid) < 1e-3, "lid clears the perfboard")

esp_x = bx + p(doc, "EspLeft")
esp_y = by + p(doc, "BoardL") - p(doc, "EspL")
esp = Part.makeBox(p(doc, "EspW"), p(doc, "EspL"), p(doc, "EspDrop"),
                   App.Vector(esp_x, esp_y, bz - p(doc, "EspDrop")))
check(overlap(esp, base) < 1e-3, "ESP32 fits in its bed pocket")

usb_x = esp_x + p(doc, "EspW") / 2 - p(doc, "UsbW") / 2
usb_depth = p(doc, "EspDrop") + p(doc, "UsbExtraDrop")
usb = Part.makeBox(p(doc, "UsbW"), p(doc, "UsbL") + p(doc, "UsbProj"), usb_depth,
                   App.Vector(usb_x, by + p(doc, "BoardL") - p(doc, "UsbL"), bz - usb_depth))
check(overlap(usb, base) < 1e-3, "USB-C connector clears its pocket and notch")

probe = Part.makeBox(0.01, 0.01, 50, App.Vector(usb_x + 1, usb.BoundBox.YMin + 0.5, -1))
expected = p(doc, "Floor") + p(doc, "Bed") - p(doc, "UsbPocketDepth")
check(abs(probe.common(base).Volume / 1e-4 - expected) < 0.05,
      "floor under the USB pocket is {} mm".format(round(expected, 2)))

check(abs(lid.BoundBox.ZLength - 7.6) < 1e-6, "lid is 6 mm deep inside plus the roof")

before = base.BoundBox.XLength
doc.Params.set("Wall", "3")
doc.recompute()
after = doc.getObject("Base").Shape.BoundBox.XLength
check(abs(after - before - 2.0) < 1e-6, "changing Params.Wall rebuilds the base")

if failures:
    print("{} check(s) failed".format(len(failures)))
    sys.stdout.flush()
    os._exit(1)
print("all checks passed")
sys.stdout.flush()
os._exit(0)
