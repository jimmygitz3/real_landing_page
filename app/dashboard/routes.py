from flask import Blueprint, render_template
from flask_login import login_required, current_user
from sqlalchemy import func
from ..extensions import db
from ..models import Order, OrderItem, Listing


dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")


@dashboard_bp.route("/")
@login_required
def home():
	if current_user.is_farmer() or current_user.is_admin():
		return farmer_dashboard()
	return buyer_dashboard()


def farmer_dashboard():
	sales = (
		db.session.query(func.coalesce(func.sum(OrderItem.quantity * OrderItem.price_cents), 0))
		.join(Order, Order.id == OrderItem.order_id)
		.join(Listing, Listing.id == OrderItem.listing_id)
		.filter(Listing.farmer_id == current_user.id, Order.status == "paid")
		.scalar()
	)
	own_listings = Listing.query.filter_by(farmer_id=current_user.id).order_by(Listing.created_at.desc()).limit(10).all()
	return render_template("dashboard/farmer.html", sales_cents=int(sales or 0), listings=own_listings)


def buyer_dashboard():
	orders = Order.query.filter_by(buyer_id=current_user.id).order_by(Order.created_at.desc()).limit(10).all()
	return render_template("dashboard/buyer.html", orders=orders)


@dashboard_bp.route("/orders")
@login_required
def orders():
	orders = Order.query.filter_by(buyer_id=current_user.id).order_by(Order.created_at.desc()).all()
	return render_template("dashboard/orders.html", orders=orders)