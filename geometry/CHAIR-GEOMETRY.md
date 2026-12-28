# Chair geometry: frame, chassis, camera positions (v3, 2026-11-20)

The reference geometry of the prototype chair for the software (simulation, perception rig, surround view,
controller, odometry). Machine-readable copy: `geometry/chair-geometry.yaml`. Values are the manufacturer's
where marked **maker**; everything else is a **photo estimate** by the user and must be measured on the
chair (section 6).

## 1. The chair

MobilityPlus+ Ultra-Light Instant Folding electric wheelchair (maker's page, selected variant).

| Parameter | Value | Source |
|---|---:|---|
| Overall length / width / height | 1000 / 640 / 960 mm | maker |
| Seat height / width / depth | 510 / 460 / 460 mm | maker |
| Armrest width | 500 mm | maker |
| Rear (drive) wheel | 12.5 in: diameter 317.5 mm, radius 158.75 mm | maker, nominal tyre size |
| Front caster | 8 in: diameter 203.2 mm, radius 101.6 mm | maker, nominal |

## 2. Frame `base_link`

- Origin: the **midpoint of the rear (drive) axle**: the differential drive's turning point. This is the
  automotive convention (vehicle reference at the rear axle; "about 2/3 back" was its approximation) and
  the usual ROS choice for `base_link`.
- x forward, y left, z up (REP-103). Yaw positive to the left, pitch positive up.
- Height above the ground: 0.15875 m (the rear wheel radius; level ground, nominal tyre). The ground is
  the plane z = -0.15875; `base_footprint` is the point below the origin on it.

## 3. Chassis (photo estimates, in `base_link`, metres)

| Point | x | y | z | Note |
|---|---:|---:|---:|---|
| Rear axle midpoint | 0.000 | 0.000 | 0.000 | `base_link` |
| Rear wheel centres | 0.000 | ±0.270 | 0.000 | track 0.540 |
| Front caster centres | +0.540 | ±0.240 | -0.057 | wheelbase 0.540, straight ahead |
| Seat centre | +0.260 | 0.000 | +0.351 | cushion |
| Backrest top | +0.050 | 0.000 | +0.801 | |
| Footrest centre | +0.730 | 0.000 | -0.059 | about 100 mm above ground |
| Front extremity | +0.800 | | | envelope |
| Rear extremity | -0.200 | | | envelope: axle 0.200 from the rear |

Differential drive: wheel radius r = 0.15875 m, track b = 0.540 m (estimate). Collision envelope
1.00 x 0.64 x 0.96 m. Ground clearance: not verified.

## 4. Cameras

Four fisheye cameras (MCL12D2_AF, 135 x 100.7 deg). Angles are decisions (2026-11-19); positions are
photo estimates.

| Camera | x | y | z | Above ground | Yaw | Pitch | Mount |
|---|---:|---:|---:|---:|---:|---:|---|
| Front left (fl, cam 0) | +0.360 | +0.280 | +0.591 | 0.750 | +25 | -15 | outer armrest loop, front end |
| Front right (fr, cam 1) | +0.360 | -0.280 | +0.591 | 0.750 | -25 | -15 | outer armrest loop, front end |
| Rear left (rl, cam 2) | +0.050 | +0.240 | +0.791 | 0.950 | +140 | -15 | outside upper backrest post |
| Rear right (rr, cam 3) | +0.050 | -0.240 | +0.791 | 0.950 | -140 | -15 | outside upper backrest post |

Roll 0. Pitch may go to -20. Front baseline 0.560 m, rear baseline 0.480 m, front pair 0.310 m ahead of
the rear pair and 0.200 m lower. An LSM6DS3 IMU sits rigid with each front camera.

## 5. Crosscheck (pascal, 2026-11-20)

Consistent: length (0.800 + 0.200), width (track 0.540 + tyres = 0.64), the z values (seat, caster,
backrest top), the rear cameras on the backrest posts (y just outside the 460 mm seat, x at the backrest
top), the front cameras' y just outside the 500 mm armrest width.

Open: **the front cameras' x.** Three estimates exist: +0.36 (this table), about +0.52 (the plan
drawing of the mounting study, pixel measurement), about +0.54 (the first table moved to the axle). The
seat's front edge is near +0.49 and the armrests end near it, so +0.36 may be 10-15 cm too far back.
Range kept in the YAML (`front_x_range_m`). Also: 0.750 m is at or above the armrest pad (the study's
picture shows the cameras below the pad); the legs and the footrest (to +0.80) hide the near floor
straight ahead from both front cameras.

## 6. To measure on the chair

1. Rear axle centre to the rear extremity (now 0.200).
2. Rear wheel centre to centre: the track (now 0.540).
3. Rear axle to the caster centres: the wheelbase (now 0.540).
4. Each camera's lens centre: forward of the rear axle, sideways from the centreline, above the ground.
5. Loaded rear wheel radius (the rolling radius for the odometry).
