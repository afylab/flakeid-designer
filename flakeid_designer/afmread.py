"""(2026-12-16) The AFM's X, Y, Z read from the NanoScope window's status bar ("Z: -19028.0 µm | Optics: ... | X:
48924.5 µm | Y: 89904.8 µm"), for the AFM list's calibration points (Fill, next to each point's X, Y, Z).

Two ways, the first that works:
  1. the status bar's text, asked from Windows (the NanoScope window's msctls_statusbar32 panes): exact, also when the
     window is covered;
  2. a screenshot of every screen: the labels "Z:", "X:", "Y:" found in it and the numbers after them read with
     templates of the status bar's characters (Segoe UI 9 pt, cut from a screenshot of the AFM PC; the "3", missing
     there, made from the "8" until a read by way 1 gives the real one: learned, ~/.flakeid_designer_afm_glyphs.npz).
Either way the status bar's picture around the numbers comes back (shown under the X, Y, Z: what was read).

Windows only (the AFM PC: Windows 7, Python 3.8); read_image() is the screenshot part on any picture (tests).
Python 3.8: no newer syntax.
"""
from __future__ import annotations

import base64
import io
import json
import os
import re
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
GLYPHS = HERE / "static" / "afm_status_glyphs.json"       # the templates (tools: make_afm_glyphs in tests' data)
LEARNED = Path.home() / ".flakeid_designer_afm_glyphs.npz"
FIELDS = ("Z", "X", "Y")
NUM = "0123456789.-"


# ---------------------------------------------------------------------------------------------- the templates
def load_glyphs():
    """{char: (template h x (w+1) float, advance w)}, {label: template}: the shipped ones, the learned ones over them."""
    j = json.loads(GLYPHS.read_text(encoding="utf-8"))
    T = {c: (np.array(v["t"], float), int(v["w"])) for c, v in j["chars"].items()}
    L = {k: np.array(v, float) for k, v in j["labels"].items()}
    try:
        if LEARNED.is_file():
            z = np.load(str(LEARNED))
            for k in z.files:
                c = k[1:] if k.startswith("c") else None
                if c and c in T and z[k].shape == T[c][0].shape:
                    T[c] = (z[k].astype(float), T[c][1])
    except Exception:
        pass
    return T, L


def _cc(a, b):
    a = a - a.mean()
    b = b - b.mean()
    d = np.sqrt((a * a).sum() * (b * b).sum())
    return float((a * b).sum() / d) if d > 0 else 0.0


# ---------------------------------------------------------------------------------------------- the screenshot
def find_labels(g, L, thr=0.8):
    """The labels in the grey picture g: {"X": [(score, x, y), ...], ...} (x, y: the label's top left), best first.
    A label right after a letter ("EncX:") is not one: 3 blank columns before it."""
    import cv2
    out = {}
    g32 = g.astype(np.float32)
    for k in FIELDS:
        t = L[k + ":"].astype(np.float32)
        r = cv2.matchTemplate(g32, t, cv2.TM_CCOEFF_NORMED)
        ys, xs = np.where(r >= thr)
        hits = sorted(((float(r[y, x]), int(x), int(y)) for y, x in zip(ys, xs)), reverse=True)
        keep = []
        for s, x, y in hits:
            if any(abs(x - x2) < 6 and abs(y - y2) < 6 for _, x2, y2 in keep):
                continue
            h = t.shape[0]
            left = g[y:y + h, max(0, x - 4):max(0, x - 1)]
            if left.size and (left < np.median(g[y:y + h, x:x + t.shape[1]]) - 60).any():
                continue                                   # (EncX:, EncY:)
            keep.append((s, x, y))
        out[k] = keep[:8]
    return out


