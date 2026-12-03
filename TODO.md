# MuroranTiles — Active work

Updated: 2026-12-04

## Completed

- Set the product display cap to z22. Building data still ends at z16; z16 is reused above that.
- Reduced the map panel from 470 px to 330 px CSS width. Its measured outer width is 356 px, down from 496 px (28%). The three tour buttons fit in one row.
- The attribution starts collapsed on a fresh page load.
- Changed the product page, map controls and README to short English.
- The Path toggle shows the estimated 3D camera-eye trace recorded during playback.
- Replaced the back and forward buttons with one draggable range slider. It scrubs the landmark, railway and City Hall scenes and resumes playback from the chosen position.
- Playback speed changes take effect during playback.
- Shortened the live tile readout to `z15 / 114 tiles / 2.18 MiB / 0.250 s`.
- Added a terrain-clearance check during playback. If the DEM reports less than 35 m clearance, the camera pitch moves closer to top-down. When terrain is missing, the fallback pitch is 22 degrees.
- Replaced Three.js `getPointAt()` route sampling with a fixed arc-length sample table. This avoids the observed invalid point in the route animation.
- Browser check: the route line is visible, playback advances, the UI stays compact, attribution is collapsed, and no new console error appeared in the short playback check.

## Ordered plan

1. [x] Set display maxzoom to z22 and keep data maxzoom at z16. Shrink the panel, collapse attribution, use simple English, and keep only the air trace.
2. [ ] Review scenic clearance and framing. The steelworks, Mount Sokuryo foothill and Cape Chikyu approach showed buildings in three spot checks. Review continuous playback, especially on steep ground. Measure the 35 m clearance heuristic and record when DEM samples are missing.
3. [ ] Tune the Muroran scenic tour. Follow the developed waterfront via Tsukiji, then city streets and the Cape Chikyu approach. Keep buildings in view through turns. The Sapporo Odori route is a separate checked first pass in E027.
4. [ ] Review the low rail view on surface, tunnel and bridge segments. Check terrain clearance and compare horizontal, vertical and turn rates with Dorayaki before setting limits.
5. [ ] Verify the library roof against the PLATEAU mesh and plan the City Hall jump to it. Review both endpoints and the arc under the z22 display cap.
6. [x] Extend Sapporo to nine meshes with whole-building LOD1 fallback. Verify the archive and compare to minimal MVT extrusion for the same building IDs. See E023.
7. [x] Reconcile the Sapporo size comparison, cinematic route, homepage and architecture notes. See E026–E028.
8. [x] Review this Sapporo work, record the xing 3D Tiles sample, and update PR #3. Continue the controlled xing comparison as follow-up.

**Stage 8 of 8.** Sapporo expansion, matched MVT controls, recovered LOD2 geometry, cinematic Odori route, coastal palette and experiment notes are in PR #3. The first xing sample is measured in E028; its source-version mismatch keeps the broader comparison open. Muroran's continuous route-clearance audit also remains open.

## Pages review

- [x] Check the landmark route in playback and load the railway and City Hall scenes.
- [x] Add a downtown Sapporo entry to the landing page.
- [x] Open [PR #3](https://github.com/hfu/murorantiles/pull/3) for the previous Pages update.
- [x] Compare the central-to-south Sapporo sample with matched IDs and data zoom. See E026.
- [x] Test a low, cinematic Odori Park route in the shared Sapporo viewer. See E027.
- [ ] Complete the controlled Murorantiles vs xing comparison. Reconcile PLATEAU source version, LOD, building population, spatial coverage, and cold-view request bytes. The first Odori B3DM sample is in E028 but is not conclusive.
- [x] Review the wider Sapporo addition and linked route.
- [ ] Review Muroran tour terrain clearance through continuous playback. Exact City Hall roof contact still needs data above z22.

## Later

- [ ] Budget texture transfer and browser decode after settling wider Sapporo coverage.
- [x] Diagnose the 432 downtown Sapporo LOD2 fallbacks and retry with a stable plane. See E025.
- [ ] Test viewport-based tile delivery before a full-city build.
- [ ] Consider publishing the LinkedIn draft after review.
- [ ] Enable GitHub integration **Pull requests: write** after the owner changes access.
- [x] Inspect the xing Chuo LOD1 manifest and three Odori-intersecting B3DM payloads. Keep this preliminary result separate from the A/MVT comparison. See E028.
