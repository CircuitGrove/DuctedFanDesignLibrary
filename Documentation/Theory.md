# Turbomachinery theory, with a focus on axial compressors

This is the background for where the library is going: designing multi-stage axial compressors and generating 3D-printable geometry for them. It covers preliminary (mean-line and radial) design. It is not a substitute for CFD or testing.

The library does **not** yet implement most of this. See [Roadmap.md](Roadmap.md).

## Contents

1. [What a stage does](#1-what-a-stage-does)
2. [Notation and velocity triangles](#2-notation-and-velocity-triangles)
3. [Work: the Euler equation](#3-work-the-euler-equation)
4. [The three design coefficients](#4-the-three-design-coefficients)
5. [Pressure rise](#5-pressure-rise)
6. [Loading limits](#6-loading-limits)
7. [From flow angles to blade shape](#7-from-flow-angles-to-blade-shape)
8. [Along the span: radial equilibrium](#8-along-the-span-radial-equilibrium)
9. [Multiple stages](#9-multiple-stages)
10. [Losses and off-design behaviour](#10-losses-and-off-design-behaviour)
11. [Mechanical limits and 3D printing](#11-mechanical-limits-and-3d-printing)
12. [A worked example](#12-a-worked-example)
13. [References](#13-references)

## 1. What a stage does

An axial compressor stage is a **rotor** row followed by a **stator** row.

- The rotor does work on the air. It raises stagnation pressure and temperature and adds swirl.
- The stator does no work. It removes swirl, turning kinetic energy into static pressure, and sets the flow up for the next rotor.
- An optional **inlet guide vane** row ahead of the first rotor sets the swirl it sees.

In both rows the flow is slowed: the passage between blades acts as a diffuser. Slowing a flow against a rising pressure is what makes compressors harder than turbines: ask for too much in one row and the boundary layer separates. This is why one stage gives only a modest pressure rise and compressors need many.

A **ducted fan** is a single low-pressure stage (rotor plus stator) whose useful output is jet momentum. A **propeller** is an unducted rotor, usually analysed with blade-element and momentum theory instead; the relations below do not describe it.

## 2. Notation and velocity triangles

| Symbol | Meaning |
|---|---|
| $r$ | radius |
| $\omega$ | shaft speed, rad/s |
| $U = \omega r$ | blade speed |
| $C$ | absolute velocity |
| $W$ | velocity relative to the rotor |
| $C_x$ | axial velocity |
| $C_\theta$, $W_\theta$ | tangential (swirl) components |
| $\alpha$ | absolute flow angle, from the axial direction |
| $\beta$ | relative flow angle, from the axial direction |
| 1, 2, 3 | rotor inlet, rotor exit (stator inlet), stator exit |
| $h_0$, $T_0$, $p_0$ | stagnation enthalpy, temperature, pressure |

At any station the two frames are related by $\mathbf{W} = \mathbf{C} - \mathbf{U}$. With $\alpha$ positive in the direction of rotation and $\beta$ positive against it:

$$C_\theta = C_x \tan\alpha, \qquad W_\theta = C_x \tan\beta = U - C_\theta, \qquad U = C_x(\tan\alpha + \tan\beta)$$

These are the conventions `CalcStageBladeAngles` uses. [velocity_triangles.svg](velocity_triangles.svg) is a sketch of the blade rows and triangles; its labels are stored as Inkscape flowed text, which web browsers show as black boxes.

## 3. Work: the Euler equation

The torque on a blade row equals the rate of change of angular momentum of the air through it. For a rotor, the work per unit mass is

$$\Delta h_0 = U_2 C_{\theta 2} - U_1 C_{\theta 1}$$

At constant radius this is $\Delta h_0 = U\,\Delta C_\theta$. Everything a rotor does to the energy of the flow is in the change of swirl.

## 4. The three design coefficients

A preliminary design is usually set by three dimensionless numbers.

**Flow coefficient**, how fast the air moves through compared with the blade speed:

$$\phi = \frac{C_x}{U}$$

**Stage loading coefficient**, how much work the stage does:

$$\psi = \frac{\Delta h_0}{U^2}$$

**Degree of reaction**, the share of the static enthalpy rise that happens in the rotor:

$$R = \frac{h_2 - h_1}{h_3 - h_1}$$

For a **repeating stage** (same inlet and exit velocity) with constant $C_x$:

$$\psi = \phi(\tan\beta_1 - \tan\beta_2) = \phi(\tan\alpha_2 - \tan\alpha_1)$$

$$R = \frac{\phi}{2}(\tan\beta_1 + \tan\beta_2)$$

Solving for the four angles:

$$\tan\beta_1 = \frac{R + \psi/2}{\phi}, \qquad \tan\beta_2 = \frac{R - \psi/2}{\phi}$$

$$\tan\alpha_1 = \frac{1 - R - \psi/2}{\phi}, \qquad \tan\alpha_2 = \frac{1 - R + \psi/2}{\phi}$$

So choosing $\phi$, $\psi$ and $R$ at one radius fixes all the flow angles there. With $R = 0.5$ the rotor and stator triangles are mirror images.

Typical starting ranges are $\phi \approx 0.4$ to $0.7$, $\psi \approx 0.2$ to $0.45$, and $R \approx 0.5$ to $0.7$ at mid-span.

## 5. Pressure rise

The work raises the stagnation temperature:

$$\Delta T_0 = \frac{\Delta h_0}{c_p}$$

With stage isentropic efficiency $\eta_s$, the stage pressure ratio is

$$\frac{p_{03}}{p_{01}} = \left(1 + \eta_s \frac{\Delta T_0}{T_{01}}\right)^{\gamma/(\gamma-1)}$$

For air, $\gamma \approx 1.4$ and $c_p \approx 1005$ J/(kg·K). The shaft power the air absorbs is $P = \dot m\,\Delta h_0$.

Because $\Delta h_0 = \psi U^2$, **pressure rise is bought with blade speed**. Blade speed is limited by stress and by Mach number.

Over many stages, **polytropic efficiency** is the better figure to hold constant: overall isentropic efficiency falls as the pressure ratio rises even when every stage is equally good.

## 6. Loading limits

Two quick checks on how hard a blade row diffuses the flow. Apply both to the rotor (using $W$) and the stator (using $C$), at hub, mid-span and tip.

**de Haller ratio.** Keep

$$\frac{W_2}{W_1} \gtrsim 0.72 \qquad\text{and}\qquad \frac{C_3}{C_2} \gtrsim 0.72$$

**Lieblein diffusion factor**, which includes the effect of blade spacing:

$$DF = 1 - \frac{W_2}{W_1} + \frac{|\Delta W_\theta|}{2\,\sigma\, W_1}$$

where the **solidity** $\sigma = c/s$ is chord over blade spacing, $s = 2\pi r / Z$ for $Z$ blades. A design value below about 0.45 is comfortable; losses climb quickly above about 0.55 to 0.6.

## 7. From flow angles to blade shape

The air does not follow the blade exactly, so blade angles are not flow angles.

| Term | Meaning |
|---|---|
| blade (metal) angle $\beta'$ | direction of the camber line at the leading or trailing edge |
| incidence $i$ | inlet flow angle minus inlet blade angle |
| deviation $\delta$ | exit flow angle minus exit blade angle |
| camber $\theta$ | $\beta'_1 - \beta'_2$ |
| stagger $\xi$ | angle of the chord line from axial |

It follows that the flow turning is $\beta_1 - \beta_2 = \theta + i - \delta$.

**Deviation** can be estimated with Carter's rule:

$$\delta = \frac{m\,\theta}{\sqrt{\sigma}}, \qquad m = 0.23\left(\frac{2a}{c}\right)^2 + 0.002\,\beta'_2$$

where $a/c$ is the position of maximum camber from the leading edge and $\beta'_2$ is in degrees. Because $\delta$ depends on $\theta$, iterate.

For a **circular-arc** camber line with camber angle $\theta$:

$$\frac{\text{maximum camber}}{c} = \frac{1}{2}\tan\frac{\theta}{4}, \qquad \xi = \beta'_1 - \frac{\theta}{2}$$

**Section families.** Compressor practice uses NACA 65-series, C4 and double circular arc sections. The NACA four-digit sections this library uses were developed for isolated wings. They are a reasonable starting point at low speed, provided the camber is specified as an angle as above.

## 8. Along the span: radial equilibrium

Blade speed changes with radius, so one set of angles is not enough. The angles at different radii are also not independent: swirling flow needs a radial pressure gradient to hold it on a curved path. With no radial velocity, **simple radial equilibrium** is

$$\frac{dh_0}{dr} - T\frac{ds}{dr} = C_x\frac{dC_x}{dr} + \frac{C_\theta}{r}\frac{d(r C_\theta)}{dr}$$

If work and entropy are uniform along the span and $C_x$ is to be uniform too, then $r C_\theta$ must be constant: the **free vortex** law,

$$C_\theta = \frac{K}{r}$$

with a different $K$ before and after the rotor. Mid-span values (subscript $m$) then give the rest of the span:

$$\phi = \phi_m\frac{r_m}{r}, \qquad \psi = \psi_m\left(\frac{r_m}{r}\right)^2, \qquad R = 1 - (1 - R_m)\left(\frac{r_m}{r}\right)^2$$

Note what this means: **$\psi$ is not constant along the span.** Every radius does the same work, so the loading coefficient is highest at the hub and the reaction is lowest there. The hub usually limits the design. Other vortex laws (constant reaction, exponential, forced) trade this differently, and then $C_x$ varies with radius and must be solved for.

## 9. Multiple stages

**The annulus must shrink.** Density rises through the machine, so to keep $C_x$ roughly constant the flow area must fall:

$$A = \frac{\dot m}{\rho\, C_x}$$

either by raising the hub, lowering the casing, or both.

**Work-done factor.** End-wall boundary layers build up through the machine and reduce the work each rotor actually does:

$$\Delta h_0 = \lambda\, U\, \Delta C_\theta$$

with $\lambda$ near 0.98 for a first stage, falling to about 0.85 after many stages.

**Blade counts.** Rotor and stator wakes interact. Choose counts with no common factor, and avoid equal numbers, to reduce noise and forced vibration.

**Matching.** A stage that is fine alone may stall or choke in a stack, especially away from design speed, because the front and rear stages are pushed in opposite directions. Real machines handle this with bleed or variable vanes.

A design procedure:

1. Fix the requirement: mass flow, pressure ratio, shaft speed or drive, size limits.
2. Choose tip speed and hub-to-tip ratio within stress and Mach limits.
3. Choose mid-span $\phi$, $\psi$, $R$; get the number of stages from the work needed.
4. Size the annulus at each station.
5. Apply a vortex law and check loading at hub, mid and tip.
6. Choose solidity, chord and blade counts.
7. Set camber and stagger with incidence and deviation.
8. Check stress, vibration and manufacturability; iterate.

## 10. Losses and off-design behaviour

| Source | Notes |
|---|---|
| Profile loss | blade boundary layers and wakes; rises with diffusion and roughness |
| End-wall and secondary flow | large in short blades |
| Tip clearance | as a rough rule, 1 to 2 points of efficiency per 1 % of clearance over blade height |
| Shock loss | only when relative velocity approaches the speed of sound |

**Reynolds number** $Re = \rho W c / \mu$ matters at model scale. The classical correlations come from tests at higher Reynolds numbers; below roughly $2\times10^5$ expect higher loss and deviation than they predict.

**Stall and surge.** Throttling a compressor (raising back pressure) lowers the flow and raises incidence. Eventually blade rows stall; the whole system may then surge, with flow oscillating or reversing. The performance map (pressure ratio against mass flow at several speeds) with its surge line describes this. A mean-line design says nothing about how close to surge the machine will run.

## 11. Mechanical limits and 3D printing

**Centrifugal stress.** For a blade of constant cross-section, at its root:

$$\sigma_{root} = \frac{\rho\,\omega^2 (r_t^2 - r_h^2)}{2} = \frac{\rho\, U_t^2}{2}\left(1 - (r_h/r_t)^2\right)$$

A thin rotating rim carries $\sigma = \rho U^2$, and a real hub or disc needs its own analysis. Bending from air loads and centrifugal untwisting add to these.

For a PLA-like density of 1240 kg/m³ and a hub-to-tip ratio of 0.6:

| Allowable stress | Tip speed limit (blade root only) |
|---|---|
| 10 MPa | about 160 m/s |
| 20 MPa | about 225 m/s |

The allowable stresses are **assumed round figures**, not material data. Printed parts are weaker across layers, creep, fatigue and soften with temperature. Measure coupons from your own printer and material, and keep a generous safety factor.

**Vibration.** Blades must not have natural frequencies near shaft-speed multiples or the passing frequency of neighbouring rows. Check this over the whole speed range (a Campbell diagram).

**Printing.**

- Trailing edges need a minimum thickness the printer can make; a sharp edge will not print.
- Print orientation sets which way the part is weak.
- Layer lines are roughness on a surface a few centimetres long.
- Achievable tip clearance depends on dimensional accuracy, growth under load and shaft runout.
- Temperature rises with every stage; low-temperature plastics limit the stage count.

> **Safety.** A printed rotor can burst without warning, and the fragments are dangerous. Spin-test inside a containment that would stop them, stand out of the plane of rotation, and approach design speed in steps.

## 12. A worked example

A small repeating stage, free vortex. The numbers illustrate the method; they are not a tested design.

**Choices:** tip radius 50 mm, hub radius 30 mm, 30 000 rpm, sea-level inlet, mid-span $\phi = 0.55$, $\psi = 0.25$, $R = 0.5$, $\eta_s = 0.80$, $\lambda = 0.95$.

Mid-span blade speed is 125.7 m/s, tip speed 157.1 m/s, axial velocity 69.1 m/s.

| Station | $r$ mm | $\psi$ | $R$ | $\beta_1$ | $\beta_2$ | $\alpha_1$ | $\alpha_2$ | rotor $W_2/W_1$ | stator $C_3/C_2$ |
|---|---|---|---|---|---|---|---|---|---|
| hub | 30 | 0.444 | 0.11 | 24.4° | −8.6° | 42.3° | 56.6° | 0.92 | 0.74 |
| mid | 40 | 0.250 | 0.50 | 48.7° | 34.3° | 34.3° | 48.7° | 0.80 | 0.80 |
| tip | 50 | 0.160 | 0.68 | 59.9° | 53.7° | 28.6° | 42.3° | 0.85 | 0.84 |

The hub stator is the tightest. Raising mid-span $\psi$ to 0.30 would take it below 0.72, which is why 0.25 was chosen.

**Performance.** Work per stage 3.75 kJ/kg, temperature rise 3.7 K, stage pressure ratio about 1.037, mass flow 0.41 kg/s, **shaft power about 1.55 kW per stage**. The relative Mach number at the tip is 0.41.

| Stages | Overall pressure ratio | Exit hub radius | Shaft power |
|---|---|---|---|
| 1 | 1.037 | 30.6 mm | 1.5 kW |
| 3 | 1.113 | 31.7 mm | 4.6 kW |
| 5 | 1.192 | 32.8 mm | 7.7 kW |

**Mid-span rotor blading** (solidity 1.0, chord 18 mm, incidence 0, maximum camber at mid-chord): about 14 blades, diffusion factor 0.35, flow turning 14.4°, camber 20.1°, deviation 5.8°, stagger 38.6°, Reynolds number about $1.2\times10^5$.

**Blade root stress** at this speed, PLA-like density: about 10 MPa.

Three lessons from the numbers:

- Each printable stage gives only a few percent of pressure rise.
- **Drive power, not geometry, is likely the first limit.** Power scales roughly with $\omega^3 r^5$ for similar designs, so halving the speed cuts it to an eighth (and the pressure rise to about a quarter).
- The Reynolds number is low enough that real losses will exceed textbook estimates.

## 13. References

- S. L. Dixon and C. A. Hall, *Fluid Mechanics and Thermodynamics of Turbomachinery*
- H. I. H. Saravanamuttoo, G. F. C. Rogers, H. Cohen and others, *Gas Turbine Theory*
- N. A. Cumpsty, *Compressor Aerodynamics*
- R. H. Aungier, *Axial-Flow Compressors*, ASME Press
- NASA SP-36, *Aerodynamic Design of Axial-Flow Compressors*, 1965
