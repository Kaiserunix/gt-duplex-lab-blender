# License, Provenance & Third-Party Asset BOM (`LICENSE_AND_PROVENANCE.md`)

## 1. Provenance Statement (100% Original Work)

The author created **`gt_duplex_lab_space.blend`** (*Aperture 03 — Precision Optics & Micro-Fabrication Duplex Lab*) and its accompanying files independently for this order. This statement of **100% original work** covers the scene, the six scripts listed below, the four Markdown documents, the PNG previews and the walkthrough video.

| Scope | Files |
|---|---|
| Verification and rendering | `scripts/audit_docs.py`, `scripts/binary_audit.py`, `scripts/geometry_checks.py`, `scripts/render_6views.py`, `scripts/shader_checks.py`, `scripts/verify_gt_space.py` |
| Documentation | `README.md`, `GT_SPEC_AND_TASKS.md`, `UNIQUENESS_MANIFEST.md`, `LICENSE_AND_PROVENANCE.md` |
| Preview media | `previews/*.png`, `previews/duplex_lab_walkthrough.mp4` |

- **Authoring Toolchain**: Pure native **Blender 4.5.18 LTS** (`build hash 4b433dc91dcc`, bundled Python `3.11.15`) + standard Cycles / Nishita Sky / native `ShaderNodeTree` procedural nodes + `FFmpeg` (H.264 MP4 container encoding from original rendered frames).
- **No Derivative / No Scraped Content**: No external 3D asset packs, CAD downloads, Sketchfab/TurboSquid/PolyHaven models, commercial texture libraries, third-party HDRIs, third-party fonts, or paid Blender add-ons were used in any part of the scene.

### R09 scene identification

The saved scene contains 286 objects and 273 individual mesh data-blocks. Its 2,517,683 base polygons evaluate to 3,898,528 faces. The compressed file occupies 66,366,119 bytes (63.29 MiB). All 360 modifiers remain live, including 81 `SOLIDIFY`, 273 `BEVEL` and 6 `ARRAY` modifiers.

`gt_duplex_lab_space.blend` SHA-256 `34c85a1502484607c892650f77fe204ef77827ffe7832c027966119e642e186f`

The seat shells, paired casters, optical instruments, service hardware and structural joints were built from native mesh profiles and sweeps. The optical cells, belt teeth, knurled controls, desk hardware and service runs use geometry stored directly in the host meshes. The named CAD selections are stored in the scene. Liquid surfaces are static profiles. Thin-film response, directional grain, bump and ambient occlusion use native Blender nodes. No model importer, texture library or third-party asset was used. All five 1080p images, the six-view sheet and the 240-frame walkthrough use this scene revision. Cycles used OptiX with 96 samples per pixel for the stills, 64 for the audit tiles and 24 for the video.

## 2. Third-Party Asset Bill of Materials (BOM)

| Category | Item Count | Source URL | License | Notes |
|---|---:|---|---|---|
| External 3D Models / Linked `.blend` Libraries | `0` | N/A | N/A | All 273 meshes use original procedural geometry. The scene contains 273 mesh objects, 273 mesh data-blocks and no linked libraries. |
| External Image Textures / HDRIs | `0` | N/A | N/A | A clean open shows only Blender's internal `Render Result` (`VIEWER`, empty file path). The 19 procedural `GT_MAT_*` PBR node groups and native Nishita sky have no external image dependencies. |
| External Fonts | `0` | N/A | N/A | All architectural signage (`LAB 03`, `LAB 01`, `03`) constructed as native 3D mesh geometry; montage labels rendered via embedded 5×7 bitmap array |
| Third-Party Blender Add-ons / Plugins | `0` | N/A | N/A | Verified clean open under `--factory-startup --disable-autoexec -t 4 --offline-mode` |
| External Simulation Caches | `0` | N/A | N/A | `len(bpy.data.cache_files) == 0` |

## 3. Rights Grant & Permitted Use (AI Training, Evaluation & Adaptation)

The author hereby grants the commissioning client and platform (and their affiliates, researchers, and engineering teams) a **worldwide, perpetual, irrevocable, royalty-free, non-exclusive license** to use all deliverables in this repository for:

1. **AI Model Training & Fine-Tuning**: Including pre-training, post-training, supervised fine-tuning, reinforcement learning, multimodal/3D/code-generation training, and synthetic data augmentation.
2. **Internal Evaluation, Benchmarking & Analysis**: Including automated extraction of objects, geometry, spatial relationships, modifiers, constraints, shaders, and animation curves to evaluate model outputs.
3. **Adaptation & Derivative Task Creation**: Including modifying, remixing, slicing, simplifying, or re-parameterizing the `.blend` scene, scripts, and specifications to author new executable Blender evaluation tasks and automated grading suites.
4. **Reproduction & Internal Distribution**: Storing, copying, and executing the engineering files across internal research, evaluation, and CI environments without attribution bottlenecks.

## 4. Compliance & Privacy Attestation

- **Zero Production Data**: No confidential enterprise blueprints, real building CAD plans, or customer production datasets were used.
- **Zero Credentials & Secrets**: No API keys, tokens, passwords, private keys, or local user paths appear in any deliverable file (automated checks cover text patterns, raw and decompressed scene bytes, file-browser directories, PNG metadata, MP4 container metadata and AVC SEI).
- **Zero Personal Information (PII)**: No real personal names, emails, phone numbers, addresses, or identifiable imagery are included.
- **Zero Unauthorized Third-Party IP**: No trademarks, branded product logos, or restricted third-party assets are included.
