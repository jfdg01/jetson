#!/usr/bin/env python3
"""
airframe_step.py -- fly a velocity step per airframe profile and time the response.

The check behind `sitl_fly_leg.AIRFRAMES`. A param readback proves the autopilot KEPT
the value, not that the airframe flies differently: WPNAV_SPEED can be accepted and
still not reached (thrust), and a raised ANGLE_MAX can be accepted and then sink the
copter (holding altitude at lean t needs T/W >= 1/cos t). So fly it: full-speed step
north, hold, full reverse, and read four numbers off the achieved velocity.

    .venv-ft/bin/python runners/airframe_step.py                  # every profile
    .venv-ft/bin/python runners/airframe_step.py --only elite --seconds 12

Needs SITL on 5760 (`.venv-ft/bin/python runners/boot_sim.py` or the panel's
"arm + takeoff" brings one up). Spectator/god mode is not measurable here and does not
need to be -- it is a teleport, so its step response is one render tick by construction.
"""
import argparse
import math
import time

import sitl_fly_leg as mavfly

SAMPLE_HZ = 10.0     # rows kept per second; the setpoint goes out every loop pass


def latest(m, typ):
    """Newest buffered `typ`, discarding the backlog. Returns None if none is queued.

    Reading ONE message per tick reads the OLDEST queued one, so the backlog becomes
    latency that grows without bound: the same elite step measured 4 m/s^2 of
    acceleration sampled that way and 13 m/s^2 sampled this way, and the slow version
    reads as a slow airframe rather than as a slow reader.
    """
    out = None
    while True:
        msg = m.recv_match(type=typ, blocking=False)
        if msg is None:
            return out
        out = msg


def step_leg(m, v, seconds, sign):
    """Command `sign * v` north and sample the achieved velocity. Returns samples."""
    out = []
    t0 = time.time()
    while time.time() - t0 < seconds:
        mavfly.send_velocity(m, sign * v, 0.0)
        msg = latest(m, "LOCAL_POSITION_NED")
        t = time.time() - t0
        if msg is not None and (not out or t - out[-1][0] >= 1.0 / SAMPLE_HZ):
            out.append((t, msg.vx, msg.vy, -msg.z))
    return out


def first_at(samples, want, sign):
    """Time of the first sample whose north velocity passes `sign * want`."""
    for t, vx, _vy, _alt in samples:
        if (vx >= want) if sign > 0 else (vx <= -want):
            return t
    return None


def measure(m, name, seconds, alt):
    frame = mavfly.AIRFRAMES[name]
    v = frame["v_max"]
    missed = [k for k, got in mavfly.set_params(m, frame["params"]).items()
              if got is None]
    # pos_control latches the limits at mode init, so the params only reach an
    # airborne copter after GUIDED is re-entered
    if not mavfly.reinit_guided(m):
        raise SystemExit(f"{name}: never got back into GUIDED")
    step_leg(m, 0.0, 4.0, +1)                         # brake to hover first: a profile
    fwd = step_leg(m, v, seconds, +1)                 # measured from a moving start
    back = step_leg(m, v, seconds, -1)                # inherits the previous one's speed
    step_leg(m, 0.0, 4.0, +1)
    peak = max(math.hypot(s[1], s[2]) for s in fwd)
    t90 = first_at(fwd, 0.9 * v, +1)
    # reversal: from the reverse command to actually moving backward at 90 % cruise
    rev = first_at(back, 0.9 * v, -1)
    sag = alt - min(s[3] for s in fwd + back)
    return {"airframe": name, "cmd_v": v, "peak_v": peak, "t90": t90,
            "reversal": rev, "alt_sag": sag, "missed": missed}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="tcp:127.0.0.1:5760")
    ap.add_argument("--alt", type=float, default=45.0, help="m AGL, the panel's default")
    ap.add_argument("--seconds", type=float, default=12.0, help="hold per direction")
    ap.add_argument("--only", action="append", choices=sorted(mavfly.AIRFRAMES),
                    help="profile to fly (repeatable); default is all of them")
    args = ap.parse_args()

    m = mavfly.connect(args.url)
    alt = mavfly.arm_and_takeoff(m, args.alt, note=print, speedup=10.0)
    rows = [measure(m, name, args.seconds, alt)
            for name in (args.only or sorted(mavfly.AIRFRAMES))]
    mavfly.send_velocity(m, 0.0, 0.0)

    print(f"\nalt {alt:.1f} m, {args.seconds:.0f} s per direction, "
          f"sampled at {SAMPLE_HZ:.0f} Hz")
    print(f"{'airframe':10} {'cmd':>6} {'peak':>6} {'t90':>6} {'reversal':>9} "
          f"{'alt sag':>8}")
    for r in rows:
        t90 = f"{r['t90']:.1f}s" if r["t90"] else "never"
        rev = f"{r['reversal']:.1f}s" if r["reversal"] else "never"
        print(f"{r['airframe']:10} {r['cmd_v']:5.1f}  {r['peak_v']:5.1f}  {t90:>6} "
              f"{rev:>9} {r['alt_sag']:7.1f}m"
              + (f"   params not applied: {','.join(r['missed'])}" if r["missed"] else ""))
    # The assert is the point of running it at all: a profile that cannot reach its own
    # commanded cruise is a lie on the stick, and a big sag means ANGLE_MAX is past the
    # airframe's thrust and the copter is trading altitude for lean.
    for r in rows:
        assert r["peak_v"] > 0.8 * r["cmd_v"], f"{r['airframe']}: never reached cruise"
        assert r["alt_sag"] < 5.0, f"{r['airframe']}: lost {r['alt_sag']:.1f} m of altitude"
    print("OK: every profile reaches its cruise and holds altitude")


if __name__ == "__main__":
    main()
