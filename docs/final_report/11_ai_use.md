# 11. AI use statement

<!-- Owner: Özkan Damdelen. Sources: README "AI use" section, AI statement in reports/veri_fizibilite_raporu.md,
docs/gorev_sirasi_ve_promptlar.md and docs/proje_durumu.md section 7 (the prompts), .claude/settings.json,
PR #26 description. Review counts from GitHub (gh pr list/view: reviews, mergedBy, comments), checked
08.12.2026 after PR #37. Member paragraphs in 11.3 are filled in from each member's note (prompt P12-H). -->

The course asks every group to state how AI tools were used. This section covers the whole repository and
this report.

## 11.1 Tools and what they were used for

We used Claude Code (Anthropic), an AI coding assistant that runs in the editor and the terminal. Every team
member used it in their own work. It was used for:

- **Code and tests.** Download, check and conversion scripts; the modules for scenes, visibility, routing and
  evaluation; the experiment and demo scripts; and their unit tests.
- **Running and checking.** Running the test suite, the demo and the experiment, and reading their output.
- **Documents.** Drafts of the feasibility report, the README, the project status notes and the sections of
  this report.
- **Reviews.** First reading of pull requests before a team member reviewed them.

The prompts we gave it are kept in the repository (`docs/gorev_sirasi_ve_promptlar.md` and section 7 of
`docs/proje_durumu.md`), so the instructions behind each task can be read.

## 11.2 What the team decided and checked

The AI tool did not decide what the project does. The team, with the advisor, decided:
- the research questions and hypotheses;
- the data sources and test regions;
- the change of focus after meeting 4 and the scope limits (no targeting or fire calculations);
- the scene format;
- which results go into the report.

Every change went through a team member before it reached `main`:

- **Ownership.** Each member worked on their own branch and committed under their own GitHub account. The commit
  history is the record of individual contributions.
- **Review.** The plan was that every pull request is reviewed by a second member and merged by the team
  lead. The GitHub record shows that this was only partly followed:
  - Of the 24 pull requests by members other than the lead (up to #52), 10 have a recorded approving review:
    seven by the lead (#2, #3, #23, #24, #35, #41, #42), two by Furkan Şenol (#46, #50) and one by Muhammed
    İkbal Ceyhan (#47).
  - Seven more were merged by another member without a recorded review (#9, #10, #11, #13, #16, #48, #49).
  - Seven were merged by their author without a recorded review (#12, #30-#34, #52).
  - Of the lead's own 28 pull requests (mostly documents, the demo and the experiment), only #51 has a recorded
    review, by Furkan Şenol. The results of the others were checked afterwards by the
    members whose modules they use; for example, Furkan Şenol's review comment on PR #26.
- **Tests.** The test suite ran on every pull request from PR #4 on (GitHub Actions, added 19.11.2026). After
  the unreviewed merges of #30-#34, the full suite was run again on `main` and the Antalya scenes were rebuilt
  from the merged code.
- **Numbers.** Every number in this report was taken from a script output under `reports/`, and the source
  file is noted next to it. The prompts told the tool not to write a number it could not trace to a file and
  to report weak results as weak.
- **Commits.** AI attribution lines are switched off in commit messages and pull requests
  (`.claude/settings.json`). This section and the README's "AI use" section are where AI use is declared.

## 11.3 Where the tool was wrong

AI output was treated as a draft that can be wrong. Three examples from this semester:

- **Run-time estimate.** Before the ray-traced reference was added to the experiment, the tool estimated that
  a full run would take about half an hour. Measured on one seed, it did not finish in an hour. We switched to
  the Embree ray tracer and compared it with trimesh's own ray tracer on 20 routes before using any result. The
  two gave identical values (PR #26).
- **A claim from stand-in libraries.** The tool first tested the synthetic scenes with simple stand-ins for
  rasterio and shapely, and from that run it claimed that the share of obstacle cells fell from 10 % at 5 m to
  8.5 % at 30 m. Run with the real libraries on a member's machine, the share was about 10 % at all three
  resolutions, and the claim was dropped before it reached the report.

- **Reference data and citations.** During the Antalya line-of-sight demo, entries from an OpenCelliD file
  other than the reference snapshot were written into `data/data_manifest.csv` as duplicates. The manifest was
  restored and the demo was run again on the reference file (commits 2147f98, 8cbab9a, 704e7b4). When section
  3.2 was drafted, two DOIs for classic viewshed papers taken from web summaries were wrong: one did not
  resolve and one pointed to an unrelated paper. Every citation in that section was then checked against the
  Crossref API.

<!-- Second example: Muhammed İkbal Ceyhan's note (16.12.2026). Checked with make_scene("hills", 0) at 5, 10
and 30 m: obstacle_mask().mean() = 9.98 %, 10.5 %, 10.09 %. The H4 effect in section 8.6 is about visibility,
not the obstacle share. Third example: Furkan Şenol's note (18.12.2026); the three commits exist on main
(07.11.2026 and 21.11.2026). -->

## 11.4 Member statements

<!-- Each member: one or two sentences on what they used the tool for and what they checked themselves.
Collected with prompt P12-H; paste here unchanged. -->

- **Özkan Damdelen:** Used Claude Code to write and test:
  - the Phase 0 data scripts, the scene format and the evaluation metrics;
  - the demo and the Task 8 experiment;
  - the README, the status notes and my report sections.

  I wrote the prompts, decided the scope and the experiment settings, read every diff before committing, and
  checked the reported numbers against the CSV files.
- **Muhammed İkbal Ceyhan:** Used Claude Code to write and test:
  - the A* planner with slope and visibility cost, and routing on scenes;
  - the synthetic scene generator with the observer settings, and the integration tests;
  - my report sections (3.1, 5.3, 7.1-7.2).

  I made every commit myself after running all tests and scripts on my own machine. Decisions that affect
  other members' code (the default distance between observers, which pull request the integration tests go
  into) were made together with the team lead.
  <!-- Translated from his Turkish note of 16.12.2026; confirmed by him on 23.12.2026. -->
- **Feyiz Ali Bozkurt:** Used Claude Code to write and test:
  - the OSM building layer and the real-data scene converter;
  - the two Antalya scenes with their observers, and the task generator;
  - the observer removal demo and my report sections (5.4, 6, 7.3 and the data part of 9).

  I read the changes before committing them and approved each push. The tests, the scene builds and the
  comparison of the report numbers with the CSV files were run with the tool on my own machine.
  <!-- From docs/presentation_feyiz.md on feature/presentation-feyiz (PR #52), 23.12.2026; unchanged. -->
- **Furkan Şenol:** Used Claude Code to draft and test:
  - the line-of-sight module and the Antalya line-of-sight demo;
  - the observer viewshed, the visibility cost layer and the ray-traced ground truth;
  - the optional observer removal router, the H4 understatement check and my report sections (3.2, 5.2, 8.6,
    9.2).

  I chose the visibility model parameters and the validation checks, reviewed every diff and test before
  committing, checked the reference OpenCelliD inputs and every DOI against Crossref, and checked the reported
  numbers against the CSV outputs.
  <!-- From his note of 18.12.2026, list order changed to match the other statements. -->