def read_number(g, x, y, T, lw):
    """The number after a label at (x, y) (lw: the label's width): (text, mean score) or (None, why)."""
    h = next(iter(T.values()))[0].shape[0]
    band = g[y:y + h + 2, x:x + lw + 130]                   # (the status bar there: the rest of the screen's row aside)
    if band.shape[0] < h + 1:
        return None, "the picture ends"
    bg = float(np.median(band))
    dark = lambda a: (a < bg - 70).any()                     # noqa: E731
    pos = x + lw
    # the first character starts at the first dark column after the label (the templates: their leftmost dark column
    # at their column 1): not a later one ("-19028.0" is not "19028.0")
    cols = (band[:h, lw:lw + 14] < bg - 70).any(0)
    if not cols.any():
        return None, "nothing after the label"
    first = int(np.argmax(cols))
    txt, scores = "", []
    for step in range(16):
        best = None
        for c, (t, w) in T.items():
            if c not in NUM:
                continue
            if c == "-" and txt:
                continue
            for dy in (0, 1):
                for dx in ((first - 2, first - 1, first, first + 1) if step == 0 else (-1, 0, 1, 2)):
                    x0 = pos + dx - 1
                    cut = g[y + dy:y + dy + h, x0:x0 + w + 1]
                    if cut.shape != t.shape or not dark(cut[:, 1:-1]):
                        continue
                    s = _cc(t, cut)
                    if best is None or s > best[0]:
                        best = (s, c, dx, w)
        if best is None or best[0] < 0.6:
            break
        s, c, dx, w = best
        txt += c
        scores.append(s)
        pos = pos + dx + w
        nxt = g[y:y + h, pos:pos + 3]
        if nxt.size == 0 or not dark(nxt):
            break                                            # (a space: the number ends, " µm")
    if not re.fullmatch(r"-?\d+(\.\d+)?", txt):
        return None, f"read {txt!r}"
    return txt, float(np.mean(scores))


def read_image(img, T=None, L=None):
    """X, Y, Z from a picture of the screen (an RGB / grey array): dict(x, y, z, box=(x0, y0, x1, y1), score, text)
    or dict(error, box?)."""
    if T is None:
        T, L = load_glyphs()
    g = np.asarray(img, float)
    if g.ndim == 3:
        g = g[..., :3] @ np.array([0.299, 0.587, 0.114])     # (as PIL's "L")
    hits = find_labels(g, L)
    best = None
    for sz, xz, yz in hits["Z"] or [(0, None, None)]:
        for sx, xx, yx in hits["X"]:
            for sy, xy, yy in hits["Y"]:
                if xz is not None and (abs(yz - yx) > 2 or not xz < xx):
                    continue
                if abs(yx - yy) > 2 or not xx < xy < xx + 400:
                    continue
                sc = sx + sy + (sz or 0)
                if best is None or sc > best[0]:
                    best = (sc, (xz, yz), (xx, yx), (xy, yy))
    if best is None:
        found = [k for k in FIELDS if hits[k]]
        return dict(error="the NanoScope status bar (X: and Y: on one line) is not on the screen"
                    + (f" (found {', '.join(found)})" if found else ""))
    out, sc = {}, []
    for k, p in zip(FIELDS, best[1:]):
        if p[0] is None:
            continue
        lw = L[k + ":"].shape[1]
        t, s = read_number(g, p[0], p[1], T, lw)
        if t is None:
            return dict(error=f"{k}: not readable ({s})", box=_box(best, g))
        out[k.lower()] = float(t)
        out[k.lower() + "_text"] = t
        sc.append(s)
    out.update(box=_box(best, g), score=round(float(np.mean(sc)), 3))
    return out


def _box(best, g):
    xs = [p[0] for p in best[1:] if p[0] is not None]
    ys = [p[1] for p in best[1:] if p[1] is not None]
    x0, x1 = max(0, min(xs) - 8), min(g.shape[1], max(xs) + 160)
    y0, y1 = max(0, min(ys) - 6), min(g.shape[0], max(ys) + 22)
    return (int(x0), int(y0), int(x1), int(y1))


# ---------------------------------------------------------------------------------------------- Windows
def _dpi_aware():
    try:
        import ctypes
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def grab_screen():
    """Every screen as one RGB array (Windows)."""
    _dpi_aware()
    from PIL import ImageGrab
    try:
        im = ImageGrab.grab(all_screens=True)
    except TypeError:                                        # (an old Pillow)
        im = ImageGrab.grab()
    return np.asarray(im.convert("RGB"))


