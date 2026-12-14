# 2026-12-14: 1.5.0, geologic map types

Asked: add geologic map types, update README, gallery and wiki; note that mapwright should use polywright for 3D maps.

Built `scripts/mpw_geology.py`: `gen geology` (bedrock map, cross-section, stratigraphic column, block.svg, block.obj with vertex colours) and `gen tectonic --parent WORLD` (re-runs `mpw_gen.plate_uplift` on the world mesh, so no world format change). Reference: references/geologic-maps.md. SKILL.md hands 3D maps to polywright. Tests: tests/test_geology.py; full suite OK.

Dead ends: the section draws buried units that never outcrop, so the colour lookup must cover all strata, not only the map legend. World mesh points are jittered; plate cells drawn at 1.0 x spacing leave speckle, 1.4 x does not.

Open, optional: contacts are cell-stepped (no smoothing); the section is one fixed east-west line at mid map (no `--section` option); only one fault; tectonic map is for worlds, not regions; block.svg not converted by `render`.
