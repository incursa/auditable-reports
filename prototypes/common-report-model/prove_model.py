#!/usr/bin/env python3
"""Bounded draft common-report-model proof; not a production compiler."""

from __future__ import annotations

import argparse
from copy import deepcopy
import json
from pathlib import Path
import re
from typing import Any


MODEL_VERSION = "common-report-model.draft-0"
DATA_VERSION = "report-prepared-data.draft-0"
ID_PATTERN = re.compile(r"^[a-z][a-z0-9_-]{0,63}$")
FORMATS = {"number", "currency", "percent", "text", "date"}
TARGETS = {"responsive-html", "paginated", "spreadsheet", "embedded-app"}
VISUALIZATION_VERSION = "prepared-visualization.draft-0"
VISUAL_KINDS = {"bar", "line", "scatter", "histogram"}
REPORT_CONFIG_DEFAULTS = {
    "documentType": "report",
    "orientation": "landscape",
    "pageSize": "Letter",
    "sourceDisplay": "visible",
    "dateDisplay": "timestamp",
    "pdfName": "report.pdf",
}


class ModelError(ValueError):
    """A deterministic draft-model validation failure."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ModelError(message)


def require_id(value: Any, label: str) -> str:
    require(isinstance(value, str) and bool(ID_PATTERN.fullmatch(value)), f"{label} must be a stable lowercase id")
    return value


def require_object(value: Any, label: str) -> dict[str, Any]:
    require(isinstance(value, dict), f"{label} must be an object")
    return value


def require_array(value: Any, label: str) -> list[Any]:
    require(isinstance(value, list), f"{label} must be an array")
    return value


def require_text(value: Any, label: str) -> str:
    require(isinstance(value, str) and bool(value.strip()), f"{label} must be non-empty text")
    return value


def validate_prepared(prepared: dict[str, Any]) -> None:
    require(prepared.get("packageVersion") == DATA_VERSION, f"packageVersion must be {DATA_VERSION}")
    require_text(prepared.get("generatedAt"), "prepared.generatedAt")
    require_text(prepared.get("status"), "prepared.status")
    datasets = require_object(prepared.get("datasets"), "prepared.datasets")
    require(bool(datasets), "prepared.datasets must not be empty")
    for dataset_id, rows in datasets.items():
        require_id(dataset_id, "dataset id")
        rows = require_array(rows, f"dataset {dataset_id}")
        require(all(isinstance(row, dict) for row in rows), f"dataset {dataset_id} rows must be objects")

    sources = require_array(prepared.get("sources"), "prepared.sources")
    require(bool(sources), "prepared.sources must not be empty")
    source_ids: set[str] = set()
    for source in sources:
        source = require_object(source, "source")
        source_id = require_id(source.get("id"), "source id")
        require(source_id not in source_ids, f"duplicate source id: {source_id}")
        require_text(source.get("label"), f"source {source_id} label")
        require_text(source.get("path"), f"source {source_id} path")
        source_ids.add(source_id)

    measures = require_object(prepared.get("measures", {}), "prepared.measures")
    for measure_id, measure in measures.items():
        require_id(measure_id, "measure id")
        measure = require_object(measure, f"measure {measure_id}")
        dataset_id = require_id(measure.get("dataset"), f"measure {measure_id} dataset")
        require(dataset_id in datasets, f"measure {measure_id} references unknown dataset {dataset_id}")
        rows = datasets[dataset_id]
        require(len(rows) == 1, f"measure {measure_id} dataset {dataset_id} must contain exactly one evaluated row")
        field = require_text(measure.get("field"), f"measure {measure_id} field")
        require(field in rows[0], f"measure {measure_id} field {field} is missing from {dataset_id}")
        format_name = measure.get("format", "number")
        require(format_name in FORMATS - {"text", "date"}, f"measure {measure_id} format is unsupported")
        require_text(measure.get("label"), f"measure {measure_id} label")
        context = require_array(measure.get("evaluationContext", []), f"measure {measure_id} evaluationContext")
        values = require_object(prepared.get("parameterValues", {}), "prepared.parameterValues")
        missing = [name for name in context if name not in values]
        require(not missing, f"measure {measure_id} is missing parameter values: {', '.join(missing)}")


def selected_profile(definition: dict[str, Any], profile_id: str) -> dict[str, Any]:
    profiles = require_object(definition.get("profiles"), "definition.profiles")
    require(profile_id in profiles, f"unknown profile: {profile_id}")
    profile = require_object(profiles[profile_id], f"profile {profile_id}")
    require(profile.get("target") in TARGETS, f"profile {profile_id} has an unsupported target")
    require(profile.get("unsupported") in {"error", "omit-with-note", "static-fallback", "table-fallback", "host-action"},
            f"profile {profile_id} has an unsupported fallback policy")
    capabilities = require_array(profile.get("capabilities"), f"profile {profile_id} capabilities")
    require(all(isinstance(item, str) and item for item in capabilities), f"profile {profile_id} capabilities must be strings")
    return profile


def validate_requirements(block: dict[str, Any], profile: dict[str, Any]) -> None:
    required = require_array(block.get("requires", []), f"block {block.get('id', '?')} requires")
    capabilities = set(profile["capabilities"])
    missing = sorted(set(required) - capabilities)
    if missing:
        policy = profile["unsupported"]
        raise ModelError(
            f"block {block.get('id', '?')} requires unsupported capabilities for target "
            f"{profile['target']}: {', '.join(missing)} (policy: {policy})"
        )


def compile_artifact(
    definition: dict[str, Any],
    prepared: dict[str, Any],
    profile_id: str,
) -> dict[str, Any]:
    require(definition.get("modelVersion") == MODEL_VERSION, f"modelVersion must be {MODEL_VERSION}")
    require_id(definition.get("id"), "definition.id")
    title = require_text(definition.get("title"), "definition.title")
    description = require_text(definition.get("description"), "definition.description")
    validate_prepared(prepared)
    profile = selected_profile(definition, profile_id)

    datasets = deepcopy(prepared["datasets"])
    sources = deepcopy(prepared["sources"])
    source_ids = {source["id"] for source in sources}
    measures = prepared.get("measures", {})
    manifest_cards: list[dict[str, Any]] = []
    manifest_charts: list[dict[str, Any]] = []
    manifest_tables: list[dict[str, Any]] = []
    manifest_blocks: list[dict[str, Any]] = [
        {"id": "title", "type": "markdown", "body": f"# {title}"}
    ]
    used_blocks = {"title"}
    used_items: set[str] = set()

    for raw in require_array(definition.get("content"), "definition.content"):
        block = require_object(raw, "content block")
        block_id = require_id(block.get("id"), "block id")
        require(block_id not in used_blocks, f"duplicate block id: {block_id}")
        validate_requirements(block, profile)
        kind = block.get("kind")
        source_id = block.get("sourceId")
        if source_id is not None:
            require(source_id in source_ids, f"block {block_id} references unknown source {source_id}")

        if kind == "narrative":
            compiled: dict[str, Any] = {
                "id": block_id,
                "type": "markdown",
                "body": require_text(block.get("markdown"), f"block {block_id} markdown"),
            }
            if source_id:
                compiled["sourceId"] = source_id
            manifest_blocks.append(compiled)
        elif kind == "metrics":
            card_ids: list[str] = []
            for measure_id in require_array(block.get("measureIds"), f"block {block_id} measureIds"):
                require(measure_id in measures, f"block {block_id} references unknown measure {measure_id}")
                measure = measures[measure_id]
                card_id = require_id(f"{block_id}_{measure_id}"[:64], "card id")
                require(card_id not in used_items, f"duplicate item id: {card_id}")
                card: dict[str, Any] = {
                    "id": card_id,
                    "description": measure.get("description", measure["label"]),
                    "dataset": measure["dataset"],
                    "sourceId": source_id,
                    "metrics": [{
                        "label": measure["label"],
                        "field": measure["field"],
                        "format": measure.get("format", "number"),
                    }],
                }
                if measure.get("signed") is True:
                    card["metrics"][0]["signed"] = True
                manifest_cards.append(card)
                card_ids.append(card_id)
                used_items.add(card_id)
            require(bool(card_ids), f"block {block_id} must reference at least one measure")
            manifest_blocks.append({"id": block_id, "type": "metric-strip", "cardIds": card_ids})
        elif kind == "table":
            dataset_id = require_id(block.get("dataset"), f"table {block_id} dataset")
            require(dataset_id in datasets, f"table {block_id} references unknown dataset {dataset_id}")
            columns: list[dict[str, Any]] = []
            for raw_column in require_array(block.get("columns"), f"table {block_id} columns"):
                column = require_object(raw_column, f"table {block_id} column")
                field = require_text(column.get("field"), f"table {block_id} column field")
                require(all(field in row for row in datasets[dataset_id]), f"table {block_id} field {field} is not present in every row")
                compiled_column: dict[str, Any] = {"field": field, "label": require_text(column.get("label"), f"table {block_id} column label")}
                format_name = column.get("format")
                if format_name:
                    require(format_name in FORMATS, f"table {block_id} column {field} format is unsupported")
                    if format_name in {"text", "date"}:
                        compiled_column["type"] = format_name
                    else:
                        compiled_column["format"] = format_name
                if column.get("role"):
                    compiled_column["role"] = require_text(column["role"], f"table {block_id} column role")
                columns.append(compiled_column)
            require(bool(columns), f"table {block_id} must have columns")
            table: dict[str, Any] = {
                "id": block_id,
                "title": require_text(block.get("title"), f"table {block_id} title"),
                "dataset": dataset_id,
                "sourceId": source_id,
                "kind": block.get("tableKind", "standard"),
                "density": block.get("density", "spacious"),
                "layout": "full",
                "columns": columns,
            }
            if block.get("subtitle"):
                table["subtitle"] = require_text(block["subtitle"], f"table {block_id} subtitle")
                table["showDescription"] = True
            if block.get("initialSort"):
                sort = require_object(block["initialSort"], f"table {block_id} initialSort")
                field = require_text(sort.get("field"), f"table {block_id} sort field")
                require(field in {column["field"] for column in columns}, f"table {block_id} sort field must be displayed")
                require(sort.get("direction") in {"asc", "desc"}, f"table {block_id} sort direction must be asc or desc")
                table["defaultSort"] = {"field": field, "direction": sort["direction"]}
            manifest_tables.append(table)
            manifest_blocks.append({"id": block_id, "type": "table", "tableId": block_id})
            used_items.add(block_id)
        elif kind == "grouped-table":
            shared_columns = require_array(block.get("columns"), f"grouped table {block_id} columns")
            require(bool(shared_columns), f"grouped table {block_id} must have columns")
            groups = require_array(block.get("groups"), f"grouped table {block_id} groups")
            require(bool(groups), f"grouped table {block_id} must have explicit groups")
            for raw_group in groups:
                group = require_object(raw_group, f"grouped table {block_id} group")
                group_id = require_id(group.get("id"), f"grouped table {block_id} group id")
                group_title = require_text(group.get("title"), f"grouped table {block_id} group title")
                dataset_id = require_id(group.get("dataset"), f"grouped table {block_id} group {group_id} dataset")
                require(dataset_id in datasets, f"grouped table {block_id} group {group_id} references unknown dataset {dataset_id}")
                heading_id = require_id(f"{block_id}_{group_id}_heading"[:64], "group heading id")
                metric_id = require_id(f"{block_id}_{group_id}_subtotal"[:64], "group subtotal id")
                table_id = require_id(f"{block_id}_{group_id}_detail"[:64], "group detail id")
                for derived_id in (heading_id, metric_id, table_id):
                    require(derived_id not in used_blocks, f"duplicate derived block id: {derived_id}")

                heading: dict[str, Any] = {
                    "id": heading_id,
                    "type": "markdown",
                    "body": f"## {group_title}\n{group.get('description', '')}".strip(),
                    "keepTogether": True,
                }
                if source_id:
                    heading["sourceId"] = source_id
                manifest_blocks.append(heading)

                card_ids: list[str] = []
                for measure_id in require_array(group.get("measureIds"), f"grouped table {block_id} group {group_id} measureIds"):
                    require(measure_id in measures, f"grouped table {block_id} group {group_id} references unknown measure {measure_id}")
                    measure = measures[measure_id]
                    card_id = require_id(f"{metric_id}_{measure_id}"[:64], "group subtotal card id")
                    require(card_id not in used_items, f"duplicate item id: {card_id}")
                    manifest_cards.append({
                        "id": card_id,
                        "description": measure.get("description", measure["label"]),
                        "dataset": measure["dataset"],
                        "sourceId": source_id,
                        "metrics": [{
                            "label": measure["label"],
                            "field": measure["field"],
                            "format": measure.get("format", "number"),
                            **({"signed": True} if measure.get("signed") is True else {}),
                        }],
                    })
                    card_ids.append(card_id)
                    used_items.add(card_id)
                require(bool(card_ids), f"grouped table {block_id} group {group_id} needs prepared subtotal measures")
                manifest_blocks.append({"id": metric_id, "type": "metric-strip", "cardIds": card_ids, "keepTogether": True})

                compiled_columns: list[dict[str, Any]] = []
                for raw_column in shared_columns:
                    column = require_object(raw_column, f"grouped table {block_id} column")
                    field = require_text(column.get("field"), f"grouped table {block_id} column field")
                    require(all(field in row for row in datasets[dataset_id]),
                            f"grouped table {block_id} group {group_id} field {field} is not present in every row")
                    compiled_column: dict[str, Any] = {
                        "field": field,
                        "label": require_text(column.get("label"), f"grouped table {block_id} column label"),
                    }
                    format_name = column.get("format")
                    if format_name:
                        require(format_name in FORMATS, f"grouped table {block_id} column {field} format is unsupported")
                        compiled_column["type" if format_name in {"text", "date"} else "format"] = format_name
                    if column.get("role"):
                        compiled_column["role"] = require_text(column["role"], f"grouped table {block_id} column role")
                    compiled_columns.append(compiled_column)
                table: dict[str, Any] = {
                    "id": table_id,
                    "title": f"{group_title} detail",
                    "subtitle": require_text(group.get("subtotalLabel"), f"grouped table {block_id} group {group_id} subtotalLabel"),
                    "showDescription": True,
                    "dataset": dataset_id,
                    "sourceId": source_id,
                    "kind": block.get("tableKind", "standard"),
                    "density": block.get("density", "spacious"),
                    "layout": "full",
                    "columns": compiled_columns,
                }
                initial_sort = block.get("initialSort")
                if initial_sort:
                    sort = require_object(initial_sort, f"grouped table {block_id} initialSort")
                    field = require_text(sort.get("field"), f"grouped table {block_id} sort field")
                    require(field in {column["field"] for column in compiled_columns},
                            f"grouped table {block_id} sort field must be displayed")
                    require(sort.get("direction") in {"asc", "desc"}, f"grouped table {block_id} sort direction must be asc or desc")
                    table["defaultSort"] = {"field": field, "direction": sort["direction"]}
                manifest_tables.append(table)
                manifest_blocks.append({"id": table_id, "type": "table", "tableId": table_id})
                used_items.add(table_id)
                used_blocks.update({heading_id, metric_id, table_id})
        elif kind == "visualization":
            require(block.get("visualizationVersion") == VISUALIZATION_VERSION,
                    f"visualization {block_id} version must be {VISUALIZATION_VERSION}")
            forbidden = sorted(set(block) & {"transform", "transforms", "aggregate", "bin", "calculate", "window", "lookup"})
            require(not forbidden, f"visualization {block_id} contains renderer-side transforms: {', '.join(forbidden)}")
            visual_kind = block.get("visualKind")
            require(visual_kind in VISUAL_KINDS, f"visualization {block_id} kind must be one of: {', '.join(sorted(VISUAL_KINDS))}")
            dataset_id = require_id(block.get("dataset"), f"visualization {block_id} dataset")
            require(dataset_id in datasets, f"visualization {block_id} references unknown dataset {dataset_id}")
            rows = datasets[dataset_id]
            require(2 <= len(rows) <= (50 if visual_kind == "scatter" else 24),
                    f"visualization {block_id} has an unsupported prepared row count")
            require(block.get("nullPolicy") == "error", f"visualization {block_id} nullPolicy must be error in the bounded proof")
            require_text(block.get("textAlternative"), f"visualization {block_id} textAlternative")
            encoding = require_object(block.get("encoding"), f"visualization {block_id} encoding")
            require(set(encoding) == {"x", "y"}, f"visualization {block_id} supports exactly x and y encodings")
            x = require_object(encoding["x"], f"visualization {block_id} x encoding")
            y = require_object(encoding["y"], f"visualization {block_id} y encoding")
            x_field = require_text(x.get("field"), f"visualization {block_id} x field")
            y_field = require_text(y.get("field"), f"visualization {block_id} y field")
            require(all(x_field in row and y_field in row for row in rows),
                    f"visualization {block_id} encoding fields must be present in every prepared row")
            require(all(row[x_field] is not None and row[y_field] is not None for row in rows),
                    f"visualization {block_id} rejects null encoded values")
            require(all(isinstance(row[y_field], (int, float)) and not isinstance(row[y_field], bool) for row in rows),
                    f"visualization {block_id} y field must be numeric")
            if visual_kind == "scatter":
                require(all(isinstance(row[x_field], (int, float)) and not isinstance(row[x_field], bool) for row in rows),
                        f"visualization {block_id} scatter x field must be numeric")
            x_type = x.get("type")
            expected_x_type = "quantitative" if visual_kind == "scatter" else "nominal"
            require(x_type == expected_x_type,
                    f"visualization {block_id} x type must be {expected_x_type} for {visual_kind}")
            require(y.get("type") == "quantitative", f"visualization {block_id} y type must be quantitative")
            y_format = y.get("format", "number")
            require(y_format in FORMATS - {"text", "date"}, f"visualization {block_id} y format is unsupported")
            series = require_array(block.get("series"), f"visualization {block_id} series")
            require(len(series) == 1, f"visualization {block_id} supports exactly one prepared series")
            series_item = require_object(series[0], f"visualization {block_id} series item")
            require_id(series_item.get("id"), f"visualization {block_id} series id")
            require(series_item.get("valueField") == y_field,
                    f"visualization {block_id} series valueField must match encoding.y.field")
            require_text(series_item.get("label"), f"visualization {block_id} series label")
            scales = require_object(block.get("scales", {}), f"visualization {block_id} scales")
            unknown_scales = sorted(set(scales) - {"x", "y"})
            require(not unknown_scales, f"visualization {block_id} has unsupported scales: {', '.join(unknown_scales)}")
            for channel, scale in scales.items():
                scale = require_object(scale, f"visualization {block_id} {channel} scale")
                require(set(scale) <= {"zero"}, f"visualization {block_id} {channel} scale has unsupported properties")
                if "zero" in scale:
                    require(scale["zero"] is True, f"visualization {block_id} only supports zero-based scales")
            alternative = require_object(block.get("tableAlternative"), f"visualization {block_id} tableAlternative")
            require(alternative.get("dataset") == dataset_id,
                    f"visualization {block_id} tableAlternative must use the same prepared dataset")
            alternative_fields = require_array(alternative.get("fields"), f"visualization {block_id} tableAlternative fields")
            require(alternative_fields == [x_field, y_field],
                    f"visualization {block_id} tableAlternative must expose x and y fields in order")
            chart_type = {"bar": "bar", "line": "line", "scatter": "scatter", "histogram": "bar"}[visual_kind]
            chart: dict[str, Any] = {
                "id": block_id,
                "title": require_text(block.get("title"), f"visualization {block_id} title"),
                "subtitle": require_text(block.get("textAlternative"), f"visualization {block_id} textAlternative"),
                "showDescription": True,
                "type": chart_type,
                "dataset": dataset_id,
                "sourceId": source_id,
                "intent": "distribution" if visual_kind == "histogram" else "relationship" if visual_kind == "scatter" else "trend" if visual_kind == "line" else "comparison",
                "encodings": {
                    "x": {"field": x_field, "type": x_type, "label": require_text(x.get("label"), f"visualization {block_id} x label")},
                    "y": {"field": y_field, "type": "quantitative", "format": y_format, "label": require_text(y.get("label"), f"visualization {block_id} y label")},
                },
                "valueFormat": y_format,
                "layout": "full",
                "maxRows": 50 if visual_kind == "scatter" else 24,
            }
            manifest_charts.append(chart)
            manifest_blocks.append({"id": block_id, "type": "chart", "chartId": block_id})
            used_items.add(block_id)
        else:
            raise ModelError(f"block {block_id} has unsupported kind: {kind}")

        used_blocks.add(block_id)

    require(len(manifest_blocks) > 1, "definition.content must not be empty")
    config = deepcopy(REPORT_CONFIG_DEFAULTS)
    config.update(profile.get("artifactReportConfig", {}))
    require(config["orientation"] in {"portrait", "landscape"}, "artifactReportConfig orientation is unsupported")
    require(config["pageSize"] in {"Letter", "Legal", "A4"}, "artifactReportConfig pageSize is unsupported")

    compact_sources = [
        {key: source[key] for key in ("id", "label", "path") if key in source}
        for source in sources
    ]
    artifact: dict[str, Any] = {
        "surface": "report",
        "reportConfig": config,
        "manifest": {
            "version": 1,
            "surface": "report",
            "title": title,
            "description": description,
            "generatedAt": prepared["generatedAt"],
            "cards": manifest_cards,
            "charts": manifest_charts,
            "tables": manifest_tables,
            "sources": compact_sources,
            "blocks": manifest_blocks,
        },
        "snapshot": {
            "version": 1,
            "generatedAt": prepared["generatedAt"],
            "status": prepared["status"],
            "datasets": datasets,
        },
        "sources": sources,
    }
    if prepared.get("evidence") is not None:
        artifact["evidence"] = deepcopy(prepared["evidence"])
    return artifact


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    require(isinstance(value, dict), f"{path} must contain a JSON object")
    return value


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--definition", required=True)
    parser.add_argument("--prepared-data", required=True)
    parser.add_argument("--profile", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    try:
        artifact = compile_artifact(
            load_json(Path(args.definition)),
            load_json(Path(args.prepared_data)),
            args.profile,
        )
    except (OSError, json.JSONDecodeError, ModelError) as exc:
        parser.error(str(exc))
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(artifact, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

