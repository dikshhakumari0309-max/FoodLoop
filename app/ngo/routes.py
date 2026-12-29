
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user

from app.extensions import db
from app.models import Donation, DonationRequest, FoodSafetyReport


ngo = Blueprint("ngo", __name__)


# 1. BROWSE AVAILABLE FOOD
@ngo.route("/available-food")
@login_required
def available_food():

    if current_user.role != "ngo":
        flash("Access denied. NGOs only.", "danger")
        return redirect(url_for("auth.dashboard"))

    donations = Donation.query.filter_by(
        status="available"
    ).order_by(Donation.created_at.desc()).all()

    return render_template(
        "ngo/available_food.html",
        donations=donations
    )


# 2. REQUEST FOOD
@ngo.route("/request/<int:donation_id>", methods=["POST"])
@login_required
def request_food(donation_id):

    if current_user.role != "ngo":
        flash("Only NGOs can request food.", "danger")
        return redirect(url_for("auth.dashboard"))

    donation = Donation.query.filter_by(
        donation_id=donation_id,
        status="available"
    ).first_or_404()

    try:
        quantity = int(request.form.get("quantity", 0))

        if quantity <= 0 or quantity > donation.quantity:
            raise ValueError

    except (ValueError, TypeError):
        flash("Enter a valid requested quantity.", "danger")
        return redirect(url_for("ngo.available_food"))

    existing_request = DonationRequest.query.filter_by(
        donation_id=donation_id,
        ngo_id=current_user.user_id
    ).first()

    if existing_request:
        flash("You have already requested this donation.", "warning")
        return redirect(url_for("ngo.available_food"))

    new_request = DonationRequest(
        donation_id=donation_id,
        ngo_id=current_user.user_id,
        quantity_requested=quantity,
        status="pending"
    )

    db.session.add(new_request)
    db.session.commit()

    flash("Food request submitted successfully!", "success")

    return redirect(url_for("ngo.my_requests"))


# 3. VIEW MY REQUESTS
@ngo.route("/my-requests")
@login_required
def my_requests():

    if current_user.role != "ngo":
        flash("Access denied. NGOs only.", "danger")
        return redirect(url_for("auth.dashboard"))

    requests = (
        db.session.query(DonationRequest, Donation)
        .join(
            Donation,
            DonationRequest.donation_id == Donation.donation_id
        )
        .filter(
            DonationRequest.ngo_id == current_user.user_id
        )
        .order_by(DonationRequest.requested_at.desc())
        .all()
    )

    return render_template(
        "ngo/my_requests.html",
        requests=requests
    )


# 4. REPORT UNSAFE FOOD
@ngo.route("/report-food/<int:donation_id>", methods=["POST"])
@login_required
def report_food(donation_id):

    if current_user.role not in ["ngo", "volunteer"]:
        flash("Only NGOs and volunteers can report unsafe food.", "danger")
        return redirect(url_for("auth.dashboard"))

    donation = Donation.query.get_or_404(donation_id)

    reason = request.form.get("reason")
    description = request.form.get("description", "").strip()

    allowed_reasons = [
        "spoiled_food",
        "wrong_ingredients",
        "allergen_misrepresentation",
        "possible_contamination",
        "false_information",
        "other"
    ]

    if reason not in allowed_reasons or not description:
        flash("Please select a reason and describe the problem.", "danger")
        return redirect(url_for("ngo.available_food"))

    new_report = FoodSafetyReport(
        donation_id=donation.donation_id,
        reporter_id=current_user.user_id,
        reason=reason,
        description=description,
        status="pending"
    )

    db.session.add(new_report)
    db.session.commit()

    flash("Food safety report submitted successfully!", "success")

    return redirect(url_for("ngo.available_food"))

