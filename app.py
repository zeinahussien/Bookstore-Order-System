from flask import Flask, render_template, request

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
    return render_template("catalog.html")

if __name__ == "__main__":
    app.run(port=5001)