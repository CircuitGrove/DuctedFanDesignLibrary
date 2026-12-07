"""Headless smoke test for the Blender 5.3 port of DuctedFanDesignLibrary.

Run directly:   blender -b --python tests/blender_smoke.py
Run via pytest: tests/test_blender_smoke.py (needs a `blender` on PATH)

What it does:
  1. re-runs the recorded golden values for the pure functions inside
     Blender's own Python (sanity: the port changed no maths),
  2. exercises every Blender-facing code path: primitives, booleans,
     edit-mode ops, transform ops, the bmesh convex hull, and the full
     Rotor / Stator / LEDHolder / Propeller builders,
  3. registers the two GUI modules and checks their operators and Scene
     properties exist.

Blender itself always exits 0 after --python even on an uncaught
exception, so this script prints "SMOKE OK" on success and, on failure,
prints "SMOKE FAILED: ..." and forces a non-zero exit code itself.
"""
import importlib
import importlib.util
import os
import sys
import traceback

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

import math

import bpy
import mathutils

# The library modules use relative imports (the repo root is the
# extension package), so load it as a package -- same package name as
# tests/conftest.py registers, but here the REAL __init__.py is run
# (Blender has a real bpy). This also exercises the extension entry
# point: __init__.py imports both GUI modules at load time.
PACKAGE_NAME = os.path.basename(REPO_ROOT)
if PACKAGE_NAME not in sys.modules:
    _spec = importlib.util.spec_from_file_location(
        PACKAGE_NAME, os.path.join(REPO_ROOT, "__init__.py"),
        submodule_search_locations=[REPO_ROOT])
    _pkg = importlib.util.module_from_spec(_spec)
    sys.modules[PACKAGE_NAME] = _pkg
    _spec.loader.exec_module(_pkg)

DLUtils = importlib.import_module(PACKAGE_NAME + ".DLUtils")
TurboMachLib = importlib.import_module(PACKAGE_NAME + ".TurboMachLib")
EDFLibrary = importlib.import_module(PACKAGE_NAME + ".EDFLibrary")
PropLibrary = importlib.import_module(PACKAGE_NAME + ".PropLibrary")


def check(cond, msg):
    if not cond:
        raise AssertionError(msg)


def verts_of(name):
    return len(bpy.data.objects[name].data.vertices)


def max_radius_from_x_axis(name):
    """Largest distance of any vertex from the world X axis (hub axis)."""
    ob = bpy.data.objects[name]
    r = 0.0
    for v in ob.data.vertices:
        p = ob.matrix_world @ v.co
        r = max(r, math.hypot(p.y, p.z))
    return r


