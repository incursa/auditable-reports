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

    def test_visualization_rejects_renderer_side_transforms(self) -> None:
        definition = deepcopy(self.definition)
        definition["content"][3]["transform"] = [{"aggregate": "sum"}]
        with self.assertRaisesRegex(MODULE.ModelError, "renderer-side transforms: transform"):
            MODULE.compile_artifact(definition, self.prepared, "responsive")

    def test_histogram_uses_prepared_bins_and_lowers_to_existing_bar(self) -> None:
        artifact = MODULE.compile_artifact(self.definition, self.prepared, "responsive")
        histogram = next(chart for chart in artifact["manifest"]["charts"] if chart["id"] == "variance_distribution")
        self.assertEqual("bar", histogram["type"])
        self.assertEqual("distribution", histogram["intent"])
        self.assertEqual("variance_bins", histogram["dataset"])
        self.assertEqual(6, artifact["snapshot"]["datasets"]["variance_bins"][1]["workstream_count"])

    def test_scatter_requires_numeric_prepared_x_values(self) -> None:
        prepared = deepcopy(self.prepared)
        prepared["datasets"]["risk_relationship"][0]["risk_exposure"] = "high"
        with self.assertRaisesRegex(MODULE.ModelError, "scatter x field must be numeric"):
            MODULE.compile_artifact(self.definition, prepared, "responsive")

    def test_visualization_requires_same_dataset_table_alternative(self) -> None:
        definition = deepcopy(self.definition)
        definition["content"][3]["tableAlternative"]["dataset"] = "workstreams"
        with self.assertRaisesRegex(MODULE.ModelError, "tableAlternative must use the same prepared dataset"):
            MODULE.compile_artifact(definition, self.prepared, "responsive")


if __name__ == "__main__":
    unittest.main()
