from __future__ import annotations

from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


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

    def test_data_bound_block_requires_a_source(self) -> None:
        definition = deepcopy(self.definition)
        metrics = next(block for block in definition["content"] if block["kind"] == "metrics")
        del metrics["sourceId"]
        with self.assertRaisesRegex(MODULE.ModelError, "kind metrics requires sourceId"):
            MODULE.compile_artifact(definition, self.prepared, "responsive")

    def test_emitted_data_items_require_known_sources(self) -> None:
        artifact = MODULE.compile_artifact(self.definition, self.prepared, "responsive")
        artifact["manifest"]["tables"][0]["sourceId"] = "missing_source"
        with self.assertRaisesRegex(MODULE.ModelError, "must reference a known source"):
            MODULE.validate_emitted_artifact(artifact)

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
        with self.assertRaisesRegex(MODULE.ModelError, "mixes incompatible scalar kinds"):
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

    def test_cli_loader_rejects_decimal_that_current_artifact_cannot_preserve(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "precision.json"
            path.write_text('{"value": 0.123456789012345678901}', encoding="utf-8")
            with self.assertRaisesRegex(MODULE.ModelError, "cannot be represented exactly"):
                MODULE.load_json(path)

    def test_cli_loader_preserves_an_exact_binary_decimal(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "exact.json"
            path.write_text('{"value": 0.5}', encoding="utf-8")
            self.assertEqual(0.5, MODULE.load_json(path)["value"])

    def test_input_byte_limit_is_checked_before_json_parsing(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "oversize.json"
            path.write_bytes(b" " * (MODULE.MAX_INPUT_BYTES + 1))
            with self.assertRaisesRegex(MODULE.ModelError, "exceeds the input byte limit"):
                MODULE.load_json(path)

    def test_output_limit_fails_without_publishing_a_partial_artifact(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "artifact.json"
            arguments = [
                "prove_model.py",
                "--definition", str(FIXTURE / "definition.json"),
                "--prepared-data", str(FIXTURE / "prepared-data.json"),
                "--profile", "responsive",
                "--output", str(output),
            ]
            with patch.object(MODULE, "MAX_OUTPUT_BYTES", 1), patch("sys.argv", arguments):
                with self.assertRaises(SystemExit):
                    MODULE.main()
            self.assertFalse(output.exists())
            self.assertFalse(output.with_name("artifact.json.tmp").exists())

    def test_cross_target_unsafe_integer_is_rejected(self) -> None:
        prepared = deepcopy(self.prepared)
        prepared["datasets"]["summary"][0]["forecast"] = 9_007_199_254_740_992
        with self.assertRaisesRegex(MODULE.ModelError, "integer exceeds the exact cross-target range"):
            MODULE.compile_artifact(self.definition, prepared, "responsive")

    def test_nonfinite_number_is_rejected(self) -> None:
        prepared = deepcopy(self.prepared)
        prepared["datasets"]["summary"][0]["forecast"] = float("inf")
        with self.assertRaisesRegex(MODULE.ModelError, "must be finite"):
            MODULE.compile_artifact(self.definition, prepared, "responsive")

    def test_boolean_is_not_admitted_as_a_number(self) -> None:
        prepared = deepcopy(self.prepared)
        prepared["datasets"]["summary"][0]["forecast"] = True
        with self.assertRaisesRegex(MODULE.ModelError, "must be numeric"):
            MODULE.compile_artifact(self.definition, prepared, "responsive")

    def test_mixed_scalar_kinds_in_one_field_are_rejected(self) -> None:
        prepared = deepcopy(self.prepared)
        prepared["datasets"]["workstreams"][1]["budget"] = "750000"
        with self.assertRaisesRegex(MODULE.ModelError, "mixes incompatible scalar kinds"):
            MODULE.compile_artifact(self.definition, prepared, "responsive")

    def test_empty_dataset_cannot_vacuously_validate_table_fields(self) -> None:
        prepared = deepcopy(self.prepared)
        prepared["datasets"]["workstreams"] = []
        with self.assertRaisesRegex(MODULE.ModelError, "cannot validate field bindings for empty dataset"):
            MODULE.compile_artifact(self.definition, prepared, "responsive")

    def test_malformed_format_type_is_rejected_deterministically(self) -> None:
        definition = deepcopy(self.definition)
        definition["content"][2]["columns"][1]["format"] = ["currency"]
        with self.assertRaisesRegex(MODULE.ModelError, "format is unsupported"):
            MODULE.compile_artifact(definition, self.prepared, "responsive")

    def test_malformed_parameter_values_are_rejected_deterministically(self) -> None:
        prepared = deepcopy(self.prepared)
        prepared["parameterValues"] = []
        with self.assertRaisesRegex(MODULE.ModelError, "prepared.parameterValues must be an object"):
            MODULE.compile_artifact(self.definition, prepared, "responsive")

    def test_nested_dataset_value_is_rejected(self) -> None:
        prepared = deepcopy(self.prepared)
        prepared["datasets"]["workstreams"][0]["budget"] = {"amount": 900000}
        with self.assertRaisesRegex(MODULE.ModelError, "must be a scalar JSON value"):
            MODULE.compile_artifact(self.definition, prepared, "responsive")

    def test_duplicate_authored_block_id_is_rejected_before_lowering(self) -> None:
        definition = deepcopy(self.definition)
        definition["content"][1]["id"] = definition["content"][0]["id"]
        with self.assertRaisesRegex(MODULE.ModelError, "duplicate block id"):
            MODULE.compile_artifact(definition, self.prepared, "responsive")

    def test_derived_table_alternative_id_cannot_collide_with_authored_block(self) -> None:
        definition = deepcopy(self.definition)
        definition["content"].append({
            "id": "monthly_forecast_table",
            "kind": "narrative",
            "markdown": "collision",
            "requires": ["content.narrative"],
        })
        with self.assertRaisesRegex(MODULE.ModelError, "derived table alternative id collides"):
            MODULE.compile_artifact(definition, self.prepared, "responsive")

    def test_declared_but_unimplemented_fallback_is_rejected(self) -> None:
        definition = deepcopy(self.definition)
        definition["profiles"]["responsive"]["unsupported"] = "table-fallback"
        with self.assertRaisesRegex(MODULE.ModelError, "declared but not implemented"):
            MODULE.compile_artifact(definition, self.prepared, "responsive")

    def test_planned_target_is_rejected_before_lowering(self) -> None:
        with self.assertRaisesRegex(MODULE.ModelError, "planned but not supported"):
            MODULE.compile_artifact(self.definition, self.prepared, "embedded")

    def test_chart_exact_table_alternative_is_emitted_from_same_dataset(self) -> None:
        artifact = MODULE.compile_artifact(self.definition, self.prepared, "responsive")
        table = next(item for item in artifact["manifest"]["tables"] if item["id"] == "monthly_forecast_table")
        block = next(item for item in artifact["manifest"]["blocks"] if item["id"] == "monthly_forecast_table")
        self.assertEqual("monthly_forecast", table["dataset"])
        self.assertEqual(["month", "forecast"], [column["field"] for column in table["columns"]])
        self.assertEqual("monthly_forecast_table", block["tableId"])
        self.assertEqual(self.prepared["datasets"]["monthly_forecast"], artifact["snapshot"]["datasets"][table["dataset"]])

    def test_raw_html_in_narrative_is_rejected(self) -> None:
        definition = deepcopy(self.definition)
        definition["content"][0]["markdown"] = "<script>alert(1)</script>"
        with self.assertRaisesRegex(MODULE.ModelError, "contains raw HTML"):
            MODULE.compile_artifact(definition, self.prepared, "responsive")

    def test_non_relative_markdown_link_is_rejected(self) -> None:
        definition = deepcopy(self.definition)
        definition["content"][0]["markdown"] = "[unsafe](javascript:alert(1))"
        with self.assertRaisesRegex(MODULE.ModelError, "contains a non-relative link"):
            MODULE.compile_artifact(definition, self.prepared, "responsive")

    def test_source_path_traversal_is_rejected(self) -> None:
        prepared = deepcopy(self.prepared)
        prepared["sources"][0]["path"] = "../secret.json"
        with self.assertRaisesRegex(MODULE.ModelError, "must not traverse parent directories"):
            MODULE.compile_artifact(self.definition, prepared, "responsive")

    def test_dataset_row_limit_is_enforced(self) -> None:
        prepared = deepcopy(self.prepared)
        row = deepcopy(prepared["datasets"]["workstreams"][0])
        prepared["datasets"]["workstreams"] = [deepcopy(row) for _ in range(MODULE.MAX_ROWS_PER_DATASET + 1)]
        with self.assertRaisesRegex(MODULE.ModelError, "exceeds the row limit"):
            MODULE.compile_artifact(self.definition, prepared, "responsive")

    def test_definition_depth_limit_is_enforced(self) -> None:
        definition = deepcopy(self.definition)
        nested: dict[str, object] = {}
        cursor = nested
        for _ in range(MODULE.MAX_JSON_DEPTH + 2):
            next_value: dict[str, object] = {}
            cursor["next"] = next_value
            cursor = next_value
        definition["extra"] = nested
        with self.assertRaisesRegex(MODULE.ModelError, "JSON nesting exceeds"):
            MODULE.compile_artifact(definition, self.prepared, "responsive")

    def test_cancellation_is_observed_before_output(self) -> None:
        with self.assertRaisesRegex(MODULE.ModelError, "compilation cancelled"):
            MODULE.compile_artifact(self.definition, self.prepared, "responsive", cancelled=lambda: True)

    def test_emitted_reference_graph_is_self_consistent(self) -> None:
        artifact = MODULE.compile_artifact(self.definition, self.prepared, "responsive")
        MODULE.validate_emitted_artifact(artifact)
        source_ids = {source["id"] for source in artifact["sources"]}
        self.assertEqual(source_ids, {source["id"] for source in artifact["manifest"]["sources"]})


if __name__ == "__main__":
    unittest.main()
