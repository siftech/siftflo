"""Test files need names of their own: pytest imports them by name alone
(there are no packages under tests/), so two files of one name, in tests/
and tests/browser/ say, stop the whole run before it starts."""

from collections import Counter
from pathlib import Path

TESTS = Path(__file__).resolve().parent


def test_every_test_file_has_a_name_of_its_own():
    names = Counter(path.name for path in TESTS.rglob("test_*.py"))
    assert [name for name, count in names.items() if count > 1] == []
