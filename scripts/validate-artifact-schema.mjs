import fs from "node:fs";
import path from "node:path";
import process from "node:process";
import { fileURLToPath } from "node:url";
import Ajv2020 from "ajv/dist/2020.js";

const scriptDirectory = path.dirname(fileURLToPath(import.meta.url));
export const repositoryRoot = path.resolve(scriptDirectory, "..");
export const schemaPath = path.join(repositoryRoot, "schemas", "artifact", "v1", "artifact.schema.json");
export const canonicalArtifactRoot = path.join(
  repositoryRoot,
  "skill",
  "create-auditable-reports",
  "assets",
);

export function findArtifacts(root) {
  const artifacts = [];
  for (const entry of fs.readdirSync(root, { withFileTypes: true })) {
    const candidate = path.join(root, entry.name);
    if (entry.isDirectory()) {
      artifacts.push(...findArtifacts(candidate));
    } else if (entry.isFile() && entry.name === "artifact.json") {
      artifacts.push(candidate);
    }
  }
  return artifacts.sort();
}

export function createValidator() {
  const schema = JSON.parse(fs.readFileSync(schemaPath, "utf8"));
  const ajv = new Ajv2020({ allErrors: true, strict: true });
  return ajv.compile(schema);
}

export function validateArtifact(filePath, validate = createValidator()) {
  let artifact;
  try {
    artifact = JSON.parse(fs.readFileSync(filePath, "utf8"));
  } catch (error) {
    return [`${filePath}: invalid JSON: ${error.message}`];
  }

  if (validate(artifact)) {
    return [];
  }
  return validate.errors.map((error) => {
    const location = error.instancePath || "/";
    const detail = error.params?.additionalProperty
      ? ` (${error.params.additionalProperty})`
      : "";
    return `${filePath}:${location}: ${error.message}${detail}`;
  });
}

function resolveInputs(arguments_) {
  if (arguments_.length === 0) {
    return findArtifacts(canonicalArtifactRoot);
  }
  const files = [];
  for (const argument of arguments_) {
    const candidate = path.resolve(process.cwd(), argument);
    const stat = fs.statSync(candidate);
    files.push(...(stat.isDirectory() ? findArtifacts(candidate) : [candidate]));
  }
  return [...new Set(files)].sort();
}

export function main(arguments_ = process.argv.slice(2)) {
  const validate = createValidator();
  const files = resolveInputs(arguments_);
  const errors = files.flatMap((file) => validateArtifact(file, validate));
  if (errors.length > 0) {
    for (const error of errors) console.error(error);
    return 1;
  }
  console.log(`Validated ${files.length} artifact(s) against ${path.relative(repositoryRoot, schemaPath)}.`);
  return 0;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  process.exitCode = main();
}
