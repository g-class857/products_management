"""Command-line client for the Product REST API.

Usage examples:
    python client.py add "Laptop" 999.99 --quantity 5 --description "14-inch"
    python client.py list
    python client.py get 1
    python client.py update 1 --price 899 --quantity 3
    python client.py delete 1

Set PRODUCT_API_URL to point at a different server
(default: http://127.0.0.1:5000).
"""
import argparse
import json
import os
import sys

import requests

BASE_URL = os.environ.get("PRODUCT_API_URL", "http://127.0.0.1:5000").rstrip("/")
TIMEOUT = 5  # seconds


def call(method, path, **kwargs):
    """Send a request, print the result, and return True on success."""
    url = f"{BASE_URL}{path}"
    try:
        resp = requests.request(method, url, timeout=TIMEOUT, **kwargs)
    except requests.exceptions.ConnectionError:
        print(f"Could not connect to {BASE_URL}. Is the server running?", file=sys.stderr)
        return False
    except requests.exceptions.Timeout:
        print("The request timed out.", file=sys.stderr)
        return False

    if resp.status_code == 204:
        print("Done (no content returned).")
        return True

    try:
        body = resp.json()
    except ValueError:
        body = resp.text

    if resp.ok:
        print(json.dumps(body, indent=2))
        return True

    message = body.get("error") if isinstance(body, dict) else body
    print(f"Error {resp.status_code}: {message}", file=sys.stderr)
    return False


def cmd_add(args):
    payload = {"name": args.name, "price": args.price}
    if args.quantity is not None:
        payload["quantity"] = args.quantity
    if args.description is not None:
        payload["description"] = args.description
    return call("POST", "/products", json=payload)


def cmd_list(_args):
    return call("GET", "/products")


def cmd_get(args):
    return call("GET", f"/products/{args.id}")


def cmd_update(args):
    payload = {}
    if args.name is not None:
        payload["name"] = args.name
    if args.price is not None:
        payload["price"] = args.price
    if args.quantity is not None:
        payload["quantity"] = args.quantity
    if args.description is not None:
        payload["description"] = args.description
    if not payload:
        print("Nothing to update: pass at least one of --name, --price, --quantity, --description.", file=sys.stderr)
        return False
    return call("PUT", f"/products/{args.id}", json=payload)


def cmd_delete(args):
    return call("DELETE", f"/products/{args.id}")


def build_parser():
    parser = argparse.ArgumentParser(description="Client for the Product REST API")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("add", help="register a new product")
    p.add_argument("name")
    p.add_argument("price", type=float)
    p.add_argument("--quantity", type=int)
    p.add_argument("--description")
    p.set_defaults(func=cmd_add)

    p = sub.add_parser("list", help="list all products")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("get", help="show one product")
    p.add_argument("id", type=int)
    p.set_defaults(func=cmd_get)

    p = sub.add_parser("update", help="update fields of a product")
    p.add_argument("id", type=int)
    p.add_argument("--name")
    p.add_argument("--price", type=float)
    p.add_argument("--quantity", type=int)
    p.add_argument("--description")
    p.set_defaults(func=cmd_update)

    p = sub.add_parser("delete", help="delete a product")
    p.add_argument("id", type=int)
    p.set_defaults(func=cmd_delete)

    return parser


def main():
    args = build_parser().parse_args()
    sys.exit(0 if args.func(args) else 1)


if __name__ == "__main__":
    main()
