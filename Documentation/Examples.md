# Published examples

Compressor problems and design data from outside this project, for checking the design calculations. The [worked example in Theory.md](Theory.md#12-a-worked-example) was calculated from the same relations it illustrates, so it cannot check them.

Nothing here is implemented as a test yet.

## 1. Solved problems (NPTEL course notes)

Source: [NPTEL, Fluid Machinery, problems on compressors](https://archive.nptel.ac.in/content/storage2/courses/112104117/chapter_4/4_12a1.html), problems 5 to 7. Some inputs, and the answers to problem 6, are images on that page.

Air with $R = 287$ J/(kg·K) and $\gamma = 1.4$. The page does not state an angle convention in its text; the [convention in Theory.md](Theory.md#2-notation-and-velocity-triangles) (angles from axial) reproduces the answers.

The "Recalculated" values were obtained from the relations in Theory.md.

### Problem 7: one stage

**Given:** inlet 300 K and 1.0 bar (used as static values); degree of reaction 0.5; mean diameter 0.4 m; 15 000 rpm; blade height 0.08 m; $\beta_2 = \alpha_1 = 25°$; axial velocity 150 m/s; work-done factor 0.90; stage isentropic efficiency 0.85; mechanical efficiency 0.97.

| Result | Published | Recalculated |
|---|---|---|
| $\beta_1 = \alpha_2$ | 58.44° | 58.44° |
| Mass flow | 17.51 kg/s | 17.51 kg/s |
| Shaft power | 0.89 MW | 0.890 MW |
| Stage pressure ratio | 1.58 | 1.577 |
| Relative Mach number at rotor inlet | 0.83 | 0.825 |

### Problem 6: free vortex

**Given:** blade speed 150, 200 and 250 m/s at root, mean and tip; stagnation temperature rise 20 K and axial velocity 150 m/s, both constant along the span; work-done factor 0.93; degree of reaction 0.5 at the mean radius; swirl velocity inversely proportional to radius.

Published value, with the recalculated one in brackets:

| Angle | Root | Mean | Tip |
|---|---|---|---|
| $\alpha_1$ | 22.10° (22.24°) | 17.04° (17.05°) | 13.77° (13.78°) |
| $\beta_1$ | 30.71° (30.59°) | 45.75° (45.76°) | 54.88° (54.87°) |
| $\alpha_2$ | 53.74° (53.85°) | 45.75° (45.76°) | not given (39.40°) |
| $\beta_2$ | −19.95° (−20.25°) | 17.04° (17.05°) | 40.36° (40.21°) |

The mean values agree to 0.01°. Root and tip differ by up to 0.30°. The published root and tip values imply a slightly different mean swirl from the published mean angles, so rounding in the source is the likely cause, but that is not confirmed. A test of root and tip needs a tolerance of about 0.35°.

### Problem 5: six identical stages

**Given:** degree of reaction 0.5; $\beta_2 = 30°$; flow coefficient 0.5; first-stage inlet 290 K and 101 kPa stagnation, 87 kPa static; flow area 0.38 m²; six stages; mechanical efficiency 0.98. No work-done factor is given.

| Result | Published | Recalculated |
|---|---|---|
| Axial velocity | 135.51 m/s | 135.04 m/s |
| Mass flow | 56.20 kg/s | 55.98 kg/s |
| Shaft power | 10.68 MW | 10.57 MW |

The power is about 1 % lower. The published figures correspond to an inlet static temperature about 0.08 K below the one the given data produce.

## 2. NASA low-speed axial compressor

A real four-stage research compressor. Source: C. A. Wasserbauer, H. F. Weaver and R. G. Senyitko, [*NASA Low-Speed Axial Compressor for Fundamental Research*](https://ntrs.nasa.gov/api/citations/19950016775/downloads/19950016775.pdf), NASA TM-4635, 1995, Table I.

| Design parameter | Value |
|---|---|
| Stages | 4 repeating, plus an inlet guide vane |
| Tip radius, hub radius | 61.0 cm, 48.8 cm |
| Rotational speed | 980 rpm |
| Tip speed | 61.0 m/s |
| Axial velocity | 24.4 m/s |
| Mass flow | 12.3 kg/s |
| Pressure ratio, temperature ratio | 1.042, 1.013 |
| Blades, rotor and stator | 39, 52 |
| Chord at midspan, rotor and stator | 10.2 cm, 9.4 cm |
| Blade setting angle at midspan, rotor and stator | 43°, 42° |
| Axial gap between rows | 2.54 cm |
| Rotor tip clearance | 0.17 cm (1.40 % of span) |

The table does not agree with itself on speed: 980 rpm at a 61.0 cm radius is 62.6 m/s, not 61.0 m/s.

The report describes the facility. It does not give blade sections along the span or measured performance.

## Not covered

No outside check has been found yet for the diffusion factor, de Haller ratio, deviation, solidity or blade stress, and neither source is near the size or Reynolds number of a small printed compressor.
