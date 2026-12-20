from __future__ import annotations

import json
from pathlib import Path

import pytest

from fasthep_render.reports.schema_validation import (
    prepare_schema_validation_context,
    run_schema_validation_render,
)


def test_schema_validation_context_derives_counts_ratios_and_details() -> None:
    context = prepare_schema_validation_context(
        {"mc": _comparison()},
        labels={
            "mc": {
                "label": "MC",
                "name": "CompareMCSchemas",
                "reference_label": "Legacy MC",
                "target_label": "FAST-HEP MC",
            }
        },
    )

    comparison = context["comparisons"][0]
    assert comparison["label"] == "MC"
    assert comparison["name"] == "CompareMCSchemas"
    assert comparison["reference_label"] == "Legacy MC"
    assert comparison["target_label"] == "FAST-HEP MC"
    assert comparison["counts"] == {
        "reference": 5,
        "target": 5,
        "common": 3,
        "compatible": 1,
        "incompatible": 2,
        "only_in_reference": 2,
        "only_in_target": 2,
    }
    assert comparison["ratios"]["common_over_reference"]["label"] == "60.0%"
    assert comparison["ratios"]["compatible_over_common"]["label"] == "33.3%"
    assert comparison["only_in_reference"] == ["legacy_only_a", "legacy_only_b"]
    assert comparison["only_in_target"] == ["fasthep_only_a", "fasthep_only_b"]
    assert comparison["incompatible_fields"] == [
        {
            "field": "shape_diff",
            "reference_shape": "scalar",
            "target_shape": "jagged",
        },
        {
            "field": "type_diff",
            "reference_type": "int32",
            "target_type": "float",
        },
    ]


def test_schema_validation_context_handles_zero_denominators() -> None:
    context = prepare_schema_validation_context({"data": _empty_comparison()})
    comparison = context["comparisons"][0]

    assert comparison["ratios"]["common_over_reference"]["label"] == "n/a"
    assert comparison["ratios"]["compatible_over_common"]["label"] == "n/a"
    assert comparison["counts"]["incompatible"] == 0


def test_schema_validation_render_writes_markdown_html_and_manifest_metadata(
    tmp_path: Path,
) -> None:
    markdown = tmp_path / "reports" / "schema-validation.md"
    html = tmp_path / "reports" / "schema-validation.html"

    outputs = run_schema_validation_render(
        {
            "mc": _comparison(),
            "data": _empty_comparison(),
        },
        spec={
            "comparisons": {
                "mc": {"label": "MC"},
                "data": {"label": "Data"},
            },
            "outputs": [
                {"path": "reports/schema-validation.md", "format": "markdown"},
                {"path": "reports/schema-validation.html", "format": "html"},
            ],
        },
        ctx={
            "outdir": str(tmp_path),
            "input_products": {
                "mc": {
                    "node_id": "stage.CompareMCSchemas",
                    "port": "comparison",
                    "kind": "schema_comparison",
                    "path": "artifacts/comparisons/CompareMCSchemas.json",
                }
            },
        },
        meta={"node_id": "render.SchemaValidationReport.0"},
    )

    assert [output.metadata["format"] for output in outputs] == ["markdown", "html"]
    report = markdown.read_text(encoding="utf-8")
    html_text = html.read_text(encoding="utf-8")
    assert "# Schema Validation Report" in report
    assert "reference = legacy" in report
    assert "target = FAST-HEP" in report
    assert "Differences are diagnostic" in report
    assert "Run 3 2024" not in report
    assert "| MC | 3 | 1 | 2 | 2 | 2 |" in report
    assert "`legacy_only_a`" in report
    assert "`legacy_only_b`" in report
    assert "`fasthep_only_a`" in report
    assert "`fasthep_only_b`" in report
    assert "| `type_diff` | int32 | float |  |  |" in report
    assert "No fields are missing from FAST-HEP." in report
    assert "No additional fields are present in FAST-HEP." in report
    assert "No common fields are incompatible." in report
    assert "shared" not in report
    assert "<html" in html_text
    assert "Schema Validation Report" in html_text
    manifest = outputs[0].metadata["writer_manifest"]
    # Flow owns the recorded location; the sink reports where it wrote.
    assert "path" not in manifest
    assert "path_type" not in manifest
    assert outputs[0].path == str(markdown)
    assert manifest["inputs"] == [
        {
            "name": "mc",
            "node_id": "stage.CompareMCSchemas",
            "port": "comparison",
            "path": "artifacts/comparisons/CompareMCSchemas.json",
            "kind": "schema_comparison",
        }
    ]


