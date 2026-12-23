# RIA closed-belt fit review / 2026-11-09

**Reconcile the listed belt and its tensioning method before relying on the next printed leg assembly.** The BOM specifies two 300 mm GT3 closed belts. Current CAD uses 16/48-tooth pulleys, 3 mm pitch, and fixed nominal 100 mm centers. No deliberate center-adjustment feature or tensioner was found in the reviewed source.

| Nominal pitch geometry | Result |
|---|---:|
| Required open-belt path at 100 mm centers | 298.339014 mm |
| Listed 300 mm belt minus that path | **1.660986 mm** |
| Ideal centers matching 300 mm, before pretension | 100.840276 mm |
| Center increase from the current value | 0.840276 mm |

This is a **geometry/BOM reconciliation item, not proof of an actual failed belt fit**. The 300 mm description is assumed to be pitch length; the exact purchased specification, tolerance, stiffness, installation preload and printed geometry have not been established. The calculated center is not a final design dimension or an instruction to change `config.leg.length`, which also drives other robot geometry.

## Why the render does not settle this

`models/transmission.py:21–24` uses the configured leg length directly as pulley centers. `models/util/belt.py:29–33` constructs a fitted visual band from the convex hull of pitch-radius circles. It has no selected closed-loop belt length, belt tooth-count or pretension input. At its current polygon resolution that path is 298.336490 mm, only 0.002524 mm from the analytical path. The 1.661 mm mismatch is not a display-polygon resolution effect.

`models/upperleg.py` uses circular motor mounting, ring-mounting and shaft holes. Its `slot2D` makes the solid beam outline, and its rectangular through-opening is for the servo; neither is a belt-adjustment slot. This source inspection does not rule out an unmodeled assembly technique or later physical modification.

## Calculation and evidence

For pitch radii `R >= r`, center distance `C`, and `d = R-r`:

`L = 2 sqrt(C²-d²) + π(R+r) + 2 d asin(d/C)`

Radii are tooth count × pitch / (2π). This is equivalent to the tangent/wrap formulation in [CMU's timing-belt calculator](https://courses.ideate.cmu.edu/16-223/f2022/text/code/timing-belt-calculator.html), read in full. An independent reviewer and a high-resolution geometric convex hull agree with the result. Seven calculation/source-contract tests pass.

SDP/SI's indexed [technical handbook §22](https://www.sdp-si.com/D820/PDFS/Technical-Section.pdf) corroborates the pitch-circle equations, and its indexed [fixed-center discussion §12.4](https://shop.sdp-si.com/products/synchronous-drive-belts-pulleys-cables/handbook-of-timing-belts-and-pulleys.html) flags tolerance accumulation and installation tension. Direct retrieval of those complete references returned 403/unavailable, so no full manufacturer manual review or product-specific tension qualification is claimed.

Next, confirm the actual belt's pitch length and manufacturer tension/tolerance data, then choose a compatible center-distance/adjustment strategy. Verify installation and loaded tooth engagement on the printed assembly. Do not infer a particular tension or simply substitute a shorter belt from these nominal numbers.

## Reproduce / changes

Run `python3 check_belt.py`, then `python3 -m unittest -v test_belt` from the bundle directory. The script reads six frozen source files and writes only its local results. Mathematical tests use standard Python; the separate polygon cross-check uses already-installed Shapely.

Source hashes and readback are in `results.json`, `freshness.json` and `manifest.json`. No CAD dimensions, hardware model, firmware, native KiCad session, installed package or purchased item was changed. Existing work was preserved. The PCB independently remains `d0d250c3…`, with pass18 published and pass19 still unpublished.
