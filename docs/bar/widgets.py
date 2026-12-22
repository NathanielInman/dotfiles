"""Forwarding stub: widgets now lives in Lamproom/herokit."""

import os
import sys
from pathlib import Path

if "herokit" not in sys.modules:
    _hk = os.environ.get("HEROKIT") or str(Path(__file__).resolve().parents[3] / "herokit")
    if Path(_hk).is_dir() and _hk not in sys.path:
        sys.path.insert(0, _hk)
import herokit.widgets as _impl  # noqa: E402

sys.modules[__name__] = _impl
