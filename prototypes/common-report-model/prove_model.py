#!/usr/bin/env python3
"""Bounded draft common-report-model proof; not a production compiler."""

from __future__ import annotations

import argparse
from copy import deepcopy
from decimal import Decimal, InvalidOperation
import json
import math
from pathlib import Path
import re
from typing import Any, Callable


MODEL_VERSION = "common-report-model.draft-0"
DATA_VERSION = "report-prepared-data.draft-0"
ID_PATTERN = re.compile(r"^[a-z][a-z0-9_-]{0,63}$")
FORMATS = {"number", "currency", "percent", "text", "date"}
TARGETS = {"responsive-html", "paginated", "spreadsheet", "embedded-app"}
QUALIFIED_TARGETS = {"responsive-html", "paginated"}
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
MAX_INPUT_BYTES = 4 * 1024 * 1024
MAX_OUTPUT_BYTES = 16 * 1024 * 1024
MAX_JSON_DEPTH = 32
MAX_DATASETS = 128
MAX_ROWS_PER_DATASET = 10_000
MAX_TOTAL_ROWS = 50_000
MAX_FIELDS_PER_ROW = 256
MAX_CONTENT_BLOCKS = 256
MAX_STRING_LENGTH = 64_000
JS_SAFE_INTEGER = 9_007_199_254_740_991
MARKDOWN_LINK = re.compile(r"\]\(([^)]+)\)")
RAW_HTML = re.compile(r"<\s*/?\s*[A-Za-z!][^>]*>")
URI_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")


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
    require(len(value) <= MAX_STRING_LENGTH, f"{label} exceeds the string length limit of {MAX_STRING_LENGTH}")
    return value


def check_cancelled(cancelled: Callable[[], bool] | None) -> None:
    if cancelled is not None and cancelled():
        raise ModelError("compilation cancelled")


def json_depth(value: Any, depth: int = 0) -> int:
    require(depth <= MAX_JSON_DEPTH, f"JSON nesting exceeds the limit of {MAX_JSON_DEPTH}")
    if isinstance(value, dict):
        return max((json_depth(item, depth + 1) for item in value.values()), default=depth)
    if isinstance(value, list):
        return max((json_depth(item, depth + 1) for item in value), default=depth)
    return depth


def require_safe_path(value: Any, label: str) -> str:
    path = require_text(value, label)
    normalized = path.replace("\\", "/")
    require(not Path(path).is_absolute(), f"{label} must be a confined relative path")
    require(not URI_SCHEME.match(path), f"{label} must not use a URI scheme")
    require(".." not in normalized.split("/"), f"{label} must not traverse parent directories")
    return path


def require_safe_markdown(value: Any, label: str) -> str:
    markdown = require_text(value, label)
    require(not RAW_HTML.search(markdown), f"{label} contains raw HTML")
    for target in MARKDOWN_LINK.findall(markdown):
        clean = target.strip().strip("<>").split(maxsplit=1)[0]
        require(not URI_SCHEME.match(clean), f"{label} contains a non-relative link")
        require(".." not in clean.replace("\\", "/").split("/"), f"{label} link escapes its relative root")
    return markdown


def scalar_kind(value: Any, label: str) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        require(abs(value) <= JS_SAFE_INTEGER, f"{label} integer exceeds the exact cross-target range")
        return "integer"
    if isinstance(value, float):
        require(math.isfinite(value), f"{label} numeric value must be finite")
        return "number"
    if isinstance(value, str):
        require(len(value) <= MAX_STRING_LENGTH, f"{label} exceeds the string length limit of {MAX_STRING_LENGTH}")
        return "string"
    raise ModelError(f"{label} must be a scalar JSON value")


def validate_dataset(
    dataset_id: str,
    rows: list[Any],
    cancelled: Callable[[], bool] | None = None,
) -> set[str]:
    require(len(rows) <= MAX_ROWS_PER_DATASET,
            f"dataset {dataset_id} exceeds the row limit of {MAX_ROWS_PER_DATASET}")
    fields: set[str] | None = None
    kinds: dict[str, set[str]] = {}
    for index, raw_row in enumerate(rows):
        if index % 256 == 0:
            check_cancelled(cancelled)
        row = require_object(raw_row, f"dataset {dataset_id} row {index}")
        require(len(row) <= MAX_FIELDS_PER_ROW,
                f"dataset {dataset_id} row {index} exceeds the field limit of {MAX_FIELDS_PER_ROW}")
        row_fields = set(row)
        require(all(isinstance(field, str) and bool(field) for field in row_fields),
                f"dataset {dataset_id} row {index} field names must be non-empty strings")
        if fields is None:
            fields = row_fields
        else:
            require(row_fields == fields, f"dataset {dataset_id} rows must have the same field set")
        for field, value in row.items():
            kind = scalar_kind(value, f"dataset {dataset_id} row {index} field {field}")
            if kind != "null":
                kinds.setdefault(field, set()).add(kind)
    for field, observed in kinds.items():
        numeric = observed <= {"integer", "number"}
        require(len(observed) <= 1 or numeric,
                f"dataset {dataset_id} field {field} mixes incompatible scalar kinds: {', '.join(sorted(observed))}")
    return fields or set()


