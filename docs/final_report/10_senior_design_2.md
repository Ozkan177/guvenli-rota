# 10. Plan for Senior Design II

<!-- Owner: all members, merged by Özkan Damdelen. Sources: CSE 491 proposal (local docx, sections 1, 5, 6, 7, 8:
objectives O1-O5, NFR-2, technology table, work packages WP1-WP6, risks); section 4 of this report (FR/NFR
status); CLAUDE.md (meeting 4 and 5 notes, open questions); docs/final_report_outline.md section 10.
Muhammed İkbal Ceyhan's notes (16.12.2026) are in WP A, WP D and 10.2; Furkan Şenol's (18.12.2026) in WP B,
D and E. Ookla coverage from reports/veri_fizibilite_raporu.md; layer timings from section 5.2 and
reports/checks/exp_visibility.csv (visibility_s, median 1.1 s at 10 m and 7.6 s at 5 m with 4 observers).
Feyiz Ali Bozkurt's notes (23.12.2026) are in WP B, WP C and 10.2; Ookla tile count and the Phase 0 ρ from
reports/veri_fizibilite_raporu.md (sections 4 and 7); OBSERVERS and TASKS in scripts/build_real_scene.py. -->

Senior Design I built the base: a scene format, a visibility model, weighted A* with a visibility cost, and an
experiment that checks the planner against ray-traced ground truth. Each item below builds on that code. The
proposal's goals that moved to Senior Design II are listed in section 4: the Pareto set (FR-2), the evidence
record (FR-3), the verified Turkish justification (FR-4), "why not" questions (FR-5), the map interface (FR-1)
and the local language model (NFR-2). The plan below is a draft. It will be agreed with the supervisor at the
first meeting of CSE 492.

## 10.1 Work packages

| WP | Work and output | Builds on | Members |
|---|---|---|---|
| A | **Multi-objective search.** NAMOA* for the exact Pareto set and NSGA-II (pymoo) for an approximate set, on travel cost, visibility and connectivity. The baseline is weighted A* run over a sweep of `w_vis` values (for example 0, 0.5, 1, 2, 5, 10), which gives the convex points of the Pareto front cheaply. All three are compared on the same tasks: run time, memory and hypervolume, with the criteria normalised and one fixed reference point. NAMOA* needs a lower bound per criterion: today's heuristic for travel cost, and 0 for visibility and connectivity. | `routing/astar.py`, the experiment script and its paired tests | Özkan Damdelen, Muhammed İkbal Ceyhan |
| B | **Connectivity cost.** A link-quality layer from line of sight to the cell sites, checked against Ookla tiles where they exist (H1 at tile level). This is the third cost next to travel and visibility. Line of sight is geometric today, with no diffraction or Fresnel zone; Earth curvature (k = 4/3, already an option) is switched on for long links. OpenCelliD positions with `changeable = 1` are estimates, and a missing Ookla tile (only 7.5 % of the Konya plain and 1.0 % of Saklıkent are covered) means "no data", not "no coverage": nobody ran a test there. The two are kept apart. Validation is realistic only in Antalya (303 tiles in 2026 Q3), with the Phase 0 result (ρ = +0.175) as the baseline to beat. | `connectivity/line_of_sight.py`, Phase 0 data and H1 pre-test (section 8.2) | Feyiz Ali Bozkurt, Furkan Şenol |
| C | **Evidence record and "why not" questions.** A JSON record with the costs of the chosen route and at least two alternatives, the most visible and weakest-signal segments, and the weights. "Why not through X?" is answered by forcing the route through X and solving again. The weakest-signal segments depend on WP B, which ends in week 6 while WP C starts in week 5, so the connectivity field is optional at first. Every number is stored with its unit and rounding, so the WP D verifier can compare it exactly. | A* results (`AStarResult`), route metrics (`evaluation/metrics.py`) | Özkan Damdelen, Feyiz Ali Bozkurt |
| D | **Turkish justification with a verifier.** A 4-bit open-weight model, run locally on an 8 GB GPU, writes the justification from the evidence record. A rule-based verifier checks every number and comparison. After three failed tries, a template text is shown. Three conditions are compared: template only, model with the evidence record, and model without it. The verifier takes its numbers from the same source as the evidence record, and the record states which visibility measure it holds: the router's own grid (`AStarResult`) or the 1 m resampled share of section 8.1. The verifier reads Turkish number formats ("4,2", "%10,6"), with a rounding tolerance for each kind of number, and the model may not state a connectivity value where there is no data. The share of answers that fall back to the template text is reported as a metric. | WP C | Muhammed İkbal Ceyhan, Furkan Şenol |
| E | **Map interface.** A web map (Leaflet with a Python backend). The user picks start and goal, places observers, sets the weights, and sees the Pareto routes with their justification. The visibility layer is the slowest step (about 1 s at 10 m and 8 s at 5 m with four observers), so it is cached and computed again only when the observers change, not when only the weights do (NFR-1). | Scene format, `scene_route.plan_route` | Furkan Şenol, Özkan Damdelen |
| F | **Integration, experiments and report.** End-to-end runs on synthetic and real scenes, timing against NFR-1, final report and demo. | All | All members |

