from datetime import datetime, timezone
from urllib.parse import urlsplit
from flask import Blueprint, flash, redirect, render_template, request, url_for, session
from flask_login import current_user, login_user, logout_user
from flask_wtf import FlaskForm
from wtforms import PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired
from werkzeug.security import check_password_hash
from app import db
from app.models import User

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


class LoginForm(FlaskForm):
    username = StringField("Usuario", validators=[DataRequired()])
    password = PasswordField("Contraseña", validators=[DataRequired()])
    submit = SubmitField("Iniciar sesión")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    form = LoginForm()
    if form.validate_on_submit():
        username = form.username.data.strip()
        user = db.session.query(User).filter_by(username=username).first()
        # Mensaje genérico: no revelar si la cuenta existe.
        if user and user.enabled and check_password_hash(user.password_hash, form.password.data):
            session.clear()
            login_user(user)
            session.permanent = True
            user.last_login_at = datetime.now(timezone.utc)
            db.session.commit()
            next_url = request.args.get("next", "")
            # Evitar redirecciones externas.
            parsed = urlsplit(next_url)
            if next_url.startswith("/") and not next_url.startswith("//") and not parsed.netloc:
                return redirect(next_url)
            return redirect(url_for("main.dashboard"))
        flash("Credenciales inválidas o cuenta deshabilitada.", "danger")
    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout", methods=["POST"])
def logout():
    logout_user()
    session.clear()
    flash("Sesión cerrada.", "success")
    return redirect(url_for("auth.login"))
