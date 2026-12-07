"""End-to-end packaging check for the Blender 5.x extension.

Run via pytest (needs a `blender` binary on PATH; skipped otherwise):
    python3 -m pytest tests/test_extension_check.py -q

Two tests:

test_extension_packaging -- what it does, in order:
  1. builds the extension zip (`blender --command extension build`),
  2. checks the zip holds ONLY the add-on (the .py files + the
     manifest) -- this is what the manifest's [build]
     paths_exclude_pattern is for,
  3. installs the zip into a throwaway HOME and enables it
     (`extension install-file -r user_default --enable`),
  4. in a fresh headless run, checks BOTH panels are registered with
     their labels -- with the old code (no explicit bl_idname) both
     panels defaulted to "CustomPanel", one displaced the other, and
     this check fails,
  5. disables the extension (`bpy.ops.preferences.addon_disable`, the
     same operator the Get-Extensions UI uses) and checks it raises
     nothing and both panels go away; the old code's unregister raised
     mid-way (RuntimeError: missing bl_rna) and left a panel behind,
  6. enables it again in a FRESH session and checks both panels come
     back, then checks a further fresh run still has them.

test_extension_same_session_toggle -- toggles the extension OFF and ON
twice inside ONE Blender process, checking after every step that the
panels, the four operators (draw.rotor/stator/stage/prop) and every
Scene property register() adds are all gone after a disable and all
back after an enable, with nothing printed as an error. This is the
regression test for the unregister() leak: before the fix the first
re-enable raised "register_class(...): already registered as a subclass
'DrawRotor'" (operators and Scene properties survived the disable) and
the disable checks failed. Verified to fail against the commit before
the fix.

Blender always exits 0 after --python even on an uncaught exception, so
each probe prints a marker on success and the wrapper checks for the
markers (and for the absence of tracebacks) rather than exit codes.
"""
import os
import shutil
import subprocess
import zipfile

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLENDER = shutil.which("blender")

EXTENSION_ID = "ducted_fan_design_library"
MODULE_NAME = "bl_ext.user_default." + EXTENSION_ID

# The zip must hold exactly the add-on: the root .py files, the manifest
# and the LICENSE.
EXPECTED_ZIP_ENTRIES = {
    "LICENSE",
    "__init__.py",
    "DLUtils.py",
    "EDFLibrary.py",
    "GUI_DuctedFan.py",
    "GUI_prop.py",
    "PropLibrary.py",
    "TurboMachLib.py",
    "blender_manifest.toml",
}

# Shared probe snippets (run inside Blender via --python).
_PANELS_BODY = """
EXPECTED = {
    "VIEW3D_PT_ducted_fan": "Ducted Fan Design Library",
    "VIEW3D_PT_ducted_fan_prop": "Propeller Design Library",
}


def panel_state():
    state = {}
    for idname in EXPECTED:
        cls = getattr(bpy.types, idname, None)
        state[idname] = cls.bl_label if cls is not None else None
    return state
"""

PANELS_PROBE = """import bpy
""" + _PANELS_BODY + """
state = panel_state()
for idname, label in EXPECTED.items():
    assert state[idname] == label, \\
        "panel %s = %r, want %r" % (idname, state[idname], label)
# the old clash: both panels defaulted to this idname and one was
# displaced by the other; with explicit bl_idnames it must be absent
assert getattr(bpy.types, "CustomPanel", None) is None, \\
    "a panel is still registered under the clashing 'CustomPanel'"
print("PANELS OK", state)
"""

DISABLE_PROBE = """import bpy

MOD = %r
""" % MODULE_NAME + _PANELS_BODY + """
state = panel_state()
assert all(v is not None for v in state.values()), \\
    "panels not registered before disable: %r" % (state,)

bpy.ops.preferences.addon_disable(module=MOD)

state = panel_state()
assert all(v is None for v in state.values()), \\
    "panels still registered after disable: %r" % (state,)
print("DISABLE OK")

bpy.ops.wm.save_userpref()
print("SAVED")
"""

ENABLE_PROBE = """import bpy

MOD = %r
""" % MODULE_NAME + _PANELS_BODY + """
state = panel_state()
assert all(v is None for v in state.values()), \\
    "extension should be disabled at startup, got %r" % (state,)
print("DISABLED AT STARTUP OK")

bpy.ops.preferences.addon_enable(module=MOD)

state = panel_state()
for idname, label in EXPECTED.items():
    assert state[idname] == label, \\
        "after re-enable: %s = %r, want %r" % (idname, state[idname],
                                               label)
print("ENABLE OK")

bpy.ops.wm.save_userpref()
print("SAVED")
"""