def status_bar_texts():
    """The panes' texts of every NanoScope window's status bar (Windows: msctls_statusbar32, read in its process's
    memory) -> [[pane text, ...], ...]; [] when there is none or it cannot be read."""
    if sys.platform != "win32":
        return []
    import ctypes
    from ctypes import wintypes as W
    u32, k32 = ctypes.windll.user32, ctypes.windll.kernel32
    LRESULT = ctypes.c_ssize_t
    u32.SendMessageTimeoutW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM, W.UINT, W.UINT, ctypes.POINTER(ctypes.c_size_t)]
    u32.SendMessageTimeoutW.restype = LRESULT
    u32.GetWindowTextW.argtypes = [W.HWND, W.LPWSTR, ctypes.c_int]
    u32.GetClassNameW.argtypes = [W.HWND, W.LPWSTR, ctypes.c_int]
    u32.GetWindowThreadProcessId.argtypes = [W.HWND, ctypes.POINTER(W.DWORD)]
    k32.OpenProcess.restype = W.HANDLE
    k32.OpenProcess.argtypes = [W.DWORD, W.BOOL, W.DWORD]
    k32.VirtualAllocEx.restype = ctypes.c_void_p
    k32.VirtualAllocEx.argtypes = [W.HANDLE, ctypes.c_void_p, ctypes.c_size_t, W.DWORD, W.DWORD]
    k32.VirtualFreeEx.argtypes = [W.HANDLE, ctypes.c_void_p, ctypes.c_size_t, W.DWORD]
    k32.ReadProcessMemory.argtypes = [W.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
    k32.CloseHandle.argtypes = [W.HANDLE]
    WNDENUMPROC = ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
    SB_GETPARTS, SB_GETTEXTLENGTHW, SB_GETTEXTW = 0x0406, 0x040C, 0x040D
    SMTO_ABORTIFHUNG = 0x0002

    def send(h, msg, wp, lp):
        res = ctypes.c_size_t(0)
        ok = u32.SendMessageTimeoutW(h, msg, wp, lp, SMTO_ABORTIFHUNG, 700, ctypes.byref(res))
        return res.value if ok else None

    tops = []

    def top_cb(h, _):
        b = ctypes.create_unicode_buffer(256)
        u32.GetWindowTextW(h, b, 256)
        if b.value.startswith("NanoScope"):
            tops.append(h)
        return True
    u32.EnumWindows(WNDENUMPROC(top_cb), 0)
    out = []
    for top in tops:
        bars = []

        def child_cb(h, _):
            b = ctypes.create_unicode_buffer(64)
            u32.GetClassNameW(h, b, 64)
            if b.value.lower() == "msctls_statusbar32":
                bars.append(h)
            return True
        u32.EnumChildWindows(top, WNDENUMPROC(child_cb), 0)
        for bar in bars:
            pid = W.DWORD(0)
            u32.GetWindowThreadProcessId(bar, ctypes.byref(pid))
            hp = k32.OpenProcess(0x0008 | 0x0010 | 0x0020 | 0x0400, False, pid.value)
            if not hp:
                continue
            mem = None
            try:
                mem = k32.VirtualAllocEx(hp, None, 4096, 0x1000 | 0x2000, 0x04)
                if not mem:
                    continue
                n = send(bar, SB_GETPARTS, 0, 0) or 0
                texts = []
                for i in range(min(int(n), 32)):
                    ln = send(bar, SB_GETTEXTLENGTHW, i, 0)
                    if ln is None:
                        break
                    ln = int(ln) & 0xFFFF
                    if ln <= 0 or ln > 2000:
                        texts.append("")
                        continue
                    if send(bar, SB_GETTEXTW, i, mem) is None:
                        break
                    buf = ctypes.create_string_buffer((ln + 1) * 2)
                    got = ctypes.c_size_t(0)
                    if not k32.ReadProcessMemory(hp, mem, buf, (ln + 1) * 2, ctypes.byref(got)):
                        break
                    texts.append(buf.raw[:ln * 2].decode("utf-16-le", "replace"))
                if texts:
                    out.append(texts)
            finally:
                if mem:
                    k32.VirtualFreeEx(hp, mem, 0, 0x8000)
                k32.CloseHandle(hp)
    return out


def parse_panes(texts):
    """{"x": .., "y": .., "z": ..} from status bar pane texts ("X: 48924.5 µm"; "EncX: ..." is not X)."""
    out = {}
    for t in texts:
        m = re.match(r"\s*([XYZ])\s*:\s*(-?\d+(?:\.\d+)?)", t or "")
        if m:
            out.setdefault(m.group(1).lower(), float(m.group(2)))
            out.setdefault(m.group(1).lower() + "_text", m.group(2))
    return out


def learn(g, res, T, L):
    """A read by way 1 (the true text) and the screenshot: the characters' pictures there kept as templates (the "3"
    above all: made up at first)."""
    try:
        hits = find_labels(g, L)
        new = {}
        for k in ("X", "Y", "Z"):
            txt = res.get(k.lower() + "_text")
            if not txt or not hits[k]:
                continue
            _, x, y = hits[k][0]
            pos = x + L[k + ":"].shape[1]
            h = next(iter(T.values()))[0].shape[0]
            bg = float(np.median(g[y:y + h, x:pos + 60]))
            for i, c in enumerate(txt):
                t, w = T[c]
                # (where the character's template fits best: the first one near the first dark column after the
                # label, the next ones right after the one before, as read_number reads them)
                cols = (g[y:y + h, pos:pos + 14] < bg - 112).any(0) if i == 0 else None
                if cols is not None and not cols.any():
                    break
                starts = ([pos + int(np.argmax(cols)) + d for d in (-2, -1, 0, 1)] if i == 0 else
                          [pos + d for d in (-1, 0, 1, 2)])
                cands = [(_cc(t, q), q, st - pos) for st in starts for dy in (0, 1)
                         for q in [g[y + dy:y + dy + h, st - 1:st - 1 + w + 1]] if q.shape == t.shape]
                if not cands:
                    break
                best = max(cands, key=lambda q: q[0])
                if c.isdigit():
                    new.setdefault(c, []).append(best[1])
                pos += best[2] + w
        if new:
            old = {}
            if LEARNED.is_file():
                z = np.load(str(LEARNED))
                old = {k: z[k] for k in z.files}
            for c, cuts in new.items():
                old["c" + c] = np.mean(cuts, 0).astype(np.float32)
            np.savez(str(LEARNED), **old)
    except Exception:
        pass


def crop_png(img, box, scale=2):
    """The picture's box as a PNG data URL (scaled up: the small text readable)."""
    from PIL import Image
    x0, y0, x1, y1 = box
    a = np.asarray(img)[y0:y1, x0:x1]
    im = Image.fromarray(a.astype(np.uint8))
    im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    b = io.BytesIO()
    im.save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode("ascii")


def read_afm_position(image=None, keep_failed=None):
    """The AFM's X, Y, Z now (Fill): dict(x, y, z, src: "status bar" | "screenshot", crop: data URL, score) or
    dict(error, crop?).  image: a picture file instead of the screen (tests; the env FLAKEID_AFMREAD_IMAGE).
    keep_failed: a folder where a failed read's screenshot is kept (afm_fill_failed.png, .json)."""
    image = image or os.environ.get("FLAKEID_AFMREAD_IMAGE")
    if not image and sys.platform != "win32":
        return dict(error="only on the AFM's Windows PC")
    T, L = load_glyphs()
    direct = {}
    if not image:
        try:
            for panes in status_bar_texts():
                d = parse_panes(panes)
                if "x" in d and "y" in d:
                    direct = d
                    break
        except Exception:
            direct = {}
    try:
        if image:
            from PIL import Image
            img = np.asarray(Image.open(image).convert("RGB"))
        else:
            img = grab_screen()
    except Exception as e:
        if direct:
            return dict(direct, src="status bar")
        return dict(error=f"no screenshot: {type(e).__name__}: {e}")
    g = img.astype(float) @ np.array([0.299, 0.587, 0.114])
    r = read_image(g, T, L)
    crop = crop_png(img, r["box"]) if r.get("box") else None
    if direct:
        if r.get("box"):
            learn(g, direct, T, L)
        out = dict(direct, src="status bar", crop=crop)
        if "x" in r and (abs(r["x"] - direct["x"]) > 0.05 or abs(r["y"] - direct["y"]) > 0.05):
            out["ocr_differs"] = True
        return out
    if "error" in r:
        if keep_failed:
            try:
                from PIL import Image
                kf = Path(keep_failed)
                kf.mkdir(parents=True, exist_ok=True)
                Image.fromarray(img.astype(np.uint8)).save(str(kf / "afm_fill_failed.png"))
                (kf / "afm_fill_failed.json").write_text(json.dumps(dict(error=r["error"], at=time.strftime("%Y-%m-%d %H:%M:%S"))))
            except Exception:
                pass
        return dict(error=r["error"], crop=crop)
    return dict({k: v for k, v in r.items() if k != "box"}, src="screenshot", crop=crop)
