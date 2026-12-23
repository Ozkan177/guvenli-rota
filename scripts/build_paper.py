"""Assemble the CSE 491 final report in the course template's structure (Part A paper skeleton, Part B progress).

The parts live in docs/final_paper/ as NN_name.md and are joined in file-name order. A file NN_name.local.md
next to NN_name.md replaces it: the cover with the student numbers is kept that way, because the repository is
public (*.local.md is ignored by git). HTML comments are source notes and are removed, and figure links are
rewritten for the output folder. With --docx the result is converted with pandoc, using the course template
(docs/CSE491_Final_Report_Template.docx, local copy) as the style reference when it is present.

At the end the script prints the word count of each part and every line that still says TBD, comments included.
The long version of the report, with all source notes, is built by scripts/build_report.py.

Usage:
    python scripts/build_paper.py            # writes reports/final_paper.md
    python scripts/build_paper.py --docx     # also reports/final_paper.docx via pandoc, if installed

Standard library only, so the test runs in CI.
"""
import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_report import find_tbd, rebase_links, strip_comments  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PARTS_DIR = ROOT / "docs" / "final_paper"
OUT_MD = ROOT / "reports" / "final_paper.md"
TEMPLATE = ROOT / "docs" / "CSE491_Final_Report_Template.docx"

PART_FILE = re.compile(r"^\d{2}_[^.]+\.md$")
WORD = re.compile(r"[A-Za-zÀ-ÿĞğİıŞşÇçÖöÜü0-9][\w'’.,%-]*")


def part_files(folder=PARTS_DIR):
    """NN_name.md files in name order, each replaced by NN_name.local.md when that file exists."""
    files = []
    for p in sorted(folder.glob("*.md")):
        if PART_FILE.match(p.name):
            local = p.with_name(p.stem + ".local.md")
            files.append(local if local.exists() else p)
    return files


def word_count(text):
    """Words outside comments, tables and image lines: a rough guide to the page limits."""
    lines = [line for line in strip_comments(text).split("\n")
             if not line.lstrip().startswith(("|", "!["))]
    return len(WORD.findall("\n".join(lines)))


def assemble(folder=PARTS_DIR, out_dir=OUT_MD.parent):
    parts = []
    for p in part_files(folder):
        parts.append(rebase_links(strip_comments(p.read_text(encoding="utf-8")), p.parent, out_dir).strip())
    return "\n\n".join(parts) + "\n"


def to_docx(md_path, docx_path, reference_doc=TEMPLATE):
    """Convert with pandoc; return False when pandoc is not installed."""
    pandoc = shutil.which("pandoc")
    if pandoc is None:
        return False
    cmd = [pandoc, str(md_path), "-o", str(docx_path), "--resource-path", str(Path(md_path).resolve().parent)]
    if reference_doc is not None and Path(reference_doc).exists():
        cmd += ["--reference-doc", str(reference_doc)]
    subprocess.run(cmd, check=True)
    return True


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=OUT_MD)
    parser.add_argument("--docx", action="store_true", help="also write a .docx next to --out (needs pandoc)")
    args = parser.parse_args(argv)

    files = part_files()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(assemble(out_dir=args.out.parent), encoding="utf-8")
    print(f"wrote {args.out} from {', '.join(p.name for p in files)}")

    for p in files:
        print(f"  {p.name}: {word_count(p.read_text(encoding='utf-8'))} words (without tables)")
    open_items = [(p.name, i, line) for p in files for i, line in find_tbd(p.read_text(encoding="utf-8"))]
    if open_items:
        print(f"\n{len(open_items)} line(s) still contain TBD (including source comments):")
        for name, i, line in open_items:
            print(f"  {name}:{i}: {line[:100]}")

    if args.docx:
        docx = args.out.with_suffix(".docx")
        if to_docx(args.out, docx):
            note = "" if TEMPLATE.exists() else " (course template not found, default styles)"
            print(f"wrote {docx}{note}")
        else:
            print("pandoc not found: install it (https://pandoc.org/installing.html) or open the .md in Word",
                  file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
