"""Constants we need for the new carlaui"""
from pathlib import Path

from grounding.contract import CARRY_IMAGE_SIZE

# We keep the camera and sensor matched. Square since everything else is square too.
CAM_W, CAM_H, CAM_FOV = 960, 960, 90
# The Jetson gets EVERY rendered frame (`--feed-hz` to decimate). It used to get one
# in six, and the reason no longer held:
#   * "at 20 Hz the catch-up never converges" was true of stride-1 replay, where the
#     backlog drains at (carry_hz - CAM_HZ). Since CATCHUP_JUMP the tracker jumps to
#     the newest pending frame, so the feed rate does not enter convergence at all.
#   * decimating does not save the Orin any work: the carry is 5.76-6.27 Hz measured
#     (R-46, P6.6) and takes the newest frame whenever it is free. More frames on the
#     host only means the one it takes is fresher -- 0-33 ms old instead of 0-200 ms.
#   * at 5 Hz against a ~6 Hz carry the gap is ~1 feed frame per answer, which is BELOW
#     everything the paced fps grid measured (2-20 f/answer). At 30 Hz it is ~5, which
#     is the grid's own 30 fps row (foh k=3, 52% of the delay ceiling). The consumer
#     rule now runs in the regime it was measured in.
# Cost is host-side only: a 1920->960 INTER_AREA resize per frame on the sensor callback
# instead of one in six, and a 120-frame ring that now holds 4 s instead of 24 s.
CAM_HZ = 30.0
# What the operator is rendered. Feed == live unless --feed-hz says otherwise.
LIVE_HZ = 30.0
FEED_EVERY = max(1, round(LIVE_HZ / CAM_HZ))
# Same seed every run, so "the scene" means one scene across sessions. Only holds
# on a world with no other traffic in it -- an occupied spawn point is rejected
# server-side and silently drops that car, so re-spawn on top of an old fleet is
# not the same fleet. Startup loads a fresh server, which is the case that counts.
SPAWN_SEED = 1234
AUTO_SPAWN = 50   # vehicles spawned once on startup; --auto-spawn 0 to skip
# On-Orin SAM2 carry runs ~6-10 Hz (image_size 512-640, measured), well under the feed.
# Replaying EVERY buffered frame drains at only (carry_hz - CAM_HZ) ~= a few frames/s,
# so a ~4.5 s grounding backlog took seconds to clear and never felt live. Instead,
# when behind, JUMP toward the newest pending frame: SAM2 re-anchors by APPEARANCE
# across the gap (it is a video segmenter, not a per-frame detector), and CARLA nadir
# targets move <~10 px over the whole lag, so a big jump costs ~nothing. The cap stops
# one step from skipping so far it loses a genuinely fast target. Steady-state this
# self-regulates: when carry outpaces the feed there is <=1 pending and it takes it
# (smooth); when it falls behind it jumps back to live. P5.1's idle_catchup, sharpened.
# In SECONDS of feed, not frames: a fixed 12-frame cap was 2.4 s of skip at 5 Hz and
# would be 0.4 s at 30, which turns a cold 4.85 s backlog into a slow crawl instead of
# one jump. 2.4 s reproduces the old cap exactly at --feed-hz 5.
CATCHUP_SEC = 2.4
CATCHUP_JUMP = max(1, round(CATCHUP_SEC * CAM_HZ))


def set_feed_hz(hz: float) -> None:
    """Rebind the three feed-rate globals (`--feed-hz`).

    A function and not three lines in main() because CAM_HZ is read by module-level
    helpers -- the coast advice, the instruments strip -- that have no args in scope,
    and because `global` after the argparse default would be a SyntaxError.
    """
    global CAM_HZ, FEED_EVERY, CATCHUP_JUMP
    CAM_HZ = float(hz)
    FEED_EVERY = max(1, round(LIVE_HZ / CAM_HZ))
    CATCHUP_JUMP = max(1, round(CATCHUP_SEC * CAM_HZ))
