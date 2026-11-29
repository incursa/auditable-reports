#!/usr/bin/env python3
"""Generate the deterministic synthetic delivery-operations proof fixture."""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
REGIONS = [
    ("north", "North region", "Jordan Lee", 0),
    ("south", "South region", "Casey Morgan", 1),
    ("central", "Central region", "Riley Patel", 2),
    ("west", "West region", "Avery Chen", 3),
]
STATUSES = ["On track", "Watch", "At risk", "On track", "On track", "Watch"]


def rows_for(region_id: str, region_title: str, owner: str, region_index: int) -> list[dict]:
    rows = []
    for index in range(1, 29):
        budget = 145_000 + region_index * 17_500 + index * 8_250
        variance_rate = (-0.025, 0.0, 0.018, 0.042, 0.067, 0.011)[(index + region_index) % 6]
        variance = round(budget * variance_rate)
        forecast = budget + variance
        completion = min(96, 18 + index * 2 + region_index * 3)
        status = STATUSES[(index + region_index) % len(STATUSES)]
        rows.append({
            "project_id": f"{region_id.upper()}-{index:03d}",
            "project": f"{region_title} delivery initiative {index:02d}",
            "owner": owner if index % 4 else [item[2] for item in REGIONS][(region_index + 1) % 4],
            "status": status,
            "budget": budget,
            "forecast": forecast,
            "variance": variance,
            "completion_percent": completion / 100,
            "target_date": f"2027-{((index + region_index) % 6) + 1:02d}-{((index * 3) % 25) + 1:02d}",
        })
    return rows


