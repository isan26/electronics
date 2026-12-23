# Drift IX · P1S

Open DriftIX.3mf as a project. From Drift VIII only reprint plate 3 (Front). Insert the 5 mm LED from inside the lower-left opening. The 5.2 mm hole allows 0.1 mm radial clearance. Seat the flange inside and secure the LED if loose. Its center is 24 mm from the left edge and 16 mm above the bottom of the front panel.

## Measured fits
The impeller has a 2.3 mm through bore. Test the full hub engagement unpowered before operation. The motor cradle follows the 20 × 15 mm profile with 14 mm flats. The potentiometer panel opening is 7 mm. The separate dial retains its 6.2 mm shaft hole pending a shaft measurement. Rear USB-C is 15 × 5.2 mm with 2.25 mm corner radii. The clip span equals the opening width. Secure the body inside with compatible adhesive, keep contacts clear and strain-relieve the leads.

## Storage
Print drawer open side up and stand on its broad base. Remove any brim or first-layer flare along sliding surfaces. Slide the drawer into the stand from the grille side with the pull facing out. Test the slide before fitting the fan. The 104 × 19.6 mm mouth leaves 0.5 mm clearance per side and 0.6 mm overhead. The 99 × 81 × 17 mm pocket is for small light items. Keep contents below the rim. The drawer pulls all the way out. Support it when extended and remove it before carrying. The top of the pedestal is open between guide lips. Check USB cable slack and clearance when tilting.

## Slicing
Import each STL independently in millimetres at 100%. Print one each of the nine components. No resizing. Start with 0.20 mm layers, 4 walls, 5 solid top and bottom layers, 15% gyroid. Clear PLA typically looks frosted. Orange is optional for the rotor.
- Housing upright, Front and RearCarrier outer faces down, Stand feet down. Inspect horizontal pivot holes and the short tie-window bridges in Preview. Use a brim on the stand if needed.
- Pivot knobs hex sockets up, dial bore up. Keep holes free of supports.
- Impeller hub flat as supplied. Start at 0.12 mm, solid infill, normal supports from the plate under every suspended blade with dense interfaces. Block supports in the bore. Check every layer for unsupported starts. Remove supports symmetrically. Reject any crack, delamination, warp, eccentric bore or remaining imbalance. No safe speed has been established.

## Bench assembly
1. Use two M5 × 20 hex bolts with 8 mm across flats, two M5 locknuts and two 1 mm friction washers. Seat heads in pivot knobs. Pass bolts through arms, washers and case into nuts inside the side cavities before closing. Set friction gently. Check tilt and cable clearance.
2. Use two slim 2.5 mm wide ties through the saddle recesses around the motor. Face the shaft toward the front. Align motor face flush with the front edge of the saddle. Center the motor in the open rounded seat without shims initially. Check the 45 mm bed allows terminal clearance. Do not cover motor vents. Secure leads to the rear and through the divider notch.
3. Install the rotor with hub front facing the intake, leaving 3 mm from hub rear to motor face and about 5 mm of shaft engagement. Check the shaft boss clears. The front hub face should sit 4 mm behind the intake. Verify concentricity, positive retention, balance and free rotation by hand with power disconnected. The bore is a trial friction fit. Do not run if retention or balance is uncertain.
4. Mount USB-C at the rear. The front control assumes an M7 threaded bushing and a 6 mm shaft with about 9 mm engagement in the dial. Check nut clearance. Use a motor-rated PWM board if fitting speed control. Allow slack for front removal. Secure electronics in the lower bay away from the rotor. The kit motor, electronics, ties and fasteners are purchased parts and omitted from the CAD.
5. Close both panels with eight M3 × 10 pan head screws for plastic, four each. Test one 2.6 mm pilot gently. Check the guards cannot contact the rotor. Printed grilles do not guarantee fragment containment. Use a separate protective barrier for initial testing, with both guards installed and everyone out of the plane of rotation. Start at low speed. Disconnect for rubbing, vibration, heating or hub creep. Verify airflow with a tissue held clear of the grille. This unfiltered fan is for moving air. Use appropriate source extraction for hazardous fumes.

## Editing
Open DriftIX.FCStd and expand each result in the Model tree. The housing includes a shell, duct, divider, screw bosses and cuts. Expand Impeller → Seven vanes and hub → Swept vane to edit six section sketches per vane. The sketches are unconstrained and independent. Use the shared sections list in Build.FCMacro for symmetric edits. Shaft bore cylinder radius is half the hole diameter. For batch regeneration copy the macro to a fresh writable folder and run in FreeCAD 1.1. It writes the model, STEP and STLs there. Expand Stand and Drawer for the pocket, runner clearances and pull. Do not use the STEP for feature history.
