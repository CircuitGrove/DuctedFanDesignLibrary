"""Tests for the pure functions of the DuctedFanDesignLibrary.

Two kinds of expected values, in the test names:

- test_independent_*  -- expected values justified from first principles
  (reasoning in the comment). They make no claim about today's code being
  correct; if one ever disagrees with the code, the disagreement goes to
  an issue, not into a code change.
- test_recorded_*     -- golden values recorded in tests/golden/*.json by
  running the UNCHANGED functions on fixed inputs. They pin today's
  behaviour; they do not claim it is correct.

tests/conftest.py replaces bpy/mathutils/numpy/scipy with stand-ins that
raise on any attribute access, so every test below also proves the code
path never touched Blender.
"""
import json
import math
import os

GOLDEN_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "golden")


def _close(a, b, rel=1e-9, atol=0.0):
    """Manual approximate comparison.

    pytest.approx is NOT used: it probes sys.modules['numpy'] internally,
    which would trip (or bypass) the raising stand-ins in conftest.py.
    """
    return abs(a - b) <= max(atol, rel * max(abs(a), abs(b)))


def _golden(name):
    with open(os.path.join(GOLDEN_DIR, name)) as f:
        return json.load(f)


# --------------------------------------------------------------------------
# DLUtils: interp1d, CrossProd, CalcNorm
# --------------------------------------------------------------------------

def test_independent_interp1d_is_straight_line_interpolation():
    # interp1d(x1,x2,y1,y2,x) evaluates the straight line through
    # (x1,y1) and (x2,y2):  y(x) = y1 + (y2-y1)*(x-x1)/(x2-x1).
    # At the endpoints it must return y1 resp. y2; at the midpoint the
    # average. These values are exact in binary floating point here.
    from ddfl import DLUtils
    assert DLUtils.interp1d(0.0, 1.0, 10.0, 20.0, 0.0) == 10.0
    assert DLUtils.interp1d(0.0, 1.0, 10.0, 20.0, 1.0) == 20.0
    assert DLUtils.interp1d(0.0, 1.0, 10.0, 20.0, 0.25) == 12.5
    # decreasing y and negative x range must behave the same way
    assert DLUtils.interp1d(2.0, 6.0, 8.0, 0.0, 4.0) == 4.0
    assert DLUtils.interp1d(-1.0, -5.0, 100.0, 20.0, -3.0) == 60.0


def test_independent_cross_product_is_right_handed_and_antisymmetric():
    # CrossProd is the standard component formula
    #   a x b = (a1 b2 - a2 b1, a2 b0 - a0 b2, a0 b1 - a1 b0)
    # For the right-handed unit axes this gives e1 x e2 = e3 (cyclic),
    # a x a = 0, and swapping arguments flips the sign.
    from ddfl import DLUtils
    ex = [1.0, 0.0, 0.0]
    ey = [0.0, 1.0, 0.0]
    ez = [0.0, 0.0, 1.0]
    assert DLUtils.CrossProd(ex, ey) == ez
    assert DLUtils.CrossProd(ey, ez) == ex
    assert DLUtils.CrossProd(ez, ex) == ey
    assert DLUtils.CrossProd(ex, ex) == [0.0, 0.0, 0.0]
    a = [1.0, 2.0, 3.0]
    b = [-4.0, 5.0, 6.0]
    # hand-computed: (2*6-3*5, 3*(-4)-1*6, 1*5-2*(-4)) = (-3,-18,13)
    assert DLUtils.CrossProd(a, b) == [-3.0, -18.0, 13.0]
    assert DLUtils.CrossProd(b, a) == [3.0, 18.0, -13.0]


class _Vec(list):
    """Minimal stand-in for the vector type CalcNorm expects.

    CalcNorm itself is pure arithmetic, but its inputs must support
    subtraction (in ConvexHull they are mathutils.Vector objects).
    """

    def __sub__(self, other):
        return _Vec(a - b for a, b in zip(self, other))


