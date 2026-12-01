import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "outils"))
from journal import journal  # noqa: E402


def test_format_et_masquage(capsys):
    journal("lane", "appel token=abc123")
    err = capsys.readouterr().err
    assert re.match(r"^\[lane\] \d\d:\d\d:\d\dZ ", err)
    assert "abc123" not in err and err.endswith("\n")