## 10.2 Improvements to the model

These come from the limitations in sections 8 and 9 and from meetings 4 and 5:

- **Vehicle mode in the planner.** The Antalya scene already has vehicle tasks on roads a car can use, but the
  planner routes them like pedestrians. Vehicles get a lower slope limit and a road preference.
- **Trees that block the view**, taken from the WorldCover tree class on real scenes and added as obstacles to
  synthetic scenes.
- **A more realistic observer.** The chance of being seen falls with distance, time spent in view is measured in
  seconds, and there are more observer types (tower, patrol, drone). Night and thermal vision are also covered.
  The scope stays visibility and route planning.
- **A justified `w_vis`.** The unseen route uses `w_vis = 5`, chosen by hand (section 5.3). The `w_vis` sweep
  of WP A shows how length and visibility change with the weight.
- **More real-data regions.** Scenes for the mountain (Saklıkent) and plain (Çumra) regions, which already have
  data on the common grid. The Antalya observers and the five hand-picked tasks are written in
  `scripts/build_real_scene.py`; they move to a configuration file before the other scenes are built.
- **Observer removal (extra feature, section 5.4)** stays optional and outside the main pipeline. Whether it
  moves into the multi-objective search will be decided with the supervisor.

Two questions from meeting 5 are still open for the supervisor. The first is which scenario is more realistic:
sparse buildings or observers on towers. The second is whether the ground truth should come from our own ray
tracing or from a ready-made 3D game map.

## 10.3 Schedule (draft)

| Weeks | Work |
|---|---|
| 1-2 | Agree scope and open questions with the supervisor; extend the scene format if needed (vehicle mode, trees) |
| 2-6 | WP A (multi-objective search) and WP B (connectivity cost) in parallel |
| 5-9 | WP C (evidence record, forced re-solve) |
| 8-12 | WP D (justification and verifier) |
| 9-13 | WP E (map interface) |
| 13-15 | WP F (integration, experiments, report, demo) |

## 10.4 Risks

| Risk | Plan |
|---|---|
| NAMOA* runs out of memory or time on large areas | Run it on small and medium areas or a coarser grid as the reference; use NSGA-II and weighted A* elsewhere. |
| The language model often fails the verifier | Show the template text after three failures and report how often that happens; try a larger model if needed. |
| Ookla data is too sparse to validate connectivity outside the city | Use Ookla only where tiles exist, mainly in the peri-urban region, and report the coverage. |
| Real scenes still cannot be checked for visibility | Keep synthetic scenes with known ground truth as the main test bed, and use real scenes to show the planner runs on real data. |
