# 2. Introduction and problem

<!-- Owner: Özkan Damdelen. Sources: CSE 491 proposal (docs/CSE491_Proposal_P46_Safe_Route_Planning.docx,
local copy, not in git), CLAUDE.md (project summary, meeting 3-5 notes), reports/veri_fizibilite_raporu.md. -->

## 2.1 Motivation

A field team or a vehicle that has to reach a target needs a route that is short, safe and, ideally, keeps
its communication link alive. These goals pull in different directions. The quickest route may cross open
ground in full view; the safest one may be long and go through valleys where the mobile signal drops. With
several costs there is usually no single best route, only a set of routes where none is better than another
on every cost (a Pareto set).

Our CSE 491 proposal planned a system with three cost layers (travel time, risk and connectivity) built from
open data for three regions in Turkey. Routes were to come from weighted A*, NAMOA* and NSGA-II, and a
language model was to explain in Turkish why one route was chosen over the others, with every number in the
explanation checked against the planner's own computation.

## 2.2 What changed during the semester

Phase 0 checked whether the open data could support this plan. The data was downloaded for three test regions
(peri-urban Antalya, the Saklıkent mountains and the Konya plain) and aligned on a common 30 m grid. The
feasibility report (`reports/veri_fizibilite_raporu.md`) found the data usable for slope, land cover and roads.
It also found two problems:

- **Detail.** The 30 m elevation model is a surface model, so it already contains building and tree tops.
  Land cover does not tell a field from a building or a tree at the scale that matters for line of sight.
- **No way to check.** Nothing in the open data says what an observer at a given point can actually see.
  Visibility estimated from real data could be computed, but its error could not be measured.

At the fourth meeting with our advisor (11.11.2026) the project was refocused on one question: how can a team
get from A to B without being seen by observers? It now runs in two environments:

1. **Synthetic 3D scenes.** We generate the terrain, buildings, vehicles and observers ourselves, so the true
   answer (ground truth) is known and the planner's visibility estimate can be checked against it.
2. **Real-data scenes.** A converter writes the same scene format from the Copernicus elevation model,
   OpenStreetMap buildings and ESA WorldCover (a digital-twin approach), so the same planner runs on a real
   place.

Both environments share one scene format (section 5.1), and the planner, the visibility module and the
evaluation scripts do not need to know where a scene came from. The scope is limited to visibility and route
planning; targeting and fire calculations are not part of this project.

At the fifth meeting (24.11.2026) the advisor suggested an optional planning mode in which an observer on the
route can be removed once the route reaches it, so that its view no longer counts for the rest of the route.
We added it as an extra feature that the main pipeline does not depend on (section 5.4).

The multi-objective search (NAMOA*, NSGA-II), the language-model justification and the map interface move to
Senior Design II (section 10).

## 2.3 Research questions and hypotheses

The work in this report answers three questions:

- **RQ1.** Does a route planned with a visibility cost stay out of sight more than the fastest route, and how
  much longer is it?
- **RQ2.** How much does the grid resolution change the planner's estimate of how visible a route is, compared
  with ray-traced ground truth?
- **RQ3.** Can one planner, without changes, run on both synthetic and real-data scenes?

Three hypotheses from the project plan are tested here:

- **H1** (Phase 0 pre-test): a connectivity estimate from cell tower positions is positively correlated with
  the mobile speed measured by Ookla.
- **H4**: the grid visibility cost is related to ground truth, and the error grows as the grid gets coarser.
- **H5**: a visibility-aware route reduces the share of the route spent in view compared with the fastest
  route.

The `w_vis = 0` route is called the fastest route throughout this report. It is the route with the least
slope-weighted cost, which is not always the one with the fewest metres.

## 2.4 Structure of the report

Section 3 reviews related work and section 4 the requirements. Section 5 describes the system: the scene
format, the visibility model, routing and the optional observer removal. Section 6 covers the data, section 7
the implementation and tests, and section 8 the experiments. Section 9 discusses the limitations, section 10
gives the plan for Senior Design II and section 11 states how AI tools were used.
