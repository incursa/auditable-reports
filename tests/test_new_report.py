from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_ROOT = REPO_ROOT / "skill" / "create-auditable-reports" / "scripts"
sys.path.insert(0, str(SCRIPT_ROOT))

from new_report import main  # noqa: E402


class NewReportTests(unittest.TestCase):
    def create_markdown_scaffold(self, output: Path, document_type: str = "report") -> str:
        arguments = [
            "new_report.py",
            "--name",
            "Contract Decision" if document_type == "decision-brief" else "Quarterly Review",
            "--output",
            str(output),
        ]
        if document_type != "report":
            arguments.extend(["--document-type", document_type])
        with patch.object(sys, "argv", arguments):
            self.assertEqual(0, main())
        return (output / "rebuild-report.ps1").read_text(encoding="utf-8")

    def assert_portable_rebuild_path(self, rebuild: str) -> None:
        self.assertIn("$builder = $toolRoot", rebuild)
        self.assertIn("foreach ($segment in @('skill', 'create-auditable-reports', 'scripts', 'build_report_bundle.py'))", rebuild)
        self.assertIn("Join-Path -Path $builder -ChildPath $segment", rebuild)
        self.assertNotIn("skill\\create-auditable-reports", rebuild)
        self.assertIn("$env:AUDITABLE_REPORTS_ROOT", rebuild)
        self.assertIn("build_report_bundle.py", rebuild)

    def test_standard_scaffold_has_portable_one_command_rebuild(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "quarterly-review"
            rebuild = self.create_markdown_scaffold(output)

            self.assertTrue((output / "report.report.md").is_file())
            self.assertTrue((output / "artifact.json").is_file())
            self.assert_portable_rebuild_path(rebuild)
            self.assertIn("--input', 'report.report.md", rebuild)
            self.assertIn("--output-dir', 'output", rebuild)

    def test_decision_brief_scaffold_has_durable_sources_and_one_command_rebuild(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "contract-decision"
            rebuild = self.create_markdown_scaffold(output, "decision-brief")

            self.assertTrue((output / "stakeholder-report.md").is_file())
            self.assertTrue((output / "evidence-package.json").is_file())
            self.assertTrue((output / "source-notes.md").is_file())
            self.assertTrue((output / "artifact.json").is_file())
            self.assert_portable_rebuild_path(rebuild)
            self.assertIn("--input', 'stakeholder-report.md", rebuild)
            self.assertIn("--output-dir', 'output", rebuild)


if __name__ == "__main__":
    unittest.main()
