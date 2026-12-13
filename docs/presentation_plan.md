# CSE 491 final presentation plan

Target length: 11:30 (allowed 10-12 minutes), then questions. Each member presents at least one part. Slide
content and speaker notes for each part come from prompt P14-H in `docs/gorev_sirasi_ve_promptlar.md`.

Rules:
- Show only results that exist in `reports/`. Until they exist, the slide says **TBD**, and we do not quote numbers
  from memory.
- Every figure on a slide names its file, so it can be regenerated.

## Flow

| # | Part | Time | Presenter | What is shown |
|---|---|---|---|---|
| 1 | Problem and motivation | 1:00 | Özkan Damdelen | A field team must reach B without being seen. Why the fastest route is not enough. |
| 2 | Scope and approach | 1:00 | Özkan Damdelen | Change after meeting 4: synthetic scenes with known ground truth and real-data scenes, one scene format (`docs/scene_format.md`). |
| 3 | Data and real-data scenes | 1:30 | Feyiz Ali Bozkurt | Phase 0 in one slide (five datasets, three regions, common 30 m grid). Antalya scene in two variants, DEM only and DEM + buildings; observers placed to watch the task routes (Task 11b), 20 tasks. Figures: `reports/figures/quicklook_antalya_periurban.png`, `reports/figures/real_scene_antalya.png`. |
| 4 | Synthetic scenes | 1:00 | Muhammed İkbal Ceyhan | Terrain types, buildings and vehicles, seeds, 5/10/30 m, observers at least 1000 m apart, optional tower observers. Figure: `reports/figures/synthetic/synthetic_hills_s0.png`. |
| 5 | Visibility | 1:30 | Furkan Şenol | Line of sight on the surface, observer range, field of view, day/night. Ray-traced ground truth: terrain mesh with every building as an exact prism, Embree. Figures: `reports/figures/los_antalya.png` and the visible area in `reports/figures/demo_unseen_synthetic.png`. |
| 6 | Routing | 1:00 | Muhammed İkbal Ceyhan | A* with slope and visibility cost. Fastest route (`w_vis = 0`) vs unseen route. |
| 7 | Demo | 1:30 | Özkan Damdelen | See "Demo" below. |
| 8 | First experiment | 1:30 | Furkan Şenol | 600 routes, two building settings. H5 and H4 tables (report section 8.5-8.6); see "Numbers to quote" below. |
| 9 | Observer removal, limitations and Senior Design II | 1:30 | Feyiz Ali Bozkurt | Extra feature in 20 s: observer removal (advisor's suggestion), figure `reports/figures/demo_observer_removal.png` (T3: removing G2 lowers the visible share from 4.3 % to 1.5 % for a 0.5 % longer route). Data and grid limitations (no ground truth for real scenes, 30 m overstates visibility, vehicle mode not used yet). Plan: NAMOA*, NSGA-II, connectivity cost, Turkish justification with a verifier, map interface. |
|   | **Total** | **11:30** | | |

Time per member: Özkan 3:30, Feyiz 3:00, İkbal 2:00, Furkan 3:00. (08.12.2026: the demo went from 2:00 to 1:30 and part 9 from 1:00 to 1:30, to fit the observer removal feature without changing the total.)

## Demo (part 7)

- **Run:** `scripts/demo_unseen_route.py` on synthetic hills scenes (seeds 0-4, 10 m, 2 % buildings, 4 observers;
  the figure shows the task chosen by the rule in the README) and on the Antalya DEM + buildings scene, pedestrian
  tasks only. It takes about 35 s on one desktop.
- **Show:** one figure per scene with terrain, buildings, observers and their visible area, the fastest route and
  the unseen route (`reports/figures/demo_unseen_<scene>.png`). Then the table from `reports/checks/demo_unseen.csv`:
  length, length increase, visible fraction, run time.
- **Say:** the same code runs on both scenes (RQ3). In Antalya the observers were placed to watch the routes, so
  the high visibility of the fastest route there is partly a choice of scenario.
- **Live or recorded:** run live only if it finishes in under 30 seconds on the presentation laptop. Otherwise show
  the saved figures. Either way, keep the PNGs ready as a fallback.
- **If time allows:** the GitHub Actions page with green tests.

## Numbers to quote

From `reports/checks/demo_unseen.csv` and `reports/checks/exp_visibility_summary.csv` (run of 08.12.2026, PR #37).
Rerun the scripts and update this list if the CSVs change.

| Claim | Value | Source |
|---|---|---|
| Demo, synthetic (hills s2, T8) | fastest 60.1 % visible; unseen 10.6 %, +4.2 % length | `demo_unseen.csv` |
| Demo, Antalya (T6) | fastest 60.3 % visible; unseen 0 %, +31.9 % length | `demo_unseen.csv` |
| Antalya run time | visibility 0.30 s, routes 0.12 s and 0.23 s | `demo_unseen.csv` |
| H5, 2 % buildings, 5 m | visible share median 20.4 % -> 1.5 %, length +4.7 %, 49 of 50 tasks, p = 3.6e-15 | summary CSV |
| H5, 10 % buildings, 5 m | median 1.3 % -> 0 %, 36 of 50 tasks lower, 14 equal | summary CSV |
| H4, MAE vs ground truth, 5 / 10 / 30 m | 1.41 / 2.59 / 7.07 pp (2 %), 0.45 / 1.12 / 5.04 pp (10 %) | summary CSV, `h4gt_*` |
| H4, Spearman vs ground truth, 5 -> 30 m | 0.97 -> 0.84 (2 %), 0.88 -> 0.61 (10 %) | summary CSV, `h4gt_*` |
| Experiment size and run time | 600 routes, none skipped, 333 s with Embree | README, Experiments |

## Before the presentation

- [ ] Dry run with a timer; cut any part that runs over its time.
- [ ] Every number on the slides checked against `reports/checks/`.
- [ ] Demo run on the presentation laptop from a clean clone.
- [ ] Each presenter prepares answers to likely questions on their part (P14-H).
