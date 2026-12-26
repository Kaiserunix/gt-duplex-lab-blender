# GT Specification & Reverse-Engineered Benchmark Tasks (`GT_SPEC_AND_TASKS.md`)

This document specifies the architectural coordinate grammar, collection hierarchy, custom metadata contract, procedural material system, **four executable reverse-engineered Blender benchmark tasks (`T01`–`T04`)**, automated verification contract, and provenance/rights summary for `gt_duplex_lab_space.blend`.

---

## 1. Architectural Coordinate System & Spatial Specification

- **Units**: Metric (`1 BU = 1.000 m`), right-handed Z-up, North = `+Y`, Front Entrance = `-Y`.
- **Above-Grade Superstructure Envelope**:
  - `X ∈ [-6.000, +6.000]` (`12.000 m` width)
  - `Y ∈ [-4.500, +4.500]` (`9.000 m` depth)
  - `Z ∈ [0.000, +6.000]` (`6.000 m` height to roof parapet coping top)
- **Foundation / Subgrade Structural Ground Slab**:
  - `A_L00_GROUND_SLAB_01`: finished epoxy surface at `Z = 0.000 m`, native `SOLIDIFY` thickness `0.200 m` downward (`Z ∈ [-0.200, 0.000]`), framed by chamfered precast perimeter plinth blocks (`A_L00_PLINTH_*`). Combined envelope with foundation slab: `12.000 m × 9.000 m × 6.200 m`.
- **Vertical Section & Clearances**:
  - Level 1 finished floor: `Z = 0.000 m`
  - Level 2 mezzanine finished floor (`A_L02_OFFICE_DECK_01`, `A_L02_STAIR_LANDING_01`): `Z = 3.000 m` (`SOLIDIFY` `0.185 m`, slab underside `Z = 2.815 m`, atrium steel girder underside `Z = 2.595 m`)
  - Roof slab (`A_L06_ROOF_*`): top `Z = 5.800 m` (`SOLIDIFY` `0.120 m`, underside `Z = 5.680 m`), parapet coping top `Z = 6.000 m`
  - The mezzanine three-circuit lighting rails sit at `Z = 5.480 m`. The lowest point of each evaluated spotlight assembly is `Z = 5.281 m` (`>= 5.27 m`), giving `2.281 m` above the mezzanine floor. The minimum headroom across 808 stair and mezzanine walk samples is **`2.125 m`** (`>= 2.000 m` threshold).
  - Measured clear aisles: Level 1 central atrium axis **`2.9177 m`**, Level 2 mezzanine office corridor **`2.0371 m`** (both well above `1.500 m` minimum)

---

### As-built R09 measurements

The saved scene contains 286 objects and 273 individual mesh data-blocks. Its 2,517,683 base polygons evaluate to 3,898,528 faces. The compressed file occupies 66,366,119 bytes (63.29 MiB). All 360 modifiers remain live, including 81 `SOLIDIFY`, 273 `BEVEL` and 6 `ARRAY` modifiers.

`gt_duplex_lab_space.blend` SHA-256 `34c85a1502484607c892650f77fe204ef77827ffe7832c027966119e642e186f`

The dependency graph contains 4,410,460 evaluated vertices from 3,022,104 native vertices. Six optical tops each contain an 18 × 16 grid of chamfered 6 mm blind bores at 50 mm pitch. The geometry represents nominal M6 positions. The blind bores have no internal thread. Bottle necks have raised helical ridges. All dimensions describe the architectural model and its visual details. The project carries no machining tolerance certification.

Each bench carries five posts. The two lens cells, fold mirror and receiver align at 200 mm above the working plane. The cable saddles sit clear of the bore centres. An independent ray check sampled all 1,728 bores and 832 plenum apertures. The probes, bellows, springs and feed tubes are static parts of the editable assemblies. The door leaves and walkthrough retain the five original animation actions.

The cleanroom leaves were additionally sampled at 381 angles from 0° through 95° in increments of 0.25°. At 0.001 mm tolerance the two leaves cleared each other and all 13 fixed frame, glazing and bearing objects. The installation audit covered 120 mounting contacts and 1,883 object pairs. The asset check covered 14,973 pairs including 62 support pairs. The walkthrough camera travelled 22.858 m.

## 2. Collection Hierarchy & `gt_*` Metadata Schema

