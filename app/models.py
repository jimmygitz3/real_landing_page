from datetime import datetime
from typing import Optional
from flask_login import UserMixin
from sqlalchemy import func
from .extensions import db, login_manager, bcrypt


class User(db.Model, UserMixin):
	__tablename__ = "users"
	id = db.Column(db.Integer, primary_key=True)
	email = db.Column(db.String(255), unique=True, nullable=False)
	password_hash = db.Column(db.String(255), nullable=False)
	name = db.Column(db.String(120), nullable=False)
	role = db.Column(db.String(20), nullable=False, default="buyer")  # buyer|farmer|admin
	location = db.Column(db.String(120))
	created_at = db.Column(db.DateTime, server_default=func.now())
	updated_at = db.Column(db.DateTime, onupdate=func.now())

	listings = db.relationship("Listing", backref="farmer", lazy=True)
	orders = db.relationship("Order", backref="buyer", lazy=True, foreign_keys='Order.buyer_id')

	def set_password(self, password: str) -> None:
		self.password_hash = bcrypt.generate_password_hash(password).decode("utf-8")

	def check_password(self, password: str) -> bool:
		return bcrypt.check_password_hash(self.password_hash, password)

	def is_admin(self) -> bool:
		return self.role == "admin"

	def is_farmer(self) -> bool:
		return self.role == "farmer"


@login_manager.user_loader
def load_user(user_id: str) -> Optional["User"]:
	return User.query.get(int(user_id))


class Listing(db.Model):
	__tablename__ = "listings"
	id = db.Column(db.Integer, primary_key=True)
	title = db.Column(db.String(200), nullable=False)
	description = db.Column(db.Text)
	category = db.Column(db.String(50), index=True)
	price_cents = db.Column(db.Integer, nullable=False)
	quantity = db.Column(db.Integer, nullable=False, default=1)
	unit = db.Column(db.String(50), default="unit")
	image_url = db.Column(db.String(500))
	location = db.Column(db.String(120))
	is_active = db.Column(db.Boolean, default=True, nullable=False)
	created_at = db.Column(db.DateTime, server_default=func.now())
	updated_at = db.Column(db.DateTime, onupdate=func.now())

	farmer_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)


class Order(db.Model):
	__tablename__ = "orders"
	id = db.Column(db.Integer, primary_key=True)
	status = db.Column(db.String(20), default="pending")  # pending|paid|cancelled|shipped|completed
	total_cents = db.Column(db.Integer, nullable=False, default=0)
	currency = db.Column(db.String(10), default="usd")
	created_at = db.Column(db.DateTime, server_default=func.now())
	updated_at = db.Column(db.DateTime, onupdate=func.now())

	buyer_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
	payment_intent_id = db.Column(db.String(120))

	items = db.relationship("OrderItem", backref="order", cascade="all, delete-orphan")


class OrderItem(db.Model):
	__tablename__ = "order_items"
	id = db.Column(db.Integer, primary_key=True)
	order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False)
	listing_id = db.Column(db.Integer, db.ForeignKey("listings.id"), nullable=False)
	quantity = db.Column(db.Integer, nullable=False)
	price_cents = db.Column(db.Integer, nullable=False)

	listing = db.relationship("Listing")