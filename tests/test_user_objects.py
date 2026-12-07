"""Run tests/blender_user_objects.py inside headless Blender (skipped
when no `blender` binary is on PATH)."""
import os
import shutil
import subprocess

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(REPO_ROOT, "tests", "blender_user_objects.py")
BLENDER = shutil.which("blender")


@pytest.mark.skipif(BLENDER is None, reason="no blender binary on PATH")
def test_user_objects_survive():
    proc = subprocess.run(
        [BLENDER, "--factory-startup", "-b", "--python", SCRIPT],
        capture_output=True, text=True, timeout=600,
    )
    output = proc.stdout + proc.stderr
    # blender -b exits 0 even after an exception: look for the marker.
    assert "USER OBJECTS OK" in output, output[-4000:]
