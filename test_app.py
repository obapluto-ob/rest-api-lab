import pytest
from unittest.mock import patch, MagicMock
import app as flask_app

# Snapshot of the original mock database so tests can restore it
ORIGINAL_INVENTORY = [item.copy() for item in flask_app.inventory]


@pytest.fixture(autouse=True)
def reset_inventory():
    """Restore inventory list and id counter before every test."""
    flask_app.inventory.clear()
    flask_app.inventory.extend([item.copy() for item in ORIGINAL_INVENTORY])
    flask_app.next_id = len(ORIGINAL_INVENTORY) + 1


@pytest.fixture
def client():
    flask_app.app.config["TESTING"] = True
    with flask_app.app.test_client() as c:
        yield c


def post_item(client, product_name="Test Item", stock=10, price=1.99):
    return client.post(
        "/inventory",
        json={"product_name": product_name, "stock": stock, "price": price},
    )


def _mock_off(product_name="Oat Milk"):
    """Return a mock OpenFoodFacts response for a found product."""
    mock = MagicMock()
    mock.status_code = 200
    mock.json.return_value = {
        "status": 1,
        "product": {
            "product_name": product_name,
            "brands": "TestBrand",
            "ingredients_text": "Water, oats",
            "categories": "Plant-based milks",
            "quantity": "32 fl oz",
        },
    }
    return mock


def _mock_off_not_found():
    mock = MagicMock()
    mock.status_code = 200
    mock.json.return_value = {"status": 0}
    return mock


# ---------------------------------------------------------------------------
# GET /inventory
# ---------------------------------------------------------------------------

def test_get_inventory_returns_all_seeded_items(client):
    r = client.get("/inventory")
    assert r.status_code == 200
    assert len(r.get_json()) == len(ORIGINAL_INVENTORY)


def test_get_inventory_after_add(client):
    post_item(client)
    r = client.get("/inventory")
    assert len(r.get_json()) == len(ORIGINAL_INVENTORY) + 1


# ---------------------------------------------------------------------------
# GET /inventory/<id>
# ---------------------------------------------------------------------------

def test_get_item_returns_correct_item(client):
    r = client.get("/inventory/1")
    assert r.status_code == 200
    assert r.get_json()["id"] == 1


def test_get_item_not_found(client):
    r = client.get("/inventory/9999")
    assert r.status_code == 404


# ---------------------------------------------------------------------------
# POST /inventory
# ---------------------------------------------------------------------------

def test_create_item_success(client):
    r = post_item(client, "Granola Bar", stock=20, price=2.49)
    assert r.status_code == 201
    data = r.get_json()
    assert data["product_name"] == "Granola Bar"
    assert data["stock"] == 20
    assert data["price"] == 2.49
    assert "id" in data


def test_create_item_missing_product_name(client):
    r = client.post("/inventory", json={"stock": 5})
    assert r.status_code == 400


def test_create_item_appended_to_inventory(client):
    post_item(client, "New Item")
    assert any(i["product_name"] == "New Item" for i in flask_app.inventory)


# ---------------------------------------------------------------------------
# PATCH /inventory/<id>
# ---------------------------------------------------------------------------

def test_update_item_stock_and_price(client):
    r = client.patch("/inventory/1", json={"stock": 99, "price": 9.99})
    assert r.status_code == 200
    data = r.get_json()
    assert data["stock"] == 99
    assert data["price"] == 9.99


def test_update_item_partial_fields(client):
    original_price = flask_app.inventory[0]["price"]
    r = client.patch("/inventory/1", json={"stock": 5})
    assert r.status_code == 200
    assert r.get_json()["price"] == original_price  # price unchanged


def test_update_item_not_found(client):
    r = client.patch("/inventory/9999", json={"stock": 5})
    assert r.status_code == 404


def test_update_item_no_body(client):
    r = client.patch("/inventory/1", json=None, content_type="application/json")
    assert r.status_code == 400


# ---------------------------------------------------------------------------
# DELETE /inventory/<id>
# ---------------------------------------------------------------------------

def test_delete_item_success(client):
    r = client.delete("/inventory/1")
    assert r.status_code == 200
    assert client.get("/inventory/1").status_code == 404


def test_delete_item_removes_from_list(client):
    count_before = len(flask_app.inventory)
    client.delete("/inventory/1")
    assert len(flask_app.inventory) == count_before - 1


def test_delete_item_not_found(client):
    r = client.delete("/inventory/9999")
    assert r.status_code == 404


# ---------------------------------------------------------------------------
# GET /lookup/<barcode>
# ---------------------------------------------------------------------------

def test_lookup_returns_product_details(client):
    with patch("app.requests.get", return_value=_mock_off("Oat Milk")):
        r = client.get("/lookup/1234567890")
    assert r.status_code == 200
    data = r.get_json()
    assert data["product_name"] == "Oat Milk"
    assert data["brands"] == "TestBrand"
    assert data["barcode"] == "1234567890"


def test_lookup_does_not_modify_inventory(client):
    count_before = len(flask_app.inventory)
    with patch("app.requests.get", return_value=_mock_off()):
        client.get("/lookup/1234567890")
    assert len(flask_app.inventory) == count_before


def test_lookup_product_not_found(client):
    with patch("app.requests.get", return_value=_mock_off_not_found()):
        r = client.get("/lookup/0000000000")
    assert r.status_code == 404


# ---------------------------------------------------------------------------
# POST /lookup/<barcode>/add
# ---------------------------------------------------------------------------

def test_lookup_add_creates_item(client):
    with patch("app.requests.get", return_value=_mock_off("Oat Milk")):
        r = client.post("/lookup/1234567890/add", json={"stock": 15, "price": 3.99})
    assert r.status_code == 201
    data = r.get_json()
    assert data["product_name"] == "Oat Milk"
    assert data["stock"] == 15
    assert data["price"] == 3.99


def test_lookup_add_appends_to_inventory(client):
    count_before = len(flask_app.inventory)
    with patch("app.requests.get", return_value=_mock_off()):
        client.post("/lookup/1234567890/add", json={"stock": 5, "price": 2.00})
    assert len(flask_app.inventory) == count_before + 1


def test_lookup_add_product_not_found(client):
    with patch("app.requests.get", return_value=_mock_off_not_found()):
        r = client.post("/lookup/0000000000/add", json={"stock": 5})
    assert r.status_code == 404
