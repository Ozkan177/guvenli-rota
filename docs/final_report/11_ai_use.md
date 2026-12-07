# 11. AI use statement

<!-- Owner: Özkan Damdelen. Sources: README "AI use" section, AI statement in reports/veri_fizibilite_raporu.md,
docs/gorev_sirasi_ve_promptlar.md and docs/proje_durumu.md section 7 (the prompts), .claude/settings.json,
PR #26 description. Member paragraphs in 11.3 are filled in from each member's note (prompt P12-H). -->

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
- **Review.** Members' pull requests were reviewed before the team lead merged them. The lead's own pull
  requests (mostly documents, the demo and the experiment) were merged without a second reviewer; their
  results are checked by the members whose modules they use (for example, Furkan Şenol's review comment on
  PR #26).
- **Tests.** The test suite ran on every pull request (GitHub Actions).
- **Numbers.** Every number in this report was taken from a script output under `reports/`, and the source
  file is noted next to it. The prompts told the tool not to write a number it could not trace to a file and
  to report weak results as weak.
- **Commits.** AI attribution lines are switched off in commit messages and pull requests
  (`.claude/settings.json`). This section and the README's "AI use" section are where AI use is declared.

## 11.3 Where the tool was wrong

AI output was treated as a draft that can be wrong. One example from this semester:

- **Run-time estimate.** Before the ray-traced reference was added to the experiment, the tool estimated that
  a full run would take about half an hour. Measured on one seed, it did not finish in an hour. We switched to
  the Embree ray tracer and compared it with trimesh's own ray tracer on 20 routes before using any result. The
  two gave identical values (PR #26).

<!-- TBD: one or two more examples from the member notes, if any -->

## 11.4 Member statements

<!-- Each member: one or two sentences on what they used the tool for and what they checked themselves.
Collected with prompt P12-H; paste here unchanged. -->

- **Özkan Damdelen:** Used Claude Code to write and test:
  - the Phase 0 data scripts, the scene format and the evaluation metrics;
  - the demo and the Task 8 experiment;
  - the README, the status notes and my report sections.

  I wrote the prompts, decided the scope and the experiment settings, read every diff before committing, and
  checked the reported numbers against the CSV files.
- **Muhammed İkbal Ceyhan:** **TBD**
- **Feyiz Ali Bozkurt:** **TBD**
- **Furkan Şenol:** **TBD**
