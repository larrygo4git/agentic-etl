from __future__ import annotations

import argparse
from pathlib import Path

from etl_copilot.generator import write_artifacts
from etl_copilot.metadata import load_catalog, summarize_catalog
from etl_copilot.validator import format_findings
from etl_copilot.workflow import run_copilot


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate dbt and Airflow ETL assets from a natural language request.")
    parser.add_argument("--metadata", default="examples/metadata/ecommerce_schema.json", help="Path to metadata JSON.")
    parser.add_argument("--request", default="examples/requests/customer_mrr.txt", help="Path to request text.")
    parser.add_argument("--output", default="generated/customer_mrr", help="Directory for generated assets.")
    parser.add_argument("--show-catalog", action="store_true", help="Print the loaded metadata catalog.")
    args = parser.parse_args()

    if args.show_catalog:
        print(summarize_catalog(load_catalog(args.metadata)))
        return

    request_text = Path(args.request).read_text(encoding="utf-8")
    result = run_copilot(request_text=request_text, metadata_path=args.metadata)
    write_artifacts(result.artifacts, args.output)

    print(f"Generated {len(result.artifacts)} artifacts in {args.output}")
    print()
    print("Validation findings:")
    print(format_findings(result.findings))


if __name__ == "__main__":
    main()
