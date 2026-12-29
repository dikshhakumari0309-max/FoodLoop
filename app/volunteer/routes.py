
from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from sqlalchemy import or_

from app.extensions import db
from app.models import Donation, DonationRequest, Delivery


volunteer = Blueprint("volunteer", __name__)


# 1. AVAILABLE DELIVERY TASKS
@volunteer.route("/available")
@login_required
def available_deliveries():

    if current_user.role != "volunteer":
        flash("Access denied. Volunteers only.", "danger")
        return redirect(url_for("auth.dashboard"))

    tasks = (
        db.session.query(DonationRequest, Donation)
        .join(
            Donation,
            DonationRequest.donation_id == Donation.donation_id
        )
        .outerjoin(
            Delivery,
            Delivery.request_id == DonationRequest.request_id
        )
        .filter(
            DonationRequest.status == "approved",
            or_(
                Delivery.delivery_id.is_(None),
                Delivery.volunteer_id.is_(None)
            )
        )
        .all()
    )

    return render_template(
        "volunteer/available.html",
        tasks=tasks
    )


# 2. CLAIM A DELIVERY
@volunteer.route("/claim/<int:request_id>", methods=["POST"])
@login_required
def claim_delivery(request_id):

    if current_user.role != "volunteer":
        flash("Only volunteers can claim deliveries.", "danger")
        return redirect(url_for("auth.dashboard"))

    delivery_request = DonationRequest.query.get_or_404(request_id)

    if delivery_request.status != "approved":
        flash("This delivery is not available.", "warning")
        return redirect(url_for("volunteer.available_deliveries"))

    existing_delivery = Delivery.query.filter_by(
        request_id=request_id
    ).first()

    if existing_delivery and existing_delivery.volunteer_id is not None:
        flash("This delivery has already been assigned.", "warning")
        return redirect(url_for("volunteer.available_deliveries"))

    if existing_delivery:
        existing_delivery.volunteer_id = current_user.user_id
    else:
        new_delivery = Delivery(
            request_id=request_id,
            volunteer_id=current_user.user_id,
            pickup_status="pending",
            delivery_status="pending"
        )
        db.session.add(new_delivery)

    db.session.commit()

    flash("Delivery successfully assigned to you!", "success")

    return redirect(url_for("volunteer.my_tasks"))


# 3. MY ASSIGNED TASKS
@volunteer.route("/my-tasks")
@login_required
def my_tasks():

    if current_user.role != "volunteer":
        flash("Access denied.", "danger")
        return redirect(url_for("auth.dashboard"))

    tasks = Delivery.query.filter_by(
        volunteer_id=current_user.user_id
    ).all()

    return render_template(
        "volunteer/my_tasks.html",
        tasks=tasks
    )


# 4. DELIVERY HISTORY
@volunteer.route("/history")
@login_required
def delivery_history():

    if current_user.role != "volunteer":
        flash("Access denied.", "danger")
        return redirect(url_for("auth.dashboard"))

    tasks = Delivery.query.filter_by(
        volunteer_id=current_user.user_id,
        delivery_status="completed"
    ).all()

    return render_template(
        "volunteer/history.html",
        tasks=tasks
    )


