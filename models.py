from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

db = SQLAlchemy()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(40))
    password_hash = db.Column(db.String(255), nullable=False)
    is_admin = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    items = db.relationship("Item", backref="owner", lazy=True, cascade="all, delete-orphan")

class Item(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    status = db.Column(db.String(10), nullable=False)  # lost or found
    title = db.Column(db.String(140), nullable=False)
    category = db.Column(db.String(60), default="Other")
    description = db.Column(db.Text, nullable=False)
    location = db.Column(db.String(180), nullable=False)
    event_date = db.Column(db.String(20))
    contact = db.Column(db.String(100))
    image_filename = db.Column(db.String(255))
    is_resolved = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Match(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    item_a_id = db.Column(db.Integer, db.ForeignKey("item.id"), nullable=False)
    item_b_id = db.Column(db.Integer, db.ForeignKey("item.id"), nullable=False)
    score = db.Column(db.Float, nullable=False)
    explanation = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    item_a = db.relationship("Item", foreign_keys=[item_a_id])
    item_b = db.relationship("Item", foreign_keys=[item_b_id])
    __table_args__ = (db.UniqueConstraint("item_a_id", "item_b_id", name="unique_item_pair"),)