def main():
    # ------------------------------------------------------------------
    # 1. pure functions vs the recorded goldens, inside Blender's Python
    # ------------------------------------------------------------------
    import json
    golden_dir = os.path.join(REPO_ROOT, "tests", "golden")

    with open(os.path.join(golden_dir, "interp1d.json")) as f:
        for case in json.load(f):
            check(DLUtils.interp1d(*case["args"]) == case["out"],
                  "interp1d golden mismatch: %r" % (case,))
    with open(os.path.join(golden_dir, "crossprod.json")) as f:
        for case in json.load(f):
            check(DLUtils.CrossProd(case["a"], case["b"]) == case["out"],
                  "crossprod golden mismatch: %r" % (case,))
    with open(os.path.join(golden_dir, "naca4profile.json")) as f:
        for case in json.load(f):
            verts = TurboMachLib.NACA4Profile(**case["kwargs"])
            check(len(verts) == len(case["out"]),
                  "naca4profile golden length mismatch")
            for got, want in zip(verts, case["out"]):
                check(list(got) == want, "naca4profile golden mismatch")

    # ------------------------------------------------------------------
    # 2. primitives and the DLUtils Blender API surface
    # ------------------------------------------------------------------
    # DrawBox: unit cube scaled to length x width x height, centred
    DLUtils.DrawBox("box", 10.0, 5.0, 2.0)
    check(verts_of("box") == 8, "DrawBox: expected 8 verts")
    xs = [v.co.x for v in bpy.data.objects["box"].data.vertices]
    check(abs(max(xs) - 5.0) < 1e-6 and abs(min(xs) + 5.0) < 1e-6,
          "DrawBox: x extent wrong")

    # DrawSphere: the size= -> radius= port; radius must be od/2
    DLUtils.DrawSphere("ball", 10.0, 16)
    radii = [v.co.length for v in bpy.data.objects["ball"].data.vertices]
    check(max(abs(r - 5.0) for r in radii) < 1e-4,
          "DrawSphere: verts not on radius-5 sphere")

    # DrawCylinder with a hole: outer r=10, hole r=8/2=4, boolean cut
    DLUtils.DrawCylinder("tubecyl", 20.0, 8.0, 30.0, 32)
    check("tubecyl" in bpy.data.objects, "DrawCylinder: object missing")
    check("tubecyl.hole" not in bpy.data.objects,
          "DrawCylinder: hole object not deleted")
    check(verts_of("tubecyl") > 64, "DrawCylinder: boolean cut not applied")
    rr = [math.hypot(v.co.x, v.co.y)
          for v in bpy.data.objects["tubecyl"].data.vertices]
    check(abs(max(rr) - 10.0) < 1e-3, "DrawCylinder: outer radius wrong")
    check(abs(min(rr) - 4.0) < 1e-3, "DrawCylinder: hole radius wrong")

    # MoveObject / RotateObject / ShiftVerts / SelectOnly
    DLUtils.MoveObject("box", mathutils.Vector((0, 0, 7)))
    check(abs(bpy.data.objects["box"].matrix_world.translation.z - 7.0) < 1e-6,
          "MoveObject: object did not move")
    DLUtils.RotateObject("box", mathutils.Euler((0, 0, math.pi / 2)))
    check(abs(bpy.data.objects["box"].delta_rotation_euler.z
              - math.pi / 2) < 1e-6, "RotateObject: delta rotation not set")
    before = bpy.data.objects["box"].data.vertices[0].co.x
    DLUtils.ShiftVerts("box", mathutils.Vector((1, 0, 0)))
    after = bpy.data.objects["box"].data.vertices[0].co.x
    check(abs((after - before) - 1.0) < 1e-6, "ShiftVerts: verts not shifted")
    DLUtils.SelectOnly("box")
    check(bpy.context.view_layer.objects.active.name == "box",
          "SelectOnly: active object wrong")
    check(bpy.data.objects["box"].select_get(), "SelectOnly: not selected")

    # BooleanMesh directly
    DLUtils.DrawBox("cutbox", 4.0, 4.0, 4.0)
    DLUtils.BooleanMesh("tubecyl", "cutbox", "DIFFERENCE", True)
    check("cutbox" not in bpy.data.objects, "BooleanMesh: operand not deleted")

    # ------------------------------------------------------------------
    # 3. blade geometry (createMesh path) + centre-of-twist restoration
    # ------------------------------------------------------------------
    cot = [50, 0]
    ob = TurboMachLib.NACA4Blade("blade", 6, 6, 40, 6, 12.0, 0.0,
                                 20.0, 15.0, cot, 5, 25)
    check(verts_of("blade") > 0, "NACA4Blade: no verts")
    check(len(bpy.data.objects["blade"].data.polygons) > 0,
          "NACA4Blade: no faces")
    check(cot == [50, 0], "NACA4Blade: centerOfTwist not restored")

    # ------------------------------------------------------------------
    # 4. LEDHolder: DrawSphere + MoveObject + bmesh ConvexHull + booleans
    # ------------------------------------------------------------------
    EDFLibrary.LEDHolder()
    check("Convex Hull" in bpy.data.objects, "LEDHolder: hull missing")
    check(verts_of("Convex Hull") > 0, "LEDHolder: hull empty")
    check(len(bpy.data.objects["Convex Hull"].data.polygons) > 0,
          "LEDHolder: hull has no faces")
    for leftover in ("Sphere1", "Sphere2", "Base", "LEDHole", "LEDHole2"):
        check(leftover not in bpy.data.objects,
              "LEDHolder: %s not cleaned up" % leftover)

    # ------------------------------------------------------------------
    # 5. full Rotor build (blades, booleans, spokes, trims)
    # ------------------------------------------------------------------
    EDFLibrary.Rotor(rotorName="Rotor", hubDia=25, rotorDia=64,
                     hubHeight=20, hubThickness=1, axleDia=5.5,
                     camber_root=6, camber_tip=6, camber_position=40,
                     thickness=6, bladeHeight=64 / 1.7 - 25 / 2,
                     twistAngle=0, rootChord=20, tipChord=15,
                     clearance=0.5, centerOfTwist=[50, 0],
                     nspan=5, npts=25, rootAngle=0, nRotorBlades=3)
    check("Rotor" in bpy.data.objects, "Rotor: object missing")
    check(verts_of("Rotor") > 0, "Rotor: empty mesh")
    # the INTERSECT trim keeps everything inside radius (64-2*0.5)/2 = 31.5
    check(max_radius_from_x_axis("Rotor") <= 31.6,
          "Rotor: geometry outside the trim radius")
    for leftover in ("RotorBlade0", "RotorBlade1", "RotorBlade2",
                     "cutout", "AxleHole", "cutBlades", "rimCut"):
        check(leftover not in bpy.data.objects,
              "Rotor: %s not cleaned up" % leftover)

    # ------------------------------------------------------------------
    # 6. full Stator build (duct, mount can, blades, inner LEDHolder)
    # ------------------------------------------------------------------
    EDFLibrary.Stator(ductID=32, ductThickness=1.5, ductLength=20, res=32,
                      mountFaceXLoc=10, mountCanID=14.4,
                      mountCanLength=10, nBlades=2, rootAngle=0,
                      camberRoot=6, camberTip=6, camber_position=50,
                      bladeThickness=8, bladeHeight=10, twistAngle=0,
                      rootChord=6, tipChord=6, centerOfTwist=[50, 0],
                      nspan=3, npts=12)
    check("duct" in bpy.data.objects, "Stator: duct missing")
    check(verts_of("duct") > 0, "Stator: duct empty")
    # tabs reach y = ductID/2 + tabWidth + ductThickness/2 = 27.75
    check(max_radius_from_x_axis("duct") <= 28.0,
          "Stator: geometry outside expected envelope")
    for leftover in ("can", "blade0", "blade1", "bladeCut", "tab1", "tab2"):
        check(leftover not in bpy.data.objects,
              "Stator: %s not cleaned up" % leftover)

    # ------------------------------------------------------------------
    # 7. full Propeller build
    # ------------------------------------------------------------------
    props = PropLibrary.PropellerProps()
    props.Standard()
    PropLibrary.Propeller(propName="test", propDia=7 * 25.4,
                          pitch=4 * 25.4, hubHeight=8.5, hubDia=13,
                          axleDia=5.2, PropellerProps=props,
                          bladeTransition=30, nspan=8, npts=12, nBlades=2)
    check("test" in bpy.data.objects, "Propeller: object missing")
    check(verts_of("test") > 0, "Propeller: empty mesh")
    # the INTERSECT trim keeps everything inside propDia/2
    check(max_radius_from_x_axis("test") <= 7 * 25.4 / 2 + 0.1,
          "Propeller: geometry outside the trim radius")

    # ------------------------------------------------------------------
    # 8. GUI modules: import, register, operators + Scene props present
    # ------------------------------------------------------------------
    GUI_DuctedFan = importlib.import_module(
        PACKAGE_NAME + ".GUI_DuctedFan")
    GUI_prop = importlib.import_module(PACKAGE_NAME + ".GUI_prop")

    GUI_DuctedFan.register()
    GUI_prop.register()

    for op_path in (("draw", "rotor"), ("draw", "stator"),
                    ("draw", "stage"), ("draw", "prop")):
        try:
            getattr(getattr(bpy.ops, op_path[0]), op_path[1])
        except AttributeError:
            raise AssertionError("operator %s.%s not registered" % op_path)

    for prop in ("rotorDia", "nRotBlades", "ductID", "propName"):
        check(hasattr(bpy.context.scene, prop),
              "Scene property %s not registered" % prop)

    check(bpy.context.scene.nStaBlades == 7,
          "Scene.nStaBlades default changed (expected 7)")

    print("SMOKE OK")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        print("SMOKE FAILED")
        sys.stdout.flush()
        os._exit(1)