"""Run repeatable offline regression checks against synthetic incidents."""

import json
from pathlib import Path

from app.config import Settings
from app.schemas.incident_schema import IncidentRequest
from app.services.incident_service import analyze_incident


def main() -> int:
    cases = json.loads((Path(__file__).resolve().parents[1] / "evaluations" / "cases.json").read_text())
    settings = Settings(_env_file=None, analysis_mode="demo", retrieval_mode="lexical",
                        openai_api_key=None, api_key=None)
    passed = 0
    for case in cases:
        response = analyze_incident(IncidentRequest(service_name="synthetic-service", logs=case["logs"]), settings)
        result = response.diagnosis
        well_grounded = (
            set(result.evidence_ids) <= {entry.id for entry in response.evidence}
            and set(result.runbook_ids) <= {source.id for source in response.sources}
        )
        successful = (case["cause"] in result.probable_root_cause.lower()
                      and (not case["source"] or case["source"] in result.runbook_ids)
                      and well_grounded and response.mode == "demo")
        print(f"{'PASS' if successful else 'FAIL'} {case['name']}: {result.probable_root_cause}")
        passed += int(successful)
    print(f"Offline regression: {passed}/{len(cases)} passed")
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())