def validate_display_format(rows: list[dict[str, Any]], field: str, format_name: str, label: str) -> None:
    kinds = {scalar_kind(row[field], f"{label} value") for row in rows if row[field] is not None}
    if format_name in {"number", "currency", "percent"}:
        require(kinds <= {"integer", "number"}, f"{label} format {format_name} requires numeric values")
    elif format_name == "text":
        require(kinds <= {"string"}, f"{label} format text requires string values")
    elif format_name == "date":
        require(kinds <= {"string"}, f"{label} format date requires prepared string values in this proof")


def validate_prepared(prepared: dict[str, Any], cancelled: Callable[[], bool] | None = None) -> dict[str, set[str]]:
    json_depth(prepared)
    require(prepared.get("packageVersion") == DATA_VERSION, f"packageVersion must be {DATA_VERSION}")
    require_text(prepared.get("generatedAt"), "prepared.generatedAt")
    require_text(prepared.get("status"), "prepared.status")
    datasets = require_object(prepared.get("datasets"), "prepared.datasets")
    require(bool(datasets), "prepared.datasets must not be empty")
    require(len(datasets) <= MAX_DATASETS, f"prepared.datasets exceeds the dataset limit of {MAX_DATASETS}")
    dataset_fields: dict[str, set[str]] = {}
    total_rows = 0
    for dataset_id, rows in datasets.items():
        check_cancelled(cancelled)
        require_id(dataset_id, "dataset id")
        rows = require_array(rows, f"dataset {dataset_id}")
        total_rows += len(rows)
        require(total_rows <= MAX_TOTAL_ROWS, f"prepared datasets exceed the total row limit of {MAX_TOTAL_ROWS}")
        dataset_fields[dataset_id] = validate_dataset(dataset_id, rows, cancelled)

    sources = require_array(prepared.get("sources"), "prepared.sources")
    require(bool(sources), "prepared.sources must not be empty")
    source_ids: set[str] = set()
    for source in sources:
        source = require_object(source, "source")
        source_id = require_id(source.get("id"), "source id")
        require(source_id not in source_ids, f"duplicate source id: {source_id}")
        require_text(source.get("label"), f"source {source_id} label")
        require_safe_path(source.get("path"), f"source {source_id} path")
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
        require(scalar_kind(rows[0][field], f"measure {measure_id} value") in {"integer", "number"},
                f"measure {measure_id} field {field} must be numeric")
        format_name = measure.get("format", "number")
        require(isinstance(format_name, str) and format_name in FORMATS - {"text", "date"},
                f"measure {measure_id} format is unsupported")
        require_text(measure.get("label"), f"measure {measure_id} label")
        context = require_array(measure.get("evaluationContext", []), f"measure {measure_id} evaluationContext")
        values = require_object(prepared.get("parameterValues", {}), "prepared.parameterValues")
        missing = [name for name in context if name not in values]
        require(not missing, f"measure {measure_id} is missing parameter values: {', '.join(missing)}")
    parameter_values = require_object(prepared.get("parameterValues", {}), "prepared.parameterValues")
    for parameter_id, value in parameter_values.items():
        require_id(parameter_id, "parameter id")
        scalar_kind(value, f"parameter {parameter_id}")
    return dataset_fields


def selected_profile(definition: dict[str, Any], profile_id: str) -> dict[str, Any]:
    profiles = require_object(definition.get("profiles"), "definition.profiles")
    require(profile_id in profiles, f"unknown profile: {profile_id}")
    profile = require_object(profiles[profile_id], f"profile {profile_id}")
    require(profile.get("target") in TARGETS, f"profile {profile_id} has an unsupported target")
    require(profile.get("target") in QUALIFIED_TARGETS,
            f"profile {profile_id} target {profile.get('target')} is planned but not supported by this proof")
    require(profile.get("unsupported") in {"error", "omit-with-note", "static-fallback", "table-fallback", "host-action"},
            f"profile {profile_id} has an unsupported fallback policy")
    require(profile.get("unsupported") == "error",
            f"profile {profile_id} fallback policy {profile.get('unsupported')} is declared but not implemented by this proof")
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