def main() -> None:
    datasets: dict[str, list[dict]] = {}
    measures: dict[str, dict] = {}
    groups = []
    regional_summary = []
    total_budget = total_forecast = total_variance = 0

    for region_id, region_title, owner, region_index in REGIONS:
        detail = rows_for(region_id, region_title, owner, region_index)
        budget = sum(row["budget"] for row in detail)
        forecast = sum(row["forecast"] for row in detail)
        variance = sum(row["variance"] for row in detail)
        at_risk = sum(row["status"] == "At risk" for row in detail)
        summary_id = f"{region_id}_summary"
        detail_id = f"{region_id}_projects"
        datasets[detail_id] = detail
        datasets[summary_id] = [{
            "budget": budget,
            "forecast": forecast,
            "variance": variance,
            "project_count": len(detail),
            "at_risk_count": at_risk,
        }]
        regional_summary.append({
            "region": region_title,
            "budget": budget,
            "forecast": forecast,
            "variance": variance,
            "at_risk_count": at_risk,
        })
        for suffix, field, label, format_name, signed in [
            ("budget", "budget", "Group budget", "currency", False),
            ("forecast", "forecast", "Group forecast", "currency", False),
            ("variance", "variance", "Group variance", "currency", True),
            ("projects", "project_count", "Projects", "number", False),
            ("at_risk", "at_risk_count", "At risk", "number", False),
        ]:
            measure_id = f"{region_id}_{suffix}"
            measures[measure_id] = {
                "dataset": summary_id,
                "field": field,
                "label": label,
                "format": format_name,
                "description": f"Prepared {region_title.lower()} {label.lower()}.",
                "evaluationContext": ["as_of_date", "portfolio"],
                **({"signed": True} if signed else {}),
            }
        groups.append({
            "id": region_id,
            "title": region_title,
            "description": f"Prepared delivery detail for {region_title.lower()}, grouped by the logical report rather than by the renderer.",
            "dataset": detail_id,
            "measureIds": [f"{region_id}_budget", f"{region_id}_forecast", f"{region_id}_variance", f"{region_id}_projects", f"{region_id}_at_risk"],
            "subtotalLabel": f"Prepared {region_title.lower()} subtotal values appear above this growing detail table.",
        })
        total_budget += budget
        total_forecast += forecast
        total_variance += variance

    datasets["portfolio_summary"] = [{
        "budget": total_budget,
        "forecast": total_forecast,
        "variance": total_variance,
        "project_count": sum(len(datasets[f"{region[0]}_projects"]) for region in REGIONS),
        "at_risk_count": sum(row["at_risk_count"] for row in regional_summary),
    }]
    datasets["regional_summary"] = regional_summary
    for measure_id, field, label, format_name, signed in [
        ("portfolio_budget", "budget", "Portfolio budget", "currency", False),
        ("portfolio_forecast", "forecast", "Portfolio forecast", "currency", False),
        ("portfolio_variance", "variance", "Portfolio variance", "currency", True),
        ("portfolio_projects", "project_count", "Projects", "number", False),
        ("portfolio_at_risk", "at_risk_count", "At risk", "number", False),
    ]:
        measures[measure_id] = {
            "dataset": "portfolio_summary",
            "field": field,
            "label": label,
            "format": format_name,
            "description": f"Prepared {label.lower()}.",
            "evaluationContext": ["as_of_date", "portfolio"],
            **({"signed": True} if signed else {}),
        }

    prepared = {
        "packageVersion": "report-prepared-data.draft-0",
        "generatedAt": "2026-11-28T20:00:00Z",
        "status": "complete",
        "parameterValues": {
            "as_of_date": "2026-11-28",
            "portfolio": "Synthetic national delivery portfolio",
        },
        "datasets": datasets,
        "measures": measures,
        "sources": [{
            "id": "delivery_snapshot",
            "label": "Reviewed synthetic delivery operations snapshot",
            "path": "prepared-data.json",
            "cutoff": "2026-11-28",
            "description": "Deterministic synthetic fixture generated by generate_fixture.py; no production claims.",
        }],
    }

    definition = {
        "modelVersion": "common-report-model.draft-0",
        "id": "delivery_operations_review",
        "title": "Delivery Operations Review",
        "description": "Synthetic multi-region delivery portfolio proving shared content with responsive and paginated profiles.",
        "content": [
            {
                "id": "executive_summary",
                "kind": "narrative",
                "markdown": "## Executive Summary\nThis synthetic portfolio contains 112 prepared project rows across four regions. The forecast and variance values below are saved results, not renderer calculations. The proof intentionally stresses growing tables, group boundaries, prepared subtotals, responsive table overflow, and physical pagination.",
                "sourceId": "delivery_snapshot",
                "requires": ["content.narrative"],
            },
            {
                "id": "portfolio_metrics",
                "kind": "metrics",
                "measureIds": ["portfolio_budget", "portfolio_forecast", "portfolio_variance", "portfolio_projects", "portfolio_at_risk"],
                "sourceId": "delivery_snapshot",
                "requires": ["content.metrics"],
            },
            {
                "id": "regional_variance",
                "kind": "visualization",
                "visualizationVersion": "prepared-visualization.draft-0",
                "visualKind": "bar",
                "title": "Prepared variance by region",
                "textAlternative": "The chart compares the four saved regional variance values; exact values remain in the semantic table.",
                "dataset": "regional_summary",
                "sourceId": "delivery_snapshot",
                "nullPolicy": "error",
                "encoding": {
                    "x": {"field": "region", "type": "nominal", "label": "Region"},
                    "y": {"field": "variance", "type": "quantitative", "label": "Variance", "format": "currency", "unit": "USD"},
                },
                "series": [{"id": "variance", "label": "Variance", "valueField": "variance"}],
                "scales": {"y": {"zero": True}},
                "tableAlternative": {"dataset": "regional_summary", "fields": ["region", "variance"]},
                "requires": ["visual.bar", "visual.table-alternative"],
            },
            {
                "id": "portfolio_detail_intro",
                "kind": "narrative",
                "markdown": "## Regional Detail\nEach region is an explicit logical group. Its subtotal cards bind to a prepared one-row summary dataset, followed by a 28-row detail dataset. Paginated output may split an oversize group but must repeat the table header and preserve running page content.",
                "sourceId": "delivery_snapshot",
                "requires": ["content.narrative"],
            },
            {
                "id": "regional_projects",
                "kind": "grouped-table",
                "sourceId": "delivery_snapshot",
                "columns": [
                    {"field": "project_id", "label": "Project", "format": "text", "role": "item"},
                    {"field": "project", "label": "Initiative", "format": "text", "role": "narrative"},
                    {"field": "owner", "label": "Owner", "format": "text", "role": "owner"},
                    {"field": "status", "label": "Status", "format": "text", "role": "status"},
                    {"field": "budget", "label": "Budget", "format": "currency", "role": "amount"},
                    {"field": "forecast", "label": "Forecast", "format": "currency", "role": "amount"},
                    {"field": "variance", "label": "Variance", "format": "currency", "role": "amount"},
                    {"field": "completion_percent", "label": "Complete", "format": "percent"},
                ],
                "initialSort": {"field": "project_id", "direction": "asc"},
                "groups": groups,
                "requires": ["table.basic", "table.grouping", "table.prepared-subtotals"],
            },
            {
                "id": "method_and_limitations",
                "kind": "narrative",
                "markdown": "## Method and Limitations\nAll content is synthetic. The current artifact has no first-class dynamic group region, so the bounded lowering expands four explicit group sections. This proves data/content reuse and target profiles without freezing new canonical artifact semantics. Excel and embedded profiles are specified but not rendered by this proof.",
                "sourceId": "delivery_snapshot",
                "requires": ["content.narrative"],
            },
        ],
        "profiles": {
            "responsive": {
                "target": "responsive-html",
                "unsupported": "error",
                "capabilities": ["content.narrative", "content.metrics", "table.basic", "table.grouping", "table.prepared-subtotals", "visual.bar", "visual.table-alternative"],
                "viewport": {"minimumWidthPx": 390},
                "tables": {"wideBehavior": "horizontal-scroll", "stickyHeader": True, "groupContext": "inline"},
                "artifactReportConfig": {"orientation": "landscape", "pageSize": "Letter"},
            },
            "paginated": {
                "target": "paginated",
                "unsupported": "error",
                "capabilities": ["content.narrative", "content.metrics", "table.basic", "table.grouping", "table.prepared-subtotals", "visual.bar", "visual.table-alternative", "pagination.running-content"],
                "page": {"size": "Letter", "orientation": "landscape"},
                "runningContent": {"header": "report-title", "footer": "as-of-and-page-number"},
                "tables": {"repeatHeader": True, "keepGroup": "if-possible", "oversizeGroup": "split-with-repeated-header", "horizontalOverflow": "error"},
                "artifactReportConfig": {"orientation": "landscape", "pageSize": "Letter", "pdfName": "delivery-operations-review.pdf"},
            },
            "spreadsheet": {
                "target": "spreadsheet",
                "unsupported": "table-fallback",
                "capabilities": ["content.narrative", "content.metrics", "table.basic", "table.grouping", "table.prepared-subtotals", "visual.table-alternative"],
                "sheets": {"summary": "Summary", "detailPattern": "{group}", "sources": "Sources"},
            },
            "embedded": {
                "target": "embedded-app",
                "unsupported": "host-action",
                "capabilities": ["content.narrative", "content.metrics", "table.basic", "table.grouping", "table.prepared-subtotals", "visual.bar", "visual.table-alternative"],
                "host": {"sourceAction": "open-source-record", "layout": "responsive"},
            },
        },
    }

    (ROOT / "prepared-data.json").write_text(json.dumps(prepared, indent=2) + "\n", encoding="utf-8")
    (ROOT / "definition.json").write_text(json.dumps(definition, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
