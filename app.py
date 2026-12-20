"""Simple Product Registration REST API (Flask + SQLite).

Endpoints:
    POST   /products        -> add a product
    GET    /products        -> list all products
    GET    /products/<id>   -> get one product
    PUT    /products/<id>   -> update a product (full or partial)
    DELETE /products/<id>   -> delete a product
"""
import os
import sqlite3

from flask import Flask, g, jsonify, request

DB_PATH = os.environ.get("PRODUCT_DB", "products.db")

app = Flask(__name__)


# ---------- database helpers ----------
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    with sqlite3.connect(DB_PATH) as db:
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS products (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT    NOT NULL,
                price       REAL    NOT NULL CHECK (price >= 0),
                quantity    INTEGER NOT NULL DEFAULT 0 CHECK (quantity >= 0),
                description TEXT    NOT NULL DEFAULT ''
            )
            """
        )


def row_to_dict(row):
    return {k: row[k] for k in row.keys()}


# ---------- validation ----------
def validate(data, partial=False):
    """Return (clean_dict, error_message)."""
    if not isinstance(data, dict):
        return None, "Request body must be a JSON object"

    clean = {}
    if "name" in data or not partial:
        name = data.get("name")
        if not isinstance(name, str) or not name.strip():
            return None, "'name' is required and must be a non-empty string"
        clean["name"] = name.strip()

    if "price" in data or not partial:
        price = data.get("price")
        if isinstance(price, bool) or not isinstance(price, (int, float)) or price < 0:
            return None, "'price' is required and must be a number >= 0"
        clean["price"] = float(price)

    if "quantity" in data:
        qty = data["quantity"]
        if isinstance(qty, bool) or not isinstance(qty, int) or qty < 0:
            return None, "'quantity' must be an integer >= 0"
        clean["quantity"] = qty

    if "description" in data:
        if not isinstance(data["description"], str):
            return None, "'description' must be a string"
        clean["description"] = data["description"]

    if partial and not clean:
        return None, "Provide at least one of: name, price, quantity, description"
    return clean, None


def error(message, status):
    return jsonify({"error": message}), status


def fetch_product(product_id):
    return get_db().execute(
        "SELECT * FROM products WHERE id = ?", (product_id,)
    ).fetchone()


# ---------- routes ----------
@app.post("/products")
def add_product():
    clean, err = validate(request.get_json(silent=True))
    if err:
        return error(err, 400)

    db = get_db()
    cur = db.execute(
        "INSERT INTO products (name, price, quantity, description) VALUES (?, ?, ?, ?)",
        (
            clean["name"],
            clean["price"],
            clean.get("quantity", 0),
            clean.get("description", ""),
        ),
    )
    db.commit()
    return jsonify(row_to_dict(fetch_product(cur.lastrowid))), 201


@app.get("/products")
def list_products():
    rows = get_db().execute("SELECT * FROM products ORDER BY id").fetchall()
    return jsonify([row_to_dict(r) for r in rows])


@app.get("/products/<int:product_id>")
def get_product(product_id):
    row = fetch_product(product_id)
    if row is None:
        return error("Product not found", 404)
    return jsonify(row_to_dict(row))


@app.route("/products/<int:product_id>", methods=["PUT", "PATCH"])
def update_product(product_id):
    if fetch_product(product_id) is None:
        return error("Product not found", 404)

    clean, err = validate(request.get_json(silent=True), partial=True)
    if err:
        return error(err, 400)

    # Column names come from the fixed whitelist produced by validate(),
    # never from user input, so building the SET clause is safe.
    assignments = ", ".join(f"{col} = ?" for col in clean)
    db = get_db()
    db.execute(
        f"UPDATE products SET {assignments} WHERE id = ?",
        (*clean.values(), product_id),
    )
    db.commit()
    return jsonify(row_to_dict(fetch_product(product_id)))


@app.delete("/products/<int:product_id>")
def delete_product(product_id):
    db = get_db()
    cur = db.execute("DELETE FROM products WHERE id = ?", (product_id,))
    db.commit()
    if cur.rowcount == 0:
        return error("Product not found", 404)
    return "", 204


@app.errorhandler(404)
def not_found(_e):
    return error("Route not found", 404)


@app.errorhandler(405)
def method_not_allowed(_e):
    return error("Method not allowed", 405)


if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=5000, debug=True)