def _env(home):
    """A minimal environment: HOME and BLENDER_USER_RESOURCES point into
    the throwaway dir, and any other XDG / BLENDER_USER_* overrides are
    removed, so the test never touches the real Blender profile."""
    env = os.environ.copy()
    env["HOME"] = str(home)
    for var in ("XDG_CONFIG_HOME", "XDG_CACHE_HOME", "XDG_DATA_HOME",
                "XDG_STATE_HOME", "BLENDER_USER_CONFIG",
                "BLENDER_USER_EXTENSIONS", "BLENDER_USER_DATAFILES",
                "BLENDER_USER_SCRIPTS"):
        env.pop(var, None)
    env["BLENDER_USER_RESOURCES"] = os.path.join(str(home), "blender")
    return env


def _run_blender(args, env, timeout=300):
    proc = subprocess.run([BLENDER] + args, capture_output=True,
                          text=True, timeout=timeout, env=env,
                          cwd=REPO_ROOT)
    return proc.returncode, proc.stdout + proc.stderr


def _write_probe(tmp_path, name, source):
    path = tmp_path / name
    path.write_text(source)
    return str(path)


@pytest.mark.skipif(BLENDER is None, reason="no blender binary on PATH")
def test_extension_packaging(tmp_path):
    home = tmp_path / "home"
    build_dir = tmp_path / "build"
    build_dir.mkdir()
    home.mkdir()
    env = _env(home)

    # 1. build the zip ------------------------------------------------
    rc, out = _run_blender([
        "--factory-startup", "-b", "--command", "extension", "build",
        "--source-dir", REPO_ROOT, "--output-dir", str(build_dir),
    ], env)
    assert rc == 0, out[-4000:]
    zips = list(build_dir.glob("*.zip"))
    assert len(zips) == 1, "expected one zip in %s, got %r" % (
        build_dir, [p.name for p in zips])
    zip_path = zips[0]

    # 2. the zip holds only the add-on --------------------------------
    with zipfile.ZipFile(zip_path) as zf:
        entries = {n[2:] if n.startswith("./") else n
                   for n in zf.namelist() if not n.endswith("/")}
    assert entries == EXPECTED_ZIP_ENTRIES, (
        "zip contents wrong.\n extra:   %r\n missing: %r" % (
            sorted(entries - EXPECTED_ZIP_ENTRIES),
            sorted(EXPECTED_ZIP_ENTRIES - entries)))

    # 3. install into the throwaway HOME and enable --------------------
    rc, out = _run_blender([
        "--factory-startup", "-b", "--command", "extension",
        "install-file", "-r", "user_default", "--enable", str(zip_path),
    ], env)
    assert rc == 0, out[-4000:]
    assert "Installed" in out, out[-4000:]

    # 4. fresh run: both panels registered -----------------------------
    probe = _write_probe(tmp_path, "probe_panels.py", PANELS_PROBE)
    rc, out = _run_blender(["-b", "--python", probe], env)
    assert "PANELS OK" in out, out[-4000:]
    assert "Traceback" not in out, out[-4000:]

    # 5. disable: raises nothing, panels gone, persisted ---------------
    probe = _write_probe(tmp_path, "probe_disable.py", DISABLE_PROBE)
    rc, out = _run_blender(["-b", "--python", probe], env)
    assert "DISABLE OK" in out, out[-4000:]
    assert "SAVED" in out, out[-4000:]
    # the old unregister raised mid-way and printed this
    assert "Exception in module unregister" not in out, out[-4000:]
    assert "Traceback" not in out, out[-4000:]

    # 6. re-enable in a fresh session, then a fresh run: panels back ---
    probe = _write_probe(tmp_path, "probe_enable.py", ENABLE_PROBE)
    rc, out = _run_blender(["-b", "--python", probe], env)
    assert "DISABLED AT STARTUP OK" in out, out[-4000:]
    assert "ENABLE OK" in out, out[-4000:]
    assert "Traceback" not in out, out[-4000:]

    probe = _write_probe(tmp_path, "probe_panels2.py", PANELS_PROBE)
    rc, out = _run_blender(["-b", "--python", probe], env)
    assert "PANELS OK" in out, out[-4000:]
    assert "Traceback" not in out, out[-4000:]


