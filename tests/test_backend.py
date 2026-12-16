"""Render only writes files, so it always uses a non-interactive matplotlib backend."""

from __future__ import annotations

import os
import subprocess
import sys

import pytest

MODULES = [
    "fasthep_render.hist.hist1d",
    "fasthep_render.hist.data_mc",
    "fasthep_render.hist.comparison",
    "fasthep_render.hist.heatmap2d",
]


@pytest.mark.parametrize("module", MODULES)
def test_importing_a_render_module_selects_agg_whatever_the_environment_asks(
    module: str,
) -> None:
    code = f"import {module}, matplotlib; print(matplotlib.get_backend().lower())"
    result = subprocess.run(
        [sys.executable, "-c", code],
        env={**os.environ, "MPLBACKEND": "TkAgg"},
        capture_output=True,
        text=True,
        check=True,
    )

    assert result.stdout.strip() == "agg"
