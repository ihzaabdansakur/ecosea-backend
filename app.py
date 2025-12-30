from flask import (
    Flask, request, jsonify,
    render_template, redirect, url_for, session
)
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os

# =========================
# APP CONFIG
# =========================
app = Flask(__name__)
app.secret_key = "ecosea_secret_key"

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

app.config["SQLALCHEMY_DATABASE_URI"] = "mysql+pymysql://root:@localhost/ecosea_db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["UPLOAD_FOLDER"] = os.path.join(BASE_DIR, "static/uploads")

db = SQLAlchemy(app)

# =========================
# MODEL ADMIN
# =========================
class Admin(db.Model):
    __tablename__ = "admin"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

# =========================
# MODEL LAPORAN MASYARAKAT
# =========================
class Report(db.Model):
    __tablename__ = "report"

    id = db.Column(db.Integer, primary_key=True)
    nama_pantai = db.Column(db.String(100), nullable=False)
    deskripsi = db.Column(db.Text, nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)

    image = db.Column(db.String(200))
    status = db.Column(db.String(30), default="Terkirim")
    catatan_admin = db.Column(db.Text)

    created_at = db.Column(db.DateTime, server_default=db.func.now())

# =========================
# MODEL BERITA
# =========================
class News(db.Model):
    __tablename__ = "news"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, server_default=db.func.now())

# =========================
# INIT DATABASE
# =========================
with app.app_context():
    db.create_all()

# =========================
# HOME
# =========================
@app.route("/")
def home():
    return "EcoSea Backend is running"

# =================================================
# API USER (UNTUK FLUTTER)
# =================================================
@app.route("/api/report", methods=["POST"])
def create_report():
    nama_pantai = request.form.get("nama_pantai")
    deskripsi = request.form.get("deskripsi")
    latitude = request.form.get("latitude")
    longitude = request.form.get("longitude")

    file = request.files.get("image")
    filename = None

    if file:
        filename = secure_filename(file.filename)
        file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

    report = Report(
        nama_pantai=nama_pantai,
        deskripsi=deskripsi,
        latitude=latitude,
        longitude=longitude,
        image=filename
    )

    db.session.add(report)
    db.session.commit()

    return jsonify({"message": "Laporan berhasil dikirim"}), 201

@app.route("/api/reports", methods=["GET"])
def api_reports():
    reports = Report.query.order_by(Report.created_at.desc()).all()

    data = []
    for r in reports:
        data.append({
            "id": r.id,
            "nama_pantai": r.nama_pantai,
            "deskripsi": r.deskripsi,
            "latitude": r.latitude,
            "longitude": r.longitude,
            "status": r.status,
            "image": r.image,
            "created_at": r.created_at.strftime("%Y-%m-%d")
        })

    return jsonify(data)

@app.route("/api/news", methods=["GET"])
def api_news():
    news = News.query.order_by(News.created_at.desc()).all()
    return jsonify([
        {
            "id": n.id,
            "title": n.title,
            "content": n.content,
            "created_at": n.created_at.strftime("%Y-%m-%d")
        } for n in news
    ])

# =================================================
# LOGIN ADMIN
# =================================================
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        admin = Admin.query.filter_by(
            username=request.form["username"]
        ).first()

        if admin and admin.check_password(request.form["password"]):
            session["admin_logged_in"] = True
            return redirect(url_for("admin_page"))

        return "Login gagal"

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# =================================================
# WEB ADMIN
# =================================================
@app.route("/admin")
def admin_page():
    if not session.get("admin_logged_in"):
        return redirect(url_for("login"))

    total = Report.query.count()
    terkirim = Report.query.filter_by(status="Terkirim").count()
    proses = Report.query.filter_by(status="Dalam Proses").count()
    selesai = Report.query.filter_by(status="Selesai").count()

    return render_template(
        "dashboard.html",
        total=total,
        terkirim=terkirim,
        proses=proses,
        selesai=selesai
    )

# =================================================
# WEB ADMIN
# =================================================
@app.route("/admin/reports")
def admin_reports():
    if not session.get("admin_logged_in"):
        return redirect(url_for("login"))

    reports = Report.query.order_by(Report.created_at.desc()).all()
    return render_template("reports.html", reports=reports)


@app.route("/admin/update/<int:report_id>", methods=["POST"])
def admin_update(report_id):
    if not session.get("admin_logged_in"):
        return redirect(url_for("login"))

    report = Report.query.get_or_404(report_id)
    report.status = request.form.get("status")
    report.catatan_admin = request.form.get("catatan_admin")

    db.session.commit()
    return redirect(url_for("admin_page"))

# =========================
# ADMIN BERITA
# =========================
@app.route("/admin/news", methods=["GET", "POST"])
def admin_news():
    if not session.get("admin_logged_in"):
        return redirect(url_for("login"))

    if request.method == "POST":
        news = News(
            title=request.form["title"],
            content=request.form["content"]
        )
        db.session.add(news)
        db.session.commit()
        return redirect(url_for("admin_news"))

    news_list = News.query.order_by(News.created_at.desc()).all()
    return render_template("news.html", news_list=news_list)

# =========================
# RUN
# =========================
if __name__ == "__main__":
    app.run(debug=True)
