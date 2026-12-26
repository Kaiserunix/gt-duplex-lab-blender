# Aperture 03 — Precision Optics & Micro-Fabrication Duplex Lab (Blender GT)

A 100% original, fully editable **Blender 4.5.18 LTS** architectural, interior, and man-made space Ground Truth (GT) engineering scene designed specifically for **reverse task extraction, automated geometric/parametric verification, and AI model evaluation & training**.

## R09 inspection guide

Start with the two optical islands in the ground-floor image. Follow the orange fibre from the laser housing to the receiver. The lens holders and three-point mirror share the same optical axis height. For a closer look, isolate the bench in Local View and inspect the index marks, recessed fasteners and lens rims.

The upper floor shows the curved monitor leads and desk tools. In the cleanroom, compare the bottle fill levels and inspect the horizontal return grille through the clear sash.

The saved scene contains 286 objects and 273 individual mesh data-blocks. Its 2,517,683 base polygons evaluate to 3,898,528 faces. The compressed file occupies 66,366,119 bytes (63.29 MiB). All 360 modifiers remain live, including 81 `SOLIDIFY`, 273 `BEVEL` and 6 `ARRAY` modifiers.

`gt_duplex_lab_space.blend` SHA-256 `34c85a1502484607c892650f77fe204ef77827ffe7832c027966119e642e186f`

| Inspect in Blender | Parts to isolate |
|---|---|
| `F_L01_ESD_BENCH_01` | Post holders, two lens cells, three-point mirror, laser, receiver and return fibre |
| `I_L01_STEREO_OPTICS_01` | Dioptre grips, graduated drums, cross slides and twin flexible illuminators |
| `I_L01_OSCILLOSCOPE_01` | Twin BNC leads, channel lights, silicone corners and vent slots |
| `I_L01_ADDITIVE_CELL_01` | Toothed belts, pulley flanges, rotor, cooling ducts and filament feed |
| `F_L01_LAMINAR_WORKSTATION_01` | Threaded necks, liquid surfaces, pipette carousel and dish cassette |
| `F_L02_TASK_CHAIR_01` | Alternating warp and weft, caster pins and tilt control |
| `I_L02_CAD_DISPLAY_01` and `F_L02_DESIGN_DESK_01` | Connector boots, service loops, spring arms, caliper and notebook |
| `D_L02_BALUSTRADE_FRONT` and `A_L02_ATRIUM_GIRDER_01` | Recessed glass fixings, anchor nuts and web splice hardware |

Use Mesh Data Properties to select a boolean point attribute beginning with `CAD `. In Edit Mode, use Select by Attribute to isolate those components. The file has 414 named component selections. This revision stamps 61 objects (updating geometry on 59 meshes in place, with the two entry door leaves retaining their R08 geometry). The six optical tables retain their 50 mm tooling pitch. Contact checks cover the 62 assets and their designated supports. Fasteners and fittings remain parts of their parent meshes.

Eight finishes use a second layer of grain for roughness and bump, with local ambient occlusion around joints. The glass shader reads a film thickness attribute on the optics and a separate mask on equipment guards. The same five inputs remain editable on each of the 19 groups.

## 1. Engineering Overview

- **Subject**: **Aperture 03 — Precision Optics & Micro-Fabrication Duplex Lab** (`gt_duplex_lab_space.blend`)
- **Blender Version**: `4.5.18 LTS` (Metric units, `1 BU = 1 m`, Cycles + AgX color management)
- **Architectural Envelope**:
  - Above-grade superstructure: **`12.000 m × 9.000 m × 6.000 m`** (`X ∈ [-6, +6]`, `Y ∈ [-4.5, +4.5]`, `Z ∈ [0, +6]`)
  - Subgrade structural foundation slab & perimeter plinth: `Z ∈ [-0.200, 0.000]` (`SOLIDIFY` thickness `0.200 m`), total combined height `6.200 m`
  - Floor datums: Ground finished floor `0.000 m`, Mezzanine finished floor `3.000 m` (`3.0 m + 3.0 m` story heights), Roof parapet coping `6.000 m`
- **Spatial Architecture & Circulation**:
  - Full 360° four-sided enclosure (zero "film-set" open backs): precast limestone shear walls, basalt sills, low-iron curtain-wall glazing, anodized bronze sun-control louvers, dual rooftop skylights, photovoltaic cassettes, standing seams, and rooftop exhaust extractors.
  - **Level 1 (`Z = 0.000 m`)**: Double-height central fabrication & optics atrium (`2.9177 m` clear main axis), dual ESD workbench islands (oscilloscopes, micro-additive 3D printers, stereo microscopes, 5-star lab stools), east high-density storage racks, instrument towers, mobile service carts, emergency safety shower/eyewash alcove, and a full-height glass-partitioned **Cleanroom (`LAB 01`)** with dual laminar flow workstations, ISO lockers, HEPA ceiling diffusers, and jamb-mounted differential pressure gauge.
  - **Vertical Circulation**: West structural steel staircase (`17` native `ARRAY` treads + `17` `ARRAY` risers, sloped steel stringers, brushed stainless tension cables, oak handrails, `>= 2.125 m` verified continuous headroom, zero pier interference).
  - **Level 2 (`Z = 3.000 m`)**: Sunlit open-overlook mezzanine office (`2.0371 m` clear corridor) with 4 quarter-sawn oak CAD design desks (articulated brass task lamps, felt blotters, displays, mechanical keypads, task chairs), 2 landing specimen vitrines, 3 low archive credenzas, a 6-seat conference table, an east acoustic oak slat accent wall, and a wall-mounted 65-inch-class optical telemetry display (64.2 in active diagonal, 67.4 in outer frame diagonal).
  - **MEP Infrastructure**: Flanged stainless HVAC trunks & saddles, overhead power ladder cable trays, 4 genuine 3-circuit architectural **track lighting** rails with aimed spotlight heads, ceiling-mounted linear luminaires, and rooftop PV & exhaust extractors.

