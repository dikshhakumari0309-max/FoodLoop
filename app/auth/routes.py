
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import (
    login_user,
    logout_user,
    login_required,
    current_user
)
from werkzeug.security import generate_password_hash, check_password_hash
import secrets

from app.extensions import db
from app.models import (
    User,
    FoodSafetyReport,
    Donation,
    DonationRequest,
    Delivery
)
from app.auth.forms import RegistrationForm, LoginForm


auth = Blueprint("auth", __name__)


# HELPER: ANONYMIZE DELETED ACCOUNT
def anonymize_user(user):
    user.name = "Deleted User"
    user.email = f"deleted-{user.user_id}@foodloop.invalid"
    user.password_hash = generate_password_hash(secrets.token_urlsafe(32))
    user.phone = None
    user.address = None
    user.is_verified = False
    user.verification_status = "pending"


# REGISTRATION
@auth.route("/register", methods=["GET", "POST"])
def register():

    if current_user.is_authenticated:
        return redirect(url_for("auth.dashboard"))

    form = RegistrationForm()

    if form.validate_on_submit():

        existing_user = User.query.filter_by(
            email=form.email.data
        ).first()

        if existing_user:
            flash("Email already registered. Please login.", "warning")
            return redirect(url_for("auth.login"))

        new_user = User(
            name=form.name.data,
            email=form.email.data,
            phone=form.phone.data,
            role=form.role.data,
            password_hash=generate_password_hash(form.password.data),
            verification_status=(
                "pending" if form.role.data == "ngo" else "approved"
            )
        )

        db.session.add(new_user)
        db.session.commit()

        flash("Registration successful! Please login.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form=form)


# LOGIN WITH NGO VERIFICATION
@auth.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("auth.dashboard"))

    form = LoginForm()

    if form.validate_on_submit():

        user = User.query.filter_by(
            email=form.email.data
        ).first()

        if user and check_password_hash(
            user.password_hash, form.password.data
        ):

            if user.role == "ngo":

                if user.verification_status == "rejected":
                    flash(
                        "Your NGO application has been rejected. "
                        "Please contact FoodLoop administration.",
                        "danger"
                    )
                    return redirect(url_for("auth.login"))

                if (
                    user.verification_status != "approved"
                    or not user.is_verified
                ):
                    flash(
                        "Your NGO account is awaiting Admin approval.",
                        "warning"
                    )
                    return redirect(url_for("auth.login"))

            login_user(user)
            flash("Welcome to FoodLoop!", "success")
            return redirect(url_for("auth.dashboard"))

        flash("Invalid email or password.", "danger")

    return render_template("auth/login.html", form=form)


# DASHBOARD
@auth.route("/dashboard")
@login_required
def dashboard():

    dashboards = {
        "donor": "dashboard/donor.html",
        "ngo": "dashboard/ngo.html",
        "volunteer": "dashboard/volunteer.html",
        "admin": "dashboard/admin.html"
    }

    page = dashboards.get(current_user.role)

    if page is None:
        logout_user()
        flash("Invalid account role.", "danger")
        return redirect(url_for("auth.login"))

    return render_template(page)


# USER: DELETE OWN ACCOUNT
@auth.route("/delete-account", methods=["GET", "POST"])
@login_required
def delete_account():

    if request.method == "POST":

        password = request.form.get("password", "")

        if not check_password_hash(
            current_user.password_hash, password
        ):
            flash("Incorrect password. Account was not deleted.", "danger")
            return redirect(url_for("auth.delete_account"))

        if current_user.role == "admin":
            admin_count = User.query.filter_by(role="admin").count()

            if admin_count <= 1:
                flash("The last admin account cannot be deleted.", "danger")
                return redirect(url_for("auth.delete_account"))

        anonymize_user(current_user)
        db.session.commit()

        logout_user()

        flash("Your account has been deleted.", "info")
        return redirect(url_for("auth.login"))

    return render_template("auth/delete_account.html")


# ADMIN: VIEW ALL USERS
@auth.route("/admin/users")
@login_required
def admin_users():

    if current_user.role != "admin":
        flash("Admin access required.", "danger")
        return redirect(url_for("auth.dashboard"))

    users = User.query.order_by(User.created_at.desc()).all()

    return render_template(
        "admin/users.html",
        users=users
    )


# ADMIN: DELETE ANOTHER USER
@auth.route("/admin/delete-user/<int:user_id>", methods=["POST"])
@login_required
def admin_delete_user(user_id):

    if current_user.role != "admin":
        flash("Admin access required.", "danger")
        return redirect(url_for("auth.dashboard"))

    if user_id == current_user.user_id:
        flash(
            "You cannot delete your own account from User Management.",
            "danger"
        )
        return redirect(url_for("auth.admin_users"))

    user = User.query.get_or_404(user_id)

    if user.role == "admin":
        admin_count = User.query.filter_by(role="admin").count()

        if admin_count <= 1:
            flash("The last admin account cannot be deleted.", "danger")
            return redirect(url_for("auth.admin_users"))

    anonymize_user(user)
    db.session.commit()

    flash("User account deleted successfully.", "success")

    return redirect(url_for("auth.admin_users"))


