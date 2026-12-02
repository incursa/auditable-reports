import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";
import test from "node:test";
import {
  createValidator,
  repositoryRoot,
  validateArtifact,
} from "../scripts/validate-artifact-schema.mjs";

const proofRoot = path.join(repositoryRoot, "prototypes", "common-report-model");
const fixtureRoot = path.join(proofRoot, "fixtures", "basic");
const proofPath = path.join(proofRoot, "prove_model.py");
const definitionPath = path.join(fixtureRoot, "definition.json");
const preparedDataPath = path.join(fixtureRoot, "prepared-data.json");

function resolvePython() {
  const candidates = process.env.PYTHON
    ? [[process.env.PYTHON, []]]
    : process.platform === "win32"
      ? [["py", ["-3"]], ["python", []], ["python3", []]]
      : [["python3", []], ["python", []]];

  for (const [command, prefix] of candidates) {
    const result = spawnSync(command, [...prefix, "--version"], { encoding: "utf8" });
    if (result.status === 0) return { command, prefix };
  }
  throw new Error("Python 3 was not found for common-report-model qualification.");
}

function compile(python, profile, outputPath) {
  const result = spawnSync(
    python.command,
    [
      ...python.prefix,
      proofPath,
      "--definition", definitionPath,
      "--prepared-data", preparedDataPath,
      "--profile", profile,
      "--output", outputPath,
    ],
    { encoding: "utf8", cwd: repositoryRoot },
  );
  assert.equal(
    result.status,
    0,
    `common-report-model ${profile} compilation failed:\n${result.stderr || result.stdout}`,
  );
}

for (const profile of ["responsive", "paginated"]) {
  test(`${profile} proof output is deterministic and satisfies artifact schema v1`, () => {
    const workRoot = fs.mkdtempSync(path.join(os.tmpdir(), "auditable-reports-rpt-c07-"));
    try {
      const python = resolvePython();
      const first = path.join(workRoot, `${profile}-first.json`);
      const second = path.join(workRoot, `${profile}-second.json`);
      compile(python, profile, first);
      compile(python, profile, second);

      assert.deepEqual(
        fs.readFileSync(first),
        fs.readFileSync(second),
        `${profile} CLI output changed across identical compilations`,
      );

      const validate = createValidator();
      assert.deepEqual(validateArtifact(first, validate), []);
      assert.deepEqual(validateArtifact(second, validate), []);
    } finally {
      fs.rmSync(workRoot, { recursive: true, force: true });
    }
  });
}
