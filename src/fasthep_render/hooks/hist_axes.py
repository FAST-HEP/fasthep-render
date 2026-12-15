"""Render axes of a histogram sink: the ``compile.node`` hook its spec lists."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from hepflow.model.hooks import Hook, on


def infer_render_axes_from_hist(
    render_spec: dict[str, Any],
    hist_params: dict[str, Any],
) -> dict[str, Any]:
    spec = deepcopy(render_spec)
    axes = dict(spec.get("axes") or {})
    hist_axes = list(hist_params.get("axes") or [])

    plot_axes = [
        ax
        for ax in hist_axes
        if ax.get("source") != "dataset_name" and ax.get("name") != "dataset"
    ]

    if plot_axes and "x" not in axes:
        axes["x"] = _render_axis_from_hist_axis(plot_axes[0])

    if len(plot_axes) >= 2 and "y" not in axes:
        axes["y"] = _render_axis_from_hist_axis(plot_axes[1])
    elif "y" not in axes:
        axes["y"] = {"name": "events", "label": "Events"}

    if len(plot_axes) >= 2 and "z" not in axes:
        axes["z"] = {"name": "events", "label": "Events"}

    spec["axes"] = axes
    return spec


def _render_axis_from_hist_axis(axis: dict[str, Any]) -> dict[str, Any]:
    out = {
        "name": axis["name"],
        "label": axis.get("label") or axis["name"],
    }
    bins = axis.get("bins")
    if isinstance(bins, dict) and "low" in bins and "high" in bins:
        out["limits"] = [bins["low"], bins["high"]]
    return out


class HistAxes(Hook):
    """Modify: fills the missing ``axes`` of the style from the histogram the sink renders.

    The producer is found through the stage id of the sink node; it already has its canonical
    params, because a node hook runs after the hooks of its producers. Does nothing when the
    producer has no ``axes``.
    """

    name = "fasthep.render.hist_axes"
    mode = "modify"
    scopes = ("node",)

    @on("compile.node")
    def infer(self, *, node: Any, spec: Any, context: Any) -> None:
        del spec
        producer = context.graph_nodes.get(f"stage.{node.meta.get('stage_id')}")
        if producer is None or producer is node or not producer.params.get("axes"):
            return
        style = node.params.get("spec")
        if isinstance(style, dict):
            node.params["spec"] = infer_render_axes_from_hist(
                style, dict(producer.params)
            )
