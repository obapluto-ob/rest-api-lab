# Inventory Management System

A Flask REST API for managing retail inventory with OpenFoodFacts integration and a CLI client.

## Setup

```bash
pip install -r requirements.txt
python app.py
```

The server runs at `http://127.0.0.1:5000`.

## Mock Database

The app starts with 5 pre-seeded items modeled after OpenFoodFacts data:

| ID | Product | Brand | Barcode |
|----|---------|-------|---------|
| 1 | Organic Almond Milk | Silk | 025293002456 |
| 2 | Cheerios | General Mills | 016000275287 |
| 3 | Peanut Butter | Jif | 051500255681 |
| 4 | Orange Juice | Tropicana | 048500205631 |
| 5 | Greek Yogurt | Chobani | 818290011006 |

Each item stores: `id`, `product_name`, `brands`, `barcode`, `ingredients_text`, `category`, `quantity`, `stock`, `price`.

## API Endpoints

| Method | Endpoint | Input | Output | Data Change | CLI Trigger |
|--------|----------|-------|--------|-------------|-------------|
| GET | `/inventory` | none | all items array | none | `cli.py list` |
| GET | `/inventory/<id>` | id (URL) | single item | none | `cli.py get <id>` |
| POST | `/inventory` | JSON body | created item | appends to list | `cli.py add ...` |
| PATCH | `/inventory/<id>` | id (URL) + JSON body | updated item | mutates item fields | `cli.py update ...` |
| DELETE | `/inventory/<id>` | id (URL) | confirmation message | removes from list | `cli.py delete <id>` |
| GET | `/lookup/<barcode>` | barcode (URL) | OpenFoodFacts product | none | `cli.py lookup <barcode>` |
| POST | `/lookup/<barcode>/add` | barcode (URL) + JSON body | created item | appends to list | `cli.py lookup-add ...` |

### POST /inventory — Request Body
```json
{
  "product_name": "Granola Bar",
  "brands": "Kind",
  "barcode": "602652179512",
  "ingredients_text": "Oats, honey, almonds",
  "category": "Snack bars",
  "quantity": "1.4 oz",
  "stock": 100,
  "price": 1.49
}
```
Only `product_name` is required. All other fields are optional.

### PATCH /inventory/<id> — Request Body (any subset of fields)
```json
{ "stock": 15, "price": 3.49 }
```

### POST /lookup/<barcode>/add — Request Body
```json
{ "stock": 10, "price": 4.99 }
```

## CLI Usage

Make sure the Flask server is running first, then:

```bash
# List all items
python cli.py list

# Get item by ID
python cli.py get 1

# Add a new item manually
python cli.py add "Granola Bar" 100 1.49 "602652179512"

# Update stock and price for item 1
python cli.py update 1 stock=50 price=1.99

# Delete an item
python cli.py delete 1

# Look up a product by barcode (OpenFoodFacts — does not save)
python cli.py lookup 737628064502

# Look up by barcode and add to inventory
python cli.py lookup-add 737628064502 10 2.99
```

## Running Tests

```bash
pytest test_app.py -v
```

## Project Structure

```
summative-lab/
├── app.py           # Flask REST API
├── cli.py           # CLI client
├── test_app.py      # Unit tests
├── requirements.txt
└── README.md
```
