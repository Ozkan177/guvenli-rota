## 7. Implementation: reproducibility

<!-- Owner of this part: Feyiz Ali Bozkurt (section 7 is shared with Muhammed İkbal Ceyhan, who writes the
package layout and testing parts). Sources: src/guvenli_rota/common.py (log_download), data/data_manifest.csv,
scripts/check_data_pixels.py, reports/checks/data_pixels.csv, src/guvenli_rota/scene/synthetic.py,
scripts/make_synthetic_scenes.py, scripts/build_real_scene.py, .gitignore, git log. Checked on 08.12.2026. -->

Every number in this report should be reproducible from the repository and the open data. Large files are not
committed (`data/` is ignored by git), so the repository records how the data was obtained and lets a second
machine check that it holds the same data.

**Download manifest.** Each download script calls `log_download` (`src/guvenli_rota/common.py`), which writes
one row per produced file to `data/data_manifest.csv`: dataset, version, source URL or path, file name, download
date, size in bytes and SHA256 checksum. The manifest is the only file under `data/` that is committed. It
currently has 22 rows: the DEM, WorldCover, Ookla, OpenCelliD and OSM files for the three regions, plus the
national OSM and OpenCelliD files they were clipped from. When a file is downloaded again, its row is replaced
rather than appended, so the manifest keeps one row per file.
<!-- data/data_manifest.csv (22 data rows on 08.12.2026); row replacement: common.log_download, git commits
a00e9b7 and b7c739e (duplicate rows from a second download on 06.11.2026 were removed) -->

Where possible we used versioned or dated sources rather than "latest" endpoints: the 2021 release of the
Copernicus DEM, WorldCover 2021 v200, the dated Geofabrik extract `turkey-261001.osm.pbf` for OpenStreetMap and
fixed Ookla quarters. OpenCelliD has no versioned release, so its file is recorded as a snapshot.

**Pixel-level check.** A file checksum is not enough to compare downloads across machines. The DEM and WorldCover
files are cut from cloud-optimised GeoTIFFs and written again on our side, and the file bytes change with the
compression settings and the GDAL version even when every pixel is the same. The manifest rows come from the
download of 28.10.2026. When one team member downloaded the DEM and WorldCover again on 06.11.2026, the SHA256
values of the new files no longer matched the manifest. `scripts/check_data_pixels.py` therefore hashes the
decoded pixel array of each raw raster instead of the file, together with its size, data type, CRS, nodata value
and transform, and writes the result to `reports/checks/data_pixels.csv`. The committed file was produced from
the 28.10.2026 download and is the reference. Running the script on the machine with the 06.11.2026 download
gave no `git diff` on that file, so the pixels of all six rasters (DEM and WorldCover for three regions) are
identical, and only the file encoding differs.
<!-- scripts/check_data_pixels.py docstring; reports/checks/data_pixels.csv (6 rows, commit eca37b1);
docs/proje_durumu.md section 6 (06.11.2026 download); the check was run on 23.11.2026 and again on 08.12.2026,
both times with an empty git diff -->

**Scenes from seeds.** Synthetic scenes are not committed. Each one is regenerated from its terrain type, seed,
resolution and density (section 6.3); every part of a scene draws from its own random generator seeded with the
scene seed, and no global random state is used. A test checks that the same seed gives the same scene and that
different seeds give different scenes. The real-data scenes are also not committed. `scripts/build_real_scene.py`
rebuilds them from the dated OSM extract and the common grid. The observer cells are fixed in the script, and
the report tables (`reports/checks/real_scene_antalya.csv`, `real_scene_antalya_scene.csv`) and the overview
figure are regenerated with the scenes. The task cells are read from a committed table
(`reports/checks/real_scene_antalya_tasks.csv`). The table was first written by the seeded task generator, but
the generator draws vehicle endpoints from the local road raster, and the road rasters on two of our machines
differed by 73 of about 46,600 car-road cells (built on different dates, probably with different library
versions). One changed candidate cell moves every later draw, so the two machines built the same pedestrian
tasks but different vehicle tasks. Reading the table makes every machine build the same `tasks.json`; a test
checks that the built scenes match it, and the generator only runs again when asked
(`--regenerate-tasks`).
<!-- src/guvenli_rota/scene/synthetic.py (module docstring, _rng); tests/test_synthetic.py;
scripts/build_real_scene.py (module docstring, load_tasks); tests/test_real_scene.py
(test_antalya_tasks_match_the_committed_table); road cell counts 46,688 and 46,615 from docs/proje_durumu.md
section 6 -->

**What is not fixed.** Two things can still differ between runs. First, the OpenCelliD and Ookla services may
change or remove data over time; Ookla removed some regions from its open data in April 2026 without saying
which. Second, the run times reported in section 8 depend on the machine, and the ray-traced ground truth needs
the optional Embree backend (`embreex`) to run in minutes instead of hours.
<!-- CLAUDE.md dataset notes (Ookla, April 2026); CLAUDE.md "Şu anki aşama" (Embree) -->
