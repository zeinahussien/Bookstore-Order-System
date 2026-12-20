import os
from contextlib import closing

import pyodbc
from flask import Flask, redirect, render_template, request, session, url_for, abort, flash
from werkzeug.security import check_password_hash, generate_password_hash
from decimal import Decimal, InvalidOperation

from db import get_connection
from datetime import date
from features.shopping import execute_cart, cart_error
from features.reports import publisher_order_count, sales_report, top_customers, pending_publisher_orders, top_books_by_category
from features.accounts import get_user_by_id, update_profile, update_password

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
    if session.get("role", "").lower() == "customer" and session.get("user_id"):
        try:
            execute_cart(session["user_id"], "clear")
        except (pyodbc.Error, ValueError) as error:
            return render_template("cart.html", error=cart_error(error)), 409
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

def customer_required():
    if "user_id" not in session:
        return redirect(url_for("login"))
    if session.get("role", "").lower() != "customer":
        abort(403)


@app.route("/cart")
def cart():
    denied = customer_required()
    if denied:
        return denied
    return render_template("cart.html", items=execute_cart(session["user_id"], "view"),
                           cart_total=execute_cart(session["user_id"], "total"),
                           error=request.args.get("error"))


@app.route("/cart/<action>", methods=["POST"])
def cart_action(action):
    denied = customer_required()
    if denied:
        return denied
    if action not in ("add", "update", "remove", "clear"):
        abort(404)
    isbn = request.form.get("isbn", "")
    quantity = request.form.get("quantity", type=int)
    if action in ("add", "update") and (quantity is None or not 1 <= quantity <= 2147483647):
        return redirect(url_for("cart", error="Quantity must be a positive whole number."))
    if action != "clear" and (len(isbn) != 13 or not isbn.isascii() or not isbn.isdigit()):
        return redirect(url_for("cart", error="Invalid ISBN."))
    try:
        execute_cart(session["user_id"], action, isbn, quantity)
    except (pyodbc.Error, ValueError) as error:
        return redirect(url_for("cart", error=cart_error(error)))
    return redirect(url_for("cart"))


@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    denied = customer_required()
    if denied:
        return denied
    customer_id = session["user_id"]
    error = None
    if request.method == "POST":
        card = request.form.get("card_number", "").replace(" ", "").replace("-", "")
        expiry = request.form.get("expiry", "")
        checksum = 0
        valid_card = card.isascii() and card.isdigit() and 13 <= len(card) <= 19
        if valid_card:
            for index, digit in enumerate(reversed(card)):
                value = int(digit)
                if index % 2:
                    value *= 2
                    if value > 9:
                        value -= 9
                checksum += value
        try:
            expiry_date = date.fromisoformat(expiry + "-01")
            valid_expiry = expiry_date >= date.today().replace(day=1)
        except ValueError:
            valid_expiry = False
        if not valid_card or checksum == 0 or checksum % 10 or not valid_expiry:
            error = "Enter a valid test card number and expiry date."
        else:
            try:
                order_id = execute_cart(customer_id, "checkout")
                return redirect(url_for("orders", placed=order_id))
            except (pyodbc.Error, ValueError) as exc:
                error = cart_error(exc)
    return render_template("checkout.html", items=execute_cart(customer_id, "view"),
                           cart_total=execute_cart(customer_id, "total"), error=error)


@app.route("/orders")
def orders():
    denied = customer_required()
    if denied:
        return denied
    return render_template("orders.html", items=execute_cart(session["user_id"], "history"), placed=request.args.get("placed"))


