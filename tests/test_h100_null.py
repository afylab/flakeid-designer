"""(2026-12-16k) A piece without 100x pictures (its viewer's H100=null) is built with none, not stopping the run's build."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import make_catalog_100x as MC  # noqa: E402


def test_h100_null(tmp_path):
    (tmp_path / "index.html").write_text("<script>\nconst H100=null;\nconst X=1;\n</script>", encoding="utf-8")
    assert MC.h100(tmp_path) == {}


def test_h100_map(tmp_path):
    (tmp_path / "index.html").write_text('<script>\nconst H100={"3":[{"f":"a.jpg"}]};\n</script>', encoding="utf-8")
    assert MC.h100(tmp_path) == {"3": [{"f": "a.jpg"}]}
