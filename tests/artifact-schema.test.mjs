import assert from "node:assert/strict";
import path from "node:path";
import test from "node:test";
import {
  canonicalArtifactRoot,
  createValidator,
  findArtifacts,
  repositoryRoot,
  validateArtifact,
} from "../scripts/validate-artifact-schema.mjs";

const fixtures = path.join(repositoryRoot, "tests", "fixtures", "artifact-schema");

test("all shipped canonical artifacts satisfy schema v1", () => {
  const validate = createValidator();
  const artifacts = findArtifacts(canonicalArtifactRoot);
  assert.ok(artifacts.length >= 8, "expected the shipped artifact corpus");
  for (const artifact of artifacts) {
    assert.deepEqual(validateArtifact(artifact, validate), [], artifact);
  }
});

test("independent minimal reference case satisfies schema v1", () => {
  const errors = validateArtifact(path.join(fixtures, "valid-minimal.json"));
  assert.deepEqual(errors, []);
});

test("missing required surface is rejected with a document location", () => {
  const errors = validateArtifact(path.join(fixtures, "invalid-missing-surface.json"));
  assert.ok(errors.some((error) => error.includes(":/: must have required property 'surface'")), errors.join("\n"));
});

test("non-scalar dataset cells are rejected with an exact location", () => {
  const errors = validateArtifact(path.join(fixtures, "invalid-nested-dataset-value.json"));
  assert.ok(errors.some((error) => error.includes("/snapshot/datasets/invalid/0/value")), errors.join("\n"));
});

test("unsupported manifest versions are rejected", () => {
  const errors = validateArtifact(path.join(fixtures, "invalid-version.json"));
  assert.ok(errors.some((error) => error.includes("/manifest/version")), errors.join("\n"));
});
