from __future__ import annotations

from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
PROOF = ROOT / "prototypes" / "common-report-model" / "prove_model.py"
FIXTURE = ROOT / "prototypes" / "common-report-model" / "fixtures" / "basic"
DELIVERY_FIXTURE = ROOT / "prototypes" / "common-report-model" / "fixtures" / "delivery-operations"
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

    def test_delivery_profiles_share_content_and_expand_prepared_groups(self) -> None:
        definition = json.loads((DELIVERY_FIXTURE / "definition.json").read_text(encoding="utf-8"))
        prepared = json.loads((DELIVERY_FIXTURE / "prepared-data.json").read_text(encoding="utf-8"))
        responsive = MODULE.compile_artifact(definition, prepared, "responsive")
        paginated = MODULE.compile_artifact(definition, prepared, "paginated")
        for key in ("manifest", "snapshot", "sources"):
            self.assertEqual(responsive[key], paginated[key])
        project_rows = sum(
            len(responsive["snapshot"]["datasets"][f"{region}_projects"])
            for region in ("north", "south", "central", "west")
        )
        self.assertEqual(112, project_rows)
        detail_tables = [table for table in responsive["manifest"]["tables"] if table["id"].endswith("_detail")]
        self.assertEqual(4, len(detail_tables))
        self.assertTrue(all(len(responsive["snapshot"]["datasets"][table["dataset"]]) == 28 for table in detail_tables))
        subtotal_blocks = [block for block in responsive["manifest"]["blocks"] if block["id"].endswith("_subtotal")]
        self.assertEqual(4, len(subtotal_blocks))

    def test_delivery_subtotals_are_saved_measure_values(self) -> None:
        prepared = json.loads((DELIVERY_FIXTURE / "prepared-data.json").read_text(encoding="utf-8"))
        for region in ("north", "south", "central", "west"):
            summary = prepared["datasets"][f"{region}_summary"]
            self.assertEqual(1, len(summary))
            for suffix, field in (("budget", "budget"), ("forecast", "forecast"), ("variance", "variance")):
                measure = prepared["measures"][f"{region}_{suffix}"]
                self.assertEqual(f"{region}_summary", measure["dataset"])
                self.assertEqual(field, measure["field"])
                self.assertIn(field, summary[0])


if __name__ == "__main__":
    unittest.main()
