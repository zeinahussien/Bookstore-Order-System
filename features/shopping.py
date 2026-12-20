from contextlib import closing
from pathlib import Path

import pyodbc

from db import get_connection


QUERY_DIR = Path(__file__).resolve().parent.parent / "db" / "queries"


def load_queries(filename):
    queries = {}
    for section in (QUERY_DIR / filename).read_text(encoding="utf-8-sig").split("-- query: ")[1:]:
        name, sql = section.split("\n", 1)
        queries[name.strip()] = sql.strip()
    return queries


QUERIES = load_queries("shopping.sql")


def execute_cart(customer_id, action, isbn=None, quantity=None):
    declarations = "DECLARE @customer_id INT = ?;\n"
    params = [customer_id]
    if action in ("add", "update", "remove"):
        declarations += "DECLARE @isbn VARCHAR(13) = ?;\n"
        params.append(isbn)
    if action in ("add", "update"):
        variable = "requested_quantity" if action == "add" else "new_quantity"
        declarations += f"DECLARE @{variable} INT = ?;\n"
        params.append(quantity)

    with closing(get_connection()) as conn:
        cursor = conn.cursor()
        try:
            # Serialize cart changes for this user, including checkout and logout.
            if action not in ("view", "total", "history"):
                cursor.execute("SELECT user_id FROM dbo.Users WITH (UPDLOCK, HOLDLOCK) WHERE user_id = ? AND role = 'Customer'", customer_id)
                if cursor.fetchone() is None:
                    raise ValueError("Customer not found.")
            cursor.execute("SET NOCOUNT ON;\n" + declarations + QUERIES[action], params)
            result = None
            if action in ("view", "history", "total", "checkout"):
                while cursor.description is None:
                    if not cursor.nextset():
                        raise RuntimeError("Expected query results.")
                result = cursor.fetchall() if action in ("view", "history") else cursor.fetchone()[0]
            conn.commit()
            return result
        except Exception:
            conn.rollback()
            raise


def cart_error(error):
    messages = {
        50010: "Quantity must be a positive whole number.",
        50011: "Book not found.",
        50012: "Insufficient stock.",
        50013: "Cart item not found.",
        50014: "Your cart is empty.",
        50001: "Insufficient stock.",
        1205: "Another purchase is being processed. Please try again.",
    }
    for code, message in messages.items():
        if f"({code})" in str(error):
            return message
    return "The operation could not be completed. Please try again."
