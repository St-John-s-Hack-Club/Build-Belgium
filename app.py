from flask import Flask, render_template, send_from_directory, request, url_for, redirect, flash
from dotenv import load_dotenv
import email_sender
import os


app = Flask(__name__, static_folder="static")
load_dotenv(".env")
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")

@app.route("/")
def index():
    return render_template("index.html", page="home")

@app.route('/robots.txt')
@app.route('/sitemap.xml')
def static_from_root():
    return send_from_directory(app.static_folder, request.path[1:])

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

@app.route("/note", methods=["GET", "POST"])
def note():
    if request.method == "GET":  
        return render_template("note.html", page="note")

    uname = request.form.get("name")
    email = request.form.get("email")
    subject = request.form.get("subject")
    message = request.form.get("message")
    email_sender.send_new_message(uname, email, subject, message)
    flash("Message sent. We will try to get back to you in two business days.", "message")
    return redirect(url_for('note'))
    
@app.route("/signup")
def signup():
    return render_template("signup.html", page="signup")


@app.errorhandler(404)
def page_not_found(error):
    return render_template("404.html", page="404"), 404

if __name__ == "__main__":
    app.run(debug=True)
