from __future__ import annotations

from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
PROOF = ROOT / "prototypes" / "common-report-model" / "prove_model.py"
FIXTURE = ROOT / "prototypes" / "common-report-model" / "fixtures" / "basic"
SPEC = importlib.util.spec_from_file_location("prove_common_report_model", PROOF)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class CommonReportModelProofTests(unittest.TestCase):
    def setUp(self) -> None:
        self.definition = json.loads((FIXTURE / "definition.json").read_text(encoding="utf-8"))
        self.prepared = json.loads((FIXTURE / "prepared-data.json").read_text(encoding="utf-8"))

    def test_profiles_preserve_content_and_exact_values(self) -> None:
        responsive = MODULE.compile_artifact(self.definition, self.prepared, "responsive")
        paginated = MODULE.compile_artifact(self.definition, self.prepared, "paginated")

        self.assertEqual("portrait", responsive["reportConfig"]["orientation"])
        self.assertEqual("landscape", paginated["reportConfig"]["orientation"])
        for key in ("manifest", "snapshot", "sources"):
            self.assertEqual(responsive[key], paginated[key])
        self.assertEqual(2630000, responsive["snapshot"]["datasets"]["summary"][0]["forecast"])
        self.assertEqual(
            ["summary_metrics_forecast_total", "summary_metrics_variance_total"],
            responsive["manifest"]["blocks"][2]["cardIds"],
        )

    def test_missing_capability_fails_before_lowering(self) -> None:
        definition = deepcopy(self.definition)
        definition["content"][0]["requires"].append("interaction.filter")
        with self.assertRaisesRegex(MODULE.ModelError, "unsupported capabilities.*interaction.filter"):
            MODULE.compile_artifact(definition, self.prepared, "paginated")

    def test_measure_must_be_prepared_not_calculated_by_renderer(self) -> None:
        prepared = deepcopy(self.prepared)
        prepared["measures"]["forecast_total"]["field"] = "calculated_forecast"
        with self.assertRaisesRegex(MODULE.ModelError, "field calculated_forecast is missing"):
            MODULE.compile_artifact(self.definition, prepared, "responsive")

    def test_measure_evaluation_context_requires_parameter_values(self) -> None:
        prepared = deepcopy(self.prepared)
        del prepared["parameterValues"]["as_of_date"]
        with self.assertRaisesRegex(MODULE.ModelError, "missing parameter values: as_of_date"):
            MODULE.compile_artifact(self.definition, prepared, "responsive")

    def test_unknown_source_is_rejected(self) -> None:
        definition = deepcopy(self.definition)
        definition["content"][0]["sourceId"] = "missing_source"
        with self.assertRaisesRegex(MODULE.ModelError, "unknown source missing_source"):
            MODULE.compile_artifact(definition, self.prepared, "responsive")

    def test_visualization_is_explicitly_deferred_to_c03(self) -> None:
        definition = deepcopy(self.definition)
        definition["content"].append({
            "id": "trend",
            "kind": "visualization",
            "sourceId": "delivery_snapshot",
            "requires": [],
        })
        with self.assertRaisesRegex(MODULE.ModelError, "reserved for RPT-C03"):
            MODULE.compile_artifact(definition, self.prepared, "responsive")


if __name__ == "__main__":
    unittest.main()