def test_independent_calcnorm_is_cross_of_edge_vectors():
    # CalcNorm(vert1, vert2, vert3) = (vert2-vert1) x (vert3-vert1),
    # the outward normal of the triangle's plane by the right-hand rule.
    # For the unit right triangle in the z=0 plane this is +z.
    from ddfl import DLUtils
    n = DLUtils.CalcNorm(_Vec([0.0, 0.0, 0.0]),
                         _Vec([1.0, 0.0, 0.0]),
                         _Vec([0.0, 1.0, 0.0]))
    assert list(n) == [0.0, 0.0, 1.0]
    # reversing two vertices flips the normal
    n2 = DLUtils.CalcNorm(_Vec([0.0, 0.0, 0.0]),
                          _Vec([0.0, 1.0, 0.0]),
                          _Vec([1.0, 0.0, 0.0]))
    assert list(n2) == [0.0, 0.0, -1.0]


def test_recorded_interp1d():
    from ddfl import DLUtils
    for case in _golden("interp1d.json"):
        assert DLUtils.interp1d(*case["args"]) == case["out"], case


def test_recorded_crossprod():
    from ddfl import DLUtils
    for case in _golden("crossprod.json"):
        assert DLUtils.CrossProd(case["a"], case["b"]) == case["out"], case


# --------------------------------------------------------------------------
# TurboMachLib.NACA4Profile
# --------------------------------------------------------------------------

def test_independent_naca00xx_has_max_thickness_t_at_30_percent_chord():
    # Standard NACA 4-digit thickness distribution:
    #   yt(x) = 5t (0.2969 x^0.5 - 0.126 x - 0.3516 x^2
    #          + 0.2843 x^3 - 0.1015 x^4),  t = thickness as a fraction.
    # Its maximum (about t/2 in yt, so about t in full thickness 2*yt)
    # lies near x = 0.30 chord (e.g. Wikipedia "NACA airfoil": max
    # thickness at 30% chord). With camber = 0 the code sets yc = 0 and
    # dycdx = 0 (theta = 0), so the upper surface is exactly +yt and the
    # lower exactly -yt: the profile must be symmetric about y = 0 and the
    # largest y of the upper surface equals half the thickness.
    from ddfl import TurboMachLib
    chord = 100.0
    t = 0.12  # 12% thick -> full thickness 12 mm at the max
    npts = 2000
    verts = TurboMachLib.NACA4Profile(camber=0.0, thickness=12.0,
                                      camberPos=30.0, chord=chord,
                                      npts=npts)
    # first npts vertices are the upper surface, leading edge to trailing
    # edge; the rest are the lower surface in reverse order
    upper = verts[:npts]
    lower = verts[npts:]
    assert len(verts) == 2 * npts - 1

    i_max = max(range(npts), key=lambda i: upper[i][1])
    x_at_max = upper[i_max][0] / chord
    thickness = max(v[1] for v in verts) - min(v[1] for v in verts)

    # first-principles checks (tolerances cover the discrete sampling)
    assert abs(x_at_max - 0.30) < 0.02          # max thickness ~ 30% chord
    assert _close(thickness, t * chord, rel=0.01)
    # symmetry about y = 0: upper and lower surfaces are mirrors
    for iu in range(npts):
        for il in range(len(lower)):
            if abs(upper[iu][0] - lower[il][0]) < 1e-9:
                assert _close(upper[iu][1], -lower[il][1], atol=1e-9)
                break


def test_recorded_naca4profile():
    from ddfl import TurboMachLib
    for case in _golden("naca4profile.json"):
        verts = TurboMachLib.NACA4Profile(**case["kwargs"])
        assert len(verts) == len(case["out"])
        for got, want in zip(verts, case["out"]):
            assert list(got) == want


# --------------------------------------------------------------------------
# PropLibrary: BladeAxialStress, PropellerProps
# --------------------------------------------------------------------------

