import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "build_paper", Path(__file__).resolve().parents[1] / "scripts" / "build_paper.py")
bp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bp)


def test_part_files_in_order_and_local_copy_replaces_original(tmp_path):
    for name in ["02_part_b.md", "00_cover.md", "00_cover.local.md", "01_part_a.md", "notes.md"]:
        (tmp_path / name).write_text(name, encoding="utf-8")
    assert [p.name for p in bp.part_files(tmp_path)] == ["00_cover.local.md", "01_part_a.md", "02_part_b.md"]


def test_part_files_without_local_copy(tmp_path):
    (tmp_path / "00_cover.md").write_text("x", encoding="utf-8")
    assert [p.name for p in bp.part_files(tmp_path)] == ["00_cover.md"]


def test_assemble_strips_comments_and_rebases_figures(tmp_path):
    src = tmp_path / "docs" / "final_paper"
    src.mkdir(parents=True)
    (src / "00_cover.md").write_text("<!-- note -->\n**Cover**\n", encoding="utf-8")
    (src / "01_part_a.md").write_text("# Part A\n\n![Fig. 1.](../../reports/figures/a.png){width=50%}\n",
                                      encoding="utf-8")
    out_dir = tmp_path / "reports"
    text = bp.assemble(src, out_dir)
    assert "note" not in text
    assert text.startswith("**Cover**")
    assert "](figures/a.png){width=50%}" in text


def test_word_count_skips_comments_tables_and_images():
    text = "<!-- a b c -->\nOne two, three.\n\n| x | y |\n|---|---|\n\n![Fig. 1. long caption](f.png)\n4.7 % longer\n"
    assert bp.word_count(text) == 5
