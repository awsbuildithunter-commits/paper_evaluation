"""CLI entry point for the PES AI Evaluation Pipeline."""

import argparse
import json
import os
import sys

# Ensure src is on the path when running as a script
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.pipeline.orchestrator import run_pipeline_from_file
from src.common.config import load_config, project_root


def main():
    parser = argparse.ArgumentParser(
        description="PES AI Evaluation Pipeline - run evaluation from extracted questions JSON"
    )
    parser.add_argument(
        "fixture",
        nargs="?",
        default=os.path.join(
            project_root(), "fixtures", "extracted_questions", "sample_3_questions.json"
        ),
        help="Path to extracted questions JSON file (default: sample_3_questions.json)",
    )
    parser.add_argument(
        "--config",
        default=None,
        help="Path to evaluation config JSON file",
    )
    parser.add_argument(
        "--no-persist",
        action="store_true",
        help="Do not save output files",
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="Directory to write output files",
    )

    args = parser.parse_args()

    config = load_config(args.config) if args.config else load_config()

    print(f"Running evaluation pipeline on: {args.fixture}")
    result = run_pipeline_from_file(
        args.fixture,
        config=config,
        persist=not args.no_persist,
        output_dir=args.output_dir,
    )

    print("\n=== Evaluation Summary ===")
    summary = result.get("summary", {})
    print(f"  Total marks   : {summary.get('total_marks')}")
    print(f"  Marks obtained: {summary.get('marks_obtained')}")
    print(f"  Percentage    : {summary.get('percentage')}%")
    print(f"  Needs review  : {summary.get('needs_review_questions')} question(s)")

    if result.get("weak_topics"):
        print(f"  Weak topics   : {', '.join(result['weak_topics'])}")

    print("\nFull result:")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