# What the OPERATOR is rendered, fixed: 1920x1920 (3.7 Mpx) every live frame. It no
# longer tracks the window -- the display just downscales, which supersamples rather
# than blurs, and no window drag respawns the sensor. The model's feed is unaffected:
# on_image still hands the Jetson CAM_W x CAM_H. Costs ~1.8x the old 1080p budget on
# the 3090 while it also drives CARLA; drop this if the live FPS readout sags.
LIVE_CAM_SIDE = 1920
CARLA_SH = "/home/gara/carla/CARLA_0.9.16/CarlaUE4.sh"
# ASSIST mode: yaw/pitch to keep the tracked box centred. The knob is the fraction
# of the OUTSTANDING correction spent per second, so the view eases in and never
# snaps -- 3.0 spends ~95% of it in a second. Raise it if the camera lags a fast
# target, lower it if a track switch (the box jumping across frame) whips the view.
# ponytail: P only. Add D only if you slow it down enough to ring.
ASSIST_RATE = 3.0
# CHASE: box area is the only range signal we have -- no depth, no target pose.
# Hold it at a setpoint instead of merely reacting to shrinkage: too small and the
# VLM has no pixels to re-ground with, too large and normal relative motion walks
# the target off the frame edge. Forward when it is under size, backward when over.
# 0.012 = a car at ~125 px long edge, ~17 m slant range. Not a guess: the 429-sample
# native arm of experiments/2026-06-30-roi-sr-upscale puts grounding IoU@0.25 at
# 59.1% under 30 px, 88.9% at 90-150 px and 93.5% past 150 -- the knee is 90-150 and
# everything above it costs range for +4.6pp. Calibrated FOR CARS: this is an area
# setpoint, so a fixed fraction means a different standoff per target class (a truck
# is held at 33 m, a pedestrian at 6 m). See CARLA_DEBUG_UI.md.
CHASE_TARGET_FRAC = 0.012
CHASE_SPEED = 15.0          # m/s cap along the boresight, either direction. Matches
                            # SPORT_PARAMS["WPNAV_SPEED"] -- chase is a god-camera and
                            # a follow-loop speed, both of which still fly velocity
                            # setpoints; the manual copter is lean-commanded and capped
                            # at 13 (sitl_fly_leg.V_CEIL).
# Min altitude the chase is allowed to reach, and how far above it the escape
# climbs once breached. CARLA world z, and Town10's ground is ~0, so it doubles
# as AGL. ponytail: flat-ground assumption. Raycast the terrain if a map with
# real relief shows up.
CHASE_FLOOR = 5.0
# One palette for the whole panel. DARK matches the video panes, which were dark
# from the start; ACCENT is the focus ring and doubles as the "box is on target"
# green so the two read as the same signal.
DARK, DARK_HI, TEXT, ACCENT, ALERT = "#1e1e1e", "#2d2d2d", "#e0e0e0", "#3fbf5f", "#ff6b6b"
# MUTED = secondary text (a unit, a hint), LINE = card borders and unlit pills,
# WARN = "this is the next thing to do" and "this number is not healthy but not dead".
MUTED, LINE, WARN = "#8a8a8a", "#3a3a3a", "#e0a03f"
# Two FIXED-width columns, not fractions: the left rail is one column of controls and
# the right one is one column of numbers, so neither has anything to do with how big the
# window is. All the slack goes to the picture.
#
# Everything that is a NUMBER lives in the right column, including the numbers that used
# to sit in the card headers, in the lamps and in a bar across the bottom. Four places to
# read one machine is three too many: the operator asked where to look, which is the same
# complaint as not knowing what to press. Left = what you do, right = what happened, top
# = is it alive (colour only), and nothing at the bottom at all.
# Widened for the square viewport: the picture is height-bound in a wider-than-tall
# window, so what used to be picture on the sides is now dead letterbox and the columns
# can take it for free -- the video pane still gets more width than the frame is tall.
# Every wraplength and the fly-speed slider derive from these two, so this is
# the only place to change it. On a window narrower than ~2400 px the picture starts
# paying for it instead; shrink them back if you ever fly this on a laptop.
RAIL_W, INSTR_W = 470, 580
# The operator's next action, one line each, keyed by the first unsatisfied stage.
# A panel with 20 live controls and no opinion about which one to press is why this
# exists -- see the NEXT/badge block in show_preview for who is satisfied when.
NEXT_TIP = {
    1: "step 1 -- spawn cars, or the nadir view has nothing to follow",
    2: "step 2 -- press drone to fly the airframe (or stay god and fly the camera)",
    3: "step 3 -- Shift-click a car in the view, or type a caption and press follow",
    4: "step 4 -- pick assist or auto to close the loop",
    5: "loop closed -- read the instruments column",
}
CHASE_CLIMB = 15.0
CHASE_HIST = 5              # measurements median-filtered into one area reading
# Error is in LOG area because area falls as 1/d^2: one log unit is a fixed ratio
# of range whether the target is near or far, so a single gain behaves the same
# everywhere. GAIN is m/s per log unit; 0.15 is +-16% of area, inside the mask's
# own breathing, and without it the drone hunts back and forth on nothing.
CHASE_GAIN = 2.5            # halved with CHASE_SPEED: same approach shape against
                            # half the cruise limit, instead of saturating the cap
