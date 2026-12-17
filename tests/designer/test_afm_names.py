"""(2026-12-16j) AFM files linked to flakes by name: afmplan.name_rule / match_names."""
import pytest

from flakeid_designer import afmplan as A


def test_match_by_first_part():
    files = ["d/M1.001", "d/M1.002", "d/m10.000", "d/M2_x.spm", "d/M3.spm", "d/M11.001"]
    match, rest = A.match_names('"M"+str(n)', [1, 2, 3, 10], files)
    assert match == {1: ["d/M1.001", "d/M1.002"], 3: ["d/M3.spm"], 10: ["d/m10.000"]}
    assert rest == ["d/M2_x.spm", "d/M11.001"]


@pytest.mark.parametrize("expr,n,want", [('f"M{n:03d}"', 5, "M005"), ('"S"+str(n+100)', 5, "S105"), ("str(n).zfill(2)", 5, "05"),
                                         ("n", 7, "7"), ('"F"+str(n%10)', 13, "F3")])
def test_allowed(expr, n, want):
    assert A.name_rule(expr)(n) == want


@pytest.mark.parametrize("expr", ['__import__("os")', "n.__class__", 'open("x")', "[1, 2]", '"a"*1000', "lambda: 1",
                                  'f"{n:>99999}"', "str(n).zfill(99999)", '"{}".format(n)', "", "M+", "().__class__"])
def test_refused(expr):
    with pytest.raises(ValueError):
        A.name_rule(expr)(1)


def test_error_for_a_flake():
    with pytest.raises(ValueError, match="n=1"):
        A.match_names('str(n)[3]', [1], ["1.spm"])
