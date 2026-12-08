# MuroranTiles — Active work

Updated: 2026-12-08

## Next review cycle

Each cycle should deliver a view to review, a measurement and a decision about the next change.

The Muroran build checks the official cache digest, creates a fresh run directory and checks the tile set before packaging. See E031. Sapporo's full-city archive and versioned tile index are published together at Source Cooperative.

- For future archive replacements, publish the verified archive and matching viewer index together. Verify a fresh range request and page load.
- Keep source hashes, a fixed camera view and the archive hash with each delivery measurement.
- Fix load failures and the map panel at narrow widths before simplifying the tour UI. Keep the railway route as a fixed line if it returns to active development.

- [x] Build the full FY2020 Sapporo shape archive at z16 and check downtown, suburbs and the city edge with viewport loading. See E038 and E040.
- [x] Compare full-city D with matched minimal MVT. See E040.
- [ ] Choose the lowest useful Sapporo display zoom. See the E040 view measurements.
- [x] Integrate the steel tower texture and its surrounding shape-only buildings in the full-city viewer. See E041.
- [x] Texture nine buildings in one downtown tile and compare separate images with an atlas. See E042.
- [x] Build a six-chapter Michiyuki tour for the full-city steel preview. Check sampled terrain and the flight path against the building mesh. See E043.
- [x] Check one downtown street connection at 12 m above terrain. Compare the road centerline with a straight line. See E044.
- [x] Join Odori, the Red Brick Office and Sapporo Station with a checked street route. Compare a slow corner with a stationary pan. See E045.
- [x] Use the slow rolling corner on the downtown Sapporo page. Tune and recheck the street flight. See E046.
- [x] Link the downtown street flight, the Clock Tower, the TV Tower and the Asahiyama panorama. Check each join and the continuous path. See E047.
- [x] Measure panorama frame time and resident building buffers on Apple M1. See E048.
- [ ] Check the full-city panorama on a lower-memory device.
- [ ] Check tighter texture packing and decoded image memory across adjacent textured tiles.

| Track | Next prototype | Review evidence |
| --- | --- | --- |
| Muroran | Review the corrected camera position on slopes. Refine the scenic run around buildings at the waterfront, station and hills. | Review the same landmarks and the full flight. Record where terrain or empty water dominates the frame. Compare turning and acceleration. |
| Sapporo | Check citywide archive loading and texture memory on a lower-memory device. | Record cold requests, transferred bytes, decode time, visible-building time and peak memory at the TV Tower, suburb and city edge. |
| Michiyuki | Pin v0.1.0 in the trial. Compile follow with unshifted DEM samples. Keep the eye scene available for review. | Record sampled terrain clearance and DEM gaps. Check the eye path against the PLATEAU mesh near the roof edge and plaza. Keep camera plans and camera checks separate from tile loading. |

## After the next review

1. Choose one scenic route from the browser review. Keep the viewer controls small. Prepare changes to the City Hall scene after the mesh check.
2. The Sapporo loader requests the viewport plus a one-tile margin. It keeps up to 2 MiB of offscreen geometry arrays or 16 tiles, whichever limit comes first. See E032–E034 and E040. Check frame time and total memory on a lower-memory device.
3. Extend E028 to delivered bytes and decode time at matched viewpoints, using fixed building IDs and source versions for D, minimal MVT and official PLATEAU 3D Tiles. Record geometry and attribute differences. Use the results to set the next area and the size of the texture trial.

## Sapporo detail

- [x] Inspect the official G-space V3 tower-area leaf and render one V4 CityGML LOD2 feature. See E029.
- [x] Rebuild the same nine downtown meshes with validated LOD2 solids and keep LOD1 elsewhere. Check the tower triangles in the downtown build. See E030.
- [ ] Check official sources for a TV Tower LOD3 solid. The V3 leaf examined in E029 contains LOD1 and LOD2 buildings.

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
   - [ ] Review tunnel portals and bridge approaches as distinct shots. The DEM describes the surface. It cannot place a camera in a tunnel or on a bridge deck.
   - [x] Check Higashi-Muroran streets at normal speed and add it to the product viewer. Keep the main line as the reference. See E037.
5. [ ] Verify the library roof against the PLATEAU mesh and plan the City Hall jump to it. Review both endpoints and the arc under the z22 display cap.
6. [x] Extend Sapporo to nine meshes with whole-building LOD1 fallback. Verify the archive and compare to minimal MVT extrusion for the same building IDs. See E023.
7. [x] Reconcile the Sapporo size comparison, cinematic route, homepage and architecture notes. See E026–E028.
8. [x] Review this Sapporo work, record the matched xing size comparison, and update PR #3.

**Stage 8 of 8.** Sapporo expansion, matched MVT controls, recovered LOD2 geometry, cinematic Odori route, coastal palette, and exact-ID V3 comparison are recorded in E025–E028 and PR #3. A cold-view request/decode comparison and Muroran's continuous route-clearance audit remain open.

## Pages review

- [x] Check the landmark route in playback and load the railway and City Hall scenes.
- [x] Add a downtown Sapporo entry to the landing page.
- [x] Open [PR #3](https://github.com/hfu/murorantiles/pull/3) for the previous Pages update.
- [x] Compare the central-to-south Sapporo sample with matched IDs and data zoom. See E026.
- [x] Test a low, cinematic Odori Park route in the shared Sapporo viewer. See E027.
- [x] Compare D and minimal MVT with xing for the same 1,056 V3 LOD1 buildings. See E028.
- [ ] Measure cold-view request bytes and decode time for a fixed camera in the xing and D hierarchies.
- [x] Review the wider Sapporo addition and linked route.
- [ ] Review Muroran tour terrain clearance through continuous playback. Exact City Hall roof contact still needs data above z22.

## Later

- [ ] Budget texture transfer and browser decode after settling wider Sapporo coverage.
- [x] Diagnose the 432 downtown Sapporo LOD2 fallbacks and retry with a stable plane. See E025.
- [x] Test viewport-based tile delivery for the full-city build. See E040 and the 2026-12-08 release record.
- [ ] Consider publishing the LinkedIn draft after review.
- [ ] Enable GitHub integration **Pull requests: write** after the owner changes access.
- [x] Inspect the xing Chuo LOD1 manifest and three Odori-intersecting B3DM payloads. Keep this comparison separate from the A/MVT result. See E028.