@app.route("/reports")
def reports():
    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role", "").lower() != "admin":
        abort(403)

    start = request.args.get("start", "")
    end = request.args.get("end", "")
    isbn = request.args.get("isbn", "").strip()

    sales = None
    error = None
    reorder_count = None

    if start or end:
        try:
            start_date = date.fromisoformat(start)
            end_date = date.fromisoformat(end)

            if start_date > end_date or end_date == date.max:
                raise ValueError

            sales = sales_report(start_date, end_date)
        except ValueError:
            error = "Enter a valid start and end date."

    if isbn:
        reorder_count = publisher_order_count(isbn)
    category = request.args.get("category", "").strip()
    categories = ("Science", "Art", "Religion", "History", "Geography")
    books_by_category = top_books_by_category(category) if category in categories else []

    return render_template(
        "reports.html",
        sales=sales,
        customers=top_customers(),
        start=start,
        end=end,
        error=error,
        isbn=isbn,
        reorder_count=reorder_count,
        pending_orders=pending_publisher_orders(),
        books_by_category=books_by_category,
        category=category,
        categories=categories,
    )

@app.route("/inventory/add", methods=["GET", "POST"])
def inventory_add():
    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role", "").lower() != "admin":
        abort(403)

    categories = ("Science", "Art", "Religion", "History", "Geography")
    form = request.form
    selected_authors = list(dict.fromkeys(form.getlist("author_ids")))
    error = None
    status = 200

    with closing(get_connection()) as conn:
        cursor = conn.cursor()

        cursor.execute("SELECT publisher_id, name FROM dbo.Publishers ORDER BY name")
        publishers = cursor.fetchall()

        cursor.execute("SELECT author_id, name FROM dbo.Authors ORDER BY name")
        authors = cursor.fetchall()

        if request.method == "POST":
            isbn = form.get("isbn", "").strip()
            title = form.get("title", "").strip()
            publisher_id = form.get("publisher_id", "")
            category = form.get("category", "")

            year = form.get("publication_year", type=int)
            stock = form.get("stock_quantity", type=int)
            threshold = form.get("reorder_threshold", type=int)

            try:
                price = Decimal(form.get("selling_price", ""))
            except InvalidOperation:
                price = None

            publisher_ids = {str(publisher.publisher_id) for publisher in publishers}
            author_ids = {str(author.author_id) for author in authors}

            if len(isbn) != 13 or not isbn.isascii() or not isbn.isdigit():
                error = "Enter an ISBN with exactly 13 digits."
            elif not title or len(title) > 250:
                error = "Enter a title of up to 250 characters."
            elif publisher_id not in publisher_ids:
                error = "Select a publisher."
            elif not selected_authors or any(
                author_id not in author_ids for author_id in selected_authors
            ):
                error = "Select at least one author."
            elif category not in categories:
                error = "Select a category."
            elif year is None or not 1 <= year <= 9999:
                error = "Enter a publication year between 1 and 9999."
            elif (
                price is None
                or not price.is_finite()
                or not 0 < price <= Decimal("99999999.99")
                or price != price.quantize(Decimal("0.01"))
            ):
                error = "Enter a positive price with up to two decimal places."
            elif (
                stock is None
                or threshold is None
                or not 0 <= stock <= 2147483647
                or not 0 <= threshold <= 2147483647
            ):
                error = "Enter valid nonnegative whole numbers for stock and threshold."

            if error:
                status = 400
            else:
                try:
                    cursor.execute(
                        """
                        INSERT INTO dbo.Books (
                            isbn, title, publisher_id, publication_year,
                            selling_price, category, stock_quantity, reorder_threshold
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        isbn, title, int(publisher_id), year,
                        price, category, stock, threshold,
                    )

                    cursor.executemany(
                        "INSERT INTO dbo.BookAuthors (isbn, author_id) VALUES (?, ?)",
                        [(isbn, int(author_id)) for author_id in selected_authors],
                    )

                    conn.commit()
                    return redirect(url_for("inventory"))

                except pyodbc.IntegrityError as exc:
                    conn.rollback()
                    if "(2601)" in str(exc) or "(2627)" in str(exc):
                        error = "A book with this ISBN already exists."
                        status = 409
                    elif "(547)" in str(exc):
                        error = "The book could not be saved. Check the publisher and authors."
                        status = 409
                    else:
                        raise

    return render_template(
        "book_form.html",
        publishers=publishers,
        authors=authors,
        categories=categories,
        form=form,
        selected_authors=selected_authors,
        error=error,
    ), status

@app.route("/publisher-orders")
def publisher_orders():
    if "user_id" not in session:
        return redirect(url_for("login"))
    
    if session.get("role", "").lower() != "admin":
        abort(403)
    
    search = request.args.get("q", "").strip()
    
    query = """
        SELECT po.publisher_order_id, po.isbn, b.title, p.name AS 'publisher_name', po.quantity, po.status, po.ordered_at, po.confirmed_at
        FROM dbo.PublisherOrders po
        JOIN dbo.Books b ON po.isbn = b.isbn
        JOIN dbo.Publishers p ON po.publisher_id = p.publisher_id
        """
    
    params = []

    if search:
            query += "\nWHERE b.title LIKE ? OR po.isbn = ?"
            params = [f"%{search}%", search]
    
    query += "\nORDER BY po.status DESC, po.ordered_at DESC"

    with closing(get_connection()) as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        orders = cursor.fetchall()
    
    return render_template("publisher_orders.html", orders=orders)
    
@app.route("/publisher-orders/<int:order_id>/confirm", methods=["POST"])
def confirm_delivery(order_id):
    if "user_id" not in session:
        return redirect(url_for("login"))
    
    if session.get("role", "").lower() != "admin":
        abort(403)

    query = """
        SET NOCOUNT ON;
        DECLARE @confirmed TABLE (quantity INT);

        UPDATE dbo.PublisherOrders
        SET status = 'Confirmed'
        OUTPUT INSERTED.quantity INTO @confirmed (quantity)
        WHERE publisher_order_id = ?
          AND status = 'Pending';

        SELECT quantity FROM @confirmed;
    """

    with closing(get_connection()) as conn:
        cursor = conn.cursor()
        cursor.execute(query, order_id)
        confirmed_order = cursor.fetchone()
        conn.commit()

    if confirmed_order:
        flash(
            f"Delivery confirmed. {confirmed_order.quantity} copies added to stock.",
            "success",
        )
    else:
        flash("This order is no longer pending.", "info")

    return redirect(url_for("publisher_orders"))

@app.route("/inventory/<isbn>/edit", methods=["GET", "POST"])
def edit_book(isbn):
    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role", "").lower() != "admin":
        abort(403)

    categories = ("Science", "Art", "Religion", "History", "Geography")
    error = None
    status = 200

    with closing(get_connection()) as conn:
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT isbn, title, publisher_id, publication_year, category,
                   selling_price, stock_quantity, reorder_threshold
            FROM dbo.Books
            WHERE isbn = ?
            """,
            isbn,
        )
        book = cursor.fetchone()

        if book is None:
            abort(404)

        cursor.execute("SELECT publisher_id, name FROM dbo.Publishers ORDER BY name")
        publishers = cursor.fetchall()

        cursor.execute("SELECT author_id, name FROM dbo.Authors ORDER BY name")
        authors = cursor.fetchall()

        if request.method == "GET":
            form = {
                "isbn": book.isbn,
                "title": book.title,
                "publisher_id": str(book.publisher_id),
                "publication_year": book.publication_year,
                "category": book.category,
                "selling_price": str(book.selling_price),
                "stock_quantity": book.stock_quantity,
                "reorder_threshold": book.reorder_threshold,
            }

            cursor.execute(
                "SELECT author_id FROM dbo.BookAuthors WHERE isbn = ?",
                isbn,
            )
            selected_authors = [str(row.author_id) for row in cursor.fetchall()]

        else:
            form = request.form.to_dict()
            form["isbn"] = isbn
            selected_authors = list(dict.fromkeys(request.form.getlist("author_ids")))

            title = form.get("title", "").strip()
            publisher_id = form.get("publisher_id", "")
            category = form.get("category", "")
            year = request.form.get("publication_year", type=int)
            stock = request.form.get("stock_quantity", type=int)
            threshold = request.form.get("reorder_threshold", type=int)

            try:
                price = Decimal(form.get("selling_price", ""))
            except InvalidOperation:
                price = None

            valid_publishers = {str(row.publisher_id) for row in publishers}
            valid_authors = {str(row.author_id) for row in authors}

            if not title or len(title) > 250:
                error = "Enter a title of up to 250 characters."
            elif publisher_id not in valid_publishers:
                error = "Select a publisher."
            elif not selected_authors or not set(selected_authors) <= valid_authors:
                error = "Select at least one valid author."
            elif category not in categories:
                error = "Select a category."
            elif year is None or not 1 <= year <= 9999:
                error = "Enter a publication year between 1 and 9999."
            elif (
                price is None
                or not price.is_finite()
                or not 0 < price <= Decimal("99999999.99")
                or price != price.quantize(Decimal("0.01"))
            ):
                error = "Enter a positive price with up to two decimal places."
            elif (
                stock is None
                or threshold is None
                or not 0 <= stock <= 2147483647
                or not 0 <= threshold <= 2147483647
            ):
                error = "Enter valid nonnegative whole numbers for stock and threshold."

            if error:
                status = 400
            else:
                try:
                    cursor.execute(
                        """
                        UPDATE dbo.Books
                        SET title = ?, publisher_id = ?, publication_year = ?,
                            category = ?, selling_price = ?, stock_quantity = ?,
                            reorder_threshold = ?
                        WHERE isbn = ?
                        """,
                        title, int(publisher_id), year, category,
                        price, stock, threshold, isbn,
                    )

                    cursor.execute(
                        "DELETE FROM dbo.BookAuthors WHERE isbn = ?",
                        isbn,
                    )
                    cursor.executemany(
                        "INSERT INTO dbo.BookAuthors (isbn, author_id) VALUES (?, ?)",
                        [(isbn, int(author_id)) for author_id in selected_authors],
                    )

                    conn.commit()

                except pyodbc.IntegrityError:
                    conn.rollback()
                    error = "The changes could not be saved. Check the book details and try again."
                    status = 409
                else:
                    flash("Book updated.", "success")
                    return redirect(url_for("inventory"))

    return render_template(
        "book_form.html",
        form=form,
        publishers=publishers,
        authors=authors,
        categories=categories,
        selected_authors=selected_authors,
        is_edit=True,
        error=error,
    ), status


