# Artifact schema compatibility

The canonical `artifact.json` contract is described by
`schemas/artifact/v1/artifact.schema.json`. Schema v1 covers the existing
manifest and snapshot version 1 surface; it does not introduce a second
authoring format or an automatic migration layer.

Run the pinned validator with:

```powershell
npm ci
npm run validate:artifacts
```

Pass one or more artifact files or directories after `--` to validate a
bounded set. With no arguments, the command validates every shipped
`artifact.json` under the skill assets directory. Shape errors include the
file and JSON instance path. Cross-reference and rendered-output parity remain
the responsibility of `check_report.py`; schema success is necessary but not
sufficient evidence of a correct report.

## Compatibility policy

- A v1-compatible change may only add an optional member whose absence keeps
  the same observable behavior and which existing consumers can safely ignore.
- Tightening an accepted value, making a member required, changing meaning or
  default behavior, or removing/renaming a member is breaking and requires a
  separately reviewed schema version and explicit consumer qualification.
- `manifest.version` and `snapshot.version` remain the runtime version markers
  for the current contract. Their value is `1` under this schema.
- The schema describes syntactic structure. Stable identities, referenced
  datasets/sources/widgets, evidence integrity, limits, and target behavior are
  validated by their owning compiler, parity, and rendering checks.
- No producer or consumer may silently rewrite an unsupported version. A
  migration, if ever needed, is a separately owned and reviewed capability.

The validator dependency is locked exactly in `package-lock.json`. Updating
Ajv requires a pull request that reruns the full shipped corpus and invalid
fixture suite.