def test_independent_blade_axial_stress_scales_with_rpm_squared():
    # Centrifugal loading of a blade element: F = m * omega^2 * r, and
    # stress = accumulated force / cross-section area. Doubling the rpm
    # doubles omega, so every force -- and every stress -- must grow by
    # exactly 4 (a factor of two is exact in binary floating point, and
    # squaring/multiplying by powers of two does not round).
    from ddfl import PropLibrary
    spanPts = [0, 10, 20, 30]
    areaArray = [400, 300, 200, 100]
    s1 = PropLibrary.BladeAxialStress(spanPts, areaArray, 40e6, 1300, 15000)
    s2 = PropLibrary.BladeAxialStress(spanPts, areaArray, 40e6, 1300, 30000)
    assert s2 == [4.0 * v for v in s1]
    # sanity: tensile stress must be positive everywhere
    assert all(v > 0 for v in s1)


def test_independent_blade_axial_stress_length_mismatch_returns_empty():
    # Documented guard: unequal input lengths return an empty list.
    from ddfl import PropLibrary
    assert PropLibrary.BladeAxialStress([0, 1], [1, 2, 3], 1.0, 1.0, 1.0) == []


def test_recorded_blade_axial_stress():
    from ddfl import PropLibrary
    case = _golden("blade_axial_stress.json")
    inp = case["inputs"]
    out = PropLibrary.BladeAxialStress(inp["spanPts"], inp["areaArray"],
                                       inp["YoungsModulus"], inp["density"],
                                       inp["rpm"])
    assert out == case["out"]


def test_recorded_propeller_props_allouette():
    # Pins the attribute values Allouette() assigns today.
    from ddfl import PropLibrary
    pp = PropLibrary.PropellerProps()
    pp.Allouette()
    got = {k: v for k, v in sorted(vars(pp).items())}
    assert got == _golden("propeller_props.json")["Allouette"]


def test_recorded_propeller_props_standard():
    # Pins the attribute values Standard() assigns today.
    from ddfl import PropLibrary
    pp = PropLibrary.PropellerProps()
    pp.Standard()
    got = {k: v for k, v in sorted(vars(pp).items())}
    assert got == _golden("propeller_props.json")["Standard"]


# --------------------------------------------------------------------------
# EDFLibrary: CalcStageBladeAngles, StageCalc
# --------------------------------------------------------------------------

def test_independent_stage_velocity_triangles():
    # Velocity-triangle identities for a single stage (angles in radians):
    #   U    = omega * r = rpm/60 * 2*pi * (radius/1000)     [m/s]
    #   Cx   = phi * U                                        [m/s]
    #   W1 sin(beta1) = Cx tan(beta1)
    #                     = phi*U * (psi/phi + (2R-psi)/(2 phi))
    #                     = U (R + psi/2)
    #   => CTheta1 = U - W1 sin(beta1) = U (1 - R - psi/2)
    #   W2 sin(beta2) = Cx tan(beta2) = U (R - psi/2)
    #   => CTheta2 = U (1 - R + psi/2)
    # Hence alpha1 = atan((1 - R - psi/2)/phi) and
    #       alpha2 = atan((1 - R + psi/2)/phi): both independent of U,
    # i.e. of rpm and radius -- a pure incidence/reaction statement.
    from ddfl import EDFLibrary
    R, psi, phi, rpm, radius = 0.9, 0.3, 0.6, 30000.0, 32.0
    sp = EDFLibrary.CalcStageBladeAngles(R=R, phi=phi, psi=psi,
                                         rpm=rpm, radius=radius)
    U = rpm / 60 * 2 * math.pi * radius / 1000
    assert _close(sp.Cx, phi * U, rel=1e-12)
    assert _close(sp.alpha1, math.atan((1 - R - psi / 2) / phi), rel=1e-12)
    assert _close(sp.alpha2, math.atan((1 - R + psi / 2) / phi), rel=1e-12)
    # and the same angles at a different rpm/radius: rpm- and
    # radius-independence of alpha1/alpha2 per the derivation above
    sp2 = EDFLibrary.CalcStageBladeAngles(R=R, phi=phi, psi=psi,
                                          rpm=15000.0, radius=14.4)
    assert _close(sp2.alpha1, sp.alpha1, rel=1e-12)
    assert _close(sp2.alpha2, sp.alpha2, rel=1e-12)
    # Cx does scale with U (rpm and radius) at fixed phi:
    # Cx2/Cx = (15000/30000) * (14.4/32)
    assert _close(sp2.Cx, sp.Cx * (15000.0 / 30000.0) * (14.4 / 32.0),
                  rel=1e-12)


