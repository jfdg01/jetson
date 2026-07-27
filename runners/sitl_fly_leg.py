#!/usr/bin/env python3
"""
sitl_fly_leg.py -- arm, take off, fly one straight leg. Nothing else.

A pose source for renderer gates: something has to actually move so the
camera has a pose to follow. Importable so a renderer can fly the copter on
the SAME MAVLink connection it slaves to -- SITL exposes one TCP client port
and, without MAVProxy, no second endpoint streams telemetry.

    .venv-ft/bin/python runners/sitl_fly_leg.py --alt 60 --north 8 --seconds 40
"""
import argparse
import threading
import time

from pymavlink import mavutil

GUIDED = 4  # copter custom mode
LOITER = 5  # only used to bounce out of GUIDED and back (see reinit_guided)


def wait_ack(m, command, timeout=5):
    """COMMAND_ACK for THIS command, skipping stale acks for earlier ones.

    Taking the first ACK off the wire reads the previous command's reply -- an
    arm ACK gets mistaken for a takeoff rejection, and the retry then really does
    fail because the copter is already climbing.
    """
    t0 = time.time()
    while time.time() - t0 < timeout:
        ack = m.recv_match(type="COMMAND_ACK", blocking=True, timeout=timeout)
        if ack is None:
            return None
        if ack.command == command:
            return ack
    return None


def connect(url="tcp:127.0.0.1:5760", rate_hz=20):
    """Connect and ASK FOR the telemetry we need.

    ArduPilot streams almost nothing to a GCS that never requests it -- MAVProxy
    normally does this. Skip it and LOCAL_POSITION_NED simply never arrives, so a
    pose consumer reads its initial value forever and renders a frozen camera.
    """
    m = mavutil.mavlink_connection(url)
    m.wait_heartbeat()
    for msg_id in (mavutil.mavlink.MAVLINK_MSG_ID_LOCAL_POSITION_NED,
                   mavutil.mavlink.MAVLINK_MSG_ID_ATTITUDE):
        m.mav.command_long_send(m.target_system, m.target_component,
                                mavutil.mavlink.MAV_CMD_SET_MESSAGE_INTERVAL,
                                0, msg_id, int(1e6 / rate_hz), 0, 0, 0, 0, 0)
    return m


