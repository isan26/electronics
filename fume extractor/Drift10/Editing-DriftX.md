# Editing Drift X in FreeCAD

Open DriftX-Editable.FCStd and save a copy. Double-click **00 Edit dimensions** in the Model tree. The green cells in column B drive the geometry. Type values with units, for example 6.4 mm, and press Return. Allow time for the grille fillets to recompute.

| Numbered operations | Part |
|---|---|
| 001–030 | Housing |
| 031–063 | Intake and front controls |
| 064–108 | Exhaust, USB opening and motor saddle |
| 109–122 | Stand and drawer guides |
| 123–129 | Drawer and pull |
| 130–188 | Impeller with seven lofts and 42 independent section sketches |
| 189–218 and 219–248 | Pivot knobs |
| 249–276 | Speed dial |

Expand the finished part to see its inputs. For a dimension without a spreadsheet link, select the operation and use the Data panel. For an edge round, double-click the fillet in the tree. To inspect an earlier step, hide the finished result with Space and show the earlier feature. Restore visibility before export.

Keep edits small. Large changes can invalidate fillets, clearances or blade balance. The sketch profiles are independent and unconstrained. Preserve symmetry across all seven blades. The motor controls assume the original curvature offset. Inspect fit after changing them. Changing the duct diameter does not resize the rotor.

Save the FCStd after changes. Export only the finished part you modified and check orientation in Bambu Studio. Existing STL and 3MF files do not update automatically. The original Build.FCMacro regenerates the earlier model without the spreadsheet.
