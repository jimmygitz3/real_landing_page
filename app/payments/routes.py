import os
import stripe
from flask import Blueprint, request, jsonify, url_for, redirect, flash
from flask_login import login_required, current_user
from ..extensions import db
from ..models import Order, OrderItem, Listing
from werkzeug.exceptions import BadRequest
from flask import current_app


payments_bp = Blueprint("payments", __name__, url_prefix="/payments")


def _stripe() -> stripe:
	secret = current_app.config.get("STRIPE_SECRET_KEY")
	if not secret:
		raise BadRequest("Stripe not configured")
	stripe.api_key = secret
	return stripe


@payments_bp.route("/create-checkout-session", methods=["POST"])
@login_required
def create_checkout_session():
	listing_id = request.form.get("listing_id", type=int)
	quantity = request.form.get("quantity", type=int, default=1)
	listing = Listing.query.get_or_404(listing_id)
	if not listing.is_active:
		raise BadRequest("Listing inactive")
	if quantity < 1 or quantity > listing.quantity:
		raise BadRequest("Invalid quantity")

	order = Order(buyer_id=current_user.id, total_cents=listing.price_cents * quantity)
	db.session.add(order)
	db.session.flush()
	order_item = OrderItem(order_id=order.id, listing_id=listing.id, quantity=quantity, price_cents=listing.price_cents)
	db.session.add(order_item)
	db.session.commit()

	stripe_api = _stripe()
	currency = order.currency

	session = stripe_api.checkout.Session.create(
		payment_method_types=["card"],
		mode="payment",
		line_items=[{
			"price_data": {
				"currency": currency,
				"product_data": {"name": listing.title},
				"unit_amount": listing.price_cents,
			},
			"quantity": quantity,
		}],
		success_url=url_for("payments.success", order_id=order.id, _external=True),
		cancel_url=url_for("payments.cancel", order_id=order.id, _external=True),
		metadata={"order_id": order.id},
	)

	order.payment_intent_id = session.get("payment_intent")
	db.session.commit()

	return redirect(session.url)


@payments_bp.route("/success")
@login_required
def success():
	order_id = request.args.get("order_id", type=int)
	order = Order.query.get_or_404(order_id)
	flash("Payment successful.", "success")
	return redirect(url_for("dashboard.orders"))


@payments_bp.route("/cancel")
@login_required
def cancel():
	order_id = request.args.get("order_id", type=int)
	order = Order.query.get_or_404(order_id)
	flash("Payment canceled.", "warning")
	return redirect(url_for("listings.detail", listing_id=order.items[0].listing_id))


@payments_bp.route("/webhook", methods=["POST"])
def webhook():
	payload = request.data
	sig_header = request.headers.get("Stripe-Signature")
	endpoint_secret = current_app.config.get("STRIPE_WEBHOOK_SECRET")
	stripe_api = _stripe()
	try:
		if endpoint_secret:
			event = stripe_api.Webhook.construct_event(payload, sig_header, endpoint_secret)
		else:
			event = stripe_api.Event.construct_from(request.get_json(force=True), stripe_api.api_key)
	except Exception as e:
		return jsonify(success=False, error=str(e)), 400

	if event["type"] == "checkout.session.completed":
		session = event["data"]["object"]
		order_id = session.get("metadata", {}).get("order_id")
		if order_id:
			order = Order.query.get(int(order_id))
			if order:
				order.status = "paid"
				db.session.commit()

	return jsonify(success=True)