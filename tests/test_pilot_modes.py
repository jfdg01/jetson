"""Pure-function guards for the demo UI's pilot + delivery additions.

Server-free by construction: everything here is a plain function in
runners/carla_debug_ui.py, so `make test` runs it with no CARLA, no SITL and no
Jetson. The stateful half (WARM/COLD delivery, follow-mode cycling, AUTO refusing
to run without a copter) is asserted through the real widgets in the UI's own
`--selftest`, which needs a CARLA to build a client at all.

The sign asserts are the point. A flipped key->NED mapping does not crash, it flies
the copter away from the target, and in a sim that reads as "the follow does not
work" rather than as a typo.
"""
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "runners"))

carla = pytest.importorskip("carla", reason="carla egg needed to import the UI module")
ui = pytest.importorskip("carla_debug_ui")
cr = pytest.importorskip("carla_render")


def test_manual_velocity_signs():
    """North-up nadir: w is north, d is east, e is UP (vd is down-positive)."""
    v = 5.0
    assert ui.manual_velocity({"w"}, v) == (v, 0.0, 0.0)
    assert ui.manual_velocity({"s"}, v) == (-v, 0.0, 0.0)
    assert ui.manual_velocity({"d"}, v) == (0.0, v, 0.0)
    assert ui.manual_velocity({"a"}, v) == (0.0, -v, 0.0)
    assert ui.manual_velocity({"q"}, v) == (0.0, 0.0, v)     # down
    assert ui.manual_velocity({"e"}, v) == (0.0, 0.0, -v)    # up
    assert ui.manual_velocity(set(), v) == (0.0, 0.0, 0.0)
    # opposites cancel rather than latching whichever was pressed last
    assert ui.manual_velocity({"w", "s"}, v) == (0.0, 0.0, 0.0)
    # diagonals compose, and nothing is normalised -- the cap is per-axis
    assert ui.manual_velocity({"w", "d"}, v) == (v, v, 0.0)


def test_manual_velocity_is_relative_to_the_view():
    """w flies toward the TOP OF THE SCREEN at whatever yaw the view is rotated to.

    The nadir camera rotates (arrow keys yaw the gimbal), and a world-absolute wasd
    then steers sideways or backwards on screen -- which reads as the controls being
    broken, not as a frame mismatch. So the check is stated in screen terms and run
    through the real projection: push w, and the copter's velocity must move the
    scene DOWN the screen (the drone goes up-screen), at every yaw.
    """
    v = 5.0
    ground = carla.Location(cr.BASE_N, cr.BASE_E, 0.0)   # right under the start pose
    for yaw in (0.0, 90.0, 180.0, -90.0, 37.0):
        vn, ve, vd = ui.manual_velocity({"w"}, v, yaw)
        assert abs(vd) < 1e-9
        assert abs((vn ** 2 + ve ** 2) ** 0.5 - v) < 1e-9, "yaw must not change speed"
        # where that velocity puts the camera, one second on, in CARLA world axes
        here = cr.ned_to_carla(0.0, 0.0, -50.0, np.radians(yaw))
        there = cr.ned_to_carla(vn, ve, -50.0, np.radians(yaw))
        # a point on the ground under the start pose: it must slide toward the
        # bottom of the frame (screen y grows downward) and not sideways
        u0, w0 = ui.project(ground, here)
        u1, w1 = ui.project(ground, there)
        assert w1 > w0 + 1.0, f"yaw {yaw}: w must move the scene down-screen"
        assert abs(u1 - u0) < 1.0, f"yaw {yaw}: w must not slide the scene sideways"
    # and d is screen-right: the scene slides left
    vn, ve, _ = ui.manual_velocity({"d"}, v, 37.0)
    here = cr.ned_to_carla(0.0, 0.0, -50.0, np.radians(37.0))
    there = cr.ned_to_carla(vn, ve, -50.0, np.radians(37.0))
    assert ui.project(ground, there)[0] < ui.project(ground, here)[0]


