
from flask_login import UserMixin
from datetime import datetime
from app.extensions import db


# USER MODEL
class User(UserMixin, db.Model):
    __tablename__ = "users"

    user_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    phone = db.Column(db.String(15))

    role = db.Column(
        db.Enum("donor", "ngo", "volunteer", "admin"),
        nullable=False
    )

    address = db.Column(db.Text)
    is_verified = db.Column(db.Boolean, default=False)

    verification_status = db.Column(
        db.String(20),
        nullable=False,
        default="pending"
    )

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def get_id(self):
        return str(self.user_id)


# DONATION MODEL
class Donation(db.Model):
    __tablename__ = "donations"

    donation_id = db.Column(db.Integer, primary_key=True)

    donor_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=False
    )

    food_name = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(80))
    quantity = db.Column(db.Integer, nullable=False)
    description = db.Column(db.Text)
    prepared_at = db.Column(db.DateTime)
    pickup_deadline = db.Column(db.DateTime)
    storage_condition = db.Column(db.String(100))
    allergens = db.Column(db.Text)

    status = db.Column(
        db.Enum("available", "requested", "collected", "expired"),
        default="available"
    )

    created_at = db.Column(db.DateTime, default=datetime.utcnow)


# DONATION REQUEST MODEL
class DonationRequest(db.Model):
    __tablename__ = "donation_requests"

    request_id = db.Column(db.Integer, primary_key=True)

    donation_id = db.Column(
        db.Integer,
        db.ForeignKey("donations.donation_id"),
        nullable=False
    )

    ngo_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=False
    )

    quantity_requested = db.Column(db.Integer, nullable=False)

    status = db.Column(
        db.Enum("pending", "approved", "rejected", "completed"),
        default="pending"
    )

    requested_at = db.Column(db.DateTime, default=datetime.utcnow)

    donation = db.relationship(
        "Donation",
        foreign_keys=[donation_id]
    )

    ngo = db.relationship(
        "User",
        foreign_keys=[ngo_id]
    )

    __table_args__ = (
        db.UniqueConstraint("donation_id", "ngo_id"),
    )


# DELIVERY MODEL
class Delivery(db.Model):
    __tablename__ = "deliveries"

    delivery_id = db.Column(db.Integer, primary_key=True)

    request_id = db.Column(
        db.Integer,
        db.ForeignKey("donation_requests.request_id"),
        nullable=False
    )

    volunteer_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id")
    )

    pickup_status = db.Column(db.String(50), default="pending")
    delivery_status = db.Column(db.String(50), default="pending")


# NOTIFICATION MODEL
class Notification(db.Model):
    __tablename__ = "notifications"

    notification_id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=False
    )

    message = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


# REVIEW MODEL
class Review(db.Model):
    __tablename__ = "reviews"

    review_id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=False
    )

    rating = db.Column(db.Integer)
    comment = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


# FOOD SAFETY REPORT MODEL
class FoodSafetyReport(db.Model):
    __tablename__ = "food_safety_reports"

    report_id = db.Column(db.Integer, primary_key=True)

    donation_id = db.Column(
        db.Integer,
        db.ForeignKey("donations.donation_id"),
        nullable=False
    )

    reporter_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=False
    )

    reason = db.Column(
        db.Enum(
            "spoiled_food",
            "wrong_ingredients",
            "allergen_misrepresentation",
            "possible_contamination",
            "false_information",
            "other"
        ),
        nullable=False
    )

    description = db.Column(db.Text, nullable=False)

    status = db.Column(
        db.Enum("pending", "under_review", "resolved", "dismissed"),
        default="pending",
        nullable=False
    )

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
