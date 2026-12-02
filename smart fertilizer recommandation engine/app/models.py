
from datetime import datetime
from flask_login import UserMixin
from app import db


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    fields = db.relationship(
        "Field",
        backref="owner",
        lazy=True,
        cascade="all, delete-orphan"
    )

    feedbacks = db.relationship(
        "Feedback",
        backref="user",
        lazy=True,
        cascade="all, delete-orphan"
    )


class Field(db.Model):
    __tablename__ = "fields"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(100), nullable=False)

    location = db.Column(
        db.String(150),
        nullable=False,
        default=""
    )

    area = db.Column(
        db.Float,
        nullable=False,
        default=1.0
    )

    crop_type = db.Column(
        db.String(100),
        nullable=False
    )

    # New fields for the farm's geographical coordinates
    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    soil_analyses = db.relationship(
        "SoilAnalysis",
        backref="field",
        lazy=True,
        cascade="all, delete-orphan",
        order_by="desc(SoilAnalysis.created_at)"
    )

    plant_identifications = db.relationship(
        "PlantIdentification",
        backref="field",
        lazy=True,
        cascade="all, delete-orphan",
        order_by="desc(PlantIdentification.created_at)"
    )


class SoilAnalysis(db.Model):
    __tablename__ = "soil_analyses"

    id = db.Column(db.Integer, primary_key=True)

    nitrogen = db.Column(db.Float, nullable=False)
    phosphorus = db.Column(db.Float, nullable=False)
    potassium = db.Column(db.Float, nullable=False)
    ph = db.Column(db.Float, nullable=False)

    temperature = db.Column(
        db.Float,
        nullable=False,
        default=25.0
    )

    humidity = db.Column(
        db.Float,
        nullable=False,
        default=60.0
    )

    moisture = db.Column(
        db.Float,
        nullable=False,
        default=40.0
    )

    soil_type = db.Column(
        db.String(50),
        nullable=False,
        default="Loamy"
    )

    crop_type = db.Column(
        db.String(100),
        nullable=False
    )

    recommended_fertilizer = db.Column(
        db.String(100),
        nullable=True
    )

    confidence = db.Column(
        db.Float,
        nullable=True
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    field_id = db.Column(
        db.Integer,
        db.ForeignKey("fields.id"),
        nullable=False
    )


class PlantIdentification(db.Model):
    __tablename__ = "plant_identifications"

    id = db.Column(db.Integer, primary_key=True)

    field_id = db.Column(
        db.Integer,
        db.ForeignKey("fields.id"),
        nullable=False
    )

    image_filename = db.Column(
        db.String(255),
        nullable=True
    )

    scientific_name = db.Column(
        db.String(150),
        nullable=True
    )

    common_names = db.Column(
        db.String(255),
        nullable=True
    )

    confidence = db.Column(
        db.Float,
        nullable=True
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )


class Feedback(db.Model):
    __tablename__ = "feedback"

    id = db.Column(db.Integer, primary_key=True)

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