@app.route("/profile", methods=["GET", "POST"])
def profile():
    user_id = session.get("user_id")

    if user_id is None:
        return redirect(url_for("login"))

    if session.get("role", "").lower() != "customer":
        abort(403)

    user = get_user_by_id(user_id)

    if user is None:
        abort(404)

    if request.method == "GET":
        return render_template("accounts.html", user=user, form=user)

    fields = ("first_name", "last_name", "email", "phone", "shipping_address")
    form = {field: request.form.get(field, "").strip() for field in fields}

    if not all(form.values()):
        return render_template(
            "accounts.html",
            user=user,
            form=form,
            error="Please fill in all fields.",
        ), 400

    try:
        updated = update_profile(user_id, **form)
    except ValueError as error:
        return render_template(
            "accounts.html",
            user=user,
            form=form,
            error=str(error),
        ), 400

    if not updated:
        abort(404)

    flash("Profile updated.", "success")
    return redirect(url_for("profile"))

@app.route("/profile/password", methods=["GET", "POST"])
def change_password():
    user_id = session.get("user_id")

    if user_id is None:
        return redirect(url_for("login"))

    if session.get("role", "").lower() != "customer":
        abort(403)

    if request.method == "GET":
        return render_template("change_password.html")

    current_password = request.form.get("current_password", "")
    new_password = request.form.get("new_password", "")
    confirm_password = request.form.get("confirm_password", "")

    if not all((current_password, new_password, confirm_password)):
        error = "Please fill in all three password fields."
    elif new_password != confirm_password:
        error = "The new passwords do not match."
    else:
        try:
            updated = update_password(user_id, current_password, new_password)
        except ValueError as exc:
            error = str(exc)
        else:
            if updated:
                flash("Password updated.", "success")
                return redirect(url_for("profile"))

            error = "Your current password is incorrect."

    return render_template("change_password.html", error=error), 400

if __name__ == "__main__":
    app.run(port=5001)