# Roadmap

## Goal

A **turbomachinery geometry library for 3D printing**: give it a requirement and get back a checked design and printable parts. The main target is **multi-stage axial compressors**. The theory is in [Theory.md](Theory.md).

Today the library draws one ducted-fan rotor, one stator with a motor mount, and a propeller. That is the starting point, not the destination.

## What works today

- Mean-line velocity-triangle relations for a repeating stage (`CalcStageBladeAngles`) match the textbook forms.
- NACA four-digit camber and thickness equations.
- With default settings, the rotor, stator and propeller come out as watertight, single solids.
- Drawing leaves the rest of your file alone, and values that cannot work give a message.

## What is wrong today

These date from the original design; the port to Blender 5 deliberately left the design maths and geometry as they were. "Measured" means checked by running the code in Blender 5.3.

### Aerodynamics

| Problem | Detail |
|---|---|
| **No radial equilibrium** | $\psi$ and $R$ are held constant from hub to tip, with constant $C_x$. At the defaults the tip is asked for 6.5 times the work of the root (463, 1466 and 3032 J/kg at root, mid and tip). A free vortex gives equal work at every radius. |
| **Camber is about double** | The panel code uses $\tfrac12\tan(\Delta/2)$ for maximum camber, where a circular arc turning through $\Delta$ needs $\tfrac12\tan(\Delta/4)$. At the defaults the camber line turns 19.5° for 9.4° of flow turning at the root, and 15.4° for 7.4° at the tip (computed with the code's formula and camber position). Some extra camber is needed for deviation, but that depends on solidity and blade angle, and neither is considered. |
| **Trailing edge is cut off** | The profile generators drop the last point. With 25 points a blade has 93.7 % of its chord and ends in a blunt face (measured). |
| **Angles are applied at the wrong radii** | Flow angles are computed at the hub and tip radius, but the blade sections they set start and end elsewhere (at the defaults, from 10 to 35 mm instead of 12.5 to 32 mm). |
| **Linear blend along the span** | Twist and camber are interpolated linearly between two stations; the true variation is not linear. |
| **No design checks** | No de Haller or diffusion factor, no solidity, incidence or deviation, no Mach or Reynolds number, no pressure ratio or power. |
| **Equal blade counts** | Rotor and stator both default to 7. |
| **Rotor and stator do not share a flow path** | The rotor hub is 25 mm across and the stator's centre body 31.8 mm at the defaults. |

### Software design

| Problem | Detail |
|---|---|
| **Design maths lives in button handlers** | Camber and blade angles are computed inside the panel operators, so they cannot be tested or scripted without Blender. |
| **One motor and duct baked in** | Mounting tabs, wire slot, screw pattern, spoke count, rim and stator blade height are fixed numbers. Drawing a stator always makes an LED holder too. |
| **One stage only** | Objects have fixed names (`duct`, `can`, `blade0`) and each run deletes the previous ones, so stages cannot be stacked. |
| **Controls that do nothing** | Number of stages, clearance and stator name are not used. |
| **Fragile geometry construction** | Parts are built with interactive-style operators and long chains of booleans, which depend on selection and context. Parts are found by name, so a guard has to move your objects out of the way while it builds. |
| **Weak stress estimate** | The propeller's section area is not computed correctly from the twisted outline (from reading the code), centrifugal load only, result just printed. |
| **Broken features** | "Draw Stage in 2D" and `GenerateSpecSheet` raise errors. The mean-line radius default is the sum of the hub and tip radii instead of their average. |
| **Units are implicit** | Values are millimetres, but nothing says so to Blender. |

## How to improve it

The main change is to **separate the design from the drawing**.

```
requirements ──> design core ──> blade and part geometry ──> printable files
                 (plain Python,    (sections, flow path,       (STL or 3MF,
                  no Blender)       hubs, casings)              per part)
                      │
                      └──> report: velocity triangles, loading, stress, power
```

- **Design core.** Plain Python data objects for the flow path, stages and blade rows. Free vortex first, other vortex laws later. Every limit in the theory document is a check that passes, warns or fails.
- **Geometry.** Blade sections defined by camber angle and stagger at many radii, closed trailing edges with a minimum printable thickness, meshes built directly from data.
- **Parts.** Rotor discs, spacers, stator rings, casing sections, shaft and bearing seats, with clearances as parameters and an assembly that fits.
- **Checks.** Every exported part is watertight, above the minimum wall and edge thickness, and fits the printer.
- **Blender.** A front end for viewing and export, not the place where the design happens.

## Plan

Each step is finished when its check passes. **No hardware testing is planned**, so the checks are in software and the designs stay unverified until someone builds and measures them.

| Step | Work | Done when |
|---|---|---|
| 0. Stop the harm | Protect the user's objects; end the endless loop | **Done** |
| 1. Design core | Stage and multi-stage mean-line design, vortex law, annulus sizing, loading checks, stress and power | The worked example in the theory document is reproduced by tests |
| 2. Blades | Camber, deviation and stagger from the core; full-chord sections at many radii | Measured section angles of the mesh match the design |
| 3. One printable stage | Rotor, stator, casing, hub, shaft interface | Parts are watertight, meet the thickness limits and assemble without interference |
| 4. Multi-stage example | Stacked stages on a common flow path | A two or three stage example is generated with every design check passing |
| 5. Check against the outside | Compare predictions with published test data for a comparable low-speed stage (to be chosen), and with CFD if available | Differences recorded and explained |
| Later | Off-design estimates, other section families, more machine types | |

Fixing the camber, trailing edge and radii (steps 1 and 2) **changes the shapes the library produces**. The original behaviour stays available in the history.

## Decisions

| Question | Decided |
|---|---|
| What is the first compressor for? | A worked example design in the repository. There is no test rig. |

## Open decisions

| Question | Options | Leaning |
|---|---|---|
| Example size and speed | small and slow; near the material limit | slow and single-stage first: at 100 mm and 30 000 rpm one stage already needs about 1.5 kW |
| Printing process and material | FDM (PLA, PETG, filled nylon); resin; powder-bed nylon | decide before step 2, since it sets thickness, strength and clearance |
| Geometry engine | Blender meshes; a CAD kernel (for example build123d or CadQuery) with STEP export; both | keep the design core independent, start with Blender, revisit at step 3 |
| The ducted fan and propeller code | keep and repair; keep as examples; rebuild on the new core | keep as is until the core can reproduce the fan, then rebuild |