CHASE_DEADBAND = 0.15
# How long a latched speed survives without a new box. In ANSWERS, not feed frames:
# the carry replies ~6 Hz whatever the feed does, so 0.6 s tolerates a couple of
# dropped answers and no more.
CHASE_STALE = 0.6
REMOTE_DIR = "/home/jfdg/grounding"
REMOTE_GGUF = f"{REMOTE_DIR}/phase3-terse100eos-1024-q8_0.gguf"
REMOTE_MMPROJ = f"{REMOTE_DIR}/mmproj-phase3-terse100eos-1024-f16.gguf"

# EXP-3 "click -> ground -> track", BOTH on the Orin. The point-crop rich-caption
# grounder + the SAM2 carry both run on the Jetson: grounding over JetsonBackend
# (already ssh), carry over the ssh-stdio bridge that lives on the Orin at
# ~/sam2-bench/carry_ssh_bridge.py. No SAM2 on the 3090 (constraint: the 3090 runs
# only the CARLA simulator). Defaults are the resolutions EXP-1/EXP-2/EXP-3 found:
# grounding wants more pixels on target (see ORIN_GROUND_RES), SAM2 carry is 99.4% of
# full IoU at image_size 640 for 2.5x the throughput.
EXP3_DIR = Path(__file__).resolve().parent.parent / "experiments" / "2026-07-24-point-crop-select"
CARRY_BRIDGE = "cd ~/sam2-bench && ./.venv/bin/python -u carry_ssh_bridge.py --image-size {size}{trt}"
# EXP-9's adopted lever: the fp16 TensorRT image encoder, +19.5% carry rate (173.7 -> 145.4 ms,
# 5.76 -> 6.88 Hz) for a paired median IoU delta of exactly 0.0000 [CI95 0.0000, +0.0007] over 38
# clips, PASS unchanged. Keyed by size because a TRT engine's input shape is BAKED IN at build
# time -- a mismatch is a hard fail, not a silent resize. Only 640 has an engine, so the dropdown's
# 1024 fallback for the small/distant tail stays on the eager path and simply gets no speedup.
# Paths are relative: the bridge command cd's into ~/sam2-bench first.
# 2026-07-27: DISABLED. enc640.plan was rebuilt on the Orin 2026-07-26T20:54 and since
# then the panel loses the mask on the first carry step -- the prompt goes in, nothing
# propagates. That engine is EXP-9's adopted lever running by default on the panel's
# default carry size, so every follow went through an untested build. Empty dict = every
# size falls back to the eager encoder, which is what every measured Part VI number used
# except EXP-9's own arm. Re-enable once the engine is rebuilt and re-validated against
# jetson_trt_acc.py; the +19.5% carry rate is not worth an unusable demo.
CARRY_TRT_PLANS: dict[int, str] = {}
_CARRY_TRT_PLANS_DISABLED = {640: "enc640.plan"}