# Stock ArduCopter SITL is a conservative freighter: 30 deg of lean and 2.5 m/s^2 of
# nav acceleration, which behind a GUIDED velocity stick reads as sluggish and
# unresponsive -- the copter spends a second leaning before it goes anywhere, and
# another one stopping. These are sport-airframe limits. They change the AIRFRAME,
# not the control path (still CascadePID -> LOCAL_NED velocity), and the interactive
# panel is a demo, so no P6 number is measured under them.
#
# Reversal time is what the operator actually feels: 2*v_max/accel. At 25 m/s and
# 10 m/s^2 that is 5 s, which is the reported sluggishness. Accel is capped by lean,
# not by WPNAV_ACCEL -- a_max = g*tan(ANGLE_MAX) -- and above ~60 deg a 2:1-thrust
# copter can no longer hold altitude while leaning. So: 60 deg (17 m/s^2 of authority)
# and a 15 m/s cruise, which reverses in ~1.8 s.
#
# AIRFRAMES is the comparison surface: one entry per drone "type", each spelling the
# SAME key set. Spelling every key in every profile is load-bearing, not tidiness --
# ArduPilot params are PERSISTENT, so a profile that omits a key inherits whatever the
# previous arm left there and "switching back" silently does not switch back.
# `v_max` is the m/s the operator stick and CHASE are allowed to command; it tracks
# WPNAV_SPEED, because asking for more than the airframe's cruise limit commands a lie.
# The third drone type is NOT here: it is `--pilot spectator`, a camera on a stick with
# no autopilot at all (see AIRFRAME_GOD_NOTE below).
AIRFRAMES = {
    # The panel's default since P6.1, and the one the P6.2-era demos flew.
    "sport": {
        "v_max": 15.0,
        "params": {
            "ANGLE_MAX": 6000.0,      # cdeg lean limit (stock 3000) -- the accel authority
            "WPNAV_ACCEL": 1700.0,    # cm/s^2 horizontal (stock 250); g*tan(60) is the ceiling
            "WPNAV_ACCEL_Z": 600.0,   # cm/s^2 vertical (stock 100)
            "WPNAV_SPEED": 1500.0,    # cm/s horizontal cruise (stock 1000) -- lower ON PURPOSE
            "WPNAV_SPEED_UP": 500.0,  # cm/s climb (stock 250)
            "WPNAV_SPEED_DN": 400.0,  # cm/s descent (stock 150)
            "WPNAV_JERK": 60.0,       # m/s^3 (stock 5) -- else jerk re-imposes the old ramp
            "PSC_JERK_XY": 5.0,       # m/s^3, STOCK: WPNAV_JERK does not shape a GUIDED
                                      # velocity setpoint, this one does. Left stock so the
                                      # sport ramp stays the soft one the demos flew.
            "ATC_INPUT_TC": 0.03,     # s of attitude smoothing (stock 0.15)
            "ATC_ACCEL_R_MAX": 110000.0,   # cdeg/s^2 -- stock, i.e. sport does not touch these
            "ATC_ACCEL_P_MAX": 110000.0,
        },
    },
    # Elite/racing airframe, and the numbers below are MEASURED on this SITL model
    # (airframe_step.py, 2026-07-27), not derived -- the derivation was wrong twice:
    #   * a_max is NOT g*tan(ANGLE_MAX). ArduCopter separately caps lean to the angle at
    #     which it can still hold altitude (get_althold_lean_angle_max), which on this
    #     quad settles near 53 deg = 13 m/s^2, whatever ANGLE_MAX says. Asking for 65 deg
    #     is free, it just is not granted.
    #   * top speed is drag-bound at ~20 m/s. SITL's quad drag is a COMPILED frame
    #     constant (SIM_Frame.cpp model.refSpd, no SIM_ param), and doubling thrust with
    #     SIM_ENGINE_MUL=2 bought 19.7 -> 20.4 m/s, i.e. nothing. So a cruise above ~20
    #     is uncommandable: the copter saturates and the velocity controller hunts
    #     +-1 m/s forever, which looks like a bug to whoever is flying it.
    # Hence a cruise of 18 m/s, deliberately UNDER the ceiling, with the difference from
    # sport carried by the ramp rather than the top end: PSC_JERK_XY is the knob that
    # actually shapes a GUIDED velocity setpoint (WPNAV_JERK does not), and at stock 5 it
    # is what made "elite" ramp no faster than sport. ATC_ACCEL_*_MAX is the rate the
    # attitude controller may CHANGE lean at -- without it the lean limit is reachable but
    # slow to reach, which is the same sluggishness one rung down.
    "elite": {
        "v_max": 18.0,
        "params": {
            "ANGLE_MAX": 6500.0,      # granted only up to the althold cap, ~53 deg here
            "WPNAV_ACCEL": 2100.0,    # more than the lean cap can deliver, on purpose
            "WPNAV_ACCEL_Z": 1000.0,
            "WPNAV_SPEED": 1800.0,    # under the ~20 m/s drag ceiling, else it hunts
            "WPNAV_SPEED_UP": 1000.0,
            "WPNAV_SPEED_DN": 800.0,
            "WPNAV_JERK": 200.0,
            "PSC_JERK_XY": 30.0,      # the one that matters on the velocity path
            "ATC_INPUT_TC": 0.01,
            "ATC_ACCEL_R_MAX": 250000.0,
            "ATC_ACCEL_P_MAX": 250000.0,
        },
    },
}
# Why there is no "god" airframe in this dict: no ArduCopter param removes inertia. The
# accel ceiling is thrust-and-lean (above), the velocity setpoint is still shaped by
# pos_control, and the loop still has its own delay -- a frictionless copter would mean
# editing SITL's multicopter model, not setting params. The free-cam drone is therefore
# the SPECTATOR pilot, which teleports the camera by set_transform at slider speed (up to
# 300 m/s) with no autopilot in the path at all. It is a no-dynamics UPPER BOUND, not a
# third airframe: it differs from the copter arms in TWO ways at once (no dynamics AND a
# different control path -- CHASE/center_delta instead of CascadePID -> MAVLink), so a
# comparison against it bounds the cost of flight dynamics, it does not isolate it.
AIRFRAME_GOD_NOTE = "god mode = --pilot spectator (free cam, no autopilot)"
SPORT_PARAMS = AIRFRAMES["sport"]["params"]   # kept: the name predates the dict