The four top-level collections contain 286 objects with semantic ASCII names. No name contains an automatic `.001` suffix or a pipe character.

```text
01_Architecture_Shell
├── A01_Foundation_Floor      # Ground structural slab (SOLIDIFY 0.20m) & perimeter plinth
├── A02_Facades_Walls         # 4-sided precast shear walls, lintels, sills, entry jambs, signage
├── A03_Columns_Beams         # Perimeter & gallery steel columns, atrium & roof beams
├── A04_Mezzanine             # Office deck, stair landing slab, oak fascia reveal, acoustic slat wall
└── A05_Roof_Skylights        # Split roof slabs with dual oculus cutouts, parapet copings, standing seams (ARRAY)

02_Doors_Windows_Stairs
├── D01_Doors_Hardware        # 4 hinged double glass door leaves (LOCAL LIMIT_ROTATION 0..95 deg)
├── D02_Cleanroom_Enclosure   # Full-height cleanroom glass walls, frost bands, header, pressure gauge
├── D03_Facade_Glazing        # Curtain-wall glass panes (SOLIDIFY), mullions, bronze sun louvers, skylights
├── D04_Stair_Structure       # 17-step tread ARRAY, 17-riser ARRAY, sloped stringers & handrails
└── D05_Guards_Handrails      # Mezzanine glass & oak balustrade (deduplicated corner posts)

03_MEP_Infrastructure
├── M01_HVAC_Ducts            # Stainless supply trunks, manifold, saddles, cleanroom HEPA diffusers, safety shower
├── M02_Cable_Trays           # Overhead dual-rail power ladder cable trays
├── M03_Track_Lighting        # 4 three-circuit track lighting rails w/ spotlights + 10 architectural linear fixtures
├── M04_Rooftop_Equipment     # 4 photovoltaic cassettes & 2 flush rooftop exhaust extractors
└── M05_Signage_Cameras_Lights# Architectural 3D signage, wayfinding strips, Cycles area lights, 240f walkthrough camera

04_Lab_Equipment_Furniture
├── F01_Lab_Benches_Stools    # 6 ESD lab benches + 6 caster lab stools (12 floor fixtures)
├── F02_Desktop_Instruments   # 2 oscilloscopes, 2 additive cells, 2 microscopes, 4 CAD displays, 4 keypads (14 devices)
├── F03_Storage_Carts_Towers  # 4 stock racks, 4 mobile service carts, 4 instrument towers (12 floor fixtures)
├── F04_Cleanroom_Equipment   # 2 ISO lockers + 2 laminar flow workstations w/ pipettes/petri/balance (4 floor fixtures)
├── F05_Mezzanine_Office      # 4 oak design desks, 4 task chairs, 3 low archive credenzas, 2 vitrines (13 floor fixtures)
└── F06_Mezzanine_Meeting     # 1 conference table + 6 review chairs (7 floor fixtures)
```

Every object carries stable custom properties for programmatic reverse-task extraction:
- `gt_id`: Stable unique string identifier
- `gt_role`: Functional role (`shell`, `column`, `beam`, `glazing`, `skylight`, `door`, `stair`, `rail`, `cleanroom`, `mep`, `light`, `fixture`, `instrument`, `detail`, `camera`)
- `gt_family`: Specific family classification (e.g., `esd_bench`, `laminar_workstation`, `track_lighting`, `double_glass_door`)
- `gt_level`: Floor level (`0` ground, `1` mezzanine, `2` roof)
- `gt_zone`: Spatial zone (`ATRIUM`, `CLEANROOM`, `STAIR`, `EQUIPMENT`, `MEZZANINE`, `ROOF`, etc.)
- `gt_support_id`: Exact name of the supporting mesh object for every floor fixture (`48`) and desktop instrument (`14`)
- `gt_countable`: Boolean distinguishing the 48 floor fixtures & 14 desktop instruments from architectural/MEP elements

---

## 3. Procedural PBR Material Node Groups (19 Native `GT_MAT_*` Groups)

R09 adds object-space surface grain and short-range ambient occlusion to powder coat, stainless steel, bronze, ABS, laboratory enamel, ceramic enamel, oak and epoxy. The floor joints use a 1.2 m procedural pitch and leave the finished floor elevation unchanged. The `Shop finish`, `Cover glass` and `AR film nm` attributes localise surface treatments within a single assembly. The CPU swatch test perturbs each exposed input independently within its tile. All 95 inputs produced a measurable response.