def test_spectator_wasd_is_horizontal_at_every_pitch():
    """Free cam: wasd stays parallel to the ground, qe is pure altitude.

    The camera basis taken raw made `w` dive into the road at the nadir pitch this
    panel actually flies at, which reads as the drone falling out of the sky rather
    than as a wrong basis vector. Stated the same way as the copter's key test: at
    every pitch, the horizontal keys must not change altitude, and `w` must still put
    the drone up-screen.
    """
    ground = carla.Location(0.0, 0.0, 0.0)
    for pitch in (-90.0, -89.0, -45.0, 0.0):
        for yaw in (0.0, 90.0, 180.0, -90.0, 37.0):
            t = carla.Transform(carla.Location(0.0, 0.0, 50.0),
                                carla.Rotation(pitch=pitch, yaw=yaw, roll=0.0))
            fwd, right, up = ui.spectator_basis(t)
            for name, v in (("fwd", fwd), ("right", right)):
                assert abs(v.z) < 1e-9, f"pitch {pitch}: {name} must be horizontal"
                assert abs((v.x ** 2 + v.y ** 2) ** 0.5 - 1.0) < 1e-6, "unit length"
            assert (up.x, up.y, up.z) == (0.0, 0.0, 1.0), "qe is world altitude"
            assert abs(fwd.x * right.x + fwd.y * right.y) < 1e-9, "fwd _|_ right"
            if pitch != -90.0:
                continue      # a point under the camera is only in frame at nadir
            # w is up-screen: a ground point under the camera slides down the frame
            there = carla.Transform(t.location + fwd * 5.0, t.rotation)
            assert ui.project(ground, there)[1] > ui.project(ground, t)[1] + 1.0, \
                f"yaw {yaw}: w must move the scene down-screen"
            # ...and d is screen-right, so the scene slides left
            dright = carla.Transform(t.location + right * 5.0, t.rotation)
            assert ui.project(ground, dright)[0] < ui.project(ground, t)[0] - 1.0


def test_centred_is_the_one_gate_the_whole_panel_shares():
    """No box is not centred, and the deadband is the AUTO one, not a second copy.

    This gate stops the lateral PID fighting a settled follow, and at the AIM_TOL_PX
    tolerance it is also what arms nadir AUTO's approach. A box=None reading as centred
    would launch that approach at nothing.
    """
    mx, my, tol = ui.CAM_W / 2, ui.CAM_H / 2, ui.AUTO_DEADBAND_PX
    assert not ui.centred(None)
    assert ui.centred((mx - 10, my - 10, mx + 10, my + 10))
    for dx in (tol - 1, -(tol - 1)):
        assert ui.centred((mx + dx - 5, my - 5, mx + dx + 5, my + 5)), f"dx {dx}"
    for dx in (tol + 1, -(tol + 1)):
        assert not ui.centred((mx + dx - 5, my - 5, mx + dx + 5, my + 5)), f"dx {dx}"


def test_nadir_stage_arms_once_and_does_not_stutter():
    """The approach must survive the target drifting off dead centre.

    Re-testing the entry gate every tick is what made the approach choppy: the aim
    easing cannot hold a box at dead centre while the camera is also translating, so
    a per-tick test flickers CLOSE off and the copter stops mid-run. The gate is wide
    (middle 25% of frame) and it latches. It must still DROP on the three things that
    genuinely invalidate it -- nadir reached, box lost, AUTO off -- otherwise a lost
    target leaves it flying full speed at nothing.
    """
    mx, my = ui.CAM_W / 2, ui.CAM_H / 2

    def box(dx):
        return (mx + dx - 5, my - 5, mx + dx + 5, my + 5)

    edge = ui.AIM_TOL_PX
    assert edge > ui.AUTO_DEADBAND_PX, "entry gate must be looser than the hold deadband"
    # too far off to start, even though it is well inside the old-style aim easing
    assert ui.nadir_stage(box(edge + 1), True, False, None) == "aiming"
    assert ui.nadir_stage(box(edge - 1), True, False, None) == "closing"
    # ...and once armed it stays armed at an offset that would never have armed it
    assert ui.nadir_stage(box(edge * 3), True, False, "closing") == "closing"
    # the three drops
    assert ui.nadir_stage(box(0), True, True, "closing") is None      # at nadir
    assert ui.nadir_stage(None, True, False, "closing") is None       # box lost
    assert ui.nadir_stage(box(0), False, False, "closing") is None    # AUTO off