def set_params(m, params, timeout=2.0):
    """PARAM_SET each entry, read back what the autopilot actually kept.

    Returns {name: readback} with None for anything that never came back. The
    readback IS the check: ArduPilot silently ignores a param it does not have, so
    a typo'd or firmware-missing name is indistinguishable from an applied one
    unless you ask for the value.

    Set these BEFORE the mode is entered -- pos_control picks the WPNAV_* limits up
    at mode init, so a copter already flying GUIDED keeps the old ones until it
    re-enters.
    """
    out = {}
    for name, value in params.items():
        m.mav.param_set_send(m.target_system, m.target_component,
                             name.encode(), float(value),
                             mavutil.mavlink.MAV_PARAM_TYPE_REAL32)
        out[name] = None
        t0 = time.time()
        while time.time() - t0 < timeout:
            msg = m.recv_match(type="PARAM_VALUE", blocking=True, timeout=timeout)
            if msg is None:
                break
            if msg.param_id.strip("\x00") == name:
                out[name] = msg.param_value
                break
    return out


def wait_alt(m, target, timeout=90, note=None):
    """Block until within 1 m of target altitude. Returns the altitude reached.

    `note` is an optional progress sink (a one-arg callable). A climb to 45 m takes
    ~20 s, and a caller with a screen has to be able to say so -- silence for 20 s
    reads as a hang, which is exactly how the panel's "arm + takeoff" was reported.
    """
    t0 = time.time()
    alt = 0.0
    said = None
    while time.time() - t0 < timeout:
        msg = m.recv_match(type="LOCAL_POSITION_NED", blocking=True, timeout=5)
        if msg is None:
            continue
        alt = -msg.z
        # Only on a whole-metre change. The message interval is set in SIM time, so
        # under SIM_SPEEDUP (see arm_and_takeoff) this loop runs at speedup x 20 Hz
        # of wall clock, and an unthrottled sink is a Tk after() queue flooded with
        # ~200 identical strings a second.
        if note is not None and round(alt) != said:
            said = round(alt)
            note(f"climbing {alt:.0f}/{target:.0f} m")
        if abs(alt - target) < 1.0:
            return alt
    return alt


def set_guided(m, tries=60):
    """Request GUIDED and CONFIRM it from the heartbeat. Returns True if it stuck.

    Confirmation is not optional: arming succeeds in STABILIZE too, and the copter
    also drops back out of GUIDED on its own here (no MAVProxy, so the SITL RC mode
    switch sits on STABILIZE), after which NAV_TAKEOFF just returns FAILED.
    """
    for _ in range(tries):
        m.mav.set_mode_send(m.target_system,
                            mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED, GUIDED)
        hb = m.recv_match(type="HEARTBEAT", blocking=True, timeout=2)
        if hb and hb.custom_mode == GUIDED:
            return True
        time.sleep(0.5)
    return False


def match_alt(m, alt, tol=1.5, timeout=30, speedup=1.0, note=None):
    """Fly an ALREADY-AIRBORNE copter to `alt` m AGL, holding n/e. Returns alt reached.

    The other half of "take off to where the camera is": arm_and_takeoff reuses an
    airborne copter as-is (NAV_TAKEOFF is rejected once it is not land_complete), so
    handing the free cam over to a copter that is already up would keep the copter's
    altitude and drop the view. A position setpoint at the current n/e with a new d,
    resent at 5 Hz for the same 3 s timeout reason as reset_to_origin, and sped up for
    the same reason as the takeoff climb: it is real physics, ~5 m/s of WPNAV_SPEED_UP.
    """
    t0 = time.time()
    reached = float("nan")
    if speedup > 1.0:
        set_params(m, {"SIM_SPEEDUP": float(speedup)})
    said = None
    try:
        while time.time() - t0 < timeout:
            msg = m.recv_match(type="LOCAL_POSITION_NED", blocking=True, timeout=1)
            if msg is None:
                continue
            reached = -msg.z
            if note is not None and round(reached) != said:
                said = round(reached)
                note(f"matching camera altitude {reached:.0f}/{alt:.0f} m")
            if abs(reached - alt) < tol:
                return reached
            m.mav.set_position_target_local_ned_send(
                0, m.target_system, m.target_component,
                mavutil.mavlink.MAV_FRAME_LOCAL_NED,
                0b0000110111111000,      # position-only (x,y,z); ignore vel/accel/yaw
                msg.x, msg.y, -alt, 0, 0, 0, 0, 0, 0, 0, 0)
            time.sleep(0.2)
    finally:
        if speedup > 1.0:
            set_params(m, {"SIM_SPEEDUP": 1.0})
    return reached