def validate_emitted_artifact(artifact: dict[str, Any]) -> None:
    manifest = require_object(artifact.get("manifest"), "artifact.manifest")
    cards = require_array(manifest.get("cards"), "artifact.manifest.cards")
    charts = require_array(manifest.get("charts"), "artifact.manifest.charts")
    tables = require_array(manifest.get("tables"), "artifact.manifest.tables")
    blocks = require_array(manifest.get("blocks"), "artifact.manifest.blocks")
    sources = require_array(manifest.get("sources"), "artifact.manifest.sources")
    ids_by_kind = {
        "card": {item["id"] for item in cards},
        "chart": {item["id"] for item in charts},
        "table": {item["id"] for item in tables},
        "source": {item["id"] for item in sources},
    }
    for kind, values in ids_by_kind.items():
        expected = len({"card": cards, "chart": charts, "table": tables, "source": sources}[kind])
        require(len(values) == expected, f"emitted artifact has duplicate {kind} ids")
    for block in blocks:
        block_type = block.get("type")
        if block_type == "metric-strip":
            missing = sorted(set(block.get("cardIds", [])) - ids_by_kind["card"])
            require(not missing, f"emitted metric block {block.get('id')} references missing cards: {', '.join(missing)}")
        elif block_type == "chart":
            require(block.get("chartId") in ids_by_kind["chart"],
                    f"emitted chart block {block.get('id')} references a missing chart")
        elif block_type == "table":
            require(block.get("tableId") in ids_by_kind["table"],
                    f"emitted table block {block.get('id')} references a missing table")
    top_sources = require_array(artifact.get("sources"), "artifact.sources")
    require({item["id"] for item in top_sources} == ids_by_kind["source"],
            "emitted manifest and top-level source ids must match")
    for kind, items in (("card", cards), ("chart", charts), ("table", tables)):
        for item in items:
            source_id = item.get("sourceId")
            require(isinstance(source_id, str) and source_id in ids_by_kind["source"],
                    f"emitted {kind} {item.get('id', '?')} must reference a known source")


