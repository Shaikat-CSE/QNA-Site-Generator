#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


DEFAULT_YEAR = "2019"
DEFAULT_PAPER_KEY = "4BI1-1"
DEFAULT_SITE_TITLE = "IGCSE Biology"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build the final static site from extracted question and answer HTML fragments."
    )
    parser.add_argument("--questions-dir", type=Path, default=Path("questions_html_kimi_final"))
    parser.add_argument("--answers-dir", type=Path, default=Path("answers") / "answers_html_kimi_final")
    parser.add_argument("--site-input-dir", type=Path, default=Path("extracted_site_input"))
    parser.add_argument("--output-dir", type=Path, default=Path("biology_site"))
    parser.add_argument("--year", default=DEFAULT_YEAR)
    parser.add_argument("--paper-key", default=DEFAULT_PAPER_KEY)
    parser.add_argument("--site-title", default=DEFAULT_SITE_TITLE)
    parser.add_argument("--theme", choices=("modern", "pdf"), default="modern")
    parser.add_argument("--clean", action="store_true", help="Remove existing site input/output directories before building.")
    return parser.parse_args()


def question_number_from_path(path: Path) -> int:
    try:
        return int(path.stem.rsplit("_", 1)[1])
    except (IndexError, ValueError) as exc:
        raise ValueError(f"Cannot determine question number from {path}") from exc


def rel_to(path: Path, base: Path) -> str:
    return Path(os.path.relpath(path.resolve(), base.resolve())).as_posix()


def build_manifest(
    *,
    questions_dir: Path,
    answers_dir: Path,
    site_input_dir: Path,
    year: str,
    paper_key: str,
) -> list[dict[str, object]]:
    question_files = sorted(questions_dir.glob("question_*.html"), key=question_number_from_path)
    if not question_files:
        raise FileNotFoundError(f"No extracted question HTML files found in {questions_dir}")

    manifest: list[dict[str, object]] = []
    for question_file in question_files:
        number = question_number_from_path(question_file)
        answer_file = answers_dir / f"answer_{number}.html"
        entry: dict[str, object] = {
            "year": year,
            "paper_key": paper_key,
            "question_number": number,
            "question_label": f"q{number}",
            "title": f"Question {number}",
            "question_html_path": rel_to(question_file, site_input_dir),
            "answer_html_path": rel_to(answer_file, site_input_dir) if answer_file.exists() else "",
            "html_path": f"{year}/{paper_key}/q{number}.html",
            "question_pdf": "2019-jun-igcse-biology-edexcel-4bi1-1-0-qp.pdf",
            "mark_scheme_pdf": "2019-jun-igcse-biology-edexcel-4bi1-1-0-ms.pdf",
            "chapter_name": "Biology",
            "topic_name": "Paper 1",
            "keywords": ["biology", "igcse", paper_key.lower()],
            "asset_count": 0,
            "assets": [],
        }
        manifest.append(entry)

    site_input_dir.mkdir(parents=True, exist_ok=True)
    (site_input_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (site_input_dir / "topic_index.json").write_text(
        json.dumps({"subject": DEFAULT_SITE_TITLE}, indent=2),
        encoding="utf-8",
    )
    return manifest


def main() -> int:
    args = parse_args()
    project_root = Path.cwd()
    questions_dir = args.questions_dir.resolve()
    answers_dir = args.answers_dir.resolve()
    site_input_dir = args.site_input_dir.resolve()
    output_dir = args.output_dir.resolve()

    if args.clean:
        for target in [site_input_dir, output_dir]:
            if target.exists():
                resolved = target.resolve()
                if not str(resolved).startswith(str(project_root.resolve())):
                    raise RuntimeError(f"Refusing to delete outside project root: {resolved}")
                shutil.rmtree(resolved)

    manifest = build_manifest(
        questions_dir=questions_dir,
        answers_dir=answers_dir,
        site_input_dir=site_input_dir,
        year=args.year,
        paper_key=args.paper_key,
    )

    cmd = [
        sys.executable,
        str(project_root / "build_html_from_markdowns.py"),
        "--input-dir",
        str(site_input_dir),
        "--output-dir",
        str(output_dir),
        "--site-title",
        args.site_title,
        "--html-theme",
        args.theme,
    ]
    subprocess.run(cmd, check=True)
    print(f"Manifest entries: {len(manifest)}")
    print(f"Site input      : {site_input_dir}")
    print(f"Site output     : {output_dir}")
    print(f"Home page       : {output_dir / 'index.html'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
