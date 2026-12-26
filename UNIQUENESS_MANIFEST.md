# Architectural Uniqueness & Non-Template Manifest (`UNIQUENESS_MANIFEST.md`)

## 1. Purpose-Built Order Identity

- **Target Direction**: `GT-03/05` — **Architectural / Interior / Man-Made Space**
- **Original Scene Identity**: **Aperture 03 — Precision Optics & Micro-Fabrication Duplex Lab** (`gt_duplex_lab_space.blend`)
- **Authoring Approach**: Constructed from scratch on an explicit metric architectural structural grid (`12.000 m × 9.000 m × 6.000 m` above-grade + `0.200 m` subgrade foundation slab, `3.000 m + 3.000 m` dual-level section) specifically for this architectural space pilot order.

## 2. Explicit Non-Reuse & Anti-Template Attestation

This GT engineering scene is **100% architecturally and geometrically independent** of all other orders in the GT pilot series:

| Series Reference | Subject Domain | Shared Base Mesh / Template / Repaint? | Architectural Independence Evidence |
|---|---|---|---|
| **GT-01** | Espresso Machine (Hero Mechanical Product) | **None (`0%`)** | Full 12m × 9m × 6m walkable two-story building shell, mezzanine, staircase, cleanroom, HVAC & 62 lab/office assets |
| **GT-04** | Automated Sorting Conveyor (Industrial Mechanism) | **None (`0%`)** | Zero conveyor/sorting mechanism geometry; original precision optics lab & mezzanine office architecture |
| **GT-05** | Timber Covered Bridge Generator (Procedural Civil Structure) | **None (`0%`)** | Zero bridge/truss/GN generator reuse; modern steel-and-precast curtain-wall research lab with dual hinged doors & interior spatial program |

No existing scene template was recolored, rescaled, or swapped with a different hero prop. Every architectural facade bay, structural pier/girder coordinate, stair geometry, cleanroom partition, MEP track lighting layout, 48 independent floor fixtures, 14 desktop instruments, 19 procedural `GT_MAT_*` shader node groups, and 240-frame walkthrough camera path were designed specifically for **Aperture 03**.

## 3. Structural & Visual Uniqueness Fingerprint

- **Asymmetric Functional Facades**: All 4 elevations (`South`, `North`, `West`, `East`) have distinct functional bay rhythms combining precast limestone shear panels, basalt sills, low-iron curtain glazing, and angled anodized bronze sun-control louvers — verified across all 6 required audit views (`previews/six_view_audit.png`: `front`, `back`, `left`, `right`, `top`, `three_quarter_back`).
- **Dual Rooftop Light-Wells & MEP Crown**: Two glazed structural oculus skylights over the double-height atrium flanked by 4 procedural photovoltaic cassettes, standing-seam roof arrays, and dual flush exhaust extractors.
- **Integrated Two-Level Spatial Program**: Central double-height optics fabrication floor (`LAB 03`), enclosed cleanroom (`LAB 01`) with hinged double glass doors and differential pressure monitoring, west structural steel stair (`17` live `ARRAY` treads), and open-balustrade mezzanine CAD office + 6-seat conference studio with oak acoustic slats and a 65-inch-class telemetry display (64.2 in active diagonal, 67.4 in outer frame diagonal).
- **360° Complete Non-"Film-Set" Enclosure**: Verified by `42,008` exterior enclosure rays (`0` misses) and full 360° six-view rendering (`previews/six_view_audit.png`) plus exterior rear architectural view (`previews/04_rear_facade.png`) and roof-off orthographic floor plan (`previews/05_roof_off_plan.png`).


## 4. R09 geometric fingerprint

The saved scene contains 286 objects and 273 individual mesh data-blocks. Its 2,517,683 base polygons evaluate to 3,898,528 faces. The compressed file occupies 66,366,119 bytes (63.29 MiB). All 360 modifiers remain live, including 81 `SOLIDIFY`, 273 `BEVEL` and 6 `ARRAY` modifiers.

`gt_duplex_lab_space.blend` SHA-256 `34c85a1502484607c892650f77fe204ef77827ffe7832c027966119e642e186f`

| Assembly | Evaluated faces | Distinguishing geometry |
|---|---:|---|
| Four task chairs and six review chairs | 614,528 | Alternating open weave, axle caps and tilt controls |
| Six optical tables | 473,928 | 1,728 chamfered bores, 30 posts and six folded paths |
| Two stereo microscopes | 89,236 | Graduated focusing drums, cross slides and flexible lamps |
| Two oscilloscopes | 112,688 | Two attached probes apiece and stepped bayonet connectors |
| Two printer cells | 199,288 | Three belt loops per cell, reel, PTFE feed and twin cooling ducts |
| Two laminar workstations | 203,140 | Threaded bottles, glass dish stacks and baffled return grilles |
| Four workstations including displays and keyboards | 284,176 | Two service loops per screen, spring lamps and sculpted key rows |
| Two glass rail assemblies | 153,890 | Socket recesses, clamp washers and four anchor nuts per base |
| Roof and mezzanine beams | 357,276 | Bolted splice plates with washer and stud profiles |
| Two exhaust modules | 81,788 | Four sets of curved vanes under concentric guards |

All five 1080p images, the six-view sheet and the 240-frame walkthrough use this scene revision. Cycles used OptiX with 96 samples per pixel for the stills, 64 for the audit tiles and 24 for the video.
