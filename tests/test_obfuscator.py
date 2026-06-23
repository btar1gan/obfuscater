import json

import pytest

from obfuscater.main import parse_targets
from obfuscater.obfuscator import Obfuscator


# ---- _apply_case ----------------------------------------------------------
@pytest.mark.parametrize("repl,orig,expected", [
    ("london", "KALI", "LONDON"),     # upper
    ("london", "kali", "london"),     # lower
    ("london", "Kali", "London"),     # title
    ("london", "kAli", "lOndon"),     # mixed -> per-char
])
def test_apply_case(repl, orig, expected):
    assert Obfuscator._apply_case(repl, orig) == expected


# ---- _split_compound ------------------------------------------------------
@pytest.mark.parametrize("token,parts", [
    ("KaliAPI", ["Kali", "API"]),
    ("BaseActivity", ["Base", "Activity"]),
    ("ALLUPPER", ["ALLUPPER"]),
    ("alllower", ["alllower"]),
    ("Word", ["Word"]),
    ("", []),
])
def test_split_compound(token, parts):
    assert Obfuscator._split_compound(token) == parts


# ---- obfuscate guards / modes --------------------------------------------
def test_empty_targets_returns_unchanged():
    obf = Obfuscator()
    text = "the quick brown fox"
    assert obf.obfuscate(text, []) == text          # no \b()\b corruption


def test_consistent_reuses_same_replacement():
    obf = Obfuscator(consistent=True)
    out = obf.obfuscate("Widget widget WIDGET", ["Widget"])
    a, b, c = out.split()
    # same base word, casing follows each in-text occurrence
    assert a.istitle() and b.islower() and c.isupper()
    assert a.lower() == b == c.lower()
    assert "widget" in obf.cache


def test_case_insensitive_matching():
    # lowercase text still matches a Title-case target
    obf = Obfuscator(consistent=True)
    out = obf.obfuscate("path/widget/end", ["Widget"])
    assert out != "path/widget/end"                  # it matched despite case diff


def test_deterministic_is_reproducible():
    text = "alpha beta alpha"
    a = Obfuscator(deterministic=True).obfuscate(text, ["alpha", "beta"])
    b = Obfuscator(deterministic=True).obfuscate(text, ["alpha", "beta"])
    assert a == b


def test_word_boundary():
    obf = Obfuscator(consistent=True)
    out = obf.obfuscate("id invalid /id/", ["id"])
    # "invalid" must be untouched; standalone "id" replaced
    assert "invalid" in out


def test_compound_suffix_preserved():
    obf = Obfuscator(consistent=True)
    out = obf.obfuscate("WidgetAPI", ["WidgetAPI"])
    assert out.endswith("API") and out != "WidgetAPI"


# ---- parse_targets --------------------------------------------------------
def test_parse_targets_comma():
    assert parse_targets("id, co ,x") == ["id", "co", "x"]


def test_parse_targets_single():
    assert parse_targets("Widget") == ["Widget"]


def test_parse_targets_file_crlf(tmp_path):
    p = tmp_path / "t.txt"
    p.write_bytes(b"id,co\r\nWidget\r\n")
    assert parse_targets(str(p)) == ["id", "co", "Widget"]


# ---- map round-trip + validation -----------------------------------------
def test_map_round_trip(tmp_path):
    m = tmp_path / "map.json"
    src = Obfuscator(consistent=True)
    first = src.obfuscate("Widget Widget", ["Widget"])
    src.save_map(str(m))

    reused = Obfuscator(load_map=str(m))
    assert reused.cache == src.cache
    # same target maps to the same base on a different run
    again = reused.obfuscate("Widget", ["Widget"])
    assert again.lower() == first.split()[0].lower()


def test_load_map_rejects_bad_value_types(tmp_path):
    m = tmp_path / "bad.json"
    m.write_text(json.dumps({"kali": 123}))
    with pytest.raises(ValueError):
        Obfuscator(load_map=str(m))


def test_load_map_rejects_non_object(tmp_path):
    m = tmp_path / "list.json"
    m.write_text(json.dumps(["a", "b"]))
    with pytest.raises(ValueError):
        Obfuscator(load_map=str(m))
