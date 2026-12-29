
from flask import Blueprint, render_template, redirect, url_for, flash, request
from datetime import datetime

from flask_login import login_required, current_user

from app.extensions import db
from app.models import Donation, DonationRequest


donor = Blueprint("donor", __name__)


# 1. ADD FOOD DONATION
@donor.route("/add", methods=["GET", "POST"])
@login_required
def add_donation():

    if current_user.role != "donor":
        flash("Only donors can add food donations.", "danger")
        return redirect(url_for("auth.dashboard"))

    if request.method == "POST":

        food_name = request.form.get("food_name", "").strip()
        category = request.form.get("category", "").strip()
        description = request.form.get("description", "").strip()
        storage_condition = request.form.get("storage_condition", "").strip()
        allergens = request.form.get("allergens", "").strip()

        try:
            quantity = int(request.form.get("quantity", 0))

            if not food_name or quantity <= 0:
                raise ValueError

        except (ValueError, TypeError):
            flash("Enter a valid food name and quantity.", "danger")
            return render_template("donor/add_donation.html")

        prepared_value = request.form.get("prepared_at", "")
        deadline_value = request.form.get("pickup_deadline", "")

        try:
            prepared_at = (
                datetime.strptime(prepared_value, "%Y-%m-%dT%H:%M")
                if prepared_value else None
            )

            pickup_deadline = (
                datetime.strptime(deadline_value, "%Y-%m-%dT%H:%M")
                if deadline_value else None
            )

        except ValueError:
            flash("Please enter valid dates and times.", "danger")
            return render_template("donor/add_donation.html")

        new_donation = Donation(
            donor_id=current_user.user_id,
            food_name=food_name,
            category=category,
            quantity=quantity,
            description=description,
            prepared_at=prepared_at,
            pickup_deadline=pickup_deadline,
            storage_condition=storage_condition,
            allergens=allergens,
            status="available"
        )

        db.session.add(new_donation)
        db.session.commit()

        flash("Food donation added successfully!", "success")

        return redirect(url_for("donor.my_donations"))

    return render_template("donor/add_donation.html")


# 2. VIEW MY DONATIONS
@donor.route("/my-donations")
@login_required
def my_donations():

    if current_user.role != "donor":
        flash("Access denied. Donors only.", "danger")
        return redirect(url_for("auth.dashboard"))

    donations = Donation.query.filter_by(
        donor_id=current_user.user_id
    ).order_by(Donation.created_at.desc()).all()

    return render_template(
        "donor/my_donations.html",
        donations=donations
    )


# 3. VIEW INCOMING NGO REQUESTS
@donor.route("/requests")
@login_required
def donation_requests():

    if current_user.role != "donor":
        flash("Access denied. Donors only.", "danger")
        return redirect(url_for("auth.dashboard"))

    requests_list = (
        DonationRequest.query
        .join(Donation)
        .filter(Donation.donor_id == current_user.user_id)
        .order_by(DonationRequest.requested_at.desc())
        .all()
    )

    return render_template(
        "donor/requests.html",
        requests_list=requests_list
    )


# 4. APPROVE OR REJECT NGO REQUEST
@donor.route("/request/<int:request_id>/<action>", methods=["POST"])
@login_required
def manage_request(request_id, action):

    if current_user.role != "donor":
        flash("Access denied. Donors only.", "danger")
        return redirect(url_for("auth.dashboard"))

    if action not in ["approve", "reject"]:
        flash("Invalid request action.", "danger")
        return redirect(url_for("donor.donation_requests"))

    donation_request = (
        DonationRequest.query
        .join(Donation)
        .filter(
            DonationRequest.request_id == request_id,
            Donation.donor_id == current_user.user_id
        )
        .first_or_404()
    )

    donation = Donation.query.get_or_404(
        donation_request.donation_id
    )

    if donation_request.status != "pending":
        flash("This request has already been processed.", "warning")
        return redirect(url_for("donor.donation_requests"))

    if action == "approve":

        if donation.status != "available":
            flash("This donation is no longer available.", "warning")
            return redirect(url_for("donor.donation_requests"))

        donation_request.status = "approved"
        donation.status = "requested"

        flash("NGO request approved successfully!", "success")

    else:

        donation_request.status = "rejected"

        flash("NGO request rejected.", "info")

    db.session.commit()

    return redirect(url_for("donor.donation_requests"))


# 5. EDIT FOOD DONATION
@donor.route("/edit/<int:donation_id>", methods=["GET", "POST"])
@login_required
def edit_donation(donation_id):

    if current_user.role != "donor":
        flash("Access denied. Donors only.", "danger")
        return redirect(url_for("auth.dashboard"))

    donation = Donation.query.filter_by(
        donation_id=donation_id,
        donor_id=current_user.user_id
    ).first_or_404()

    if donation.status != "available":
        flash("Only available donations can be edited.", "warning")
        return redirect(url_for("donor.my_donations"))

    if request.method == "POST":

        food_name = request.form.get("food_name", "").strip()
        category = request.form.get("category", "").strip()
        description = request.form.get("description", "").strip()
        storage_condition = request.form.get("storage_condition", "").strip()
        allergens = request.form.get("allergens", "").strip()

        try:
            quantity = int(request.form.get("quantity", 0))

            if not food_name or quantity <= 0:
                raise ValueError

        except (ValueError, TypeError):
            flash("Enter a valid food name and quantity.", "danger")
            return render_template(
                "donor/edit_donation.html",
                donation=donation
            )

        prepared_value = request.form.get("prepared_at", "")
        deadline_value = request.form.get("pickup_deadline", "")

        try:
            prepared_at = (
                datetime.strptime(prepared_value, "%Y-%m-%dT%H:%M")
                if prepared_value else None
            )

            pickup_deadline = (
                datetime.strptime(deadline_value, "%Y-%m-%dT%H:%M")
                if deadline_value else None
            )

        except ValueError:
            flash("Please enter valid dates and times.", "danger")
            return render_template(
                "donor/edit_donation.html",
                donation=donation
            )

        donation.food_name = food_name
        donation.category = category
        donation.quantity = quantity
        donation.description = description
        donation.prepared_at = prepared_at
        donation.pickup_deadline = pickup_deadline
        donation.storage_condition = storage_condition
        donation.allergens = allergens

        db.session.commit()

        flash("Donation updated successfully!", "success")

        return redirect(url_for("donor.my_donations"))

    return render_template(
        "donor/edit_donation.html",
        donation=donation
    )


# 6. DELETE FOOD DONATION
@donor.route("/delete/<int:donation_id>", methods=["POST"])
@login_required
def delete_donation(donation_id):

    if current_user.role != "donor":
        flash("Access denied. Donors only.", "danger")
        return redirect(url_for("auth.dashboard"))

    donation = Donation.query.filter_by(
        donation_id=donation_id,
        donor_id=current_user.user_id
    ).first_or_404()

    if donation.status != "available":
        flash("Only available donations can be deleted.", "warning")
        return redirect(url_for("donor.my_donations"))

    existing_request = DonationRequest.query.filter_by(
        donation_id=donation_id
    ).first()

    if existing_request:
        flash(
            "This donation has requests and cannot be deleted.",
            "warning"
        )
        return redirect(url_for("donor.my_donations"))

    db.session.delete(donation)
    db.session.commit()

    flash("Donation deleted successfully!", "success")

    return redirect(url_for("donor.my_donations"))
