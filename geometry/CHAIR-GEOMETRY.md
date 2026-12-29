# Chair geometry: frame, chassis, camera mounts (v4, 2026-12-29)

The reference geometry of the prototype chair for the software (simulation, perception rig, surround view,
controller, odometry). Machine-readable copy: `geometry/chair-geometry.yaml`.

How a value is known:

- **maker**: the manufacturer's page, nominal.
- **measured**: on the chair with tape and calipers, from photos of 2026-11-22. Accuracy as stated by the source:
  x ±0.02 m, y and z ±0.01 m. No photo measures x directly: every x comes from a solve over several photos.
  Left/right symmetry is assumed.
- **estimate**: judged from pictures, not measured.
- **decision**: the owner's choice.

This is not a calibration.

## 1. The chair

MobilityPlus+ Ultra-Light Instant Folding electric wheelchair (maker's page, selected variant).

| Parameter | Value | Source |
|---|---:|---|
| Overall length / width / height | 1000 / 640 / 960 mm | maker; the height is the top of the push bar |
| Seat height / width / depth | 510 / 460 / 460 mm | maker |
| Armrest width | 500 mm | maker |
| Rear (drive) wheel | 12.5 in: diameter 317.5 mm, radius 158.75 mm | maker, nominal tyre size |
| Rear tyre width | 60 mm | measured |
| Front caster | 8 in: diameter 203.2 mm, radius 101.6 mm | maker, nominal |

**Related model, identity not confirmed: XFGW25-203.** It may be the same chair under another name. These are published
values for comparison; none of them is used here.

| | [FDA 510(k) K212854](https://www.accessdata.fda.gov/cdrh_docs/pdf21/K212854.pdf) | [Seller's page](https://www.sinovehicles.net/XFGW25-203-Aluminium-Alloy-Travel-Folding-Electric-Wheelchair-For-Elderly-pd781233098.html) |
|---|---|---|
| Length x width x height | 1100 x 630 x 960 mm | 1070 x 645 x 970 mm |
| Rear wheel | 12.5 in, pneumatic | 12 in (320 x 60 mm), pneumatic |
| Front wheel | 8 in | 8 in (200 x 50 mm) |
| Weight | 32.5 kg with battery | 26 kg without battery, battery 2.2 kg (12 Ah) |
| Maximum load | 100 kg | 120 kg |
| Minimum turning radius | 1200 mm | 910 mm |
| Anti-tippers | two, at the rear | wheels 52 x 15 mm |
| Speed; slope; obstacle | 6 km/h; 12 deg; 40 mm | |
| Static stability forward / rearward / sideways | 30 / 17 / 14 deg | |
| Braking | about 2 s, at most 1.5 m | |

The published lengths (1000, 1070 and 1100 mm) differ, so the measured outline of 1.007 m (section 4) stands. The FDA
document supports the 12.5 in rear wheel.

## 2. Frame `base_link`

- Origin: the **midpoint of the rear (drive) axle**: the differential drive's turning point, the usual ROS choice
  for `base_link`.
- x forward, y left, z up (REP-103). Yaw positive to the left, pitch positive up.
- Height above the ground: 0.15875 m (the nominal rear wheel radius; level ground). The ground is the plane
  z = -0.15875; `base_footprint` is the point below the origin on it.

## 3. Chassis (in `base_link`, metres)

| Point | x | y | z | Status |
|---|---:|---:|---:|---|
| Rear axle midpoint | 0.000 | 0.000 | 0.000 | `base_link` |
| Rear wheel centres | 0.000 | ±0.2825 | 0.000 | measured: track 0.565 |
| Caster swivel axes | +0.630 | ±0.280 | | measured |
| Caster wheel centres, driving forward | +0.570 | ±0.280 | -0.057 | measured: swivel minus 0.060 trail |
| Front end | +0.848 | | | measured: footrest tip |
| Rear end | -0.159 | | | measured: rear tyre |
| Seat centre | +0.260 | 0.000 | +0.351 | estimate |
| Backrest top | +0.050 | 0.000 | +0.801 | estimate, does not fit |
| Footrest centre | +0.730 | 0.000 | -0.059 | estimate, does not fit |

**Two distances to the casters.** `wheelbase_m` (0.570) is the axle to the caster **wheel centres**, where the
casters touch the ground driving forward. `caster_swivel_x_m` (0.630) is the axle to the swivel axes, which are fixed
to the frame. Driving backward the wheels turn round and touch the ground at +0.690.

Differential drive: wheel radius r = 0.15875 m (nominal), track b = 0.565 m.

**The estimates against the measured values.** They are kept as they were. The comparison uses the outline drawing
made from the photos, which is simplified, so it is an indication, not a measurement:

- Seat centre: the height fits. With the maker's depth of 0.460 the seat would start at x 0.03, while the back tube is
  near x 0.08 at that height: the centre may be 0.03 to 0.05 too far back.
- Backrest top: does not fit. The back tube is at x -0.005 at z 0.700 and leans backward, so at z 0.801 it is near
  x -0.03, not +0.05.
- Footrest centre: does not fit. With the tip at +0.848 the plate's centre is near x +0.79. The drawing also shows
  the plate about 0.16 above the ground, not 0.10.

## 4. Outline and safety limits

### Outline (measured)

The outline is x -0.159 to +0.848, y ±0.320, height 0.960: 1.007 m long, 7 mm more than the maker's 1.000, which is
inside the stated accuracy. Ground clearance: not verified.

**The outline is not a safety limit.** It has no margin, and these parts stick out of it or were not looked at:

- the casters: 0.060 trail plus 0.1016 wheel radius reach 0.162 from the swivel axis, up to y ±0.442 when a wheel
  stands across. That happens while the chair turns on the spot. Forward they reach +0.792, inside the outline;
- the joystick box on its armrest: the drawing has it about 0.045 outside the 0.640 width (drawn, not measured);
- the cameras and their holders, which sit outside tubes at y ±0.290;
- the passenger's feet beyond the footrest tip, elbows and hands;
- **anti-tippers, possibly**: the drawing shows none, but the related model has two at the rear (section 1). Whether
  this chair has them, how far back and how low, is not known;
- a battery or a bag behind the axle. The push bar itself is drawn at about x -0.03 to -0.05, ahead of the tyre's rear
  edge (drawn, not measured).

**Turning on the spot, the outline sweeps a radius of 0.906 m about the middle of the axle.** That is the distance to the
front corners, √(0.848² + 0.320²); the circle is 1.813 m across. The casters do not govern it: at any swivel angle they
stay within 0.851 m, √(0.630² + 0.280²) + 0.060 + 0.1016. The rear corners stay within 0.357 m.

A check of a fixed box at the first heading misses this. After a turn of 15° a front corner is 0.529 m to the side of the
axle instead of 0.320 m. After about 69° it is directly beside the axle, at 0.906 m. After a half turn the front end is
0.848 m behind the axle, where the outline at the first heading ends at 0.159 m.

**A consumer must sweep the whole footprint along the motion**, not only test it at the start or at the end. In an arc it
moves the footprint along the axle's path and tests everything it passes over. The casters belong to the footprint, in
the positions they take during the motion, including after a reversal.

These radii belong to the nominal outline. They hold no margin, and they leave out the measurement uncertainty, the
passenger and everything in the list above except the casters. They are not limits; the limits follow.

### Safety limits (the owner's decision, 2026-12-29)

These are not measured. The owner decided the driving box; the circle and the opening follow from it. The source is
[`safety-limits.yaml`](safety-limits.yaml), a file of its own, apart from the measured values. All are measured from the
middle of the rear axle.

| Limit | Value | Outline | Margin over the outline | Margin left after the uncertainty |
|---|---:|---:|---:|---:|
| Driving, front (decided) | 0.95 | 0.848 | 0.102 | 0.082 |
| Driving, rear (decided) | 0.25 | 0.159 | 0.091 | 0.071 |
| Driving, each side (decided) | 0.45 | 0.320 | 0.130 | 0.120 |
| Turning fully on the spot, radius of the clear circle (follows) | 1.06 | 0.906 | 0.154 | 0.131 |

The uncertainty is ±0.02 in x and ±0.01 in y, for the circle at the front corner (0.929 m). The width is the maker's
figure; it is given the same ±0.01.

**The casters are why the side limit is 0.45.** The table gives how far they reach at any swivel angle, calculated from the
swivel axes, the trail and the wheel radius:

| Direction | Casters reach | Limit | Margin | Margin left after the uncertainty |
|---|---:|---:|---:|---:|
| Front (wheel turned forward) | 0.792 | 0.95 | 0.158 | 0.138 |
| Rear | never behind x +0.468 | 0.25 | 0.718 | 0.698 |
| Side (wheel standing across) | 0.442 | 0.45 | 0.008 | **-0.002** |
| Turning on the spot | 0.851 | 1.06 | 0.209 | 0.187 |

So no caster position leaves the box or the circle, by the nominal values. **To the side it is close:** 8 mm are left, less
than the stated ±0.01. The width of the caster wheel is not measured and not counted; 50 mm, the related model's figure
(section 1), would take another 2 mm. Measuring the casters' reach on the chair settles it (section 6).

**Openings under 0.90 m are refused** until there is a doorway mode, because the box is that wide. **Consequence: many
doors are narrower than 0.90 m. The self-driving chair refuses them until there is a doorway mode with its own limits.**

**How they combine.** The driving limits are a box fixed to the chair. The consumer sweeps the box along the whole
motion, as described above for the outline. The circle is for a full turn on the spot: the box's front corner is at
√(0.95² + 0.45²) = 1.0512 m, rounded up to 1.06 to be safe. So the circle always holds the swept box, with 9 mm to spare.

**What they do not include.** Each of these is added by the consumer or handled separately:

- the passenger's arms and feet beyond the outline;
- bags and anything else attached to the chair;
- the error of the map and of the chair's position in it;
- the stopping distance.

The joystick, drawn at about 0.365 m, has 0.085 m left inside the side limit. Anti-tippers and the full width with a
passenger are not measured (section 6). If they stick out further than the outline, the limits have to be decided again.

## 5. Cameras

Four fisheye cameras (MCL12D2_AF, 135 x 100.7 deg). The angles are decisions (2026-11-19).

**The positions are mount points on the tubes' centrelines, not lens centres.** The holders are being designed, so
the offset from tube to lens is unknown. It counts as zero until it is known (`lens_offset_xyz: null`): every camera
pose derived from the YAML is the mount point's, off by the size of the holder.

| Camera | x | y | z | Above ground | Yaw | Pitch | Mount |
|---|---:|---:|---:|---:|---:|---:|---|
| Front left (fl, cam 0) | +0.425 | +0.290 | +0.500 | 0.659 | +25 | -15 | front of the armrest loop |
| Front right (fr, cam 1) | +0.425 | -0.290 | +0.500 | 0.659 | -25 | -15 | front of the armrest loop |
| Rear left (rl, cam 2) | -0.005 | +0.210 | +0.700 | 0.859 | +140 | -15 | back tube, just below the handle foam |
| Rear right (rr, cam 3) | -0.005 | -0.210 | +0.700 | 0.859 | -140 | -15 | back tube, just below the handle foam |

Roll 0. Pitch may go to -20. Between the mount points: front baseline 0.580 m, rear baseline 0.420 m, front pair
0.430 m ahead of the rear pair and 0.200 m lower. An LSM6DS3 IMU sits rigid with each front camera.

**Closed: the front cameras' x.** v3 kept a range of 0.36 to 0.54 from three estimates. The mount point is at
+0.425 ±0.02. What is left open is the lens offset.

**Crosscheck.**

- Width: track 0.565 plus one tyre 0.060 is 0.625, inside the maker's 0.640.
- **Track, one assumption.** In its photo the tape's zero end is out of frame; it was taken to lie on the outer
  face of the right tyre. If it did not, the error can exceed the stated ±0.01. The maker's width only
  bounds it from above: a track over 0.580 would not fit in 0.640.
- The rear mounts are 0.420 apart, inside the 0.460 seat width; v3 had assumed tubes outside the seat.
- The front mounts are 0.580 apart; the maker's armrest width is 0.500. The page does not say what that width spans.

## 6. To measure on the chair

1. Tube to lens centre for each camera (three components), when the holders exist. Then fill in `lens_offset_xyz`.
2. The loaded (rolling) rear wheel radius, with the passenger's weight: push the chair ten wheel turns along a
   tape. Odometry needs it.
3. The track, directly, with **both ends of the tape in the picture**: outer face to outer face of the rear tyres,
   minus one tyre width.
4. Rear axle to the caster swivel axes and to the footrest tip, with a tape along x: no x was measured directly.
5. What stands furthest back and at which height (tyre, push bar, battery), measured from the axle; and
   what stands furthest out sideways (joystick, cameras, casters turned across).
6. Seat, backrest top and footrest plate (section 3: two of the three estimates do not fit).
7. Anti-tippers: present or not; if so, how far behind the axle and how low.
8. Mass and centre of mass, with and without a rider. The simulated plant (kinematic so far) and the slope limits will
   need them.
9. Left and right separately at least once: symmetry is assumed. Ground clearance.
10. The width and the reach of the occupied chair: elbows, hands and feet, with the usual bags. The safety limits
    (section 4) do not include them.
11. The casters' reach to the side with a wheel standing across, from the middle of the chair to the outermost point of tyre
    or fork, left and right. By calculation 8 mm are left to the side limit (section 4).