Every material is backed by a dedicated native `ShaderNodeTree` node group exposing `Base Color`, `Roughness`, `Metallic`, `Texture Scale`, and `Bump Distance` sockets with zero external image textures:
1. `GT_MAT_Precast_Limestone` (macro noise + Voronoi pore aggregate + dual-range roughness)
2. `GT_MAT_Basalt_Rainscreen` (dark architectural stone composite)
3. `GT_MAT_Epoxy_Lab_Floor` (Voronoi micro-speckle terrazzo + clearcoat gloss variation)
4. `GT_MAT_Clean_Ceramic_Enamel` (smooth cleanroom panel finish)
5. `GT_MAT_Powder_Petrol_Steel` (satin powder-coated structural steel)
6. `GT_MAT_Brushed_Stainless` (anisotropic stretched grain stainless steel)
7. `GT_MAT_Low_Iron_Glass` (physical `IOR=1.48` transmission + `Light Path` shadow-ray bypass)
8. `GT_MAT_Acid_Etched_Glass` (micro-frosted privacy glass)
9. `GT_MAT_Quarter_Sawn_Oak` (organic distorted noise + subtle wave timber grain + clearcoat)
10. `GT_MAT_Graphite_ABS` (matte engineering polymer)
11. `GT_MAT_Vulcanized_Rubber` (high-roughness dark tread/caster elastomer)
12. `GT_MAT_Signal_Orange_Coat` (satin safety accent enamel)
13. `GT_MAT_Peacock_Lab_Enamel` (satin laboratory cabinetry & cleanroom enamel)
14. `GT_MAT_Anodized_Bronze` (anodized directional brushed louver/hardware bronze)
15. `GT_MAT_Opal_Diffuser` (warm-neutral emissive luminaire diffuser)
16. `GT_MAT_Trace_Phosphor_UI` (emissive oscilloscope/CAD telemetry cyan)
17. `GT_MAT_Woven_Wool_Felt` (orthogonal wave weave + upholstery sheen)
18. `GT_MAT_Photovoltaic_Cell` (procedural brick cell grid + high-gloss silicon clearcoat)
19. `GT_MAT_Amber_Reagent_Glass` (tinted borosilicate laboratory bottle glass)

---

## 4. Four Executable Reverse-Engineered Blender Tasks (`T01`–`T04`)

Clients can extract and evaluate the following four independent, quantitatively verifiable tasks directly from `gt_duplex_lab_space.blend`:

### Task `T01` — Duplex Architectural Enclosure, Dual-Level Datums & Daylight Void
- **Objective**: Construct a complete four-sided metric (`1 BU = 1 m`) duplex research facility with exact `12.000 m × 9.000 m × 6.000 m` above-grade envelope, a `0.200 m` `SOLIDIFY` structural ground slab (`Z ∈ [-0.200, 0.000]`), mezzanine decks at `Z = 3.000 m` preserving a front double-height atrium void, roof slabs with dual glazed skylights, and operable doors with projected overlap at the jambs, head and sill.
- **Native Editability Requirements**: Retain unapplied `SOLIDIFY` and `BEVEL` modifiers on ground slab, mezzanine slabs, roof slabs, exterior shear walls, lintels, sills, and curtain glazing (`>= 79` structural shell objects).
- **Quantitative Pass Criteria & Tolerances**:
  - Above-grade shell extents = `[12.000, 9.000, 6.000] m` (`atol = 0.002 m`); total with foundation slab = `[12.000, 9.000, 6.200] m` (`atol = 0.002 m`).
  - Finished elevation datums: ground `0.000 m`, mezzanine `3.000 m`, roof parapet coping `6.000 m` (`atol = 0.002 m`).
  - The exterior audit casts `42,008` rays across all four facades, the ground slab, roof and skylights, excluding decorative trim. The closed entrance has a further `136,100` distinct probes along the jambs, meeting stile, sill and header. These include 25 µm grids over the sill returns and both points at `X = ±1.0939 m, Z = 0.0081 m`. Both tests require **`0` misses** at the sampled points. They do not certify airtightness.
- **Verification Command**:
  ```bash
  blender --background --factory-startup --disable-autoexec -t 4 --offline-mode \
    gt_duplex_lab_space.blend --python-exit-code 1 \
    --python scripts/verify_gt_space.py -- --check-editability --audit-spatial
  ```
