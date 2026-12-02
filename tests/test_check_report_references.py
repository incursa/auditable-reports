from __future__ import annotations

from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skill" / "create-auditable-reports" / "scripts"
CHECKER = SCRIPTS / "check_report.py"
ARTIFACT = ROOT / "skill" / "create-auditable-reports" / "assets" / "examples" / "project-health" / "artifact.json"
PROOF_ROOT = ROOT / "prototypes" / "common-report-model"
PROOF = PROOF_ROOT / "prove_model.py"
PROOF_FIXTURE = PROOF_ROOT / "fixtures" / "basic"
sys.path.insert(0, str(SCRIPTS))
SPEC = importlib.util.spec_from_file_location("check_report_references", CHECKER)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
PROOF_SPEC = importlib.util.spec_from_file_location("prove_common_report_model_for_reference_parity", PROOF)
assert PROOF_SPEC and PROOF_SPEC.loader
PROOF_MODULE = importlib.util.module_from_spec(PROOF_SPEC)
PROOF_SPEC.loader.exec_module(PROOF_MODULE)


class ArtifactReferenceParityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.artifact = json.loads(ARTIFACT.read_text(encoding="utf-8"))

    def errors(self, artifact: dict) -> str:
        return "\n".join(MODULE.validate_artifact_references(artifact))

    def block(self, block_type: str) -> dict:
        return next(block for block in self.artifact["manifest"]["blocks"] if block["type"] == block_type)

    def test_shipped_artifact_has_reference_parity(self) -> None:
        self.assertEqual([], MODULE.validate_artifact_references(self.artifact))

    def test_all_shipped_canonical_artifacts_have_reference_parity(self) -> None:
        asset_root = ROOT / "skill" / "create-auditable-reports" / "assets" / "examples"
        artifact_paths = sorted(asset_root.rglob("artifact.json"))
        self.assertGreaterEqual(len(artifact_paths), 2)
        for path in artifact_paths:
            with self.subTest(path=path.relative_to(ROOT)):
                artifact = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual([], MODULE.validate_artifact_references(artifact))

    def test_supported_common_report_profiles_have_reference_parity(self) -> None:
        definition = json.loads((PROOF_FIXTURE / "definition.json").read_text(encoding="utf-8"))
        prepared = json.loads((PROOF_FIXTURE / "prepared-data.json").read_text(encoding="utf-8"))
        for profile in ("responsive", "paginated"):
            with self.subTest(profile=profile):
                artifact = PROOF_MODULE.compile_artifact(definition, prepared, profile)
                self.assertEqual([], MODULE.validate_artifact_references(artifact))

    def test_metric_strip_missing_card_identifies_block_and_card(self) -> None:
        artifact = deepcopy(self.artifact)
        block = next(item for item in artifact["manifest"]["blocks"] if item["type"] == "metric-strip")
        block["cardIds"] = ["missing_card"]
        self.assertIn(f"metric-strip block {block['id']} references missing card missing_card", self.errors(artifact))

    def test_chart_missing_chart_identifies_block_and_chart(self) -> None:
        artifact = deepcopy(self.artifact)
        block = next(item for item in artifact["manifest"]["blocks"] if item["type"] == "chart")
        block["chartId"] = "missing_chart"
        self.assertIn(f"chart block {block['id']} references missing chart missing_chart", self.errors(artifact))

    def test_table_missing_table_identifies_block_and_table(self) -> None:
        artifact = deepcopy(self.artifact)
        block = next(item for item in artifact["manifest"]["blocks"] if item["type"] == "table")
        block["tableId"] = "missing_table"
        self.assertIn(f"table block {block['id']} references missing table missing_table", self.errors(artifact))

    def test_markdown_missing_source_identifies_block_and_source(self) -> None:
        artifact = deepcopy(self.artifact)
        block = next(
            item for item in artifact["manifest"]["blocks"]
            if item["type"] == "markdown" and item.get("sourceId")
        )
        block["sourceId"] = "missing_source"
        self.assertIn(f"markdown block {block['id']} references missing source missing_source", self.errors(artifact))

    def test_widget_missing_dataset_identifies_widget(self) -> None:
        artifact = deepcopy(self.artifact)
        chart = artifact["manifest"]["charts"][0]
        chart["dataset"] = "missing_dataset"
        self.assertIn(f"charts:{chart['id']} has missing dataset missing_dataset", self.errors(artifact))

    def test_widget_missing_source_identifies_widget(self) -> None:
        artifact = deepcopy(self.artifact)
        table = artifact["manifest"]["tables"][0]
        table["sourceId"] = "missing_source"
        self.assertIn(f"tables:{table['id']} has missing source missing_source", self.errors(artifact))

    def test_manifest_source_missing_from_top_level_is_rejected(self) -> None:
        artifact = deepcopy(self.artifact)
        source_id = artifact["manifest"]["sources"][0]["id"]
        artifact["sources"] = []
        self.assertIn(f"manifest source {source_id} is missing from top-level sources", self.errors(artifact))

    def test_top_level_source_missing_from_manifest_is_rejected(self) -> None:
        artifact = deepcopy(self.artifact)
        source_id = artifact["sources"][0]["id"]
        artifact["manifest"]["sources"] = []
        self.assertIn(f"top-level source {source_id} is missing from manifest.sources", self.errors(artifact))

    def test_manifest_source_shared_field_mismatch_is_rejected(self) -> None:
        artifact = deepcopy(self.artifact)
        source = artifact["manifest"]["sources"][0]
        source["path"] = "different.csv"
        self.assertIn(f"manifest source {source['id']} has mismatched path", self.errors(artifact))

    def test_orphan_widget_without_referencing_block_is_rejected(self) -> None:
        artifact = deepcopy(self.artifact)
        chart_id = artifact["manifest"]["charts"][0]["id"]
        artifact["manifest"]["blocks"] = [
            block for block in artifact["manifest"]["blocks"]
            if block.get("chartId") != chart_id
        ]
        self.assertIn(f"charts:{chart_id} has no referencing chart block", self.errors(artifact))

    def test_block_without_id_is_rejected(self) -> None:
        artifact = deepcopy(self.artifact)
        del artifact["manifest"]["blocks"][0]["id"]
        self.assertIn("manifest block at index 0 is missing id", self.errors(artifact))


if __name__ == "__main__":
    unittest.main()
