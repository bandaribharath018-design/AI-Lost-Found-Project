import os
from datetime import datetime
from functools import wraps

from flask import Flask, render_template, redirect, url_for, flash, request, abort
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User, Item, Match
from ai_matching import find_matches, AI_AVAILABLE

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-development-secret")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(BASE_DIR, "database", "lost_found.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(os.path.join(BASE_DIR, "database"), exist_ok=True)
db.init_app(app)

login_manager = LoginManager()
login_manager.login_view = "login"
login_manager.login_message_category = "info"
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def save_upload(file):
    if not file or not file.filename:
        return None
    if not allowed_file(file.filename):
        raise ValueError("Please upload a PNG, JPG, JPEG, or WEBP image.")
    # Use a random unique name rather than trusting the original filename.
    import uuid
    ext = secure_filename(file.filename).rsplit(".", 1)[1].lower()
    filename = f"{uuid.uuid4().hex}.{ext}"
    file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
    return filename

def refresh_matches(new_item):
    """Compare the newly submitted item against active items of the opposite type."""
    opposite = "found" if new_item.status == "lost" else "lost"
    candidates = Item.query.filter(
        Item.status == opposite,
        Item.is_resolved.is_(False),
        Item.id != new_item.id
    ).all()
    for candidate in candidates:
        score, explanation = find_matches(
            os.path.join(UPLOAD_FOLDER, new_item.image_filename) if new_item.image_filename else None,
            os.path.join(UPLOAD_FOLDER, candidate.image_filename) if candidate.image_filename else None,
            new_item.category, candidate.category,
            new_item.description, candidate.description
        )
        if score >= 0.25:
            a, b = sorted([new_item.id, candidate.id])
            existing = Match.query.filter_by(item_a_id=a, item_b_id=b).first()
            if not existing:
                db.session.add(Match(item_a_id=a, item_b_id=b, score=score, explanation=explanation))
    db.session.commit()

@app.errorhandler(413)
def too_large(_error):
    flash("Image is too large. Maximum upload size is 8 MB.", "danger")
    return redirect(request.referrer or url_for("dashboard"))

@app.route("/")
def index():
    recent_items = Item.query.filter_by(is_resolved=False).order_by(Item.created_at.desc()).limit(6).all()
    return render_template("index.html", recent_items=recent_items, ai_available=AI_AVAILABLE)

@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        phone = request.form.get("phone", "").strip()
        if not name or not email or len(password) < 8:
            flash("Enter your name and email, and use a password with at least 8 characters.", "danger")
        elif User.query.filter_by(email=email).first():
            flash("An account with that email already exists.", "danger")
        else:
            user = User(name=name, email=email, phone=phone,
                        password_hash=generate_password_hash(password))
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash("Welcome! Your account has been created.", "success")
            return redirect(url_for("dashboard"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            return redirect(url_for("dashboard"))
        flash("Incorrect email or password.", "danger")
    return render_template("login.html")

@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))

@app.route("/dashboard")
@login_required
def dashboard():
    my_items = Item.query.filter_by(user_id=current_user.id).order_by(Item.created_at.desc()).all()
    matches = Match.query.join(Item, Match.item_a_id == Item.id).filter(
        (Item.user_id == current_user.id)
    ).order_by(Match.score.desc()).limit(10).all()
    # Include matches where the user's item is item_b as well.
    other_matches = Match.query.join(Item, Match.item_b_id == Item.id).filter(
        Item.user_id == current_user.id
    ).all()
    unique_matches = {m.id: m for m in matches + other_matches}
    return render_template("dashboard.html", my_items=my_items,
                           matches=sorted(unique_matches.values(), key=lambda m: m.score, reverse=True))

@app.route("/report/<status>", methods=["GET", "POST"])
@login_required
def report_item(status):
    if status not in {"lost", "found"}:
        abort(404)
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        category = request.form.get("category", "Other").strip()
        description = request.form.get("description", "").strip()
        location = request.form.get("location", "").strip()
        event_date = request.form.get("event_date") or None
        contact = request.form.get("contact", "").strip()
        image = request.files.get("image")
        if not title or not description or not location:
            flash("Please complete the title, description, and location fields.", "danger")
            return render_template("report_item.html", status=status)
        try:
            image_filename = save_upload(image) if image and image.filename else None
        except ValueError as exc:
            flash(str(exc), "danger")
            return render_template("report_item.html", status=status)
        item = Item(user_id=current_user.id, status=status, title=title, category=category,
                    description=description, location=location, event_date=event_date,
                    contact=contact, image_filename=image_filename)
        db.session.add(item)
        db.session.commit()
        refresh_matches(item)
        flash("Your report was submitted. We checked it for possible matches.", "success")
        return redirect(url_for("item_details", item_id=item.id))
    return render_template("report_item.html", status=status)

@app.route("/matches")
@login_required
def all_matches():
    my_ids = [i.id for i in Item.query.filter_by(user_id=current_user.id).all()]
    if not my_ids:
        matches = []
    else:
        matches = Match.query.filter(
            db.or_(Match.item_a_id.in_(my_ids), Match.item_b_id.in_(my_ids))
        ).order_by(Match.score.desc()).all()
    return render_template("matches.html", matches=matches)

@app.route("/item/<int:item_id>")
def item_details(item_id):
    item = db.get_or_404(Item, item_id)
    possible = []
    if current_user.is_authenticated:
        possible = Match.query.filter(db.or_(Match.item_a_id == item.id, Match.item_b_id == item.id)).order_by(Match.score.desc()).all()
    return render_template("item_details.html", item=item, possible_matches=possible)

@app.post("/item/<int:item_id>/resolve")
@login_required
def resolve_item(item_id):
    item = db.get_or_404(Item, item_id)
    if item.user_id != current_user.id and not current_user.is_admin:
        abort(403)
    item.is_resolved = True
    db.session.commit()
    flash("Item marked as resolved.", "success")
    return redirect(url_for("item_details", item_id=item.id))

@app.route("/admin")
@login_required
def admin():
    if not current_user.is_admin:
        abort(403)
    users = User.query.order_by(User.created_at.desc()).all()
    items = Item.query.order_by(Item.created_at.desc()).all()
    return render_template("admin.html", users=users, items=items)

@app.post("/admin/item/<int:item_id>/delete")
@login_required
def delete_item(item_id):
    if not current_user.is_admin:
        abort(403)
    item = db.get_or_404(Item, item_id)
    if item.image_filename:
        path = os.path.join(UPLOAD_FOLDER, item.image_filename)
        if os.path.exists(path):
            os.remove(path)
    Match.query.filter(db.or_(Match.item_a_id == item.id, Match.item_b_id == item.id)).delete()
    db.session.delete(item)
    db.session.commit()
    flash("Report deleted.", "success")
    return redirect(url_for("admin"))

@app.route("/uploads/<path:filename>")
def uploaded_file(filename):
    from flask import send_from_directory
    return send_from_directory(UPLOAD_FOLDER, filename)

@app.cli.command("create-admin")
def create_admin():
    """Create an admin account: flask --app app create-admin"""
    import getpass
    email = input("Admin email: ").strip().lower()
    name = input("Admin name: ").strip()
    password = getpass.getpass("Admin password (8+ chars): ")
    if len(password) < 8:
        print("Password must be at least 8 characters.")
        return
    if User.query.filter_by(email=email).first():
        print("That email already exists.")
        return
    db.session.add(User(name=name, email=email, password_hash=generate_password_hash(password), is_admin=True))
    db.session.commit()
    print("Admin account created.")

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=True)