# Same-session toggle probe. The extension is installed and enabled
# before this process starts (the test does that); the process then
# toggles it off and on twice, checking after every step. The property
# list mirrors what register() adds -- written out independently of the
# implementation on purpose: if register() ever gains a property that
# unregister() does not remove, this test fails.
TOGGLE_PROBE = """import bpy
import contextlib
import io

MOD = "bl_ext.user_default.ducted_fan_design_library"
PANELS = ("VIEW3D_PT_ducted_fan", "VIEW3D_PT_ducted_fan_prop")
OPS = (("draw", "rotor"), ("draw", "stator"), ("draw", "stage"),
       ("draw", "prop"))
PROPS = (
    "nStages", "meanLineRadius", "rpm", "reaction", "flowCoefficient",
    "stageLoading", "rotorDia", "rotorName", "rotCenterOfTwistX",
    "rotCenterOfTwistY", "hubDia", "rotBladeThickness", "hubThickness",
    "hubLength", "shaftDia", "nRotBlades", "rotorRootChord",
    "rotorTipChord", "clearance", "statorName", "nStaBlades", "ductID",
    "ductThickness", "mountFaceXLoc", "mountCanID", "mountCanLength",
    "staBladeThickness", "ductLength", "staCenterOfTwistX",
    "staCenterOfTwistY", "staMotorScrewSpreadDia", "staMotorScrewHoleDia",
    "staMotorShaftHoleDia", "statorRootChord", "statorTipChord",
    "propName",
)


def everything(where, want):
    for idname, label in zip(PANELS, ("Ducted Fan Design Library",
                                      "Propeller Design Library")):
        cls = getattr(bpy.types, idname, None)
        got = cls.bl_label if cls is not None else None
        if want:
            assert got == label, \\
                "%s: panel %s = %r, want %r" % (where, idname, got, label)
        else:
            assert got is None, \\
                "%s: panel %s still registered" % (where, idname)
    if not want:
        stray = [n for n in dir(bpy.types)
                 if n.startswith("VIEW3D_PT_ducted_fan")]
        assert not stray, "%s: stray panel types %r" % (where, stray)
    for path in OPS:
        # NOTE: getattr on bpy.ops never raises -- bpy.ops creates
        # stubs on demand (hasattr(bpy.ops.anything) is always True).
        # Only poll() tells registration: it raises AttributeError
        # "... could not be found" for unregistered operators.
        obj = bpy.ops
        for part in path:
            obj = getattr(obj, part)
        try:
            obj.poll()
            got = True
        except AttributeError as ex:
            assert "could not be found" in str(ex), ex
            got = False
        assert got == want, \\
            "%s: operator %s registered=%s" % (where, ".".join(path), got)
    for name in PROPS:
        got = hasattr(bpy.types.Scene, name)
        assert got == want, "%s: Scene.%s registered=%s" % (where, name, got)


def toggle_op(fn, label, where):
    out, err = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            fn()
    except Exception as ex:
        raise AssertionError("%s: %s raised %r\\n%s"
                             % (where, label, ex, err.getvalue()))
    text = out.getvalue() + err.getvalue()
    for bad in ("Traceback", "Error", "Exception"):
        assert bad not in text, "%s: printed %r in %r" % (where, bad, text)


everything("startup", True)
print("STARTUP OK")

for i in (1, 2):
    toggle_op(lambda: bpy.ops.preferences.addon_disable(module=MOD),
              "addon_disable", "disable #%d" % i)
    everything("disable #%d" % i, False)
    print("DISABLE %d OK" % i)

    toggle_op(lambda: bpy.ops.preferences.addon_enable(module=MOD),
              "addon_enable", "enable #%d" % i)
    everything("enable #%d" % i, True)
    print("ENABLE %d OK" % i)

print("TOGGLE OK")
"""


@pytest.mark.skipif(BLENDER is None, reason="no blender binary on PATH")
def test_extension_same_session_toggle(tmp_path):
    """Toggle the extension off and on twice inside ONE Blender process.

    Regression test for the unregister() leak: before the fix the
    operators and Scene properties survived a disable, so the first
    re-enable raised "register_class(...): already registered as a
    subclass 'DrawRotor'" and the disable checks failed. Verified to
    fail without the fix.
    """
    home = tmp_path / "home"
    build_dir = tmp_path / "build"
    build_dir.mkdir()
    home.mkdir()
    env = _env(home)

    # build + install + enable, same setup as test_extension_packaging
    rc, out = _run_blender([
        "--factory-startup", "-b", "--command", "extension", "build",
        "--source-dir", REPO_ROOT, "--output-dir", str(build_dir),
    ], env)
    assert rc == 0, out[-4000:]
    zips = list(build_dir.glob("*.zip"))
    assert len(zips) == 1, "expected one zip in %s, got %r" % (
        build_dir, [p.name for p in zips])

    rc, out = _run_blender([
        "--factory-startup", "-b", "--command", "extension",
        "install-file", "-r", "user_default", "--enable", str(zips[0]),
    ], env)
    assert rc == 0, out[-4000:]
    assert "Installed" in out, out[-4000:]

    # one process: disable -> enable -> disable -> enable, fully
    # checked after every step (the probe asserts; markers below)
    probe = _write_probe(tmp_path, "probe_toggle.py", TOGGLE_PROBE)
    rc, out = _run_blender(["-b", "--python", probe], env)
    for marker in ("STARTUP OK", "DISABLE 1 OK", "ENABLE 1 OK",
                   "DISABLE 2 OK", "ENABLE 2 OK", "TOGGLE OK"):
        assert marker in out, out[-4000:]
    assert "Traceback" not in out, out[-4000:]