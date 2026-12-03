# MuroranTiles — Active work

Updated: 2026-12-04

## Completed

- Set the product display cap to z22. Building data still ends at z16; z16 is reused above that.
- Reduced the map panel from 470 px to 330 px CSS width. Its measured outer width is 356 px, down from 496 px (28%). The three tour buttons fit in one row.
- The attribution starts collapsed on a fresh page load.
- Changed the product page, map controls and README to short English.
- The Path toggle shows the estimated 3D camera-eye trace recorded during playback.
- Replaced the back and forward buttons with one draggable range slider. It scrubs the landmark, railway and City Hall scenes and resumes playback from the chosen position.
- Shortened the live tile readout to `z15 / 114 tiles / 2.18 MiB / 0.250 s`.
- Added a terrain-clearance check during playback. If the DEM reports less than 35 m clearance, the camera pitch moves closer to top-down. When terrain is missing, the fallback pitch is 22 degrees.
- Replaced Three.js `getPointAt()` route sampling with a fixed arc-length sample table. This avoids the observed invalid point in the route animation.
- Browser check: the route line is visible, playback advances, the UI stays compact, attribution is collapsed, and no new console error appeared in the short playback check.

## Ordered plan

1. [x] Set display maxzoom to z22 and keep data maxzoom at z16. Shrink the panel, collapse attribution, use simple English, and keep only the air trace.
2. [ ] Review scenic clearance and framing. The steelworks, Mount Sokuryo foothill and Cape Chikyu approach showed buildings in three spot checks. Review continuous playback, especially on steep ground. Measure the 35 m clearance heuristic and record when DEM samples are missing.
3. [ ] Tune the scenic tour. The new route follows the developed waterfront via Tsukiji, then city streets and the Cape Chikyu approach. Tune the opening pan toward Tsukiji and keep buildings in view through turns.
4. [ ] Tune the rail tour and camera motion. Start with a low, near-level cab view on a verified surface segment. Handle tunnels and bridges separately. Compare horizontal, vertical and turn rates with Dorayaki before setting limits.
5. [ ] Verify the library roof against the PLATEAU mesh and plan the City Hall jump to it. Review both endpoints and the arc under the z22 display cap.
6. [ ] Assess the six non-planar LOD2 buildings in the Sapporo sample. The fixed two-tile D archive passed byte checks and rendered in MapLibre. Review rejected faces before choosing LOD1 fallback or a triangulation policy. Confirm the dataset terms before sharing the archive.
7. [ ] Reconcile docs and measurements as each scene is verified.
8. [ ] Review all three scenes together and capture screenshots for review.

**Stage 2 of 8.** The first route and framing pass for stage 3 is in place. The bounded conversion for stage 6 ran independently. The continuous terrain check and the six rejected Sapporo buildings are open.

## Pages review

- [x] Check the landmark route in playback and load the railway and City Hall scenes.
- [x] Keep the two-tile Sapporo sample as a local review page.
- [ ] Review the Pages update in a PR to main. The checks for clearance, cab height and the library roof remain follow-up work.

## Later

- [ ] Review the software bill of materials and the unpublished LinkedIn draft.
- [ ] Enable GitHub integration **Pull requests: write** after the owner changes access.
