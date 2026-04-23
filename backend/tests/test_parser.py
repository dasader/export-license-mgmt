# backend/tests/test_parser.py
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from parse_pdf import has_korean, is_control_number, build_tree


def test_has_korean_with_korean():
    assert has_korean("복합재료 구조물") is True

def test_has_korean_with_english():
    assert has_korean("CATEGORY 1 - SPECIAL MATERIALS") is False

def test_has_korean_with_mixed():
    assert has_korean("사용않음(Not used since 2015)") is True

def test_is_control_number_base():
    assert is_control_number("1A001") is True

def test_is_control_number_with_dot():
    assert is_control_number("1A002.a") is True

def test_is_control_number_deep():
    assert is_control_number("1A002.a.1") is True

def test_is_control_number_very_deep():
    assert is_control_number("1A004.a.4.a") is True

def test_is_control_number_category_header():
    assert is_control_number("1A") is False

def test_is_control_number_regime_code():
    assert is_control_number("(IL1.A.1)") is False

def test_is_control_number_bracket():
    assert is_control_number("[중첩구조]") is False

def test_is_control_number_page_num():
    assert is_control_number("- 4 -") is False

def test_build_tree_single_level():
    flat = [
        {"control_number": "1A001", "description": "설명1"},
        {"control_number": "1A002", "description": "설명2"},
    ]
    tree = build_tree(flat)
    assert len(tree) == 2
    assert tree[0]["control_number"] == "1A001"
    assert tree[0]["children"] == []

def test_build_tree_with_children():
    flat = [
        {"control_number": "1A002", "description": "부모설명"},
        {"control_number": "1A002.a", "description": "자식설명a"},
        {"control_number": "1A002.b", "description": "자식설명b"},
    ]
    tree = build_tree(flat)
    assert len(tree) == 1
    assert tree[0]["control_number"] == "1A002"
    assert len(tree[0]["children"]) == 2
    assert tree[0]["children"][0]["control_number"] == "1A002.a"

def test_build_tree_deep_nesting():
    flat = [
        {"control_number": "1A002", "description": "루트"},
        {"control_number": "1A002.a", "description": "레벨1"},
        {"control_number": "1A002.a.1", "description": "레벨2"},
    ]
    tree = build_tree(flat)
    assert len(tree) == 1
    level1 = tree[0]["children"][0]
    assert level1["control_number"] == "1A002.a"
    level2 = level1["children"][0]
    assert level2["control_number"] == "1A002.a.1"
    assert level2["children"] == []