def reinit_guided(m, timeout=5.0):
    """Bounce GUIDED -> LOITER -> GUIDED so pos_control re-reads the WPNAV_* limits.

    Only for an AIRBORNE copter. pos_control latches the speed/accel limits at mode
    init, so PARAM_SET alone changes the airframe of the *next* mode entry and nothing
    about the flight in progress -- which is how switching profiles between two legs
    silently measures the first profile twice. Returns True if GUIDED came back.

    Do not call this on a landed-but-armed copter: setting a mode there disarms it
    (see arm_and_takeoff).
    """
    m.mav.set_mode_send(m.target_system,
                        mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED, LOITER)
    t0 = time.time()
    while time.time() - t0 < timeout:
        hb = m.recv_match(type="HEARTBEAT", blocking=True, timeout=1)
        if hb and hb.custom_mode == LOITER:
            break
    return set_guided(m, tries=10)


def arm(m, tries=60):
    """Arm and CONFIRM from the heartbeat armed bit. Returns True if it stuck."""
    for _ in range(tries):
        m.mav.command_long_send(m.target_system, m.target_component,
                                mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM,
                                0, 1, 0, 0, 0, 0, 0, 0)
        ack = wait_ack(m, mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM, timeout=2)
        # The ACK says ACCEPTED before the motors are actually armed, so trust the
        # HEARTBEAT armed bit instead -- a takeoff sent on the ACK gets FAILED back.
        if ack and ack.result == mavutil.mavlink.MAV_RESULT_ACCEPTED:
            hb = m.recv_match(type="HEARTBEAT", blocking=True, timeout=5)
            if hb and hb.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED:
                return True
        time.sleep(1)
    return False


def arm_and_takeoff(m, alt, note=None, speedup=1.0):
    """GUIDED -> armed -> at `alt`. Raises if any step does not actually happen.

    `note` is an optional progress sink, passed through to wait_alt (see there).

    Step order is load-bearing and was expensive to find. GUIDED must be set
    BEFORE arming and never re-asserted after: setting the mode on an armed,
    still-landed copter disarms it. And the whole sequence has to finish inside
    DISARM_DELAY (10 s) or the copter disarms itself while you are still retrying.

    `speedup` runs the CLIMB at SIM_SPEEDUP x wall clock and restores it after.
    SITL has no teleport -- an airborne copter is airborne because the physics flew
    it there -- so this is how "just put it at altitude" is bought: 45 m at
    WPNAV_SPEED_UP 5 m/s is ~9 s of physics, which at 10x is ~1 s of waiting.
    It is deliberately NOT applied to the arm/mode/retry block above: DISARM_DELAY
    is 10 s of SIM time, the retry sleeps are wall clock, and a sped-up clock eats
    that budget -- at 10x a single sleep(1) retry spends the whole of it.
    """
    # A copter left flying by a previous run rejects NAV_TAKEOFF (it is not
    # land_complete), which reads as a mysterious MAV_RESULT_FAILED. Reuse it.
    pos = m.recv_match(type="LOCAL_POSITION_NED", blocking=True, timeout=5)
    if pos is not None and -pos.z > 5.0:
        return -pos.z

    if note is not None:
        note("GUIDED + arm")
    if not set_guided(m):
        raise SystemExit("never entered GUIDED")
    if not arm(m):
        raise SystemExit("never armed -- check SITL pre-arm state")

    # The motors need a beat to spin up after the armed bit sets; a takeoff sent
    # in that window comes back MAV_RESULT_FAILED. Retry, but do not touch the mode.
    for _ in range(6):
        time.sleep(1)
        m.mav.command_long_send(m.target_system, m.target_component,
                                mavutil.mavlink.MAV_CMD_NAV_TAKEOFF,
                                0, 0, 0, 0, 0, 0, 0, alt)
        ack = wait_ack(m, mavutil.mavlink.MAV_CMD_NAV_TAKEOFF, timeout=2)
        if ack and ack.result == mavutil.mavlink.MAV_RESULT_ACCEPTED:
            break
        hb = m.recv_match(type="HEARTBEAT", blocking=True, timeout=2)
        print(f"  takeoff not accepted (result={ack.result if ack else None}), "
              f"armed={bool(hb.base_mode & 128) if hb else None} "
              f"mode={hb.custom_mode if hb else None}")
    else:
        raise SystemExit("takeoff rejected -- see state above")
    if speedup > 1.0:
        set_params(m, {"SIM_SPEEDUP": float(speedup)})
    try:
        reached = wait_alt(m, alt, note=note)
    finally:
        if speedup > 1.0:
            # finally, not just the happy path: a SITL left at 10x makes every later
            # GUIDED setpoint (which are sent at a wall-clock 5 Hz) look like a 0.5 Hz
            # trickle to the autopilot, and the 3 s setpoint timeout starts firing.
            set_params(m, {"SIM_SPEEDUP": 1.0})
    if reached < alt - 2.0:
        raise SystemExit(f"never reached {alt} m (got {reached:.1f})")
    return reached


