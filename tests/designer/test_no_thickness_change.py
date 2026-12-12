"""(2026-12-12a) The Thickness change view is gone: no View button, no key 5, no Flake info button, no row in the
copy menu."""
from pathlib import Path

from flakeid_designer import __main__ as M

HTML = (Path(__file__).resolve().parents[2] / "flakeid_designer" / "index.html").read_text(encoding="utf-8")


def test_no_thickness_change_view():
    for s in ('id="imgDt"', 'id="lImgDt"', "img_dt", 'IMG.mode="dt"', 'k==="5"', '["5","thickness change"]'):
        assert s not in HTML, s


def test_no_thickness_change_copy_row():
    assert "dt" not in [k for k, _, _ in M.FRAME_KINDS]
