from contextlib import closing
from db import get_connection
from features.shopping import load_queries

QUERIES = load_queries("reports.sql")


def sales_report(start_date, end_date):
    with closing(get_connection()) as conn:
        cursor = conn.cursor()
        cursor.execute("DECLARE @start_date DATE = ?, @end_date DATE = ?;\n" + QUERIES["sales"], start_date, end_date)
        return cursor.fetchone()


def top_customers():
    with closing(get_connection()) as conn:
        cursor = conn.cursor()
        cursor.execute(QUERIES["top_customers"])
        return cursor.fetchall()

def publisher_order_count(isbn):
    with closing(get_connection()) as conn:
        cursor = conn.cursor()
        cursor.execute(QUERIES["publisher_order_count"], isbn)
        row = cursor.fetchone()
        return row.times_ordered

def pending_publisher_orders():
    with closing(get_connection()) as conn:
        cursor = conn.cursor()
        cursor.execute(QUERIES["pending_publisher_orders"])
        return cursor.fetchall()


def top_books_by_category(category):
    with closing(get_connection()) as conn:
        cursor = conn.cursor()
        cursor.execute(QUERIES["top_books_by_category"], category)
        return cursor.fetchall()
