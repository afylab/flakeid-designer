"""(2026-11-28) The share back after being offline: the changes made here are uploaded, then the designer is online
at once; the runs are walked again in the background (before: the whole walk first, 1-2 min over the VPN, with the
page offline meanwhile).  python3 -m pytest tests/designer -q"""
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import flakeid_designer.__main__ as D  # noqa: E402
import flakeid_designer.offline as OF  # noqa: E402
from test_server import server  # noqa: E402,F401


def test_online_before_the_runs_are_walked(server, monkeypatch):  # noqa: F811
    store = server["store"]
    off = OF.Offline(store, D)
    off.offline = True                                    # (it was offline)
    order, walking, release = [], threading.Event(), threading.Event()
    monkeypatch.setattr(off, "reachable", lambda: True)
    monkeypatch.setattr(off, "sync", lambda: order.append(("sync", off.offline)))
    monkeypatch.setattr(off, "pack_all", lambda: order.append(("pack", off.offline)))

    def slow_scan():                                      # (a walk of a slow share)
        walking.set()
        release.wait(10)
        return {}
    monkeypatch.setattr(store, "_scan", slow_scan)
    monkeypatch.setattr(store, "scan", lambda: (_ for _ in ()).throw(AssertionError("the walk was waited for")))
    t = threading.Thread(target=off._tick, args=(False,))
    t.start()
    t.join(5)
    try:
        assert not t.is_alive(), "still waiting for the walk"
        assert off.offline is False
        assert order == [("sync", True), ("pack", False)]  # (uploads first, while still offline)
        assert walking.wait(5)                            # (the walk started, in the background)
    finally:
        release.set()