## 2. Native Editability & Systems Inventory

Each countable asset retains its own editable mesh and modifier stack.

| System / Asset Category | Preserved Native Structure | Count / Scope |
|---|---|---|
| Top-Level Collections | `01_Architecture_Shell`, `02_Doors_Windows_Stairs`, `03_MEP_Infrastructure`, `04_Lab_Equipment_Furniture` (with semantic subcollections) | 4 top-level / 21 subcollections |
| Total Scene Objects | Unique semantic ASCII names without `.001` suffixes or pipe characters, plus `gt_*` metadata | 286 objects (273 meshes) |
| Native Modifiers | 81 `SOLIDIFY` modifiers on slabs, roof panels, walls and glass, 273 `BEVEL` modifiers and 6 `ARRAY` modifiers including treads, risers, bearing cleats and roof seams | 360 live unapplied modifiers |
| Mechanical Constraints | 2 pairs / 4 independent double glass door leaves (`D_L01_ENTRY_LEAF_L/R`, `D_L01_CLEAN_LEAF_L/R`) with signed `LOCAL` `LIMIT_ROTATION` (`0°–95°` / `-95°–0°`) | 4 active constraints |
| Procedural PBR Materials | 19 differentiated native `ShaderNodeTree` node groups (`GT_MAT_*`) with exposed editable sockets (`Base Color`, `Roughness`, `Metallic`, `Texture Scale`, `Bump Distance`) | 19 node groups / 0 external textures |
| Animation | 240 frames @ 24 fps (`10.000 s`): both sets of double glass doors opening/holding/closing + continuous single-take dual-level walkthrough camera | 5 actions / 6 timeline markers |
| Independent Furniture & Equipment | 48 independent countable floor fixtures across 13 families + 14 independent desktop instruments (unique mesh data-blocks, maximum measured support error `0.000012 mm`) | 62 countable assets |
| Evaluated geometry | All 273 scene meshes after modifier evaluation | `3,898,528` faces |
| Rig / Physics Simulation / Geometry Nodes | **None used** (intentionally omitted to keep architectural GT clean, deterministic, and zero-cache) | 0 rigs / 0 simulations / 0 GN |

## 3. Repository Structure

```text
.
├── gt_duplex_lab_space.blend          # Main native Blender 4.5.18 LTS GT engineering file
├── README.md                          # Project overview & reproducible verification guide
├── GT_SPEC_AND_TASKS.md               # Architectural spec, 4 executable reverse tasks (T01–T04) & rights summary
├── LICENSE_AND_PROVENANCE.md          # 100% original provenance, zero-3rd-party BOM & full AI training/eval license
├── UNIQUENESS_MANIFEST.md             # Architectural uniqueness attestation (independent of GT-01/04/05)
├── scripts/
│   ├── verify_gt_space.py             # Non-short-circuiting 7-module BVH/ray/constraint QA validator
│   ├── render_6views.py               # Cycles OptiX/CPU 6-view audit, 5×1080p hero, storyboard & MP4 renderer
│   ├── geometry_checks.py             # Mesh islands, bearing contacts and separation axes
│   ├── shader_checks.py               # Cycles input perturbation tests
│   ├── binary_audit.py                # Saved file, PNG and video privacy checks
│   └── audit_docs.py                  # Standalone documentation compliance & path/secret hygiene scanner
└── previews/
    ├── six_view_audit.png             # 6-angle architectural completeness montage (front/back/left/right/top/3/4 back)
    ├── 01_ground_floor_wide.png       # 1920×1080 Ground-floor atrium, lab islands & open mezzanine
    ├── 02_mezzanine_overview.png      # 1920×1080 Mezzanine office, conference zone & overlook
    ├── 03_cleanroom_detail.png        # 1920×1080 Cleanroom laminar flow workstations & instrumentation close-up
    ├── 04_rear_facade.png             # 1920×1080 Rear & side exterior architectural completeness view
    ├── 05_roof_off_plan.png           # 1920×1080 Orthographic cutaway floor plan (temporary render-only roof hide)
    └── duplex_lab_walkthrough.mp4     # 1920×1080, 24 fps, 10.000 s H.264 dual-level walkthrough + door openings
```

