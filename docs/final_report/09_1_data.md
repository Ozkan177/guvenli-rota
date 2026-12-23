# 9. Discussion and limitations

## 9.1 Data

<!-- Owner of this part: Feyiz Ali Bozkurt (section 9 is shared with Furkan Şenol, who writes the visibility model
part). Sources: reports/veri_fizibilite_raporu.md (sections 4, 6 and 7), reports/checks/grid.csv, needs.csv,
ookla.csv, opencellid.csv, real_scene_antalya.csv, real_scene_antalya_scene.csv, CLAUDE.md (meeting 4 notes).
Checked on 08.12.2026. -->

**Real-data visibility cannot be validated with open data.** For the synthetic scenes we know the geometry and
can compare the planner with a ray-traced ground truth (section 8). For Antalya we cannot. The open data do not
say where walls, trees, fences or parked vehicles are, or how tall most buildings are, so we have no reference to
measure the real-scene visibility against. The Antalya results show that the same code runs on real data. They
do not show how accurate its visibility is there.
<!-- CLAUDE.md meeting 4 notes (11.11.2026) -->

**The DEM is a surface model.** Copernicus GLO-30 contains roof and tree tops. In flat Konya the mean slope of
built-up cells (1.03°) is 2.7 times that of cropland (0.38°), and this difference comes from buildings, not from
the ground. The slope cost of the router is therefore too high inside towns. For visibility, the 30 m DSM smooths
individual buildings away: in Antalya our ground estimate lowers building cells by only 0.78 m on average. In
`antalya_dem` trees and buildings are partly in the surface, but only as a blur. In `antalya_dem_buildings`
buildings are added back as prisms, but trees are still part of the DEM, and the ground next to buildings still
carries some roof height.
<!-- reports/checks/grid.csv (konya_plain slope_mean_built 1.03, slope_mean_crop 0.38);
reports/checks/real_scene_antalya_scene.csv (ground_lowering_mean_m 0.78) -->

**Building heights are mostly assumed.** 98.36% of the Antalya buildings have neither a `height` nor a
`building:levels` tag in OSM and get a default height of 6 m. Tall apartment blocks are therefore much too low in
`antalya_dem_buildings`, which makes the scene look more open than it is. Small buildings and buildings missing
from OSM are a second error: a footprint smaller than a 30 m cell that does not cover a cell centre disappears
from the grid (section 5.1).
<!-- reports/checks/real_scene_antalya.csv -->

**Connectivity data is too sparse for rural areas.** The connectivity cost was dropped from this semester's scope,
but the Phase 0 findings still limit what can be done in Senior Design II. Ookla covers 67.0% of the Antalya
region but only 7.5% of Konya and 1.0% of Saklıkent in 2026 Q3. A missing tile means that nobody ran a test
there, not that there is no coverage, and with open data we cannot separate these two cases. OpenCelliD has no
cells at all in the two rural regions, and every position in Antalya is an estimate. The planned connectivity
cost would therefore be "unknown" in most rural cells.
<!-- reports/checks/ookla.csv (area_pct_latest); reports/checks/opencellid.csv -->

**Vehicle mode and night are assumptions, not data.** OSM road classes separate the vehicle and the pedestrian
network, but the road surface is tagged on only 0.8-16.4% of the ways in our regions, and `tracktype` almost
never. Whether a track can be driven by any car therefore has to come from user settings. For night there is no
lighting data: the OSM `lit` tag is on at most 1.6% of the ways. In our scenes night only shortens the observers'
range (300 m instead of 1500 m for people on the ground), which is a modelling choice and not a measurement.
<!-- reports/checks/needs.csv (osm_surface_tag_pct, osm_tracktype_tag_pct, osm_lit_tag_pct);
src/guvenli_rota/scene/synthetic.py (make_observers range_night_m); scripts/build_real_scene.py (OBSERVERS) -->

**Other limitations.** WorldCover is from 2021, and at 30 m narrow roads and streams disappear. The Copernicus
copy on AWS is the 2021 release. The three test regions are provisional and were not agreed with the supervisor.
Only Antalya has been converted into a real-data scene so far; Saklıkent and Konya are on the common grid but
have no observers or tasks yet. The three Antalya observers were placed by a stated rule to watch the fastest
routes of the five hand-picked tasks (T1-T5, section 6.4); the other 15 tasks come from a seeded generator. All 20
tasks share this one observer setting, so the Antalya demo shows one chosen setting, not a sample of settings.
<!-- reports/veri_fizibilite_raporu.md section 6; CLAUDE.md test regions;
reports/checks/real_scene_antalya_tasks.csv (source column) -->
