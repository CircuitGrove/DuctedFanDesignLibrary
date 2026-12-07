"""Pytest configuration for the DuctedFanDesignLibrary.

Every library module imports bpy / mathutils (and DLUtils also imports
bmesh, since the Blender 5.3 port) at the top. The functions under test
are pure, so this conftest installs stand-ins for bpy, mathutils and
bmesh into sys.modules BEFORE any library module is imported.

The stand-ins raise on ANY attribute access, so a test that passes proves
the code path it exercised never touched Blender.

The library modules use RELATIVE imports (`from . import DLUtils`), so
they can only be imported as part of a package. The repo root IS the
extension package, so this conftest registers a stand-in package whose
__path__ is the repo root, and the tests import the modules through it
(`from ddfl import DLUtils`). "ddfl" is only an alias: the repo folder
can have any name. The real root __init__.py is deliberately NOT
executed -- it imports the GUI modules, which need real bpy.

Note: the GUI_*.py modules cannot be imported under these stand-ins --
they subclass bpy.types.Operator / bpy.types.Panel at import time -- and
they contain no pure functions, so tests/ does not import them.
"""
import os
import sys
import types

# The repo root (where the library modules live) is the extension
# package. Register it under the alias the tests import, and under its
# folder name (which pytest uses), without running the real __init__.py
# (which imports the GUI modules and needs real bpy).
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _alias in ("ddfl", os.path.basename(REPO_ROOT)):
    if _alias not in sys.modules:
        _pkg = types.ModuleType(_alias)
        _pkg.__path__ = [REPO_ROOT]
        sys.modules[_alias] = _pkg


def _make_stub(name):
    """A module stand-in whose every attribute access raises."""
    mod = types.ModuleType(name)

    def __getattr__(item):
        raise AssertionError(
            "a supposedly pure code path used %s.%s -- it is not pure"
            % (name, item))

    # PEP 562 module-level __getattr__
    mod.__getattr__ = __getattr__
    return mod


for _name in ("bpy", "mathutils", "bmesh", "numpy", "scipy"):
    sys.modules[_name] = _make_stub(_name)

# Keep numpy/scipy stand-ins around as well: the port dropped the
# scipy.spatial/numpy imports from DLUtils, but the stubs keep the
# "pure path" guarantee airtight should anything ever reach for them.

# DLUtils used to do `import scipy.spatial`; both levels must exist, and the
# submodule stand-in raises when scipy.spatial.ConvexHull is touched.
sys.modules["scipy.spatial"] = _make_stub("scipy.spatial")
sys.modules["scipy"].spatial = sys.modules["scipy.spatial"]
# Make the scipy stand-in look like a (empty) package so the import
# machinery is happy.
sys.modules["scipy"].__path__ = []