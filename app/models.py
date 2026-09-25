from datetime import datetime

from flask_login import UserMixin

from app import db


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(
        db.String(100),
        nullable=False
    )

    email = db.Column(
        db.String(120),
        unique=True,
        nullable=False
    )

    password = db.Column(
        db.String(255),
        nullable=False
    )

    # User's fields
    fields = db.relationship(
        "Field",
        backref="owner",
        lazy=True,
        cascade="all, delete-orphan"
    )

    # User's feedback
    feedbacks = db.relationship(
        "Feedback",
        backref="user",
        lazy=True,
        cascade="all, delete-orphan"
    )


class Field(db.Model):
    __tablename__ = "fields"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    name = db.Column(
        db.String(100),
        nullable=False
    )

    crop_type = db.Column(
        db.String(100),
        nullable=False
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    # Soil analysis history
    soil_analyses = db.relationship(
        "SoilAnalysis",
        backref="field",
        lazy=True,
        cascade="all, delete-orphan"
    )


class SoilAnalysis(db.Model):
    __tablename__ = "soil_analyses"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    # Soil nutrients
    nitrogen = db.Column(
        db.Float,
        nullable=False
    )

    phosphorus = db.Column(
        db.Float,
        nullable=False
    )

    potassium = db.Column(
        db.Float,
        nullable=False
    )

    # Soil pH
    ph = db.Column(
        db.Float,
        nullable=False
    )

    # Crop
    crop_type = db.Column(
        db.String(100),
        nullable=False
    )

    # ML recommendation
    recommended_fertilizer = db.Column(
        db.String(100),
        nullable=True
    )

    # Analysis date/time
    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    # Related field
    field_id = db.Column(
        db.Integer,
        db.ForeignKey("fields.id"),
        nullable=False
    )


class Feedback(db.Model):
    __tablename__ = "feedback"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    # Logged-in user
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    name = db.Column(
        db.String(100),
        nullable=False
    )

    email = db.Column(
        db.String(120),
        nullable=False
    )

    feedback_type = db.Column(
        db.String(100),
        nullable=False
    )

    # Rating from 1 to 5
    rating = db.Column(
        db.Integer,
        nullable=False
    )

    message = db.Column(
        db.Text,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )