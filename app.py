from flask import Flask, render_template, request
from contextlib import closing
from db import get_connection

app = Flask(__name__)


@app.route("/")
def home():
    return render_template("base.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        return render_template(
            "login.html",
            error="Sign-in is unavailable until the database is connected.",
            username=request.form.get("username", ""),
        ), 503

    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        return render_template(
            "register.html",
            error="Registration is unavailable until the database is connected.",
            form=request.form,
        ), 503

    return render_template("register.html")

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
    return render_template("inventory.html")

@app.route("/catalog/<isbn>")
def book_details(isbn):
    return render_template("book_details.html", isbn=isbn)

if __name__ == "__main__":
    app.run(port=5001)