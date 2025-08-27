from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user
from wtforms import StringField, PasswordField, SelectField
from wtforms.validators import DataRequired, Email, Length
from flask_wtf import FlaskForm
from ..extensions import db
from ..models import User


auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


class RegisterForm(FlaskForm):
	email = StringField("Email", validators=[DataRequired(), Email()])
	name = StringField("Name", validators=[DataRequired(), Length(min=2, max=120)])
	location = StringField("Location")
	role = SelectField("Role", choices=[("farmer", "Farmer"), ("buyer", "Buyer")])
	password = PasswordField("Password", validators=[DataRequired(), Length(min=6)])


class LoginForm(FlaskForm):
	email = StringField("Email", validators=[DataRequired(), Email()])
	password = PasswordField("Password", validators=[DataRequired()])


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
	if current_user.is_authenticated:
		return redirect(url_for("index"))
	form = RegisterForm()
	if form.validate_on_submit():
		if User.query.filter_by(email=form.email.data.lower()).first():
			flash("Email already registered", "warning")
			return redirect(url_for("auth.register"))
		user = User(
			email=form.email.data.lower(),
			name=form.name.data.strip(),
			location=form.location.data.strip() if form.location.data else None,
			role=form.role.data,
		)
		user.set_password(form.password.data)
		db.session.add(user)
		db.session.commit()
		login_user(user)
		flash("Welcome! Account created.", "success")
		return redirect(url_for("index"))
	return render_template("auth/register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
	if current_user.is_authenticated:
		return redirect(url_for("index"))
	form = LoginForm()
	if form.validate_on_submit():
		user = User.query.filter_by(email=form.email.data.lower()).first()
		if user and user.check_password(form.password.data):
			login_user(user)
			flash("Logged in successfully.", "success")
			return redirect(url_for("index"))
		flash("Invalid credentials", "danger")
	return render_template("auth/login.html", form=form)


@auth_bp.route("/logout")
@login_required
def logout():
	logout_user()
	flash("Logged out.", "info")
	return redirect(url_for("index"))