def hold_velocity(m, north, stop):
    """Resend a velocity setpoint at 5 Hz until `stop` is set.

    5 Hz because the autopilot times a GUIDED setpoint out after ~3 s of silence
    and falls back to loiter -- a one-shot send looks like it works, then stops.
    """
    while not stop.is_set():
        m.mav.set_position_target_local_ned_send(
            0, m.target_system, m.target_component,
            mavutil.mavlink.MAV_FRAME_LOCAL_NED,
            0b0000111111000111,  # use vx/vy/vz only
            0, 0, 0, north, 0, 0, 0, 0, 0, 0, 0)
        time.sleep(0.2)


def fly_in_background(m, north):
    """Start the velocity hold on a thread. Returns the stop event."""
    stop = threading.Event()
    threading.Thread(target=hold_velocity, args=(m, north, stop), daemon=True).start()
    return stop


def send_velocity(m, vn, ve, vd=0.0, yaw_rate=0.0):
    """One GUIDED velocity setpoint in LOCAL_NED (north, east, down; m/s + rad/s).

    Same mask as hold_velocity (vx/vy/vz/yaw_rate used, position ignored). The
    caller resends every control tick -- a GUIDED setpoint times out after ~3 s of
    silence and the copter falls back to loiter, so a one-shot send looks like it
    works then stops. Used by run_p62_flight's closed loop: PID output -> here.
    """
    m.mav.set_position_target_local_ned_send(
        0, m.target_system, m.target_component,
        mavutil.mavlink.MAV_FRAME_LOCAL_NED,
        0b0000111111000111,          # use vx/vy/vz + yaw_rate, ignore position/accel/yaw
        0, 0, 0, vn, ve, vd, 0, 0, 0, 0, yaw_rate)


def send_position(m, n, e, d):
    """One GUIDED position setpoint in LOCAL_NED (north, east, down; metres).

    The non-blocking half of reset_to_origin, for a caller that already runs its own
    control tick and already reads the pose -- the interactive panel, where a helper
    that blocks on recv_match would compete with the panel's own drain for the same
    socket and stall the camera it is slaving (see CARLA_DEBUG_UI_FINDINGS.md finding 15).
    Same resend rule as send_velocity: a GUIDED setpoint expires after ~3 s of silence.
    """
    m.mav.set_position_target_local_ned_send(
        0, m.target_system, m.target_component,
        mavutil.mavlink.MAV_FRAME_LOCAL_NED,
        0b0000110111111000,          # position-only (x,y,z); ignore vel/accel/yaw
        float(n), float(e), float(d), 0, 0, 0, 0, 0, 0, 0, 0)


def reset_to_origin(m, alt, tol=3.0, timeout=40):
    """Fly back to LOCAL_NED (0,0,-alt) and block until within `tol` m. Returns final dist.

    Between matrix flights the copter has chased a target away from origin; each seeded
    scenario must start from the same pose so the nadir camera reacquires near origin. A
    GUIDED *position* setpoint (not velocity), resent at 5 Hz -- a one-shot send times out
    after ~3 s and drops to loiter, same failure mode as send_velocity.
    """
    t0 = time.time()
    dist = float("inf")
    while time.time() - t0 < timeout:
        m.mav.set_position_target_local_ned_send(
            0, m.target_system, m.target_component,
            mavutil.mavlink.MAV_FRAME_LOCAL_NED,
            0b0000110111111000,          # position-only (x,y,z); ignore vel/accel/yaw
            0.0, 0.0, -alt, 0, 0, 0, 0, 0, 0, 0, 0)
        msg = m.recv_match(type="LOCAL_POSITION_NED", blocking=True, timeout=1)
        if msg is None:
            continue
        dist = (msg.x ** 2 + msg.y ** 2 + ((-msg.z) - alt) ** 2) ** 0.5
        if dist < tol:
            return dist
        time.sleep(0.2)
    return dist


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="tcp:127.0.0.1:5760")
    ap.add_argument("--alt", type=float, default=60.0)
    ap.add_argument("--north", type=float, default=8.0, help="north velocity, m/s")
    ap.add_argument("--seconds", type=float, default=40.0, help="how long to hold the leg")
    args = ap.parse_args()

    m = connect(args.url)
    print(f"heartbeat from sys {m.target_system}")
    print(f"takeoff: {arm_and_takeoff(m, args.alt):.1f} m")

    stop = fly_in_background(m, args.north)
    time.sleep(args.seconds)
    stop.set()
    print(f"leg done after {args.seconds:.0f} s")


if __name__ == "__main__":
    main()