def _single_input_outputs(
    tmp_path: Path, target: dict, spec: dict | None = None
) -> str:
    outputs = run_schema_validation_render(
        target,
        spec={
            "outputs": [{"path": "report.md", "format": "markdown"}],
            **(spec or {}),
        },
        ctx={"outdir": str(tmp_path)},
    )
    return Path(outputs[0].path).read_text(encoding="utf-8")


def test_schema_validation_accepts_one_unwrapped_comparison(tmp_path: Path) -> None:
    unwrapped = _single_input_outputs(tmp_path, _comparison())
    keyed = _single_input_outputs(tmp_path, {"comparison": _comparison()})

    assert "| comparison | 3 | 1 | 2 | 2 | 2 |" in unwrapped
    assert unwrapped == keyed


def test_schema_validation_rejects_an_input_that_is_not_a_comparison() -> None:
    with pytest.raises(ValueError, match="schema-comparison objects"):
        prepare_schema_validation_context({"kind": "cutflow", "rows": []})
    with pytest.raises(ValueError, match="schema-comparison objects"):
        prepare_schema_validation_context({"mc": [1, 2]})


def test_schema_validation_names_campaigns_only_when_the_labels_give_them(
    tmp_path: Path,
) -> None:
    campaigns = {
        "reference_campaign": "Run 3 2022 / NanoAODv12",
        "target_campaign": "Run 3 2024 / NanoAODv15",
    }
    named = _single_input_outputs(
        tmp_path, {"mc": _comparison()}, {"comparisons": {"mc": campaigns}}
    )
    assert "FAST-HEP uses Run 3 2024 / NanoAODv15-derived inputs" in named
    assert "Run 3 2022 / NanoAODv12-derived inputs" in named

    same = {
        "reference_campaign": "Run 3 2022 / NanoAODv12",
        "target_campaign": "Run 3 2022 / NanoAODv12",
    }
    for labels in ({}, {"mc": same}, {"mc": {"target_campaign": "Run 3 2024"}}):
        report = _single_input_outputs(
            tmp_path, {"mc": _comparison()}, {"comparisons": labels}
        )
        assert "-derived inputs" not in report


def test_schema_validation_render_does_not_mutate_comparison_product(tmp_path: Path) -> None:
    comparison = _comparison()
    before = json.loads(json.dumps(comparison, sort_keys=True))

    run_schema_validation_render(
        {"mc": comparison},
        spec={
            "outputs": [
                {"path": "reports/schema-validation.md", "format": "markdown"},
            ],
        },
        ctx={"outdir": str(tmp_path)},
    )

    assert comparison == before


def _comparison() -> dict:
    return {
        "kind": "schema_comparison",
        "reference": "legacy_mc",
        "target": "fasthep_mc",
        "reference_dataset": "legacy_mc",
        "target_dataset": "fasthep_mc",
        "common_fields": ["shape_diff", "shared", "type_diff"],
        "compatible_fields": ["shared"],
        "only_in_reference": ["legacy_only_a", "legacy_only_b"],
        "only_in_target": ["fasthep_only_a", "fasthep_only_b"],
        "type_mismatches": [
            {"field": "type_diff", "reference": "int32", "target": "float"}
        ],
        "shape_mismatches": [
            {"field": "shape_diff", "reference": "scalar", "target": "jagged"}
        ],
        "summary": {
            "reference_fields": 5,
            "target_fields": 5,
            "common_fields": 3,
            "compatible_fields": 1,
            "only_in_reference": 2,
            "only_in_target": 2,
        },
    }


def _empty_comparison() -> dict:
    return {
        "kind": "schema_comparison",
        "reference": "legacy_data",
        "target": "fasthep_data",
        "common_fields": [],
        "compatible_fields": [],
        "only_in_reference": [],
        "only_in_target": [],
        "type_mismatches": [],
        "shape_mismatches": [],
        "summary": {
            "reference_fields": 0,
            "target_fields": 0,
            "common_fields": 0,
            "compatible_fields": 0,
            "only_in_reference": 0,
            "only_in_target": 0,
        },
    }


def test_schema_validation_reports_absolute_paths_with_a_relative_outdir(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.chdir(tmp_path)

    outputs = run_schema_validation_render(
        {"mc": _comparison()},
        spec={"outputs": [{"path": "reports/sv.md", "format": "markdown"}]},
        ctx={"outdir": "build"},
    )

    assert outputs[0].path == str(tmp_path / "build" / "reports" / "sv.md")
    assert Path(outputs[0].path).is_file()