def test_independent_stagecalc_converges_Cx_of_root_and_tip_to_mean():
    # StageCalc keeps the stage loading psi constant along the span by
    # bisecting phi at the root and at the tip until the axial velocity
    # Cx = phi*U(radius) matches the mean-line Cx to 1e-3 (the loop's own
    # tolerance). At convergence the bisection guarantee must hold, and
    # the mean-line Cx must equal phi*U at the mean radius
    # (rootRadius+tipRadius)/2.
    from ddfl import EDFLibrary
    rootRadius, tipRadius = 14.4, 32.0
    phi, rpm = 0.6, 30000.0
    lsp = EDFLibrary.StageCalc(R=0.9, phi=phi, psi=0.3, rpm=rpm,
                               rootRadius=rootRadius, tipRadius=tipRadius)
    assert abs(lsp.rootProps.Cx - lsp.meanProps.Cx) <= 1e-3
    assert abs(lsp.tipProps.Cx - lsp.meanProps.Cx) <= 1e-3
    meanRadius = (rootRadius + tipRadius) / 2
    U_mean = rpm / 60 * 2 * math.pi * meanRadius / 1000
    assert _close(lsp.meanProps.Cx, phi * U_mean, rel=1e-12)
    assert lsp.meanProps.radius == meanRadius


def test_recorded_calc_stage_blade_angles():
    from ddfl import EDFLibrary
    for case in _golden("calc_stage_blade_angles.json"):
        sp = EDFLibrary.CalcStageBladeAngles(**case["kwargs"])
        for k, want in case["out"].items():
            assert getattr(sp, k) == want, (case["kwargs"], k)


def test_recorded_stage_calc():
    from ddfl import EDFLibrary
    case = _golden("stage_calc.json")
    lsp = EDFLibrary.StageCalc(**case["inputs"])
    out = case["out"]
    assert lsp.rootRadius == out["rootRadius"]
    assert lsp.tipRadius == out["tipRadius"]
    for which in ("rootProps", "meanProps", "tipProps"):
        p = getattr(lsp, which)
        for k, want in out[which].items():
            assert getattr(p, k) == want, (which, k)


def _stage(**overrides):
    from ddfl import EDFLibrary
    values = dict(R=0.9, phi=0.6, psi=0.3, rpm=30000,
                  rootRadius=12.5, tipRadius=32.0)
    values.update(overrides)
    return EDFLibrary.StageCalc(**values)


def test_independent_stage_calc_returns_for_high_flow_coefficient():
    # Axial velocity is the same at every radius, whatever phi is. These
    # values need a root flow coefficient above 2 and used to never return.
    for phi in (1.2, 3.0, 10.0):
        s = _stage(phi=phi)
        assert abs(s.rootProps.Cx - s.meanProps.Cx) <= 1e-3
        assert abs(s.tipProps.Cx - s.meanProps.Cx) <= 1e-3


def test_independent_stage_calc_rejects_impossible_values():
    import pytest
    for bad in (dict(phi=0), dict(phi=-1), dict(rootRadius=0),
                dict(tipRadius=0), dict(rpm=-1)):
        with pytest.raises(ValueError):
            _stage(**bad)

