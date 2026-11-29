from flask import Flask, render_template
from dotenv import load_dotenv
import os

app = Flask(__name__)
load_dotenv(".env")


@app.route("/")
def index():
    return render_template("index.html", page="home")

@app.route("/about")
def about():
    return render_template("about.html", page="about")

@app.route("/faq")
def faq():
    return render_template("faq.html", page="faq")

@app.route("/contact")
def contact():
    return render_template("contact.html", page="contact")

@app.route("/privacy")
def privacy():
    return render_template("RGPD.html", page="privacy")
@app.errorhandler(404)
def page_not_found(error):
    return render_template("404.html", page="404"), 404

if __name__ == "__main__":
    app.run(debug=True)
