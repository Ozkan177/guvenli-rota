import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "build_report", Path(__file__).resolve().parents[1] / "scripts" / "build_report.py")
br = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(br)


def test_section_files_sorted_by_number_and_ignore_others(tmp_path):
    for name in ["08_experiments.md", "05_1_scene.md", "05_0_arch.md", "12_refs.md", "notes.md", "05_10_x.md"]:
        (tmp_path / name).write_text("x", encoding="utf-8")
    assert [p.name for p in br.section_files(tmp_path)] == [
        "05_0_arch.md", "05_1_scene.md", "05_10_x.md", "08_experiments.md", "12_refs.md"]


def test_strip_comments_removes_multiline_comments():
    text = "a\n\n<!-- source:\nreports/x.csv -->\n\nb <!-- n --> c\n"
    assert br.strip_comments(text) == "a\n\nb  c\n"


def test_normalise_headings_section_and_subsection_levels():
    assert br.normalise_headings("## 6. Data\n### 6.1 Sets\n#### Detail") == "# 6. Data\n## 6.1 Sets\n### Detail"
    assert br.normalise_headings("## 5.1 Scene\n### Layout") == "## 5.1 Scene\n### Layout"
    assert br.normalise_headings("# 8. Results\n## 8.1 M") == "# 8. Results\n## 8.1 M"


def test_normalise_headings_leaves_code_blocks_and_unnumbered_files():
    text = "## 6. Data\n```\n# not a heading\n```\n### 6.1 Sets"
    assert br.normalise_headings(text) == "# 6. Data\n```\n# not a heading\n```\n## 6.1 Sets"
    assert br.normalise_headings("## Notes\n### More") == "## Notes\n### More"


def test_rebase_links_points_figures_at_the_same_file(tmp_path):
    src = tmp_path / "docs" / "final_report"
    out = tmp_path / "reports"
    text = "![fig](../../reports/figures/a.png) [web](https://x.org) [s](#sec)"
    assert br.rebase_links(text, src, out) == "![fig](figures/a.png) [web](https://x.org) [s](#sec)"


def test_find_tbd_lists_open_lines():
    assert br.find_tbd("done\nwhy: **TBD** (Furkan)\nok") == [(2, "why: **TBD** (Furkan)")]


def test_missing_sections(tmp_path):
    for name in ["01_a.md", "05_0_b.md", "05_2_c.md", "07_1_d.md"]:
        (tmp_path / name).write_text("x", encoding="utf-8")
    files = br.section_files(tmp_path)
    assert br.missing_sections(files, expected=("1", "3", "5.0", "5.1", "5.2", "7")) == ["3", "5.1"]


def test_to_docx_looks_for_figures_next_to_the_markdown(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(br.shutil, "which", lambda name: "pandoc")
    monkeypatch.setattr(br.subprocess, "run", lambda cmd, check: calls.append(cmd))
    md = tmp_path / "out" / "report.md"
    assert br.to_docx(md, md.with_suffix(".docx"))
    cmd = calls[0]
    assert cmd[cmd.index("--resource-path") + 1] == str(md.parent.resolve())


def test_to_docx_without_pandoc(monkeypatch, tmp_path):
    monkeypatch.setattr(br.shutil, "which", lambda name: None)
    assert br.to_docx(tmp_path / "r.md", tmp_path / "r.docx") is False


def test_assemble_real_sections_in_order():
    text = br.assemble()
    assert "<!--" not in text
    positions = [text.index(f"\n# {n}. ") for n in (1, 2, 5, 8, 12)]
    assert positions == sorted(positions)
