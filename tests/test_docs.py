"""The names in the documentation are those of the code. check_dist.py runs the README."""

import re
from pathlib import Path

from pytest_duckmut.mutate import OFF_BY_DEFAULT, OPERATORS

ROOT = Path(__file__).parents[1]
CHANGES = (ROOT / "docs/user_guide/changes.md").read_text("utf-8")
REFERENCE = (ROOT / "docs/user_guide/reference.md").read_text("utf-8")


def rows(text, heading):
    """The first cell of each row of the table under a heading."""
    section = text.partition(f"\n## {heading}\n")[2].partition("\n## ")[0]
    return re.findall(r"^\| `([^`]+)`", section, re.M)


def test_each_operator_is_in_the_right_table():
    names = {operator.__name__ for operators in OPERATORS.values() for operator in operators}
    assert sorted(rows(CHANGES, "What is changed")) == sorted(names - {*OFF_BY_DEFAULT})
    assert sorted(rows(CHANGES, "Off by default")) == sorted(OFF_BY_DEFAULT)


def test_each_option_is_documented(pytestconfig):
    (group,) = [g for g in pytestconfig._parser._groups if g.name == "duckmut"]
    options = [name for option in group.options for name in option.names()]
    assert [row.partition(" ")[0] for row in rows(REFERENCE, "Options")] == options