def test_nadir_approach_steepens_the_look_angle_to_nadir():
    """The whole premise of nadir AUTO's CLOSING stage, as geometry.

    Fly LEVEL at a ground target with the camera aimed at it and the look angle must
    steepen monotonically past the NADIR_TOL gate, at every heading. Two ways this
    silently fails and neither raises: a sign flip flies the copter AWAY (range grows,
    the angle flattens, and it reads as "auto does not work"), and spending altitude on
    the approach removes the very quantity that makes the angle steepen at all.

    Both pilots' mappings are checked here because they are written twice: the copter's
    (cos yaw, sin yaw) NED velocity and the free cam's spectator_basis forward.
    """
    for yaw in (0.0, 90.0, 180.0, -90.0, 37.0):
        c, s = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
        # target 200 m up-screen on the ground, camera 45 m up, both mappings agree
        fwd, _, _ = ui.spectator_basis(carla.Transform(
            carla.Location(0.0, 0.0, 45.0), carla.Rotation(pitch=-60, yaw=yaw, roll=0)))
        assert abs(fwd.x - c) < 1e-6 and abs(fwd.y - s) < 1e-6, \
            f"yaw {yaw}: the free cam's forward is not the copter's (cos, sin)"
        tgt = np.array([200.0 * c, 200.0 * s])
        pos, alt, pitches = np.array([0.0, 0.0]), 45.0, []
        for _ in range(200):                       # 200 * 0.1 s at 15 m/s = 300 m
            rng = float(np.hypot(*(tgt - pos)))
            pitches.append(-np.degrees(np.arctan2(alt, rng)))
            if pitches[-1] <= -90.0 + ui.NADIR_TOL:
                break
            pos = pos + np.array([c, s]) * ui.MANUAL_V_MAX * 0.1   # LEVEL: alt untouched
        assert alt == 45.0, "the approach must not spend altitude"
        assert pitches[-1] <= -90.0 + ui.NADIR_TOL, \
            f"yaw {yaw}: never reached nadir, ended at {pitches[-1]:.1f} deg"
        assert all(b < a for a, b in zip(pitches, pitches[1:])), \
            f"yaw {yaw}: look angle flattened -- flying away from the target"


def test_handoff_pose_keeps_the_view_across_a_drone_switch():
    """Selecting a copter must inherit the god cam's look angle and altitude.

    The failure this guards is silent and looks like the panel teleporting: the copter's
    view is pilot["gim"], so a switch that does not copy the camera's yaw/pitch across
    snaps to nadir/north at a different altitude, which is what the old
    arm-takeoff/spectator/land buttons did.
    """
    fallback = 45.0
    t = carla.Transform(carla.Location(10.0, -20.0, 62.5),
                        carla.Rotation(pitch=-31.0, yaw=137.0, roll=0.0))
    assert ui.handoff_pose(t, fallback) == (137.0, -31.0, 62.5)
    # nose-up has no copter equivalent (the gimbal is [-90, 0]) -- level it, do not
    # hand the autopilot a +20 that the clamp would then read as -90
    up = carla.Transform(carla.Location(0.0, 0.0, 50.0), carla.Rotation(pitch=20.0))
    assert ui.handoff_pose(up, fallback)[1] == 0.0
    assert ui.handoff_pose(
        carla.Transform(carla.Location(0.0, 0.0, 50.0), carla.Rotation(pitch=-120.0)),
        fallback)[1] == -90.0
    # down among the buildings, "take off to my altitude" is a rooftop: --alt wins
    low = carla.Transform(carla.Location(0.0, 0.0, 3.0), carla.Rotation(pitch=-90.0))
    assert ui.handoff_pose(low, fallback)[2] == fallback
    assert ui.MIN_HANDOFF_ALT > 5.0, "arm_and_takeoff reuses anything above 5 m as-is"


