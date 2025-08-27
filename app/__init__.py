from flask import Flask, render_template
from .extensions import db, migrate, login_manager, bcrypt


def create_app(config_object: str = "config.Config") -> Flask:
	app = Flask(__name__, static_folder="static", template_folder="templates")
	app.config.from_object(config_object)

	# Extensions
	db.init_app(app)
	migrate.init_app(app, db)
	login_manager.init_app(app)
	bcrypt.init_app(app)
	login_manager.login_view = "auth.login"
	login_manager.login_message_category = "info"

	# Import models so Alembic can autogenerate migrations
	from . import models  # noqa: F401

	# Blueprints
	from .auth.routes import auth_bp
	from .listings.routes import listings_bp
	from .payments.routes import payments_bp
	from .dashboard.routes import dashboard_bp

	app.register_blueprint(auth_bp)
	app.register_blueprint(listings_bp)
	app.register_blueprint(payments_bp)
	app.register_blueprint(dashboard_bp)

	# Routes
	@app.route("/")
	def index():
		from .models import Listing
		listings = (
			Listing.query.filter_by(is_active=True)
			.order_by(Listing.created_at.desc())
			.limit(12)
			.all()
		)
		return render_template("index.html", listings=listings)

	return app