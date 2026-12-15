"""``fasthep.render.hist_axes``: render axes inferred from the histogram a sink renders."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
import yaml
from hepflow.api import compile_workflow_file

from fasthep_render.hooks.hist_axes import HistAxes, infer_render_axes_from_hist

X = {
    "name": "pt",
    "label": "pT [GeV]",
    "type": "regular",
    "source": "Muon_pt",
    "bins": {"low": 0, "high": 100, "nbins": 20},
}
DATASET = {"name": "dataset", "type": "category", "source": "dataset_name"}


def test_one_axis_gives_x_with_limits_and_an_events_y() -> None:
    out = infer_render_axes_from_hist({}, {"axes": [DATASET, X]})

    assert out["axes"]["x"] == {
        "name": "pt",
        "label": "pT [GeV]",
        "limits": [0, 100],
    }
    assert out["axes"]["y"] == {"name": "events", "label": "Events"}


def test_two_plot_axes_give_x_y_and_z() -> None:
    y = {"name": "eta", "type": "regular", "source": "Muon_eta"}

    out = infer_render_axes_from_hist({}, {"axes": [X, y]})

    assert out["axes"]["y"] == {"name": "eta", "label": "eta"}
    assert out["axes"]["z"] == {"name": "events", "label": "Events"}


def test_axes_the_style_sets_are_kept() -> None:
    mine = {"x": {"name": "mine"}}

    assert infer_render_axes_from_hist({"axes": mine}, {"axes": [X]})["axes"]["x"] == {
        "name": "mine"
    }


def _call(producer_params: dict[str, Any]) -> dict[str, Any]:
    producer = SimpleNamespace(params=producer_params)
    node = SimpleNamespace(meta={"stage_id": "H"}, params={"spec": {"op": "r"}})
    context = SimpleNamespace(graph_nodes={"stage.H": producer})
    HistAxes().infer(node=node, spec=None, context=context)
    return node.params["spec"]


def test_the_hook_does_nothing_when_the_producer_has_no_axes() -> None:
    assert _call({}) == {"op": "r"}


def test_the_hook_reads_the_producer_through_the_stage_id() -> None:
    assert _call({"axes": [X]})["axes"]["x"]["name"] == "pt"


def test_compile_infers_axes_after_the_carpenter_canonicalisation(
    tmp_path: Path,
) -> None:
    pytest.importorskip("fasthep_carpenter")
    workflow = {
        "version": "1.0",
        "use": {
            "profiles": [
                "registry",
                "fasthep_carpenter:registry",
                "fasthep_render:registry",
            ]
        },
        "data": {
            "datasets": [
                {"name": "ds", "files": [str(tmp_path / "x.root")], "nevents": 3}
            ]
        },
        "sources": {
            "events": {
                "kind": "root_tree",
                "tree": "events",
                "stream_type": "event_stream",
            }
        },
        "styles": {"plain": {"op": "hep.render.hist1d"}},
        "analysis": {
            "stages": [
                {
                    "id": "H",
                    "op": "hep.hist",
                    "params": {"dataset_axis": True, "axes": [X]},
                    "render": {"style": "plain"},
                }
            ]
        },
    }
    path = tmp_path / "workflow.yaml"
    path.write_text(yaml.safe_dump(workflow, sort_keys=False), encoding="utf-8")

    plan = compile_workflow_file(path, outdir=tmp_path / "build")

    axes = plan.get_node("render.H.0").params["spec"]["axes"]
    assert axes["x"]["name"] == "pt"
    assert axes["y"] == {"name": "events", "label": "Events"}
