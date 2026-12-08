# Ducted Fan Design Library

A Blender add-on for designing ducted fans (EDFs), multi-stage turbomachinery and propellers for RC aircraft: NACA 4-series blade profiles, rotor, stator and propeller geometry, stage and blade-angle calculations, and blade stress.

## Goal

A turbomachinery geometry library for 3D printing, with multi-stage axial compressors as the main target. Today it draws a ducted-fan rotor and stator and a propeller.

- [Documentation/Theory.md](Documentation/Theory.md): turbomachinery theory, focused on axial compressors
- [Documentation/Roadmap.md](Documentation/Roadmap.md): where the library is going, and what is wrong with it today
- [Documentation/Examples.md](Documentation/Examples.md): published problems and design data to check the calculations against

**This is not yet a tool for designing parts you can trust at speed**, and its designs are not being tested on hardware. Read the known issues first.

## About this version

This is a port of the original add-on (Blender 2.71, Python 3.4, SciPy) to Blender 5.3. SciPy is no longer needed. The math was not changed, and the tests compare the core calculations against values recorded from the original code.

For the original, see commit [`ba727e3`](https://github.com/CircuitGrove/DuctedFanDesignLibrary/tree/ba727e3).

## Requirements

- Blender 5.3 or newer (tested on 5.3.0)

No other Python packages are needed.

## Install

1. Build the extension from the repository folder:

       blender --command extension build --source-dir . --output-dir ..

2. In Blender: **Edit > Preferences > Get Extensions**, open the menu at the top right, choose **Install from Disk** and pick the zip file.

## Use

In the 3D viewport press **N** to open the sidebar:

- **Ducted Fan** tab: stage design values, and rotor and stator geometry (**Draw rotor**, **Draw stator**). Drawing a stator also creates a separate `Convex Hull` part with the LED holes.
- **Propeller** tab: **Draw Propellor**.

## Known issues

- Blade geometry has known errors (camber, trailing edge, spanwise angles). See [the roadmap](Documentation/Roadmap.md).
- **Draw Stage in 2D** raises an error (it calls a function that does not exist).
- `LinearStageProps.GenerateSpecSheet` raises an error before it finishes writing.

## Repository contents

- `EDFLibrary.py`, `PropLibrary.py`, `TurboMachLib.py`, `DLUtils.py`: the library
- `GUI_DuctedFan.py`, `GUI_prop.py`: the two sidebar panels
- `Documentation/`: theory, roadmap and published examples
- `tests/`: tests

## Tests

    python3 -m pytest tests

Needs `pytest`. The math tests run without Blender; the other tests run when a `blender` command (5.3 or newer) is on the PATH and are skipped otherwise.

## License

Copyright (C) 2013, 2014, 2026 André Roy. See the notice at the top of each source file.

GNU Affero General Public License, version 3 or later. See [LICENSE](LICENSE).

## Contact

Use the [issues on GitHub](https://github.com/CircuitGrove/DuctedFanDesignLibrary/issues).
