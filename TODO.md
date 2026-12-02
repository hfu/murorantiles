# Active work

Updated: 2026-12-03

- [x] Reload the corrected archive at the reported building and visually verify the repaired roof.
- [x] Measure z16 horizontal quantization resolution in metres and percentiles; compare it with PLATEAU accuracy and MapLibre pixel scales.
- [x] Visually verify the map opacity ramp at display z13.4 and full opacity at z13.8.
- [x] Visually verify that bvmap is the only presentation below display z13.
- [x] Review representative display zooms across z13–22; z12 is measured as a control and excluded from the product archive.
- [x] Compare display maxzoom 18 and 22 visually; data maxzoom remains 16.
- [x] Confirm the viewer uses WebGL2 and document the shared MapLibre/Three.js context.
- [ ] After implementation settles, write a compact software bill of materials (roles, versions, licenses) and identify safe component reductions.

## Current decisions under review

- Candidate default: display minzoom 13 with a 13–13.8 opacity ramp; data tiers 13–16; data maxzoom 16.
- Display maxzoom 18 is the preferred default after visual comparison; z22 works as an overzoom inspection level but has no added detail.
- The repaired roof, fade, below-z13 handoff, and representative z13–22 views passed local browser review. The owner still has the final say on display minzoom; the software bill of materials remains active for later.
