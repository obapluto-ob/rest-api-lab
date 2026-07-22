#!/usr/bin/env python3
"""CLI interface for the Inventory Management System."""

import sys
import json
import requests

BASE_URL = "http://127.0.0.1:5000"


def print_json(data):
    print(json.dumps(data, indent=2))


def handle_response(r):
    """Print response JSON; show error message on non-2xx status."""
    data = r.json()
    if not r.ok:
        print(f"Error {r.status_code}: {data.get('error', 'Unknown error')}")
    else:
        print_json(data)


# --- CLI command functions ---
# Each function maps directly to one API route.

def list_items():
    """GET /inventory — triggered by: cli.py list"""
    handle_response(requests.get(f"{BASE_URL}/inventory"))


def get_item(item_id):
    """GET /inventory/<id> — triggered by: cli.py get <id>"""
    handle_response(requests.get(f"{BASE_URL}/inventory/{item_id}"))


def add_item(product_name, stock=0, price=0.0, barcode=""):
    """POST /inventory — triggered by: cli.py add <product_name> [stock] [price] [barcode]"""
    payload = {
        "product_name": product_name,
        "stock": int(stock),
        "price": float(price),
        "barcode": barcode,
    }
    handle_response(requests.post(f"{BASE_URL}/inventory", json=payload))


def update_item(item_id, **kwargs):
    """PATCH /inventory/<id> — triggered by: cli.py update <id> field=value ..."""
    # Coerce numeric fields so the API receives the right types
    for field in ("stock", "price"):
        if field in kwargs:
            kwargs[field] = float(kwargs[field]) if field == "price" else int(kwargs[field])
    handle_response(requests.patch(f"{BASE_URL}/inventory/{item_id}", json=kwargs))


def delete_item(item_id):
    """DELETE /inventory/<id> — triggered by: cli.py delete <id>"""
    handle_response(requests.delete(f"{BASE_URL}/inventory/{item_id}"))


def lookup(barcode):
    """GET /lookup/<barcode> — triggered by: cli.py lookup <barcode>"""
    handle_response(requests.get(f"{BASE_URL}/lookup/{barcode}"))


def lookup_add(barcode, stock=0, price=0.0):
    """POST /lookup/<barcode>/add — triggered by: cli.py lookup-add <barcode> [stock] [price]"""
    payload = {"stock": int(stock), "price": float(price)}
    handle_response(requests.post(f"{BASE_URL}/lookup/{barcode}/add", json=payload))


USAGE = """
Usage:
  cli.py list
  cli.py get <id>
  cli.py add <product_name> [stock] [price] [barcode]
  cli.py update <id> [product_name=...] [stock=...] [price=...] [barcode=...]
  cli.py delete <id>
  cli.py lookup <barcode>
  cli.py lookup-add <barcode> [stock] [price]
"""


def main():
    args = sys.argv[1:]
    if not args:
        print(USAGE)
        return

    cmd = args[0]

    try:
        if cmd == "list":
            list_items()
        elif cmd == "get" and len(args) == 2:
            get_item(args[1])
        elif cmd == "add" and len(args) >= 2:
            add_item(*args[1:5])
        elif cmd == "update" and len(args) >= 2:
            kwargs = {}
            for pair in args[2:]:
                k, _, v = pair.partition("=")
                kwargs[k] = v
            update_item(args[1], **kwargs)
        elif cmd == "delete" and len(args) == 2:
            delete_item(args[1])
        elif cmd == "lookup" and len(args) == 2:
            lookup(args[1])
        elif cmd == "lookup-add" and len(args) >= 2:
            lookup_add(*args[1:4])
        else:
            print(USAGE)
    except requests.exceptions.ConnectionError:
        print("Error: Could not connect to the server. Is Flask running?")
    except ValueError as e:
        print(f"Error: Invalid input — {e}")


if __name__ == "__main__":
    main()
