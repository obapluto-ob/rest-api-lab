from flask import Flask, jsonify, request, abort
import requests

app = Flask(__name__)

# Mock database array — data modeled after OpenFoodFacts API responses.
# Each item includes an id plus the fields OpenFoodFacts would provide.
inventory = [
    {
        "id": 1,
        "product_name": "Organic Almond Milk",
        "brands": "Silk",
        "barcode": "025293002456",
        "ingredients_text": "Filtered water, almonds, cane sugar, sea salt, sunflower lecithin",
        "category": "Plant-based milks",
        "quantity": "64 fl oz",
        "stock": 30,
        "price": 4.49,
    },
    {
        "id": 2,
        "product_name": "Cheerios",
        "brands": "General Mills",
        "barcode": "016000275287",
        "ingredients_text": "Whole grain oats, modified corn starch, sugar, salt, calcium carbonate",
        "category": "Breakfast cereals",
        "quantity": "8.9 oz",
        "stock": 50,
        "price": 3.99,
    },
    {
        "id": 3,
        "product_name": "Peanut Butter",
        "brands": "Jif",
        "barcode": "051500255681",
        "ingredients_text": "Roasted peanuts, sugar, molasses, fully hydrogenated vegetable oils, salt",
        "category": "Nut butters",
        "quantity": "16 oz",
        "stock": 25,
        "price": 3.49,
    },
    {
        "id": 4,
        "product_name": "Orange Juice",
        "brands": "Tropicana",
        "barcode": "048500205631",
        "ingredients_text": "100% pure squeezed pasteurized orange juice",
        "category": "Juices",
        "quantity": "52 fl oz",
        "stock": 40,
        "price": 4.99,
    },
    {
        "id": 5,
        "product_name": "Greek Yogurt",
        "brands": "Chobani",
        "barcode": "818290011006",
        "ingredients_text": "Cultured nonfat milk, evaporated cane juice, fruit pectin, locust bean gum",
        "category": "Dairy",
        "quantity": "5.3 oz",
        "stock": 60,
        "price": 1.49,
    },
]

# Tracks the next available ID
next_id = len(inventory) + 1


def get_next_id():
    global next_id
    current = next_id
    next_id += 1
    return current


def find_item(item_id):
    """Return the item dict from the inventory list by id, or None."""
    return next((item for item in inventory if item["id"] == item_id), None)


# ---------------------------------------------------------------------------
# GET /inventory
# Input:  none
# Output: full inventory array
# Data change: none (read-only)
# CLI trigger: `python cli.py list`
# ---------------------------------------------------------------------------
@app.route("/inventory", methods=["GET"])
def get_inventory():
    return jsonify(inventory), 200


# ---------------------------------------------------------------------------
# GET /inventory/<id>
# Input:  id (URL param)
# Output: single item matching id
# Data change: none (read-only)
# CLI trigger: `python cli.py get <id>`
# ---------------------------------------------------------------------------
@app.route("/inventory/<int:item_id>", methods=["GET"])
def get_item(item_id):
    item = find_item(item_id)
    if not item:
        abort(404, description="Item not found")
    return jsonify(item), 200


# ---------------------------------------------------------------------------
# POST /inventory
# Input:  JSON body — product_name (required), brands, barcode,
#         ingredients_text, category, quantity, stock, price
# Output: newly created item with assigned id
# Data change: appends new item to inventory list
# CLI trigger: `python cli.py add <product_name> [stock] [price] [barcode]`
# ---------------------------------------------------------------------------
@app.route("/inventory", methods=["POST"])
def create_item():
    data = request.get_json()
    if not data or "product_name" not in data:
        abort(400, description="'product_name' is required")
    item = {
        "id": get_next_id(),
        "product_name": data["product_name"],
        "brands": data.get("brands", ""),
        "barcode": data.get("barcode", ""),
        "ingredients_text": data.get("ingredients_text", ""),
        "category": data.get("category", ""),
        "quantity": data.get("quantity", ""),
        "stock": data.get("stock", 0),
        "price": data.get("price", 0.0),
    }
    inventory.append(item)
    return jsonify(item), 201


# ---------------------------------------------------------------------------
# PATCH /inventory/<id>
# Input:  id (URL param), JSON body with any subset of updatable fields
# Output: updated item
# Data change: mutates matching item's fields in-place
# CLI trigger: `python cli.py update <id> stock=50 price=1.99`
# ---------------------------------------------------------------------------
@app.route("/inventory/<int:item_id>", methods=["PATCH"])
def update_item(item_id):
    item = find_item(item_id)
    if not item:
        abort(404, description="Item not found")
    data = request.get_json()
    if not data:
        abort(400, description="Request body is required")
    for field in ("product_name", "brands", "barcode", "ingredients_text",
                  "category", "quantity", "stock", "price"):
        if field in data:
            item[field] = data[field]
    return jsonify(item), 200


# ---------------------------------------------------------------------------
# DELETE /inventory/<id>
# Input:  id (URL param)
# Output: confirmation message
# Data change: removes matching item from inventory list
# CLI trigger: `python cli.py delete <id>`
# ---------------------------------------------------------------------------
@app.route("/inventory/<int:item_id>", methods=["DELETE"])
def delete_item(item_id):
    item = find_item(item_id)
    if not item:
        abort(404, description="Item not found")
    inventory.remove(item)
    return jsonify({"message": f"Item {item_id} deleted"}), 200


# ---------------------------------------------------------------------------
# GET /lookup/<barcode>
# Input:  barcode (URL param)
# Output: product details fetched from OpenFoodFacts (not stored)
# Data change: none
# CLI trigger: `python cli.py lookup <barcode>`
# ---------------------------------------------------------------------------
@app.route("/lookup/<barcode>", methods=["GET"])
def lookup_barcode(barcode):
    url = f"https://world.openfoodfacts.org/api/v0/product/{barcode}.json"
    try:
        resp = requests.get(url, timeout=5)
    except requests.exceptions.RequestException:
        abort(503, description="Could not reach OpenFoodFacts")
    if resp.status_code != 200 or resp.json().get("status") != 1:
        abort(404, description="Product not found in OpenFoodFacts")
    product = resp.json()["product"]
    return jsonify({
        "product_name": product.get("product_name", "Unknown"),
        "brands": product.get("brands", ""),
        "barcode": barcode,
        "ingredients_text": product.get("ingredients_text", ""),
        "category": product.get("categories", ""),
        "quantity": product.get("quantity", ""),
    }), 200


# ---------------------------------------------------------------------------
# POST /lookup/<barcode>/add
# Input:  barcode (URL param), JSON body — stock, price
# Output: newly created inventory item populated from OpenFoodFacts data
# Data change: appends new item to inventory list
# CLI trigger: `python cli.py lookup-add <barcode> <stock> <price>`
# ---------------------------------------------------------------------------
@app.route("/lookup/<barcode>/add", methods=["POST"])
def lookup_and_add(barcode):
    url = f"https://world.openfoodfacts.org/api/v0/product/{barcode}.json"
    try:
        resp = requests.get(url, timeout=5)
    except requests.exceptions.RequestException:
        abort(503, description="Could not reach OpenFoodFacts")
    if resp.status_code != 200 or resp.json().get("status") != 1:
        abort(404, description="Product not found in OpenFoodFacts")
    product = resp.json()["product"]
    data = request.get_json() or {}
    item = {
        "id": get_next_id(),
        "product_name": product.get("product_name", "Unknown"),
        "brands": product.get("brands", ""),
        "barcode": barcode,
        "ingredients_text": product.get("ingredients_text", ""),
        "category": product.get("categories", ""),
        "quantity": product.get("quantity", ""),
        "stock": data.get("stock", 0),
        "price": data.get("price", 0.0),
    }
    inventory.append(item)
    return jsonify(item), 201


@app.errorhandler(400)
@app.errorhandler(404)
@app.errorhandler(503)
def handle_error(e):
    return jsonify({"error": str(e.description)}), e.code


if __name__ == "__main__":
    app.run(debug=True)
