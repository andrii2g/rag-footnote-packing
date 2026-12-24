"""Generate a standalone comparison of the two context packing strategies."""

import argparse
import sys
import webbrowser
from pathlib import Path

from packing.parser import load_questions, parse_manual
from packing.report import DEFAULT_BUDGET, TEMPLATES, render_report


DATA = Path(__file__).resolve().parent / "data"


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--budget",
        type=int,
        default=DEFAULT_BUDGET,
        help="initial word budget per context (default %(default)s)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("report.html"),
        help="HTML file to write (default %(default)s)",
    )
    parser.add_argument("--no-open", action="store_true", help="skip opening the browser")
    args = parser.parse_args(argv)
    if args.budget < 0:
        parser.error("--budget must be non-negative")
    if args.output.suffix.lower() != ".html":
        parser.error("--output must end in .html")
    if args.output.is_symlink():
        parser.error("--output cannot be a symbolic link")

    try:
        output = args.output.resolve()
        if output == TEMPLATES / "report.html":
            parser.error("Choose another --output path to preserve the report template")
        manual = parse_manual((DATA / "manual.md").read_text(encoding="utf-8"))
        questions = load_questions((DATA / "questions.json").read_text(encoding="utf-8"), manual)
        report = render_report(manual, questions, args.budget)
        output.write_text(report, encoding="utf-8")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    print(f"Report saved to {output}")
    if not args.no_open and not webbrowser.open(output.as_uri()):
        print("Could not open the browser. Open the report manually.", file=sys.stderr)


if __name__ == "__main__":
    main()
