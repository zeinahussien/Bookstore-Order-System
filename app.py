import os
from contextlib import closing

import pyodbc
from flask import Flask, redirect, render_template, request, session, url_for, abort
from werkzeug.security import check_password_hash, generate_password_hash

from db import get_connection

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ["BOOKSTORE_SECRET_KEY"]


@app.route("/")
def home():
    return render_template("base.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")

    query = """
        SELECT user_id, password_hash, role
        FROM dbo.Users
        WHERE username = ?
    """

    with closing(get_connection()) as conn:
        cursor = conn.cursor()
        cursor.execute(query, username)
        user = cursor.fetchone()

    if user is None or not check_password_hash(user.password_hash, password):
        return render_template(
            "login.html",
            error="Invalid username or password.",
            username=username
            ), 401
        
    session.clear()
    session["user_id"] = user.user_id
    session["role"] = user.role

    if user.role.lower() == "admin":
        return redirect(url_for("inventory"))

    return redirect(url_for("catalog"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("register.html")

    fields = (
        "first_name",
        "last_name",
        "email",
        "phone",
        "shipping_address",
        "username"
    )

    form = {field: request.form.get(field, "").strip() for field in fields}
    password = request.form.get("password", "")

    if not all(form.values()) or not password:
        return render_template(
            "register.html",
            error="Please fill in all fields.",
            form=form,
        ), 400

    query = """
        INSERT INTO dbo.Users (
            username, password_hash, first_name, last_name, email, phone, shipping_address, role)
            VALUES (?,?,?,?,?,?,?, 'Customer')
    """

    try:
        with closing(get_connection()) as conn:
            cursor = conn.cursor()
            cursor.execute(
                query,
                form["username"],
                generate_password_hash(password),
                form["first_name"],
                form["last_name"],
                form["email"],
                form["phone"],
                form["shipping_address"],
            )
            conn.commit()

    except pyodbc.IntegrityError as error:
        if "(2601)" in str(error) or "(2627)" in str(error):
            return render_template(
                "register.html",
                error="That username or email is already in use.",
                form=form,
            ), 409
        raise

    return redirect(url_for("login"))



@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("home"))

@app.route("/catalog")
def catalog():
    search = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    author = request.args.get("author", "").strip()
    publisher = request.args.get("publisher", "").strip()

    query = """
        SELECT
            b.isbn,
            b.title,
            b.category,
            b.selling_price,
            b.stock_quantity,
            STRING_AGG(a.name, ', ') AS author_names
        FROM dbo.Books b
        JOIN dbo.Publishers p ON p.publisher_id = b.publisher_id
        LEFT JOIN dbo.BookAuthors ba ON ba.isbn = b.isbn
        LEFT JOIN dbo.Authors a ON a.author_id = ba.author_id
        """

    conditions = []
    params = []

    if search:
        conditions.append("(b.title LIKE ? OR b.isbn = ?)")
        params.extend([f"%{search}%", search])

    if category:
        conditions.append("b.category = ?")
        params.append(category)

    if author:
        conditions.append("""
            b.isbn IN (
                SELECT book_author.isbn
                FROM dbo.BookAuthors book_author
                JOIN dbo.Authors matched_author
                    ON matched_author.author_id = book_author.author_id
                WHERE matched_author.name LIKE ?
            )
            """)

        params.append(f"%{author}%")

    if publisher:
        conditions.append("p.name LIKE ?")
        params.append(f"%{publisher}%")

    if conditions:
        query += "\nWHERE " + " AND ".join(conditions)

    query += """
        GROUP BY b.isbn, b.title, b.category, b.selling_price, b.stock_quantity
        ORDER BY b.title, b.isbn
    """

    with closing(get_connection()) as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        books = cursor.fetchall()

    return render_template("catalog.html", books=books)

@app.route("/inventory")
def inventory():
    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role", "").lower() != "admin":
        abort(403)

    search = request.args.get("q", "").strip()

    query = """
        SELECT isbn, title, category, selling_price,
               stock_quantity, reorder_threshold
        FROM dbo.Books
    """
    params = []

    if search:
        query += "\nWHERE title LIKE ? OR isbn = ?"
        params = [f"%{search}%", search]

    query += "\nORDER BY title, isbn"

    with closing(get_connection()) as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        books = cursor.fetchall()

    return render_template("inventory.html", books=books)

@app.route("/catalog/<isbn>")
def book_details(isbn):
    query = """
        SELECT
            b.isbn,
            b.title,
            b.category,
            b.publication_year,
            b.selling_price,
            b.stock_quantity,
            p.name AS publisher_name,
            STRING_AGG(a.name, ', ') AS author_names
        FROM dbo.Books b
        JOIN dbo.Publishers p ON p.publisher_id = b.publisher_id
        LEFT JOIN dbo.BookAuthors ba ON ba.isbn = b.isbn
        LEFT JOIN dbo.Authors a ON a.author_id = ba.author_id
        WHERE b.isbn = ?
        GROUP BY b.isbn, b.title, b.category, b.publication_year,
                 b.selling_price, b.stock_quantity, p.name
    """

    with closing(get_connection()) as conn:
        cursor = conn.cursor()
        cursor.execute(query, isbn)
        book = cursor.fetchone()

    if book is None:
        return render_template("book_details.html", isbn=isbn), 404

    return render_template("book_details.html", isbn=isbn, book=book)

@app.route("/cart")
def cart():
    return render_template("cart.html")


if __name__ == "__main__":
    app.run(port=5001)