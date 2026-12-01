import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "outils"))
from identite import SLUG_SQL, slug  # noqa: E402

UUID_F = "0F1E2D3C-aaaa-bbbb-cccc-" + "dddddddddddd"


def test_slug_python_egal_sql():
    entrees = ["jean-luc.dupont@x.fr", "A.B@x.fr", "abc@x.fr", UUID_F]
    attendu = ["jean_luc_dupont", "a_b", "abc", "0f1e2d3c_aaaa_bbbb_cccc_dddddddddddd"]
    assert [slug(e) for e in entrees] == attendu
    assert "current_user()" in SLUG_SQL
