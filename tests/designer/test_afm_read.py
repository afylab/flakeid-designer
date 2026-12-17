"""(2026-12-16) The AFM's X, Y, Z read from the NanoScope status bar (afmread: Fill in the AFM list's calibration
points).  The data: the status bar of a screenshot of the AFM PC (Windows 7), Z: -19028.0 µm, X: 48924.5 µm, Y:
89904.8 µm; other numbers are made of that picture's own characters."""
import random
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from flakeid_designer import afmread as A  # noqa: E402

STRIP = ROOT / "tests" / "designer" / "data" / "nanoscope_statusbar.png"
HTML = (ROOT / "flakeid_designer" / "index.html").read_text(encoding="utf-8")
# the strip: 1180..2160 x 1545..1576 of the screenshot; the numbers' characters (their leftmost dark column)
G0 = np.asarray(Image.open(STRIP).convert("L")).astype(float)
OX, OY = 1180, 1545
CHARS = {"-": 1567, "1": 1571, "9": 1577, "0": 1583, "2": 1589, "8": 1595, ".": 1602, "4": 1760, "5": 1793, "6": 1702, "7": 1708}
W = {".": 2, "-": 4}
X_NUM = (1758, 1802)                                 # the X number's columns (the strip: "X: 48924.5 µm")


@pytest.fixture(autouse=True)
def no_learned(tmp_path, monkeypatch):
    monkeypatch.setattr(A, "LEARNED", tmp_path / "learned.npz")


def test_the_screenshot():
    r = A.read_image(G0)
    assert (r["z"], r["x"], r["y"]) == (-19028.0, 48924.5, 89904.8) and r["score"] > 0.95


def test_encx_is_not_x():
    T, L = A.load_glyphs()
    h = A.find_labels(G0, L)
    assert [x for _, x, _ in h["X"]] == [1747 - OX] and [x for _, x, _ in h["Y"]] == [1838 - OX]


def paint(g, text, x):
    """text drawn at column x of the X number (the strip's own characters, their spacing as on the screen)."""
    g = g.copy()
    y0, y1 = 0, g.shape[0]
    g[y0 + 8:y1 - 6, X_NUM[0] - OX:X_NUM[1] + 18 - OX] = np.median(G0[10:24, X_NUM[0] - OX:X_NUM[0] - OX + 2])
    pos = x
    for i, c in enumerate(text):
        a = CHARS[c] - OX
        w = W.get(c, 6)
        if c == ".":
            pos += 1                                 # ("4.5": the dot one column after the 4)
        g[:, pos:pos + w] = np.minimum(g[:, pos:pos + w], G0[:, a:a + w])
        pos += w
    # " µm" after it: the strip's own
    g[:, pos + 4:pos + 4 + 14] = G0[:, 1802 - OX:1816 - OX]
    return g


@pytest.mark.parametrize("seed", range(40))
def test_other_numbers(seed):
    rnd = random.Random(seed)
    digits = "01245678 9".replace(" ", "")
    n = rnd.randint(1, 5)
    s = ("-" if rnd.random() < 0.3 else "") + "".join(rnd.choice(digits) for _ in range(n)) + "." + rnd.choice(digits)
    if s.startswith("-0") or (s[0] == "0" and n > 1):
        s = s.replace("0", "1", 1)
    g = paint(G0, s, 1760 - OX)
    r = A.read_image(g)
    assert r.get("x_text") == s, (s, r)
    assert (r["z"], r["y"]) == (-19028.0, 89904.8)


def test_anywhere_on_the_screen_and_noise():
    rnd = np.random.default_rng(1)
    for k in range(5):
        H, Wd = 700, 1600
        scr = np.full((H, Wd), 60.0)
        scr[100:300, 200:900] = 250                         # (other windows)
        x0, y0 = int(rnd.integers(0, Wd - G0.shape[1])), int(rnd.integers(320, H - G0.shape[0]))
        scr[y0:y0 + G0.shape[0], x0:x0 + G0.shape[1]] = G0
        scr = np.clip(scr + rnd.normal(0, 4, scr.shape), 0, 255)
        r = A.read_image(scr)
        assert (r.get("z"), r.get("x"), r.get("y")) == (-19028.0, 48924.5, 89904.8), r


def test_no_status_bar():
    r = A.read_image(np.full((400, 900), 200.0))
    assert "error" in r and "not on the screen" in r["error"]


def test_parse_panes():
    panes = ["EncX: 0.0 um", "EncY: 0.0 um", "Theta: 0.00000 rad", "Z: -19028.0 µm", "Optics: -4267.2 µm",
             "X: 48924.5 µm", "Y: 89904.8 µm", "Motor  89.4 um", "Tip#:"]
    d = A.parse_panes(panes)
    assert (d["x"], d["y"], d["z"]) == (48924.5, 89904.8, -19028.0) and d["x_text"] == "48924.5"


def test_learning_a_character(tmp_path):
    # a read by the status bar's text: the characters' pictures there become the templates (they match the shipped
    # ones, cut from the same screen); a "3" (made up in the shipped ones) is learned when the text has one
    T, L = A.load_glyphs()
    A.learn(G0, dict(x_text="48924.5", y_text="89904.8", z_text="-19028.0"), T, L)
    assert A.LEARNED.is_file()
    T2, _ = A.load_glyphs()
    for c in "0124589":
        assert A._cc(T[c][0], T2[c][0]) > 0.99, c
    g = G0.copy()
    x = 1760 - OX                                    # X: "48924.5" -> "38924.5"
    g[11:24, x - 1:x + 6] = T["3"][0]                # (the shipped, made-up 3)
    A.learn(g, dict(x_text="38924.5"), T2, L)
    assert "c3" in np.load(str(A.LEARNED)).files
    r = A.read_image(g)
    assert r["x_text"] == "38924.5" and (r["z"], r["y"]) == (-19028.0, 89904.8)


def test_the_file_and_not_windows(monkeypatch):
    r = A.read_afm_position(image=str(STRIP))
    assert r["src"] == "screenshot" and r["x"] == 48924.5 and r["crop"].startswith("data:image/png;base64,")
    if sys.platform != "win32":
        monkeypatch.delenv("FLAKEID_AFMREAD_IMAGE", raising=False)
        assert "error" in A.read_afm_position()


def test_failed_read_kept(tmp_path):
    f = tmp_path / "blank.png"
    Image.fromarray(np.full((300, 600, 3), 200, np.uint8)).save(f)
    r = A.read_afm_position(image=str(f), keep_failed=tmp_path / "kept")
    assert "error" in r and (tmp_path / "kept" / "afm_fill_failed.png").is_file()