- **Failure Injection Check**: Deleting any facade glass/wall segment or stripping `SOLIDIFY` from `A_L00_GROUND_SLAB_01` triggers `A05_T01_ENCLOSURE_RAYS` / `A03_GROUND_SLAB_SOLIDIFY` with exit code `1`.

### Task `T02` — Parametric Steel Staircase, Structural Clearance & Continuous Headroom
- **Objective**: Build a west-side structural steel staircase connecting Level 1 (`Z = 0.000 m`) to the Level 2 mezzanine landing (`Z = 3.000 m`) using a live native `ARRAY` modifier (`17` treads, constant displacement `(0.0, 0.25, 3.0/18.0)`), synchronized risers, sloped stringers, and oak/stainless railings — strictly clear of perimeter columns, gallery piers, and overhead HVAC/lighting.
- **Quantitative Pass Criteria & Tolerances**:
  - `S_L01_STAIR_TREAD_ARRAY` retains live `ARRAY` (`count == 17`, `constant_offset_displace == (0.0, 0.25, 0.1667)` within `1e-4 m`) and `BEVEL`.
  - Evaluated component separation tests require zero penetrations between stairs and columns, cleanroom panels, ducts, trays or lights (`A05_T02_ARCH_CLASHES`).
  - All 17 bearing positions on each stringer require two seat and two web contact probes per side within 0.05 mm. The separate bearing array follows the same rise and run. Check lighting against other luminaires, cleanroom glazing and seals, overhead equipment, roof and structure. Confirm conference bracket and HEPA contacts.
  - Check the 18 oak slats, backing panel, two cleats and east shear wall, the 33 entrance sign strokes and their standoffs against the facade, and the sill lip against the plinth and sill. Require contact within 0.05 mm (`A05_T02_INSTALLATION_CONTACT`) and no penetration of surrounding meshes by the fittings (`A05_T02_FITTING_CLASHES`).
  - `808` downward surface + upward headroom ray probes across the ground approach, all 17 treads (full walking width), upper stair landing, and mezzanine turn confirm continuous stepping surface (`atol = 0.003 m`, `normal.z >= 0.95`) and minimum headroom **`>= 2.000 m`** (measured: `2.125 m`).
- **Verification Command**:
  ```bash
  blender --background --factory-startup --disable-autoexec -t 4 --offline-mode \
    gt_duplex_lab_space.blend --python-exit-code 1 \
    --python scripts/verify_gt_space.py -- --check-editability --audit-spatial
  ```
- **Failure Injection Check**: Shifting the west stair stringer by -40 mm along X into `A_L01_PIER_WEST_MID` or lowering the office track by 550 mm triggers `A05_T02_ARCH_CLASHES` / `A05_T02_STAIR_AND_HEADROOM` with exit code `1`.

### Task `T03` — Dual Hinged Double Glass Door Mechanisms & 10-Second Walkthrough Choreography
- **Objective**: Rig two independent sets of double glass doors (`D_L01_ENTRY_LEAF_L/R` and `D_L01_CLEAN_LEAF_L/R`) with accurate hinge pivots, signed local `LIMIT_ROTATION` constraints (`0°–95°` for left leaves, `-95°–0°` for right leaves), and smooth 240-frame (`24 fps`, `10.000 s`) open/hold/close animations coordinated with a collision-free single-take dual-level walkthrough camera (`CAM_WALKTHROUGH_240F`).
- **Quantitative Pass Criteria & Tolerances**:
  - All 4 leaves have active `LOCAL` `LIMIT_ROTATION` (`use_limit_x/y/z=True`, `use_transform_limit=True`, `influence=1.0`, exact `[0°, 95°]` / `[-95°, 0°]` bounds).
  - Across all `240` integer frames spanning `1..240`, each leaf reaches exact `0.0°` and `95.0°` (`atol = 0.05°`), maintains zero pivot drift (`< 0.5 mm`), and exhibits **`0` component penetrations** against paired leaves and every static mesh including floor, jambs, headers, trim and guide strips (`A05_T03_DOOR_SWEEP_240F`).
  - `A05_T03_PIVOT_CONTACT` checks three points on each of eight moving bearing interfaces per frame and 12 fixed contacts at the sill, header and cleanroom jambs. The maximum permitted deviation is 0.05 mm.
  - Across all `240` frames, `CAM_WALKTHROUGH_240F` maintains **`>= 0.14 m` volumetric clearance** from all 273 scene meshes (`0` clashes), visits both Level 1 (`Z < 1.8 m`) and Level 2 (`Z > 4.2 m`), and travels `> 14 m` continuously (`A05_CAMERA_240F_CLEARANCE`).
