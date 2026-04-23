# backend/tests/test_api.py
import sys, os, json
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

SAMPLE_TREE = [
    {
        "control_number": "1A001",
        "description": "불소화합물로 만들어진 부품",
        "children": [
            {"control_number": "1A001.a", "description": "씰, 가스킷 등", "children": []}
        ]
    },
    {
        "control_number": "1A002",
        "description": "복합재료 구조물",
        "children": []
    }
]


@pytest.fixture
def client_with_data(tmp_path):
    p = tmp_path / "items.json"
    p.write_text(json.dumps(SAMPLE_TREE), encoding="utf-8")
    os.environ["DATA_PATH"] = str(p)
    import main as m
    m._reset_cache()
    yield TestClient(m.app)
    m._reset_cache()
    os.environ.pop("DATA_PATH", None)


@pytest.fixture
def client_no_data():
    os.environ["DATA_PATH"] = "/nonexistent/items.json"
    import main as m
    m._reset_cache()
    yield TestClient(m.app)
    m._reset_cache()
    os.environ.pop("DATA_PATH", None)


def test_health(client_with_data):
    res = client_with_data.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_list_items_returns_all_numbers(client_with_data):
    res = client_with_data.get("/api/items")
    assert res.status_code == 200
    numbers = res.json()
    assert "1A001" in numbers
    assert "1A001.a" in numbers
    assert "1A002" in numbers


def test_get_item_root_includes_children(client_with_data):
    res = client_with_data.get("/api/items/1A001")
    assert res.status_code == 200
    data = res.json()
    assert data["control_number"] == "1A001"
    assert data["description"] == "불소화합물로 만들어진 부품"
    assert len(data["children"]) == 1
    assert data["children"][0]["control_number"] == "1A001.a"


def test_get_item_child(client_with_data):
    res = client_with_data.get("/api/items/1A001.a")
    assert res.status_code == 200
    assert res.json()["control_number"] == "1A001.a"


def test_get_item_not_found_returns_404(client_with_data):
    res = client_with_data.get("/api/items/9Z999")
    assert res.status_code == 404
    assert "9Z999" in res.json()["detail"]


def test_get_item_no_data_returns_503(client_no_data):
    res = client_no_data.get("/api/items/1A001")
    assert res.status_code == 503
