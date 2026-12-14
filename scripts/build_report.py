"""Assemble the final report sections into one Markdown file (and a .docx if pandoc is installed).

The sections live in docs/final_report/ as NN_name.md or NN_M_name.md and are joined in file-name order.
HTML comments (<!-- ... -->) hold source notes for the team and are removed. Headings are normalised so that
each top-level section (1, 2, ...) is '#' and each subsection (5.1, 8.2, ...) is '##'; deeper headings move
with them. At the end the script lists the planned sections that have no file yet and every line in the
section files (source comments included) that still says TBD, so the report is not handed in with gaps.

Usage:
    python scripts/build_report.py                  # writes reports/final_report.md
    python scripts/build_report.py --docx           # also reports/final_report.docx via pandoc, if installed

Standard library only, so the test runs in CI.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SECTIONS_DIR = ROOT / "docs" / "final_report"
OUT_MD = ROOT / "reports" / "final_report.md"
TITLE = ("Safe Route Planning for Mission-Critical Systems and Justification of Route Choice\n\n"
         "CSE 491 Senior Design Project I, Group 7: final report")

# Sections planned in docs/final_report_outline.md; section 5 is split into one file per subsection.
EXPECTED = ("1", "2", "3", "4", "5.0", "5.1", "5.2", "5.3", "5.4", "6", "7", "8", "9", "10", "11", "12")

SECTION_FILE = re.compile(r"^(\d{2})(?:_(\d+))?_.+\.md$")
COMMENT = re.compile(r"<!--.*?-->", re.S)
HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
NUMBERED = re.compile(r"^(\d+)(?:\.(\d+))?\.?\s")
LINK = re.compile(r"(\]\s?)\(([^)\s]+)\)")


def section_files(folder=SECTIONS_DIR):
    """Section files sorted by (section, subsection); other files are ignored."""
    found = []
    for p in folder.glob("*.md"):
        m = SECTION_FILE.match(p.name)
        if m:
            found.append(((int(m.group(1)), int(m.group(2) or 0)), p))
    return [p for _, p in sorted(found)]


def strip_comments(text):
    """Remove HTML comments and the blank lines they leave behind."""
    text = COMMENT.sub("", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"


def normalise_headings(text):
    """Shift heading levels so that 'N.' is '#' and 'N.M' is '##', keeping deeper headings relative.

    The first numbered heading in a file sets the shift; a file without one is left as it is.
    Lines inside fenced code blocks are not touched.
    """
    lines = text.split("\n")
    shift = None
    in_code = False
    for line in lines:
        if line.startswith("```"):
            in_code = not in_code
            continue
        m = HEADING.match(line)
        if m and not in_code:
            num = NUMBERED.match(m.group(2))
            if num:
                target = 2 if num.group(2) else 1
                shift = target - len(m.group(1))
                break
    if not shift:
        return text
    out, in_code = [], False
    for line in lines:
        if line.startswith("```"):
            in_code = not in_code
        m = HEADING.match(line)
        if m and not in_code:
            level = min(6, max(1, len(m.group(1)) + shift))
            line = "#" * level + " " + m.group(2)
        out.append(line)
    return "\n".join(out)


def find_tbd(text):
    """Lines that still contain TBD, as (line number, line)."""
    return [(i, line.strip()) for i, line in enumerate(text.split("\n"), 1) if "TBD" in line]


def rebase_links(text, src_dir, out_dir):
    """Rewrite relative link and image targets written for src_dir so they work from out_dir."""
    def fix(m):
        target = m.group(2)
        if re.match(r"^([a-z]+:|#|/)", target):
            return m.group(0)
        resolved = (src_dir / target).resolve()
        try:
            new = Path(os.path.relpath(resolved, out_dir.resolve())).as_posix()
        except ValueError:  # different drive on Windows
            new = resolved.as_posix()
        return f"{m.group(1)}({new})"
    return LINK.sub(fix, text)


def missing_sections(files, expected=EXPECTED):
    """Expected section numbers (e.g. '3', '5.2') that no file provides.

    A top-level number counts as present when any file starts with it (03_1_x.md provides '3');
    a subsection number needs its own file (05_2_x.md for '5.2').
    """
    have = set()
    for p in files:
        m = SECTION_FILE.match(p.name)
        major = str(int(m.group(1)))
        have.add(major)
        if m.group(2) is not None:
            have.add(f"{major}.{int(m.group(2))}")
    return [s for s in expected if s not in have]


def assemble(folder=SECTIONS_DIR, out_dir=OUT_MD.parent):
    parts = [f"# {TITLE.splitlines()[0]}\n\n{TITLE.splitlines()[-1]}\n"]
    for p in section_files(folder):
        text = normalise_headings(strip_comments(p.read_text(encoding="utf-8")))
        parts.append(rebase_links(text, p.parent, out_dir))
    return "\n\n".join(part.strip() for part in parts) + "\n"


def to_docx(md_path, docx_path):
    """Convert with pandoc; return False when pandoc is not installed."""
    pandoc = shutil.which("pandoc")
    if pandoc is None:
        return False
    # Figure links in the assembled file are relative to its own folder (rebase_links), so pandoc looks there.
    subprocess.run([pandoc, str(md_path), "-o", str(docx_path), "--toc",
                    "--resource-path", str(Path(md_path).resolve().parent)], check=True)
    return True


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=OUT_MD)
    parser.add_argument("--docx", action="store_true", help="also write a .docx next to --out (needs pandoc)")
    args = parser.parse_args(argv)

    text = assemble(out_dir=args.out.parent)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text, encoding="utf-8")
    files = section_files()
    print(f"wrote {args.out} from {len(files)} sections: {', '.join(p.stem for p in files)}")

    missing = missing_sections(files)
    if missing:
        print(f"\nsections without a file yet: {', '.join(missing)}")
    open_items = [(p.name, i, line) for p in files for i, line in find_tbd(p.read_text(encoding="utf-8"))]
    if open_items:
        print(f"\n{len(open_items)} line(s) in the sections still contain TBD (including source comments):")
        for name, i, line in open_items:
            print(f"  {name}:{i}: {line[:100]}")

    if args.docx:
        docx = args.out.with_suffix(".docx")
        if to_docx(args.out, docx):
            print(f"wrote {docx}")
        else:
            print("pandoc not found: install it (https://pandoc.org/installing.html) or open the .md in Word",
                  file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
