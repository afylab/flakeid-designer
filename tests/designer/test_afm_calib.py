"""(2026-12-16) AFM calibration from any number of points (afmplan.fit_refs): 1 point: the usual axes (not turned, scale
1), only the shift; 2: the turn too; 3 or more: turn, scale, mirror.  A polygon run's list: each polygon its own
calibration (per_group) or one for all."""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from flakeid_designer import afmplan as AP  # noqa: E402

HTML = (ROOT / "flakeid_designer" / "index.html").read_text(encoding="utf-8")


def truth(turn_deg, shift, A0=AP.NOMINAL_STAGE):
    th = math.radians(turn_deg)
    R = np.array([[math.cos(th), -math.sin(th)], [math.sin(th), math.cos(th)]])
    A = R @ A0
    return lambda p: (A @ np.asarray(p, float) + np.asarray(shift, float)).tolist()


def ref(st, T, group=None, z=None):
    a = T(st)
    return dict(flake=None, spot=True, st=list(st), chip=list(st), afm=[a[0], a[1]] + ([z] if z is not None else []), group=group)


def site(n, st, group=None):
    return dict(n=n, flake=f"r:c-f{n:04d}", st=list(st), chip=list(st), group=group)


def plan(tmp_path, refs, sites, **kw):
    b = dict(scan="r:polygons", run="r", frame="100x stage um", refs=refs, sites=sites, scan_um=20, preview=True, **kw)
    return AP.make_plan(b, tmp_path)


def test_one_point_shift_only(tmp_path):
    T = truth(0.0, [5000.0, -3000.0])
    pv = plan(tmp_path, [ref([100, 200], T)], [site(1, [4000, 9000]), site(2, [-2000, 500])])
    assert pv["transform"]["fit"].startswith("1 reference") and pv["transform"]["turn_deg"] == 0
    for s in pv["sites"]:
        st = [4000, 9000] if s["n"] == 1 else [-2000, 500]
        assert np.allclose(s["afm"][:2], T(st), atol=0.01)
    # (the usual axes: AFM X = -stage X, Y = +stage Y)
    assert pv["sites"][0]["afm"][0] == pytest.approx(-4000 + 100 + T([100, 200])[0], abs=0.01)


def test_two_points_turn(tmp_path):
    T = truth(2.5, [70000.0, 1000.0])
    pv = plan(tmp_path, [ref([0, 0], T), ref([8000, 3000], T)], [site(1, [4000, 9000])])
    assert pv["transform"]["turn_deg"] == pytest.approx(2.5, abs=1e-3) and pv["transform"]["scale"] == pytest.approx(1.0)
    assert np.allclose(pv["sites"][0]["afm"][:2], T([4000, 9000]), atol=0.01)
    with pytest.raises(ValueError):
        plan(tmp_path, [ref([0, 0], T), ref([0.2, 0], T)], [site(1, [1, 1])])


def test_three_points_full_fit(tmp_path):
    T = truth(-1.0, [10.0, 20.0])
    pv = plan(tmp_path, [ref(p, T) for p in ([0, 0], [9000, 0], [0, 7000])], [site(1, [3000, 3000])])
    assert pv["transform"]["n_refs"] == 3 and pv["transform"]["mirror"] is True
    assert np.allclose(pv["sites"][0]["afm"][:2], T([3000, 3000]), atol=0.01)


def test_chip_um_axes(tmp_path):
    T = truth(0.0, [0.0, 0.0], A0=AP.NOMINAL["chip um"])
    b = dict(scan="c", run="r", frame="chip um", refs=[ref([10, 10], T)], sites=[site(1, [500, 800])], preview=True)
    pv = AP.make_plan(b, tmp_path)
    assert np.allclose(pv["sites"][0]["afm"][:2], [500, -800], atol=0.01)


def test_each_polygon_its_own(tmp_path):
    TA, TB = truth(0.0, [100.0, 100.0]), truth(1.0, [-500.0, 2000.0])
    refs = [ref([0, 0], TA, "r:A"), ref([20000, 0], TB, "r:B"), ref([26000, 5000], TB, "r:B")]
    sites = [site(1, [3000, 1000], "r:A"), site(2, [24000, 4000], "r:B")]
    pv = plan(tmp_path, refs, sites, per_group=True)
    assert set(pv["transforms"]) == {"r:A", "r:B"}
    assert np.allclose(pv["sites"][0]["afm"][:2], TA([3000, 1000]), atol=0.01)
    assert np.allclose(pv["sites"][1]["afm"][:2], TB([24000, 4000]), atol=0.01)
    with pytest.raises(ValueError, match="r:A"):
        plan(tmp_path, refs[1:], sites, per_group=True)
    one = plan(tmp_path, refs, sites)                          # (one calibration for all: the 3 points together)
    assert "transforms" not in one and one["transform"]["n_refs"] == 3


def test_plan_written(tmp_path):
    T = truth(0.0, [0.0, 0.0])
    b = dict(scan="r:polygons", run="r", frame="100x stage um", refs=[ref([0, 0], T, "r:A")], sites=[site(1, [10, 10], "r:A")],
             per_group=True, mount=dict(m="polygons", poly=True, pieces=["A"], frame="100x stage um"), scan_um=20)
    pl = AP.make_plan(b, tmp_path)
    j = json.loads((Path(pl["folder"]) / "plan.json").read_text())
    assert j["frame"] == "100x stage um" and j["per_group"] is True and "r:A" in j["transforms"] and j["mount"]["poly"]


def test_page():
    for k in ("function afmFitPts(", "📍 Add a point on the map", "＋ Reference flake", 'id="afmPerPoly"', "function afmSpotAt(",
              "m:\"polygons\",poly:true", "per_group:!!(afmPoly()&&AFM.perPoly)"):
        assert k in HTML, k
    assert "afmHere" not in HTML
