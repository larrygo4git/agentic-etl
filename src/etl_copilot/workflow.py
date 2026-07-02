from __future__ import annotations

from etl_copilot.generator import generate_artifacts
from etl_copilot.metadata import load_catalog
from etl_copilot.models import CopilotRunResult, PipelineRequest
from etl_copilot.planner import plan_pipeline
from etl_copilot.validator import validate_spec


def run_copilot(request_text: str, metadata_path: str, target_name: str | None = None) -> CopilotRunResult:
    catalog = load_catalog(metadata_path)
    request = PipelineRequest(raw_text=request_text, target_name=target_name)
    spec = plan_pipeline(request, catalog)
    artifacts = generate_artifacts(spec, catalog)
    findings = validate_spec(spec, catalog)
    return CopilotRunResult(spec=spec, artifacts=artifacts, findings=findings)