# The other two trackers the capacity sweep probed, behind the same socket. Both vendor
# their own modified `sam2` fork, which cannot coexist with the `sam2 1.1.0` in
# ~/sam2-bench/.venv, so each gets the interpreter the sweep already built for it and a
# second bridge (`device/arm_ssh_bridge.py`, deployed to ~/tracker-sweep/code). The sam2
# entry deliberately stays on the ORIGINAL bridge: every measured Part VI number came
# through it, and it is StreamCarry, not the sweep's `Sam2Arm` wrapper.
#   dam4sam   distractor-resolving memory (Videnovic et al.), bf16
#   samurai   Kalman-reweighted memory selection (Yang et al.), fp16 as published
# Neither has been measured in closed loop -- the sweep ran replayed UAV123. Selecting one
# here is a demo lever, not a result.
ARM_BRIDGE = ("cd ~/tracker-sweep/code && ../.venv-{fam}/bin/python -u arm_ssh_bridge.py "
              "--family {fam} --size {size}")
TRACKERS = ("sam2", "dam4sam", "samurai")
# Read by `_bridge_cmd`, written by the stage-3 selector. A dict and not a plain global
# because `get_bridge` closes over it from a worker thread; a rebind would not be seen.
TRACKER = {"name": "sam2"}
# 512 IS EXP-2's operating point, not a compromise below it: EXP-2's winning PT arm never
# overrides select_p55's `ROI_RES = 512`, so its "256 px crop" is a 256 px native window
# upscaled 2x to 512. The 1024 in EXP-2 is its whole-frame NL baseline (`MAX_SIDE`), which
# the crop beat. Corrected here 2026-07-26 -- the earlier comment ("512, not EXP-2's 1024",
# and "256 starves colour on a nadir car") had the mechanism wrong; see R-47 RESOLVED in
# thesis/REMEDIATION.md. The real knob is pixels on target fed to the encoder, and every
# run agrees on its direction: EXP-3 shows the SAME 256 px window at 1024 (4x) beats it at
# 256 (1x), and EXP-4 shows a native-1920 crop beats the 960 feed crop. 1024 stays off by
# default because it costs 8.9x the latency (median 9063 ms vs 1017 ms) and the panel is a
# live demo; it is one dropdown away.
ORIN_GROUND_RES = 512
# EXP-1's adopted default: 640 is 99.4% of 1024's median IoU (0.811 vs 0.816) at 2.5x
# the on-device throughput (5.76 vs 2.34 Hz). Below 640 the Hz curve saturates (~9-10 Hz
# at 256/384/512) so the accuracy it costs buys no speed -- the sub-640 arms are dropped
# from the dropdown. 640-1024 only; raise it for the small/distant tail, where held_frac
# keeps climbing all the way to 1024 (0.859 -> 0.921). The value itself is owned by
# `grounding.contract` (R-46) -- this panel is a consumer, not a second source of truth.
ORIN_CARRY_SIZE = CARRY_IMAGE_SIZE
# The zoom picker's values. "full" is the whole frame; every other entry is a NATIVE
# px window cut around the box (EXP-6), fed to SAM2 at whatever the carry picker says
# -- magnification and pixels-fed are two levers, so the panel offers both.
CROP_SIDES = ("full", "256", "384", "512", "768", "1024")

