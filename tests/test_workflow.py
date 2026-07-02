from pathlib import Path
import unittest

from etl_copilot.workflow import run_copilot


ROOT = Path(__file__).resolve().parents[1]


class WorkflowTest(unittest.TestCase):
    def test_generates_customer_mrr_pipeline_artifacts(self) -> None:
        result = run_copilot(
            request_text=(ROOT / "examples/requests/customer_mrr.txt").read_text(encoding="utf-8"),
            metadata_path=str(ROOT / "examples/metadata/ecommerce_schema.json"),
        )

        artifact_paths = {artifact.path for artifact in result.artifacts}

        self.assertEqual(result.spec.target_table, "mart_customer_mrr")
        self.assertIn("salesforce.accounts", result.spec.sources)
        self.assertIn("stripe.charges", result.spec.sources)
        self.assertIn("dbt/models/marts/mart_customer_mrr.sql", artifact_paths)
        self.assertIn("airflow/dags/customer_mrr_pipeline.py", artifact_paths)
        self.assertTrue(any(finding.severity == "warning" for finding in result.findings))

    def test_generated_mart_filters_successful_payments(self) -> None:
        result = run_copilot(
            request_text="Build customer MRR from successful payments and account data.",
            metadata_path=str(ROOT / "examples/metadata/ecommerce_schema.json"),
        )
        mart = next(artifact for artifact in result.artifacts if artifact.path.endswith("mart_customer_mrr.sql"))

        self.assertIn("where status = 'succeeded'", mart.content)
        self.assertIn("unique_key=['customer_id', 'revenue_month']", mart.content)
        self.assertIn("amount / 100.0", mart.content)


if __name__ == "__main__":
    unittest.main()
