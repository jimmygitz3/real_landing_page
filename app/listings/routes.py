from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from wtforms import StringField, TextAreaField, IntegerField, SelectField
from wtforms.validators import DataRequired, NumberRange, Length
from flask_wtf import FlaskForm
from ..extensions import db
from ..models import Listing
from ..recommender import get_recommended_listings


listings_bp = Blueprint("listings", __name__, url_prefix="/listings")


class ListingForm(FlaskForm):
	title = StringField("Title", validators=[DataRequired(), Length(min=3, max=200)])
	description = TextAreaField("Description")
	category = SelectField("Category", choices=[
		("fruits", "Fruits"),
		("vegetables", "Vegetables"),
		("grains", "Grains"),
		("dairy", "Dairy"),
		("poultry", "Poultry"),
		("livestock", "Livestock"),
	])
	price_cents = IntegerField("Price (cents)", validators=[DataRequired(), NumberRange(min=0)])
	quantity = IntegerField("Quantity", validators=[DataRequired(), NumberRange(min=1)])
	unit = StringField("Unit", default="kg")
	image_url = StringField("Image URL")
	location = StringField("Location")


@listings_bp.route("/browse")
def browse():
	category = request.args.get("category")
	location = request.args.get("location")
	query = Listing.query.filter_by(is_active=True)
	if category:
		query = query.filter_by(category=category)
	if location:
		query = query.filter(Listing.location.ilike(f"%{location}%"))
	listings = query.order_by(Listing.created_at.desc()).all()
	recommended = get_recommended_listings(current_user.id) if current_user.is_authenticated else []
	return render_template("listings/browse.html", listings=listings, recommended=recommended)


@listings_bp.route("/new", methods=["GET", "POST"])
@login_required
def new():
	if not current_user.is_farmer() and not current_user.is_admin():
		flash("Only farmers can create listings.", "warning")
		return redirect(url_for("listings.browse"))
	form = ListingForm()
	if form.validate_on_submit():
		listing = Listing(
			title=form.title.data,
			description=form.description.data,
			category=form.category.data,
			price_cents=form.price_cents.data,
			quantity=form.quantity.data,
			unit=form.unit.data or "unit",
			image_url=form.image_url.data,
			location=form.location.data,
			farmer_id=current_user.id,
		)
		db.session.add(listing)
		db.session.commit()
		flash("Listing created", "success")
		return redirect(url_for("listings.detail", listing_id=listing.id))
	return render_template("listings/new.html", form=form)


@listings_bp.route("/<int:listing_id>")
def detail(listing_id: int):
	listing = Listing.query.get_or_404(listing_id)
	return render_template("listings/detail.html", listing=listing)


@listings_bp.route("/<int:listing_id>/edit", methods=["GET", "POST"])
@login_required
def edit(listing_id: int):
	listing = Listing.query.get_or_404(listing_id)
	if listing.farmer_id != current_user.id and not current_user.is_admin():
		flash("You cannot edit this listing.", "danger")
		return redirect(url_for("listings.detail", listing_id=listing.id))
	form = ListingForm(obj=listing)
	if form.validate_on_submit():
		form.populate_obj(listing)
		db.session.commit()
		flash("Listing updated", "success")
		return redirect(url_for("listings.detail", listing_id=listing.id))
	return render_template("listings/edit.html", form=form, listing=listing)


@listings_bp.route("/<int:listing_id>/delete", methods=["POST"])
@login_required
def delete(listing_id: int):
	listing = Listing.query.get_or_404(listing_id)
	if listing.farmer_id != current_user.id and not current_user.is_admin():
		flash("You cannot delete this listing.", "danger")
		return redirect(url_for("listings.detail", listing_id=listing.id))
	listing.is_active = False
	db.session.commit()
	flash("Listing deactivated", "info")
	return redirect(url_for("listings.browse"))