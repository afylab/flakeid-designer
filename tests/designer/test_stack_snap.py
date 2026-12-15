"""(2026-12-14a) Stack: Take image / Quick (the live camera's frame saved by the server, /api/camera/snap) and Hide all
overlays (live bar).  The page's buttons and the server's file names, folders, formats and the save window's start."""
import json
import re
import sys
import threading
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import flakeid_designer.__main__ as D  # noqa: E402
from test_server import make_run, req  # noqa: E402

HTML = (ROOT / "flakeid_designer" / "index.html").read_text(encoding="utf-8")
cv2 = pytest.importorskip("cv2")


def test_page_buttons():
    i = HTML.index('id="bCopy"')
    a, b = HTML.index('id="bSnap"'), HTML.index('id="bSnapQ"')
    assert i < a < b and HTML[a:b].count("camic") == 1               # (Take image right of Copy design JSON, then Quick)
    snap = HTML[a:HTML.index("</button>", a)]
    quick = HTML[b:HTML.index("</button>", b)]
    assert 'data-in="stack"' in snap and 'data-in="stack"' in quick
    assert snap.rstrip().endswith("Take image") and re.search(r">Quick<svg class=\"camic\"", quick)
    c, o = HTML.index('id="liveClose"'), HTML.index('id="liveNoOv"')
    assert c < o and ">Hide all overlays</button>" in HTML[o:o + 400]
    assert '$("bSnap").hidden=false;$("bSnapQ").hidden=false' in HTML         # (shown with Live camera)
    assert "if(noov){ctx.restore();return}" in HTML and ".noov .hud,.noov .cvbtn{display:none}" in HTML
    assert "if(NOOV)setNoOv(false)" in HTML                                    # (off when the live view closes)


def test_snap_name_and_formats(tmp_path):
    assert D.snap_name(tmp_path, "14_05_09") == "14_05_09.jpg"
    (tmp_path / "14_05_09.jpg").write_bytes(b"x")
    assert D.snap_name(tmp_path, "14_05_09") == "14_05_09_2.jpg"
    assert re.fullmatch(r"\d\d_\d\d_\d\d\.jpg", D.snap_name(tmp_path / "new"))
    img = (np.random.default_rng(0).random((60, 80, 3)) * 255).astype(np.uint8)
    for name, ext in (("a.png", ".png"), ("b.tif", ".tif"), ("c.JPG", ".JPG"), ("d", ".jpg"), ("sub/ü e.png", ".png")):
        p = D.save_snap(img, tmp_path / name)
        assert p.suffix == ext and p.is_file()
        back = cv2.imdecode(np.frombuffer(p.read_bytes(), np.uint8), cv2.IMREAD_COLOR)
        assert back.shape == img.shape
        if ext in (".png", ".tif"):
            assert (back == img).all()                                         # (lossless)


class _Live:
    def __init__(self, img):
        self.img = img

    def still(self):
        return None if self.img is None else self.img.copy()


@pytest.fixture()
def server(tmp_path, monkeypatch):
    monkeypatch.setenv("FLAKEID_DESIGNER_CACHE", str(tmp_path / "cache"))
    root = tmp_path / "root"
    make_run(root)
    store = D.Store([root], root / "_designer_data")
    srv = D.make_server(0, store)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    store.scan()
    yield dict(url=f"http://127.0.0.1:{srv.server_address[1]}", store=store, tmp=tmp_path)
    srv.shutdown()
    srv.server_close()


def test_snap_endpoint(server, monkeypatch):
    if D.CAM is None:
        pytest.skip("no camera module")
    img = np.full((96, 128, 3), 77, np.uint8)
    monkeypatch.setattr(D.CAM, "LIVE", _Live(img))
    folder = server["tmp"] / "Device A"
    folder.mkdir()
    sid = server["store"].folders.register(folder)[0]
    url = server["url"] + "/api/camera/snap"
    # Quick: in the stack's folder as hour_min_s.jpg, at the camera's own size
    st, _, body = req(url, "POST", dict(stack=sid, quick=True))
    j = json.loads(body)
    assert st == 200 and j["ok"] and Path(j["path"]).parent == folder and re.fullmatch(r"\d\d_\d\d_\d\d(_\d+)?\.jpg", j["name"])
    assert (j["w"], j["h"]) == (128, 96) and cv2.imread(j["path"]).shape == img.shape
    # Take image: the save window starts in the stack's folder with the next free hour_min_s name; its answer is used
    asked = {}

    def pick(prompt, start=None, name=""):
        asked.update(start=start, name=name)
        return str(server["tmp"] / "elsewhere" / "chosen.png")
    monkeypatch.setattr(D, "pick_save", pick)
    j = json.loads(req(url, "POST", dict(stack=sid))[2])
    assert j["ok"] and Path(j["path"]) == server["tmp"] / "elsewhere" / "chosen.png" and Path(j["path"]).is_file()
    assert asked["start"] == str(folder) and re.fullmatch(r"\d\d_\d\d_\d\d(_\d+)?\.jpg", asked["name"])
    monkeypatch.setattr(D, "pick_save", lambda *a, **k: None)
    n = len(list(folder.iterdir()))
    assert json.loads(req(url, "POST", dict(stack=sid))[2]) == {"cancelled": True}
    assert len(list(folder.iterdir())) == n
    # no stack folder known: Quick refuses, Take image still asks (no start folder)
    j = json.loads(req(url, "POST", dict(stack="", quick=True))[2])
    assert "save the stack first" in j["error"]
    # no camera picture
    monkeypatch.setattr(D.CAM, "LIVE", _Live(None))
    assert "no picture" in json.loads(req(url, "POST", dict(stack=sid, quick=True))[2])["error"]