def test_airframes_all_spell_the_same_params():
    """ArduPilot params are persistent, so an omitted key does not reset -- it sticks.

    A profile that leaves a key out inherits the previous arm's value, which makes
    "switch back to sport" silently fly the elite airframe. Same key set is the guard.
    """
    mavfly = pytest.importorskip("sitl_fly_leg")
    keys = [set(f["params"]) for f in mavfly.AIRFRAMES.values()]
    assert all(k == keys[0] for k in keys), "every airframe must spell every param"
    assert mavfly.SPORT_PARAMS is mavfly.AIRFRAMES["sport"]["params"]
    for name, f in mavfly.AIRFRAMES.items():
        # the stick cap has to match the airframe it is capping: commanding more than
        # WPNAV_SPEED asks the autopilot for a speed it will not fly
        assert f["v_max"] == f["params"]["WPNAV_SPEED"] / 100.0, name


def test_missing_stage_reads_as_missing():
    """A stage that has not run must not print as 0.00 -- one of those is a bug."""
    assert ui._f("deliver {:.2f} s", 0.04) == "deliver 0.04 s"
    assert ui._f("deliver {:.2f} s", 0.0) == "deliver 0.00 s"
    assert ui._f("deliver {:.2f} s", None) == "deliver --"
    assert ui._f("ground {:.0f} ms", None) == "ground --"


def _colours(img):
    return {tuple(int(c) for c in px) for px in img.reshape(-1, 3)} - {(0, 0, 0)}


def test_maintained_box_is_drawn_differently_from_a_delivered_one():
    """The WARM overlay distinction, checked in pixels rather than by reading code.

    A maintained box (nobody has asked for it yet) must not be paintable as the
    green "this is your target" box -- that is the one thing an operator watching a
    warm-start demo has to be able to tell apart.
    """
    box = (20, 20, 60, 60)
    delivered = ui.draw_overlay(np.zeros((100, 100, 3), np.uint8), box, "x", True)
    maintained = ui.draw_overlay(np.zeros((100, 100, 3), np.uint8), box, "x", True,
                                 delivered=False)
    assert (0, 255, 0) in _colours(delivered), "a delivered on-target box is green"
    assert (0, 255, 0) not in _colours(maintained), "maintained must not read as locked"
    # visible means AMBER and at least 2 px thick: it was grey and 1 px once and the
    # operator could not see it, which is the bug this assert exists to keep fixed
    assert (63, 160, 224) in _colours(maintained), "maintained is the amber 'not yours'"
    assert (maintained == np.array([63, 160, 224])).all(2).sum() > 40, "too faint"
    # brackets, not a closed rectangle: the middle of each edge stays background
    assert not _colours(maintained[40:41, 20:61]), "the box must not be closed"
    # and a delivered box that has drifted is red, not green (unchanged behaviour)
    adrift = ui.draw_overlay(np.zeros((100, 100, 3), np.uint8), box, "x", False)
    assert (0, 0, 255) in _colours(adrift)


def test_no_box_draws_nothing():
    blank = np.zeros((10, 10, 3), np.uint8)
    assert not _colours(ui.draw_overlay(blank, None, "x", True))


def test_carry_model_swap_drops_the_trt_encoder(monkeypatch):
    # default carry: tiny + EXP-9's fp16 engine at 640
    assert "--trt-encoder enc640.plan" in ui._bridge_cmd(640)
    assert "--model" not in ui._bridge_cmd(640)
    # a swapped model has no validated engine (enc640_small.plan failed EXP-9's parity
    # gate), so it must run eager -- a stale plan would be a silently wrong encoder
    monkeypatch.setattr(ui, "CARRY_MODEL", "facebook/sam2.1-hiera-small")
    cmd = ui._bridge_cmd(640)
    assert "--model facebook/sam2.1-hiera-small" in cmd
    assert "--trt-encoder" not in cmd


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
