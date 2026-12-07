"""Drawing must not change anything the user already has in the file.

Run directly:   blender --factory-startup -b --python tests/blender_user_objects.py
Run via pytest: tests/test_user_objects.py
"""
import importlib
import importlib.util
import os
import sys

import bpy

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = os.path.basename(REPO_ROOT)
spec = importlib.util.spec_from_file_location(
    NAME, os.path.join(REPO_ROOT, "__init__.py"),
    submodule_search_locations=[REPO_ROOT])
package = importlib.util.module_from_spec(spec)
sys.modules[NAME] = package
spec.loader.exec_module(package)
DLUtils = importlib.import_module(NAME + ".DLUtils")

# Names the builders use for their parts and finished objects.
NAMES = ["Cylinder", "Sphere", "Base", "cutout", "duct", "can", "blade0",
         "tab1", "AxleHole", "Rotor", "test", "Convex Hull", "LEDHole",
         "Sphere1", "RotorBlade0", "Blade_0", "box", "hole"]
OUTPUTS = ["Convex Hull", "Rotor", "duct", "test"]


def draw_all():
    for button in (bpy.ops.draw.rotor, bpy.ops.draw.stator, bpy.ops.draw.prop):
        assert button() == {'FINISHED'}


def shape(ob):
    return (len(ob.data.vertices),
            [tuple(round(c, 4) for c in v.co) for v in ob.data.vertices],
            [tuple(round(c, 4) for c in row) for row in ob.matrix_world])


def snapshot(objects):
    bpy.context.view_layer.update()
    return {ob.name: (ob.data.name if ob.type == 'MESH' else None,
                      shape(ob) if ob.type == 'MESH' else None)
            for ob in objects}


def tagged():
    return sorted(ob["ddfl_output"] for ob in bpy.data.objects
                  if "ddfl_output" in ob)


def main():
    package.register()

    # Reference: what the buttons make in an empty file.
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    draw_all()
    bpy.context.view_layer.update()
    reference = {n: len(bpy.data.objects[n].data.vertices) for n in OUTPUTS}

    # A file full of the user's own objects with awkward names.
    bpy.ops.wm.read_factory_settings(use_empty=False)
    for index, name in enumerate(NAMES):
        bpy.ops.mesh.primitive_cone_add(vertices=3 + index,
                                        location=(100 + 10 * index, 0, 0))
        bpy.context.object.name = name
        bpy.context.object.data.name = name
    spare = bpy.data.meshes.new("RotorBlade1")
    spare.use_fake_user = True
    mine = list(bpy.data.objects)       # includes the startup Cube
    names = sorted(ob.name for ob in mine)
    before = snapshot(mine)
    # leave one of them in edit mode, as a user might
    bpy.context.view_layer.objects.active = bpy.data.objects["Cube"]
    bpy.data.objects["Cube"].select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')

    draw_all()
    draw_all()                          # drawing again replaces the parts

    assert sorted(ob.name for ob in mine) == names, "a user object was renamed"
    assert snapshot(mine) == before, "a user object was changed"
    assert "RotorBlade1" in bpy.data.meshes, "a user mesh was removed"
    assert tagged() == OUTPUTS, tagged()
    for ob in bpy.data.objects:
        if "ddfl_output" in ob:
            assert len(ob.data.vertices) == reference[ob["ddfl_output"]], ob.name
    made = {ob.name for ob in bpy.data.objects} - set(names)
    assert len(made) == len(OUTPUTS), made

    # A copy of a finished part belongs to the user.
    rotor = next(o for o in bpy.data.objects if o.get("ddfl_output") == "Rotor")
    copy = rotor.copy()
    copy.data = rotor.data.copy()
    copy.name = "my rotor"
    bpy.context.scene.collection.objects.link(copy)
    bpy.ops.draw.rotor()
    assert "my rotor" in bpy.data.objects, "the user's copy was replaced"

    # A failed build leaves no half-made parts and restores every name.
    everything = sorted(o.name for o in bpy.data.objects if o.get("ddfl_output") != "test")
    real = DLUtils.BooleanMesh

    def broken(*args):
        raise RuntimeError("deliberate")
    DLUtils.BooleanMesh = broken
    try:
        bpy.ops.draw.prop()
    except RuntimeError:
        pass
    else:
        raise AssertionError("the deliberate failure did not happen")
    finally:
        DLUtils.BooleanMesh = real
    assert sorted(o.name for o in bpy.data.objects) == everything

    # Values that used to freeze Blender, and values that cannot work.
    scene = bpy.context.scene
    scene.flowCoefficient = 1.2
    assert bpy.ops.draw.rotor() == {'FINISHED'}
    scene.flowCoefficient = 0.0
    count = len(bpy.data.objects)
    try:
        result = bpy.ops.draw.rotor()
    except RuntimeError as error:
        assert "StageCalc" in str(error), error
    else:
        assert result == {'CANCELLED'}, result
    assert len(bpy.data.objects) == count
    assert snapshot(mine) == before
    print("USER OBJECTS OK")


main()