- **Verification Command**:
  ```bash
  blender --background --factory-startup --disable-autoexec -t 4 --offline-mode \
    gt_duplex_lab_space.blend --python-exit-code 1 \
    --python scripts/verify_gt_space.py -- --check-integrity --check-editability --audit-spatial
  ```
- **Failure Injection Check**: Changing any door's `max_z` to `80°` or pushing a bench into the entry swing arc triggers `A03_DOOR_CONSTRAINTS` / `A05_T03_DOOR_SWEEP_240F` with exit code `1`.

### Task `T04` — Independent Equipment & Furniture Layout, Multi-Foot Contact & Circulation Width
- **Objective**: Populate both levels with `48` independent, uniquely-meshed floor fixtures spanning `13` functional families (ESD benches, lab stools, stock racks, service carts, instrument towers, ISO lockers, laminar workstations, oak design desks, task chairs, archive credenzas, specimen vitrines, conference table, review chairs) plus `14` independent desktop instruments (oscilloscopes, additive cells, stereo microscopes, CAD displays, mechanical keypads), guaranteeing zero floating/penetration and generous clear corridors.
- **Quantitative Pass Criteria & Tolerances**:
  - `>= 48` countable floor fixtures (`13` families, unique mesh data-blocks, each `>= 25` base polygons) + `>= 14` desktop instruments (`A04_FIXTURE_COUNT`, `A04_INSTRUMENT_COUNT`, `A03_UNIQUE_FIXTURES`).
  - Ray casting at 391 locations on 203 contact components selected by family and native mesh island identity verifies that each distinct foot, caster or pad on the `62` countable assets touches its named `gt_support_id` surface within **`<= 0.002 m`** (maximum measured error **`0.000012 mm`**).
  - Evaluated connected-component separation tests across all `62` countable assets against all other scene meshes = **`0` collisions** (`A05_T04_FIXTURE_COLLISIONS`).
  - Every unique equipment-to-mesh pair is included, even when one object supports the other. The validator projects the evaluated vertices of each connected component onto face normals and edge cross products with a 0.05 mm numerical tolerance. Separation on any tested axis proves clearance. A concave component can produce a conservative overlap flag. Resolve such a flag by checking convex pieces before accepting a change. Keep the contact map synchronized with native island order.
  - Evaluate the widths between fully open leaves separately from the fixed aisles. Both door pairs clear 2.0683 m at 95 degrees. The fixed-aisle envelope spans 10 mm to 2 m above each floor. Low guide strips remain in door, equipment and camera checks.
  - Evaluated obstacle-bounded clear corridor widths **`>= 1.500 m`** on both floors (measured: ground atrium **`2.9177 m`**, mezzanine office **`2.0371 m`**).
- **Verification Command**:
  ```bash
  blender --background --factory-startup --disable-autoexec -t 4 --offline-mode \
    gt_duplex_lab_space.blend --python-exit-code 1 \
    --python scripts/verify_gt_space.py -- --check-editability --check-complexity --audit-spatial
  ```
- **Failure Injection Check**: Lifting any fixture by `5 mm` or moving `F_L01_INSTRUMENT_TOWER_01` by (+250, -250, 0) mm into the east middle pier triggers `A05_T04_SUPPORT_2MM` / `A05_T04_FIXTURE_COLLISIONS` with exit code `1`.

---

## 5. Provenance, Rights & Compliance Summary

- **Authorship**: 100% original procedural construction authored specifically for this architectural GT order (`Blender 4.5.18 LTS`, Python 3.11).
- **Third-Party Asset BOM**: **0 items** (zero external 3D models, zero third-party textures/HDRIs, zero external fonts, zero paid or third-party add-ons).
- **Authorized Scope of Use**: Full perpetual, royalty-free authorization covering **AI model training, internal evaluation and analysis, and adapting/deriving benchmark tasks**, with zero production data, zero credentials, and zero personal privacy information. Complete legal terms are documented in [LICENSE_AND_PROVENANCE.md](./LICENSE_AND_PROVENANCE.md).