**Opening the scene** requires only Blender 4.5.18 LTS. The 19 procedural materials and the Nishita sky use native nodes. The file has no linked libraries, external textures, fonts, caches or required add-ons.

All five 1080p images, the six-view sheet and the 240-frame walkthrough use this scene revision. Cycles used OptiX with 96 samples per pixel for the stills, 64 for the audit tiles and 24 for the video.

**Verification tools** include Blender's bundled NumPy and zstandard modules. Run the standalone audit with Blender's bundled Python. A Python environment without zstandard needs a Node executable with built-in Zstd support. Full media verification requires ffprobe on PATH. Video encoding also requires FFmpeg with libx264. The six-view and rear exterior renders add a temporary studio ground for shadows. The saved architectural envelope is unchanged.

## 4. Clean-Environment Verification Commands

Run all commands from the repository root using **Blender 4.5.18 LTS** in clean factory mode (any failed assertion returns non-zero exit code `1`):

```bash
# 1. Clean open & version/object check
blender --background --factory-startup --disable-autoexec -t 4 --offline-mode \
  gt_duplex_lab_space.blend --python-exit-code 1 \
  --python-expr "import bpy; print('VERSION:', bpy.app.version_string, 'OBJECTS:', len(bpy.data.objects)); assert bpy.app.version == (4, 5, 18)"

# 2. Full 7-module automated QA (open, integrity, editability, complexity, spatial BVH/rays, provenance, delivery)
blender --background --factory-startup --disable-autoexec -t 4 --offline-mode \
  gt_duplex_lab_space.blend --python-exit-code 1 \
  --python scripts/verify_gt_space.py -- --stage final --out work/qa_final

# 3. Individual module checks (compatible CLI flags)
blender --background --factory-startup --disable-autoexec -t 4 --offline-mode gt_duplex_lab_space.blend --python-exit-code 1 --python scripts/verify_gt_space.py -- --check-integrity
blender --background --factory-startup --disable-autoexec -t 4 --offline-mode gt_duplex_lab_space.blend --python-exit-code 1 --python scripts/verify_gt_space.py -- --check-editability
blender --background --factory-startup --disable-autoexec -t 4 --offline-mode gt_duplex_lab_space.blend --python-exit-code 1 --python scripts/verify_gt_space.py -- --check-complexity
blender --background --factory-startup --disable-autoexec -t 4 --offline-mode gt_duplex_lab_space.blend --python-exit-code 1 --python scripts/verify_gt_space.py -- --audit-spatial

# 4. Standalone documentation & compliance audit (using Blender's bundled Python 3.11)
python scripts/audit_docs.py
python scripts/binary_audit.py

# 5. Re-render the six-view sheet in an isolated output directory
blender --background --factory-startup --disable-autoexec -t 4 --offline-mode \
  gt_duplex_lab_space.blend --python-exit-code 1 \
  --python scripts/render_6views.py -- --mode audit --final --samples 64 --out work/audit_recheck
```

The final run records each modifier and constraint, all 95 exposed material input settings, fixed-seed Cycles swatches and per-input pixel changes. It verifies media format and privacy. Compare images and footage visually with the saved revision before release. Saving a file in Blender can reintroduce local file-browser paths. Repeat both audits on the actual saved bytes after any edit.

## 5. Provenance & Licensing Summary

All 3D geometry, procedural PBR shader node groups, animation curves, Python scripts, documentation, and preview media in this repository are **100% original work** created specifically for this GT delivery, with **zero third-party assets or paid add-ons**. Full rights are granted for **AI model training, internal evaluation and analysis, and deriving/adapting benchmark tasks** — see [LICENSE_AND_PROVENANCE.md](./LICENSE_AND_PROVENANCE.md) and [UNIQUENESS_MANIFEST.md](./UNIQUENESS_MANIFEST.md) for complete terms.


## 6. Preview checksums

| File in `previews/` | SHA-256 |
|---|---|
| `01_ground_floor_wide.png` | `151e8df57352f3683b1897e3e0949c1b78f0b5b80a28c30cbbdbbf5d807b0f88` |
| `02_mezzanine_overview.png` | `280fbca8e05a4306be6dd7d589a59ced0ab8d477574141e64338d4a229da93c1` |
| `03_cleanroom_detail.png` | `c13e24df1e9ecd8ed7425fd38ce1e4968c6e9e46bdb2bd8c03742458fe3d16be` |
| `04_rear_facade.png` | `2b8c44de094bed807ef63fa25bd92a59c8d4043d079cb15e5a0111c5284bf7d5` |
| `05_roof_off_plan.png` | `5e4a0eeb06c01b0c012cf3cc900ce985e4b7a88d194b303bb764532cb369a36c` |
| `duplex_lab_walkthrough.mp4` | `436b3d67e088e3fe7b852056c506ac022b34ecd5ee8591c6be3ee51e1ab33ed4` |
| `six_view_audit.png` | `000c00853386523726d717bf07fe4efb30505c0a5279bb472268490bfbc55719` |
