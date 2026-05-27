
from flask import Flask, render_template, request, redirect, url_for, session, send_file
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import hashlib
import qrcode
import os
from reportlab.pdfgen import canvas

app = Flask(__name__)
app.secret_key = "educert_secret"

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///educert.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100))
    email = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(200))
    role = db.Column(db.String(50))

class Diploma(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student = db.Column(db.String(100))
    university = db.Column(db.String(200))
    diploma_id = db.Column(db.String(100))
    hash = db.Column(db.String(200))
    qr = db.Column(db.String(200))

with app.app_context():
    db.create_all()

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        user = User(
            username=request.form["username"],
            email=request.form["email"],
            password=generate_password_hash(request.form["password"]),
            role=request.form["role"]
        )
        db.session.add(user)
        db.session.commit()
        return redirect(url_for("login"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = User.query.filter_by(email=request.form["email"]).first()

        if user and check_password_hash(user.password, request.form["password"]):
            session["user"] = user.username
            session["role"] = user.role
            return redirect(url_for("dashboard"))

    return render_template("login.html")

@app.route("/dashboard")
def dashboard():
    diplomas = Diploma.query.all()
    return render_template("dashboard.html", diplomas=diplomas)

@app.route("/add_diploma", methods=["POST"])
def add_diploma():
    student = request.form["student"]
    university = request.form["university"]
    diploma_id = request.form["diploma_id"]

    text = student + university + diploma_id
    hash_value = hashlib.sha256(text.encode()).hexdigest()

    qr_path = f"static/{diploma_id}.png"
    img = qrcode.make(f"http://127.0.0.1:5000/verify/{diploma_id}")
    img.save(qr_path)

    diploma = Diploma(
        student=student,
        university=university,
        diploma_id=diploma_id,
        hash=hash_value,
        qr=qr_path
    )

    db.session.add(diploma)
    db.session.commit()

    return redirect(url_for("dashboard"))

@app.route("/verify/<diploma_id>")
def verify(diploma_id):
    diploma = Diploma.query.filter_by(diploma_id=diploma_id).first()
    return render_template("verify.html", diploma=diploma)

@app.route("/pdf/<diploma_id>")
def pdf(diploma_id):

    diploma = Diploma.query.filter_by(diploma_id=diploma_id).first()

    filename = f"{diploma_id}.pdf"

    c = canvas.Canvas(filename)

    c.drawString(100, 750, "EduCert Digital Diploma")
    c.drawString(100, 700, f"Student: {diploma.student}")
    c.drawString(100, 670, f"University: {diploma.university}")
    c.drawString(100, 640, f"Diploma ID: {diploma.diploma_id}")
    c.drawString(100, 610, f"Hash: {diploma.hash}")

    c.save()

    return send_file(filename, as_attachment=True)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

if __name__ == "__main__":
    # Render берген портты оқиды, егер таппаса 5000 портын қосады
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)