# --- copter pilot mode: the P6.1/P6.2 rig, live -----------------------------
# The god pilot is a camera on a stick. The SYSTEM under test flies an ArduCopter
# SITL and slaves the camera to the pose the autopilot reports -- that is the whole
# of P6.1, and it is what makes the pixels a consequence of the control output
# instead of an input to it. Both pilots stay here because they answer different
# questions (see the module docstring).
MAVLINK_URL = "tcp:127.0.0.1:5760"
COPTER_ALT = 45.0        # m AGL. P6.2-DELIVERY flew 45 m nadir. Note G6: q8_0 is
                         # non-discriminative on a car at that range, which is why
                         # the click designator (EXP-3 point crop) exists.
# SIM_SPEEDUP for the takeoff climb ONLY, so "arm + takeoff" reads as spawning the
# copter rather than watching it climb. 10x turns 45 m at 5 m/s into ~1 s of wall
# clock; measured 10.04x against SITL's own clock, and it restores to 1.0 after.
# Do not raise it much further: SITL's physics is a fixed 1200 Hz of SIM_RATE_HZ, so
# past the point where one box can produce that many steps per wall second the
# speedup silently stops being real.
ARM_SPEEDUP = 10.0
# The copter's top speed is sitl_fly_leg.V_CEIL, deliberately NOT duplicated here --
# it is one leg of a measured tuning (lean, drag, speed) that only makes sense read
# together, and the panel is not the place that owns it. The fly slider goes to 300,
# which is a god-camera speed, not a copter one, so the copter clamps to it.
GIMBAL_RATE = 90.0       # deg/s the arrow keys slew the gimbal in copter mode
# A GUIDED setpoint expires after ~3 s of silence and the copter drops to loiter, so
# it must be resent -- but not at the 60 Hz render tick. 20 Hz, up from 10: under the
# operator's hand this is no longer a keepalive but a closed loop (velocity error ->
# lean, in send_manual_attitude), and a loop that only corrects every 100 ms spends
# half of it flying the previous answer. Still a fiftieth of the MAVLink traffic.
CMD_HZ = 20.0
# AUTO follow gains. CascadePID's default kp_lat=0.02 only holds a target under
# dense (20 Hz oracle) delivery; at the on-device carry rate the P-lag lets a moving
# target walk off frame (steady-state offset = v/kp). These are the raised gains the
# P6.2 warm arm flew. ponytail: P only -- add D when it rings, not before.
AUTO_KP_LAT = 0.06
# ...and it rings. A P-only pixel servo closed through ~0.3-1 s of carry+delivery
# dead time is a limit cycle: the copter arrives, the box it is still reacting to is
# a second old, so it overshoots and comes back -- visible as the view hunting around
# a centred target. The deadband is the cheap half of the fix: inside it the loop
# commands nothing, so hunting decays instead of sustaining. 24 px of 960x960 is
# ~2.5% of frame width, ~3 m of ground at 45 m AGL and ~5 m at 75 m.
# ponytail: deadband before D. Add the D term if a MOVING target still rings.
AUTO_DEADBAND_PX = 24.0
FOLLOW_MODES = ("manual", "assist", "auto")

# How long the box may sit on the wrong vehicle (or on no vehicle at all) before
# the UI calls it drift. Long enough to ride out an occlusion or a bad frame or
# two, short enough that the operator is not steering a lie: at ~6 answers/s that is
# ~30 consecutive bad measurements, which is not a glitch.
DRIFT_S = 5.0

# How much of the smaller of (tracker box, actor's projected box) must overlap
# before we call it the same vehicle. Low on purpose: a mask clipped by a pole or
# a banner keeps only part of the vehicle, and that is still a lock, not a drift.
MATCH_OVERLAP = 0.30

# How often the carry loop re-runs the identity match (green/red + drift). It is
# the loop's one GIL-heavy step -- projecting 8 verts x ~40 vehicles is ~320 numpy
# calls that block the tk render tick, and per-step it starved the display to ~5 fps
# the moment carry started (the CARLA server itself stayed at ~56 fps). The SAM2 box
# updates every step regardless; identity only needs a few Hz for a 5 s drift window.
MATCH_HZ = 4.0