def compile_artifact(
    definition: dict[str, Any],
    prepared: dict[str, Any],
    profile_id: str,
    cancelled: Callable[[], bool] | None = None,
) -> dict[str, Any]:
    json_depth(definition)
    check_cancelled(cancelled)
    require(definition.get("modelVersion") == MODEL_VERSION, f"modelVersion must be {MODEL_VERSION}")
    require_id(definition.get("id"), "definition.id")
    title = require_text(definition.get("title"), "definition.title")
    description = require_text(definition.get("description"), "definition.description")
    dataset_fields = validate_prepared(prepared, cancelled)
    profile = selected_profile(definition, profile_id)

    content = require_array(definition.get("content"), "definition.content")
    require(len(content) <= MAX_CONTENT_BLOCKS,
            f"definition.content exceeds the block limit of {MAX_CONTENT_BLOCKS}")
    authored_block_ids: set[str] = set()
    for raw in content:
        block = require_object(raw, "content block")
        block_id = require_id(block.get("id"), "block id")
        require(block_id != "title", "block id collides with reserved block id: title")
        require(block_id not in authored_block_ids, f"duplicate block id: {block_id}")
        authored_block_ids.add(block_id)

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

    for raw in content:
        check_cancelled(cancelled)
        block = require_object(raw, "content block")
        block_id = require_id(block.get("id"), "block id")
        require(block_id not in used_blocks, f"duplicate block id: {block_id}")
        validate_requirements(block, profile)
        kind = block.get("kind")
        source_id = block.get("sourceId")
        if source_id is not None:
            require_id(source_id, f"block {block_id} sourceId")
            require(source_id in source_ids, f"block {block_id} references unknown source {source_id}")
        if kind in {"metrics", "table", "grouped-table", "visualization"}:
            require(source_id is not None, f"block {block_id} kind {kind} requires sourceId")

        if kind == "narrative":
            compiled: dict[str, Any] = {
                "id": block_id,
                "type": "markdown",
                "body": require_safe_markdown(block.get("markdown"), f"block {block_id} markdown"),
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
                require(card_id not in authored_block_ids, f"derived item id collides with authored block id: {card_id}")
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
            require(bool(dataset_fields[dataset_id]),
                    f"table {block_id} cannot validate field bindings for empty dataset {dataset_id} without an owner-approved schema")
            columns: list[dict[str, Any]] = []
            for raw_column in require_array(block.get("columns"), f"table {block_id} columns"):
                column = require_object(raw_column, f"table {block_id} column")
                field = require_text(column.get("field"), f"table {block_id} column field")
                require(all(field in row for row in datasets[dataset_id]), f"table {block_id} field {field} is not present in every row")
                compiled_column: dict[str, Any] = {"field": field, "label": require_text(column.get("label"), f"table {block_id} column label")}
                format_name = column.get("format")
                if format_name:
                    require(isinstance(format_name, str) and format_name in FORMATS,
                            f"table {block_id} column {field} format is unsupported")
                    validate_display_format(datasets[dataset_id], field, format_name,
                                            f"table {block_id} column {field}")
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
                require(bool(dataset_fields[dataset_id]),
                        f"grouped table {block_id} group {group_id} cannot validate field bindings for empty dataset {dataset_id} without an owner-approved schema")
                heading_id = require_id(f"{block_id}_{group_id}_heading"[:64], "group heading id")
                metric_id = require_id(f"{block_id}_{group_id}_subtotal"[:64], "group subtotal id")
                table_id = require_id(f"{block_id}_{group_id}_detail"[:64], "group detail id")
                for derived_id in (heading_id, metric_id, table_id):
                    require(derived_id not in used_blocks, f"duplicate derived block id: {derived_id}")
                    require(derived_id not in authored_block_ids,
                            f"derived block id collides with authored block id: {derived_id}")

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
                    require(card_id not in authored_block_ids,
                            f"derived item id collides with authored block id: {card_id}")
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
                        require(isinstance(format_name, str) and format_name in FORMATS,
                                f"grouped table {block_id} column {field} format is unsupported")
                        validate_display_format(datasets[dataset_id], field, format_name,
                                                f"grouped table {block_id} column {field}")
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
            require(isinstance(y_format, str) and y_format in FORMATS - {"text", "date"},
                    f"visualization {block_id} y format is unsupported")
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
            alternative_id = require_id(f"{block_id}_table"[:64], "visualization table alternative id")
            require(alternative_id not in authored_block_ids,
                    f"derived table alternative id collides with authored block id: {alternative_id}")
            require(alternative_id not in used_blocks, f"duplicate derived block id: {alternative_id}")
            require(alternative_id not in used_items, f"duplicate item id: {alternative_id}")
            require(block_id not in used_items, f"duplicate item id: {block_id}")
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
            manifest_tables.append({
                "id": alternative_id,
                "title": f"{chart['title']} exact data",
                "subtitle": "Prepared values used by the visualization.",
                "showDescription": True,
                "dataset": dataset_id,
                "sourceId": source_id,
                "kind": "standard",
                "density": "compact",
                "layout": "full",
                "columns": [
                    {"field": x_field, "label": x["label"], **({"type": "text"} if x_type == "nominal" else {"format": "number"})},
                    {"field": y_field, "label": y["label"], "format": y_format},
                ],
            })
            manifest_blocks.append({
                "id": alternative_id,
                "type": "table",
                "tableId": alternative_id,
            })
            used_blocks.add(alternative_id)
            used_items.update({block_id, alternative_id})
        else:
            raise ModelError(f"block {block_id} has unsupported kind: {kind}")

        used_blocks.add(block_id)

    require(len(manifest_blocks) > 1, "definition.content must not be empty")
    config = deepcopy(REPORT_CONFIG_DEFAULTS)
    profile_config = require_object(profile.get("artifactReportConfig", {}), "profile artifactReportConfig")
    require(set(profile_config) <= set(REPORT_CONFIG_DEFAULTS),
            "artifactReportConfig contains unsupported properties")
    config.update(profile_config)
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
    validate_emitted_artifact(artifact)
    return artifact


def parse_exact_float(token: str) -> float:
    try:
        exact = Decimal(token)
        converted = float(exact)
    except (InvalidOperation, OverflowError, ValueError) as exc:
        raise ModelError(f"invalid decimal literal: {token}") from exc
    require(math.isfinite(converted), f"numeric literal must be finite: {token}")
    require(Decimal(repr(converted)) == exact,
            f"numeric literal cannot be represented exactly by the current artifact contract: {token}")
    return converted


def reject_nonfinite_constant(token: str) -> Any:
    raise ModelError(f"numeric literal must be finite: {token}")


def load_json(path: Path) -> dict[str, Any]:
    size = path.stat().st_size
    require(size <= MAX_INPUT_BYTES, f"{path} exceeds the input byte limit of {MAX_INPUT_BYTES}")
    value = json.loads(
        path.read_text(encoding="utf-8"),
        parse_float=parse_exact_float,
        parse_constant=reject_nonfinite_constant,
    )
    require(isinstance(value, dict), f"{path} must contain a JSON object")
    json_depth(value)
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
        output = Path(args.output)
        serialized = json.dumps(artifact, indent=2, ensure_ascii=False) + "\n"
        output_size = len(serialized.encode("utf-8"))
        require(output_size <= MAX_OUTPUT_BYTES, f"artifact exceeds the output byte limit of {MAX_OUTPUT_BYTES}")
        output.parent.mkdir(parents=True, exist_ok=True)
        temporary = output.with_name(f"{output.name}.tmp")
        temporary.write_text(serialized, encoding="utf-8")
        temporary.replace(output)
    except (OSError, json.JSONDecodeError, ModelError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

