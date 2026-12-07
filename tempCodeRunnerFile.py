@app.route("/catalog")
def catalog():
    return render_template("catalog.html")