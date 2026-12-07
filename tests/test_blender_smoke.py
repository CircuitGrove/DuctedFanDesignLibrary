"""Run tests/blender_smoke.py inside headless Blender.

The smoke test itself needs a real bpy, so it cannot run under the
pytest stand-ins in conftest.py; this wrapper shells out to
`blender -b --python tests/blender_smoke.py` instead. It is skipped
automatically when no `blender` binary is on PATH.
"""
import os
import shutil
import subprocess

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SMOKE = os.path.join(REPO_ROOT, "tests", "blender_smoke.py")
BLENDER = shutil.which("blender")


@pytest.mark.skipif(BLENDER is None, reason="no blender binary on PATH")
def test_blender_smoke():
    proc = subprocess.run(
        [BLENDER, "-b", "--python", SMOKE],
        capture_output=True, text=True, timeout=1800,
    )
    output = proc.stdout + proc.stderr
    # blender -b always exits 0 after --python, even on a Python
    # exception, so the script's own markers are the real verdict.
    assert "SMOKE OK" in output, output[-4000:]
    assert "SMOKE FAILED" not in output
    assert proc.returncode == 0, output[-4000:]