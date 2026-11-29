"""Stacks kept in a folder of their own (docs/stack_workflow.md, "Stack folders"): <folder>/<name>.stack (JSON,
vdw-stack/1) with the pick-up pictures and attachments in 01_stacking/, each fabrication step in NN_<step>/ (step.json
and its photos), the better-microscope originals in final/ and the KLayout files in klayout/.

The page knows a folder stack by an id made from the folder's path ("d~" + 16 hex); its files are served at
/stackfile/<id>/<path in the folder>.  Inside the .stack file those references are written "stack:<path in the
folder>", so the folder can be moved or opened from another computer (another drive letter) as it is.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import time
import urllib.parse
from pathlib import Path

try:
    from . import people as PP
except ImportError:                                  # (run as a script)
    import people as PP                              # type: ignore

PREFIX = "d~"
REF = "stack:"
LOCK = ".designer_lock.json"
STEP_RE = re.compile(r"^(\d{1,3})_")
PIC_EXT = (".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp")
# um per pixel of the device-photo microscope (BX51 + its camera), as the page's FAB_UM: for pictures named *_<N>x.*
UM_PER_PX = {"5x": 2.1788, "10x": 1.0894, "20x": 0.5447, "50x": 0.22839, "100x": 0.11419, "150x": 0.07613}
OBJ_RE = re.compile(r"(?:^|[_\- .])([0-9!]{1,3})\s*[xX](?=$|[_\- .(])")
MAX_RECENT = 15


class Conflict(Exception):
    def __init__(self, info):
        super().__init__("saved elsewhere since it was opened")
        self.info = info


def is_folder_id(sid):
    return isinstance(sid, str) and sid.startswith(PREFIX)


def _hid(key):
    return PREFIX + hashlib.sha1(key.encode("utf-8")).hexdigest()[:16]


def folder_id(folder):
    """(2026-11-27e) A folder on the lab share: made from its path below Microscope Images (lower case: the share does
    not tell case apart), so the stack has one id on every computer (Mac /Volumes/..., PC Z:\\ or \\\\NAS-...).  The id
    goes into the shared pick-up decisions ("used", design_id): before, a stack had another id on each computer, and
    undoing a pick-up elsewhere left the flake "used".  A folder elsewhere: from its whole path, as before."""
    tail = PP._images_split(folder)
    if tail is not None:
        return _hid("share:" + "/".join(tail).lower())
    return legacy_folder_id(folder)


def legacy_folder_id(folder):
    """The id before 2026-11-27e: from the folder's path as this computer writes it."""
    return _hid(os.path.normcase(os.path.abspath(str(folder))).rstrip("\\/"))


