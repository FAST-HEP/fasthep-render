"""``matplotlib.pyplot`` with the non-interactive ``Agg`` backend.

Render only writes files. With a display set matplotlib would pick an interactive backend
(TkAgg), whose objects break when they are garbage-collected off the main thread (Dask
workers and threads). The render modules import ``plt`` from here, so the backend is chosen
before ``pyplot`` is imported.
"""

from __future__ import annotations

import matplotlib as mpl

mpl.use("Agg", force=True)

import matplotlib.pyplot as plt

__all__ = ["plt"]