# ADMIN: VIEW NGO VERIFICATION
@auth.route("/admin/ngos")
@login_required
def admin_ngos():

    if current_user.role != "admin":
        flash("Admin access required.", "danger")
        return redirect(url_for("auth.dashboard"))

    ngos = User.query.filter_by(
        role="ngo"
    ).order_by(User.created_at.desc()).all()

    return render_template(
        "admin/ngos.html",
        ngos=ngos
    )


# ADMIN: APPROVE NGO
@auth.route("/admin/approve-ngo/<int:user_id>", methods=["POST"])
@login_required
def approve_ngo(user_id):

    if current_user.role != "admin":
        flash("Admin access required.", "danger")
        return redirect(url_for("auth.dashboard"))

    ngo = User.query.filter_by(
        user_id=user_id,
        role="ngo"
    ).first_or_404()

    ngo.is_verified = True
    ngo.verification_status = "approved"

    db.session.commit()

    flash("NGO approved successfully!", "success")

    return redirect(url_for("auth.admin_ngos"))


# ADMIN: REJECT NGO
@auth.route("/admin/reject-ngo/<int:user_id>", methods=["POST"])
@login_required
def reject_ngo(user_id):

    if current_user.role != "admin":
        flash("Admin access required.", "danger")
        return redirect(url_for("auth.dashboard"))

    ngo = User.query.filter_by(
        user_id=user_id,
        role="ngo"
    ).first_or_404()

    ngo.is_verified = False
    ngo.verification_status = "rejected"

    db.session.commit()

    flash("NGO application rejected successfully.", "success")

    return redirect(url_for("auth.admin_ngos"))


# ADMIN: RECONSIDER REJECTED NGO
@auth.route("/admin/reconsider-ngo/<int:user_id>", methods=["POST"])
@login_required
def reconsider_ngo(user_id):

    if current_user.role != "admin":
        flash("Admin access required.", "danger")
        return redirect(url_for("auth.dashboard"))

    ngo = User.query.filter_by(
        user_id=user_id,
        role="ngo"
    ).first_or_404()

    ngo.is_verified = False
    ngo.verification_status = "pending"

    db.session.commit()

    flash("NGO application moved back to pending verification.", "success")

    return redirect(url_for("auth.admin_ngos"))


# ADMIN: VIEW ALL FOOD SAFETY REPORTS
@auth.route("/admin/reports")
@login_required
def admin_reports():

    if current_user.role != "admin":
        flash("Admin access required.", "danger")
        return redirect(url_for("auth.dashboard"))

    reports = FoodSafetyReport.query.order_by(
        FoodSafetyReport.created_at.desc()
    ).all()

    return render_template(
        "admin/reports.html",
        reports=reports
    )


# ADMIN: UPDATE FOOD SAFETY REPORT STATUS
@auth.route("/admin/report/<int:report_id>/<action>", methods=["POST"])
@login_required
def update_report_status(report_id, action):

    print("REPORT STATUS ROUTE CALLED:", report_id, action)

    if current_user.role != "admin":
        flash("Admin access required.", "danger")
        return redirect(url_for("auth.dashboard"))

    status_updates = {
        "under_review": "under_review",
        "resolve": "resolved",
        "dismiss": "dismissed"
    }

    if action not in status_updates:
        flash("Invalid report action.", "danger")
        return redirect(url_for("auth.admin_reports"))

    report = FoodSafetyReport.query.get_or_404(report_id)
    report.status = status_updates[action]

    db.session.commit()

    flash("Food safety report status updated successfully!", "success")

    return redirect(url_for("auth.admin_reports"))


# ADMIN: VIEW ALL DONATIONS
@auth.route("/admin/donations")
@login_required
def admin_donations():

    if current_user.role != "admin":
        flash("Admin access required.", "danger")
        return redirect(url_for("auth.dashboard"))

    donations = Donation.query.order_by(
        Donation.created_at.desc()
    ).all()

    return render_template(
        "admin/donations.html",
        donations=donations
    )


# ADMIN: ANALYTICS DASHBOARD
@auth.route("/admin/analytics")
@login_required
def admin_analytics():

    if current_user.role != "admin":
        flash("Admin access required.", "danger")
        return redirect(url_for("auth.dashboard"))

    total_users = User.query.count()

    total_donations = Donation.query.count()

    pending_requests = DonationRequest.query.filter_by(
        status="pending"
    ).count()

    approved_requests = DonationRequest.query.filter_by(
        status="approved"
    ).count()

    completed_deliveries = Delivery.query.filter_by(
        delivery_status="completed"
    ).count()

    total_food_quantity = db.session.query(
        db.func.coalesce(db.func.sum(Donation.quantity), 0)
    ).scalar()

    available_donations = Donation.query.filter_by(
        status="available"
    ).count()

    requested_donations = Donation.query.filter_by(
        status="requested"
    ).count()

    collected_donations = Donation.query.filter_by(
        status="collected"
    ).count()

    return render_template(
        "admin/analytics.html",
        total_users=total_users,
        total_donations=total_donations,
        pending_requests=pending_requests,
        approved_requests=approved_requests,
        completed_deliveries=completed_deliveries,
        total_food_quantity=total_food_quantity,
        available_donations=available_donations,
        requested_donations=requested_donations,
        collected_donations=collected_donations
    )


# LOGOUT
@auth.route("/logout")
@login_required
def logout():

    logout_user()
    flash("You have been logged out.", "info")

    return redirect(url_for("auth.login"))