# the ways the lab computers reached the share before 2026-11-27e (their ids are in older decisions and browser copies)
LEGACY_SHARES = ([f"{c}:" for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"]
                 + [r"\\NAS-E6-27-E4\Documents", r"\\128.111.16.66\Documents"])
LEGACY_MAC = "/Volumes/Documents"


def legacy_ids(folder):
    """Every id the folder may have had before 2026-11-27e: this computer's, and for a folder on the share the ids
    of a PC (any drive letter, the share's name or address) and of a Mac."""
    out = {legacy_folder_id(folder)}
    tail = PP._images_split(folder)
    if tail is not None:
        for r in LEGACY_SHARES:
            out.add(_hid("\\".join([r, "Microscope Images"] + tail).lower()))
        out.add(_hid("/".join([LEGACY_MAC, "Microscope Images"] + tail)))
    out.discard(folder_id(folder))
    return sorted(out)


def same_folder(path, sid):
    return sid == folder_id(path) or sid in legacy_ids(path)


def safe_part(name, fallback="step"):
    return re.sub(r"[^A-Za-z0-9_-]+", "_", str(name or "")).strip("_")[:60] or fallback


def stack_files(folder):
    try:
        return sorted(p for p in Path(folder).glob("*.stack") if not p.name.startswith((".", "._")))
    except OSError:
        return []


def choose_file(folder):
    """The folder's .stack file: the only one, else the newest (as the scanner's Device photos); None if none."""
    fs = stack_files(folder)
    if len(fs) <= 1:
        return fs[0].name if fs else None
    return max(fs, key=lambda f: f.stat().st_mtime).name


def _walk(x, fn):
    if isinstance(x, dict):
        return {k: _walk(v, fn) for k, v in x.items()}
    if isinstance(x, list):
        return [_walk(v, fn) for v in x]
    return fn(x) if isinstance(x, str) else x


def to_file(body, sid):
    """Page -> file: /stackfile/<sid>/<path> -> stack:<path> (sid: one id, or a list: the stack's old ids too)."""
    pres = [f"/stackfile/{x}/" for x in ([sid] if isinstance(sid, str) else sid)]

    def fn(s):
        for pre in pres:
            if s.startswith(pre):
                return REF + urllib.parse.unquote(s[len(pre):])
        return s
    return _walk(body, fn)


def to_page(body, sid):
    """File -> page: stack:<path> -> /stackfile/<sid>/<path> (quoted)."""
    return _walk(body, lambda s: url(sid, s[len(REF):]) if s.startswith(REF) else s)


def url(sid, rel):
    return f"/stackfile/{sid}/" + "/".join(urllib.parse.quote(q) for q in str(rel).replace("\\", "/").split("/") if q)


def unique_name(d, name):
    """A safe file name for `name` not yet used in folder d (name_2.jpg, ...)."""
    safe = re.sub(r"[^A-Za-z0-9_.~@+-]+", "_", Path(str(name)).name).strip("._")[-120:] or "picture.jpg"
    stem, ext = os.path.splitext(safe)
    fn, k = safe, 2
    while (Path(d) / fn).exists():
        fn, k = f"{stem}_{k}{ext}", k + 1
    return fn


def photo_entry(p, fn):
    """A step.json photo from the page's description of a picture."""
    def num(v):
        try:
            return float(v) if v not in (None, "") and float(v) > 0 else None
        except (TypeError, ValueError):
            return None
    return dict(objective=(str(p.get("objective") or "").strip() or "picture")[:40], label=(str(p.get("label") or "").strip() or "main")[:60],
                file=fn, um_per_px=num(p.get("um_per_px")), w=int(p["w"]) if num(p.get("w")) else None,
                h=int(p["h"]) if num(p.get("h")) else None)


_STEP_T = {}                                         # step.json path -> (mtime_ns, size, its time): read once per change


def _step_time(d):
    """A step's time (its step.json taken / at), for ordering; read again only when the file changes (the share)."""
    p = Path(d) / "step.json"
    try:
        st = p.stat()
        c = _STEP_T.get(str(p))
        if c and c[0] == st.st_mtime_ns and c[1] == st.st_size:
            return c[2]
        j = json.loads(p.read_text(encoding="utf-8"))
        t = float(j.get("taken") or j.get("at") or 0)
        _STEP_T[str(p)] = (st.st_mtime_ns, st.st_size, t)
        return t
    except (OSError, ValueError, TypeError, AttributeError):
        return 0.0


def step_dirs(folder):
    """[(number, name)] of the step folders (holding a step.json), in order: the NN_<step> folders by their number, and
    (2026-11-29b) picture folders used in place under their own names (number 0) among them by the time of their
    pictures."""
    num, other = [], []
    try:
        for d in Path(folder).iterdir():
            if d.name.startswith(".") or not d.is_dir() or not (d / "step.json").is_file():
                continue
            m = STEP_RE.match(d.name)
            if m:
                num.append((int(m.group(1)), d.name))
            else:
                other.append((_step_time(d), d.name))
    except OSError:
        pass
    num.sort()
    if not other:
        return num
    other.sort()
    out, i = [], 0
    for n, name in num:
        t = _step_time(Path(folder) / name)
        while i < len(other) and t and other[i][0] < t:
            out.append((0, other[i][1]))
            i += 1
        out.append((n, name))
    return out + [(0, name) for _, name in other[i:]]


def objective_of(name):
    """'100x' from a picture named like DQD12_tgetch_100x.jpg ('!00x', a slip of the shift key, read as 100x), or None."""
    m = OBJ_RE.search(Path(name).stem)
    return (m.group(1).replace("!", "1").lstrip("0") or "0") + "x" if m else None


def picture_size(p):
    try:
        from PIL import Image
        with Image.open(str(p)) as im:                   # (the header only)
            return im.size
    except Exception:
        return None, None


def folder_pictures(d):
    """The pictures directly in folder d (sorted by name), each dict(name, objective, um_per_px, w, h, label)."""
    out = []
    for p in sorted(Path(d).iterdir(), key=lambda q: q.name.lower()):
        if p.is_file() and not p.name.startswith(".") and p.suffix.lower() in PIC_EXT:
            o = objective_of(p.name)
            w, h = picture_size(p)
            out.append(dict(name=p.name, objective=o or "picture", um_per_px=UM_PER_PX.get(o or ""), w=w, h=h, label="main"))
    for x in out:                                        # (two pictures at one magnification: told apart by name)
        if sum(1 for y in out if y["objective"] == x["objective"]) > 1:
            x["label"] = Path(x["name"]).stem[:60]
    return out


def next_number(folder):
    n = 1                                                  # (01_stacking counts as 01)
    try:
        for d in Path(folder).iterdir():
            m = STEP_RE.match(d.name)
            if m and d.is_dir():
                n = max(n, int(m.group(1)))
    except OSError:
        pass
    return n + 1


def read_step(folder, dname, sid):
    """A step folder's step.json as the page's fabrication step."""
    try:
        j = json.loads((Path(folder) / dname / "step.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    u = (lambda f: url(sid, f"{dname}/{f}") if f else None)
    photos = []
    for p in j.get("photos") or []:
        photos.append(dict(objective=p.get("objective"), label=p.get("label") or "main", um_per_px=p.get("um_per_px"),
                           w=p.get("w"), h=p.get("h"), url=u(p.get("file")), thumb=u(p.get("thumb") or p.get("file")),
                           align=p.get("align"),
                           terrace_map=u(p.get("terrace_map")),
                           terraces=[dict(n=t.get("n"), area_um2=t.get("area_um2"), contrast=t.get("contrast"), hc=u(t.get("hc")))
                                     for t in p.get("terraces") or []]))
    page = j.get("page") or next((h.name for h in sorted((Path(folder) / dname).glob("*.html")) if not h.name.startswith(".")), None)
    return dict(id="dir:" + dname, dir=dname, title=j.get("name") or dname, description=j.get("description") or "",
                at=j.get("at"), taken=j.get("at"), by=j.get("by"), device=j.get("device"), oxide_nm=j.get("oxide_nm"),
                source=j.get("source"), set=dname, photos=photos,
                page=u(page) if page and (Path(folder) / dname / page).is_file() else None)


class Folders:
    """The folder stacks this designer has opened (the id -> folder), its recent list (in the config), and their
    files."""

    def __init__(self, load_config, save_config, user_name):
        self.load_config, self.save_config, self.user_name = load_config, save_config, user_name
        self.reg = {}                                     # id -> [folder Path, file name]

    # -- which folder
    def recents(self):
        return [dict(r, id=folder_id(r["path"])) for r in (self.load_config().get("recent_stacks") or []) if r.get("path")]

    def remember(self, sid, name=None):
        folder, fname = self.reg[sid]
        cfg = self.load_config()
        rs = [r for r in cfg.get("recent_stacks") or [] if r.get("path") and not same_folder(r["path"], sid)
              and Path(r["path"]) != Path(folder)]
        rs.insert(0, dict(path=str(folder), file=fname, name=name or Path(fname).stem, at=int(time.time() * 1000)))
        cfg["recent_stacks"] = rs[:MAX_RECENT]
        self.save_config(cfg)

    def forget(self, sid):
        cfg = self.load_config()
        cfg["recent_stacks"] = [r for r in cfg.get("recent_stacks") or [] if r.get("path") and not same_folder(r["path"], sid)]
        self.save_config(cfg)
        self.reg.pop(sid, None)

    def where(self, sid):
        """(folder, file name) of a folder stack id: opened in this session, else from the recent list; else None."""
        if sid in self.reg:
            return self.reg[sid]
        for r in self.recents():
            if r["id"] == sid or sid in legacy_ids(r["path"]):       # (an id from before 2026-11-27e: a browser's copy)
                self.reg[sid] = [Path(r["path"]), r.get("file") or choose_file(r["path"]) or safe_part(Path(r["path"]).name) + ".stack"]
                return self.reg[sid]
        return None

    def register(self, path):
        """A folder (or a .stack file in it) -> (id, folder, file name, exists)."""
        p = Path(path)
        if p.suffix.lower() == ".stack" and not p.is_dir():
            folder, fname = p.parent, p.name
        else:
            folder, fname = p, choose_file(p)
        if not folder.is_dir():
            raise ValueError(f"{folder}: not a folder (or not reachable: is the share connected?)")
        exists = bool(fname) and (folder / fname).is_file()
        fname = fname or safe_part(folder.name, "stack") + ".stack"
        sid = folder_id(folder)
        self.reg[sid] = [folder, fname]
        return sid, folder, fname, exists

    # -- reading
    def sig(self, sid):
        w = self.where(sid)
        if not w:
            return "none"
        folder, fname = w
        try:
            st = (folder / fname).stat()
            s = f"{st.st_mtime_ns}-{st.st_size}"
        except OSError:
            s = "missing"
        for _, d in step_dirs(folder):
            try:
                s += f"|{d}-{(folder / d / 'step.json').stat().st_mtime_ns}"
            except OSError:
                pass
        return s

    def read(self, sid):
        """The stack as the page uses it (references as URLs, fabrication steps from the step folders, _sig, folder,
        file) or None."""
        w = self.where(sid)
        if not w:
            return None
        folder, fname = w
        f = folder / fname
        try:
            st = f.stat()
            j = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        if not isinstance(j, dict):
            return None
        j = to_page(j, sid)
        fab = j.get("fab") if isinstance(j.get("fab"), dict) else {}
        removed = set(fab.get("removed") or [])
        steps = [s for s in fab.get("steps") or [] if not s.get("dir")]
        steps += [s for s in (read_step(folder, d, sid) for _, d in step_dirs(folder) if d not in removed) if s]
        j["fab"] = dict(fab, steps=steps)
        j["_sig"] = f"{j.get('rev', 0)}-{st.st_mtime_ns}-{st.st_size}"
        j["folder"], j["file"] = str(folder), fname
        j["_ids"] = [x for x in [folder_id(folder)] + legacy_ids(folder) if x != sid]   # (the decisions it made before)
        return j

    def listing(self):
        """(signature, [dict(id, data)]) of the folder stacks opened in this session."""
        sids = sorted(self.reg)
        sig = "|".join(f"{s}:{self.sig(s)}" for s in sids)
        out = []
        for s in sids:
            d = self.read(s)
            if d is not None:
                out.append(dict(id=s, data=d))
        return sig, out

    # -- writing
    def put(self, sid, body, host):
        """Save the stack (as Store.put_stack: the version the page opened must still be the file's, else Conflict;
        rev counted, `updated` later than the version replaced).  The fabrication steps of step folders are not kept in
        the file: their name and description are written back to their step.json."""
        w = self.where(sid)
        if not w:
            raise OSError("this stack's folder is not known here: open it again (Open...)")
        folder, fname = w
        if not folder.is_dir():
            raise OSError(f"{folder}: not reachable (is the share connected?)")
        body = dict(body, by=body.get("by") or self.user_name())
        base, force = body.pop("_base", None), body.pop("_force", False)
        bsig = body.pop("_base_sig", None)
        for k in ("_sig", "_offline", "_ids", "folder", "file"):
            body.pop(k, None)
        f = folder / fname
        cur, csig = None, None
        try:
            st = f.stat()
            cur = json.loads(f.read_text(encoding="utf-8"))
            csig = f"{cur.get('rev', 0)}-{st.st_mtime_ns}-{st.st_size}" if isinstance(cur, dict) else None
        except (OSError, ValueError):
            cur = None
        cur = cur if isinstance(cur, dict) else None
        other = cur and not force and cur.get("session") != body.get("session")
        if other and (csig != bsig if bsig else (base is not None and (cur.get("updated") or 0) > base)):
            raise Conflict(dict(by=cur.get("by"), at=cur.get("updated"), host=cur.get("saved_on")))
        fab = body.get("fab") if isinstance(body.get("fab"), dict) else None
        if fab:
            for s in fab.get("steps") or []:
                if s.get("dir"):
                    self._step_back(folder, s)
            fab = dict(fab, steps=[s for s in fab.get("steps") or [] if not s.get("dir")])
            body["fab"] = fab
        body = to_file(body, [sid, folder_id(folder)] + legacy_ids(folder))
        body["format"] = body.get("format") or "vdw-stack/1"
        body["saved_on"] = host
        body["rev"] = int((cur or {}).get("rev") or 0) + 1
        body["updated"] = max(int(body.get("updated") or 0), int(time.time() * 1000), int((cur or {}).get("updated") or 0) + 1)
        tmp = folder / f".{fname}.tmp"
        tmp.write_text(json.dumps(body, indent=1), encoding="utf-8")
        os.replace(str(tmp), str(f))
        st = f.stat()
        return dict(sig=f"{body['rev']}-{st.st_mtime_ns}-{st.st_size}", rev=body["rev"], updated=body["updated"])

    @staticmethod
    def _step_back(folder, s):
        p = Path(folder) / s["dir"] / "step.json"
        try:
            j = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        name, desc = s.get("title") or j.get("name"), s.get("description") or ""
        if j.get("name") == name and (j.get("description") or "") == desc:
            return
        j["name"], j["description"] = name, desc
        tmp = p.with_name(".step.json.tmp")
        tmp.write_text(json.dumps(j, indent=1), encoding="utf-8")
        os.replace(str(tmp), str(p))

    def lock(self, sid, session, host, release=False, stale_s=150):
        w = self.where(sid)
        if not w or not w[0].is_dir():
            return True, None
        f = w[0] / LOCK
        try:
            other = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else None
        except (OSError, ValueError):
            other = None
        mine = other is not None and other.get("session") == session
        if release:
            if mine:
                try:
                    f.unlink()
                except OSError:
                    pass
            return True, None
        if other and not mine and time.time() - (other.get("beat") or 0) < stale_s:
            return False, dict(by=other.get("by"), host=other.get("host"), since=other.get("since"))
        try:
            f.write_text(json.dumps(dict(session=session, by=self.user_name(), host=host, beat=time.time(),
                                         since=(other or {}).get("since") if mine else time.time())), encoding="utf-8")
        except OSError:
            pass
        return True, None

    # -- files
    def file(self, sid, parts):
        """The file at <folder>/<parts...> (no way out of the folder) or None."""
        w = self.where(sid)
        if not w or not parts or any(q in ("", ".", "..") or "\\" in q or ":" in q for q in parts):
            return None
        p = w[0].joinpath(*parts)
        return p if p.is_file() else None

    def set_align(self, sid, dname, fname, align):
        """A step photo's placement on the substrate's layout (the aligned photos), written into its step.json."""
        w = self.where(sid)
        if not w or not dname or dname in (".", "..") or "/" in dname or "\\" in dname:
            return False
        p = w[0] / dname / "step.json"
        try:
            j = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return False
        hit = False
        for ph in j.get("photos") or []:
            if ph.get("file") == fname:
                ph["align"], hit = align, True
        if hit:
            tmp = p.with_name(".step.json.tmp")
            tmp.write_text(json.dumps(j, indent=1, allow_nan=False), encoding="utf-8")
            os.replace(str(tmp), str(p))
        return hit

    def put_file(self, sid, src):
        """A file (the substrate's GDS) copied into the stack's folder under its own name (unchanged when the same file
        is there already, else name_2, ...); returns (its URL, its name, its path)."""
        w = self.where(sid)
        if not w:
            raise OSError("this stack's folder is not known here: open it again (Open...)")
        src = Path(src)
        dst = w[0] / src.name
        if not (dst.is_file() and dst.stat().st_size == src.stat().st_size and dst.read_bytes() == src.read_bytes()):
            dst = w[0] / unique_name(w[0], src.name)
            shutil.copy2(str(src), str(dst))
        return url(sid, dst.name), dst.name, dst

    def dir_of(self, sid, sub):
        w = self.where(sid)
        return (w[0] / sub) if w else None

    def store(self, sid, data, name, sub="01_stacking", stamp=True):
        """Write an upload into <folder>/<sub>/ under a new name; returns (its URL, its file name, its path)."""
        w = self.where(sid)
        if not w:
            raise OSError("this stack's folder is not known here: open it again (Open...)")
        d = w[0] / sub
        d.mkdir(parents=True, exist_ok=True)
        safe = re.sub(r"[^A-Za-z0-9_.~@+-]+", "_", Path(name).name).strip("._")[-120:] or "file"
        if stamp:
            safe = f"{time.strftime('%Y%m%d_%H%M%S')}_{safe}"
        stem, ext = os.path.splitext(safe)
        fn, k = safe, 2
        while (d / fn).exists():
            fn, k = f"{stem}_{k}{ext}", k + 1
        (d / fn).write_bytes(data)
        return url(sid, f"{sub}/{fn}"), fn, d / fn

    def new_step(self, sid, title, description, by, photos):
        """A new step folder NN_<title> from pictures taken any way (another microscope, SEM, a phone): photos =
        [{name, data (bytes), objective, label, um_per_px, w, h}], written under their own names (made safe and
        unique) with a step.json.  Returns the page's step."""
        w = self.where(sid)
        if not w:
            raise OSError("this stack's folder is not known here: open it again (Open...)")
        folder, fname = w
        name = (title or "").strip() or "step"
        dname = f"{next_number(folder):02d}_{safe_part(name)}"
        dst = folder / dname
        dst.mkdir(parents=True)
        out = []
        for p in photos:
            fn = unique_name(dst, p.get("name") or "picture.jpg")
            (dst / fn).write_bytes(p["data"])
            out.append(photo_entry(p, fn))
        now = int(time.time() * 1000)
        j = dict(format="vdw-fabstep/1", name=name, description=description or "", device=Path(fname).stem, photos=out,
                 taken=now, at=now, by=by, source="designer: new step from pictures")
        (dst / "step.json").write_text(json.dumps(j, indent=1), encoding="utf-8")
        return read_step(folder, dname, sid)

    def inside(self, sid, src):
        """(the stack's folder, the name of src when src is a folder directly in it, else None)."""
        w = self.where(sid)
        if not w:
            raise OSError("this stack's folder is not known here: open it again (Open...)")
        try:
            rel = Path(src).resolve().relative_to(w[0].resolve())
        except (ValueError, OSError):
            rel = None
        return w, (rel.parts[0] if rel is not None and len(rel.parts) == 1 else None)

    def step_from_folder(self, sid, src, title, description, by):
        """(2026-11-29b) A fabrication step from a folder of plain pictures (e.g. DQD12/tgetch): a folder directly in
        the stack's folder is used where it is (a step.json written into it: nothing copied or renamed); one elsewhere
        is copied into a new NN_<step> folder as before.  The objective of each picture is read from its name (_100x)."""
        (folder, fname), name = self.inside(sid, src)
        src = Path(src)
        if name is not None and (src / "step.json").is_file():
            return read_step(folder, name, sid)          # (already a step)
        pics = folder_pictures(src)
        if not pics:
            raise ValueError(f"{src}: no pictures (.jpg .png .tif .bmp) directly in this folder")
        if name is None:
            photos = [dict(p, data=(src / p["name"]).read_bytes()) for p in pics]
            return self.new_step(sid, title or src.name, description, by, photos)
        if name == "01_stacking":
            raise ValueError("01_stacking holds the stacking pictures: choose the step's own folder")
        now = int(time.time() * 1000)
        taken = min(int((src / p["name"]).stat().st_mtime * 1000) for p in pics)
        j = dict(format="vdw-fabstep/1", name=(title or "").strip() or name, description=description or "",
                 device=Path(fname).stem, photos=[photo_entry(p, p["name"]) for p in pics], taken=taken, at=now, by=by,
                 source="designer: the folder used in place")
        p = src / "step.json"
        tmp = src / ".step.json.tmp"
        tmp.write_text(json.dumps(j, indent=1), encoding="utf-8")
        os.replace(str(tmp), str(p))
        return read_step(folder, name, sid)

    def pictures_in(self, sid, src, sub="final"):
        """(2026-11-29b) The pictures of a folder for the stack's final pictures, as URLs: a folder in the stack's folder
        used where it is; one elsewhere copied into <stack>/<sub>/ first (names kept, made unique)."""
        (folder, _), name = self.inside(sid, src)
        src = Path(src)
        pics = folder_pictures(src)
        if not pics:
            raise ValueError(f"{src}: no pictures (.jpg .png .tif .bmp) directly in this folder")
        if name is None:
            d = folder / sub
            d.mkdir(parents=True, exist_ok=True)
            for p in pics:
                fn = unique_name(d, p["name"])
                shutil.copy2(str(src / p["name"]), str(d / fn))
                p["name"] = fn
            name = sub
        return [dict(p, url=url(sid, f"{name}/{p['name']}")) for p in pics]

    def import_step(self, sid, src, title, description, by, photo_set=None):
        """A new step folder NN_<title> from a set of device photos: a step folder of the scanner (step.json: its files
        copied) or an older Device photos folder (*_photos.json + its record from Store.device_photo_set: converted).
        Returns the page's step."""
        w = self.where(sid)
        if not w:
            raise OSError("this stack's folder is not known here: open it again (Open...)")
        folder, fname = w
        src = Path(src)
        device = Path(fname).stem
        name = (title or "").strip() or "step"
        dname = f"{next_number(folder):02d}_{safe_part(name)}"
        dst = folder / dname
        dst.mkdir(parents=True)
        now = int(time.time() * 1000)
        if (src / "step.json").is_file():
            j = json.loads((src / "step.json").read_text(encoding="utf-8"))
            for f in src.iterdir():
                if f.is_file() and f.name != "step.json" and not f.name.startswith("."):
                    shutil.copy2(str(f), str(dst / f.name))
            j.update(name=name, description=description or j.get("description") or "")
        else:
            rec = photo_set or {}
            if not rec.get("photos"):
                raise ValueError(f"{src}: no device photos here (a step folder with step.json, or the scanner's Device photos with *_photos.json)")
            stem = f"{safe_part(device, 'device')}_{safe_part(name)}"
            used, photos = set(), []

            def cp(rel, want):
                if not rel:
                    return None
                b, ext = os.path.splitext(want)
                fn, k = want, 2
                while fn in used:
                    fn, k = f"{b}_{k}{ext}", k + 1
                used.add(fn)
                shutil.copy2(str(src / rel), str(dst / fn))
                return fn
            for p in rec.get("photos") or []:
                mag = safe_part(p.get("objective"), "x")
                fn = cp(p.get("jpg"), f"{stem}_{mag}.jpg")
                photos.append(dict(objective=p.get("objective"), label=p.get("label") or "main", file=fn, um_per_px=p.get("um_per_px"),
                                   w=p.get("w"), h=p.get("h"), terrace_map=cp(p.get("terrace_map"), f"{stem}_{mag}_terraces.jpg"),
                                   terraces=[dict(n=t.get("n"), area_um2=t.get("area_um2"), contrast=t.get("contrast"),
                                                  hc=cp(t.get("hc"), f"{stem}_{mag}_T{t.get('n')}.jpg")) for t in p.get("terraces") or []]))
            j = dict(format="vdw-fabstep/1", name=name, description=description or "", device=device,
                     oxide_nm=rec.get("oxide_nm"), photos=photos, taken=int(src.stat().st_mtime * 1000))
        j.update(at=now, by=by, source="designer import", imported_from=str(src))
        (dst / "step.json").write_text(json.dumps(j, indent=1), encoding="utf-8")
        return read_step(folder, dname, sid)
