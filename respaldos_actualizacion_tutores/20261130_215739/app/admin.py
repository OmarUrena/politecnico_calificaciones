from functools import wraps
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SelectField, BooleanField, SubmitField
from wtforms.validators import DataRequired, Email, Length, Optional
from sqlalchemy import func, or_
from werkzeug.security import generate_password_hash
from app import db
from app.models import User

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")
ROLES = [("admin","Administrador"), ("staff","Personal autorizado"), ("teacher","Docente"), ("student","Estudiante"), ("psychologist", "Psicólogo/a (solo consulta)"), ("coordinator", "Coordinador/a (solo consulta)"), ("liaison", "Vinculadora (solo consulta)"), ("director", "Director"), ("academic_secretary", "Secretaría Docente")]

def admin_required(view):
    @wraps(view)
    @login_required
    def wrapper(*args, **kwargs):
        if current_user.role != "admin":
            abort(403)
        return view(*args, **kwargs)
    return wrapper

class UserForm(FlaskForm):
    username = StringField("Usuario", validators=[DataRequired(), Length(min=3, max=80)])
    full_name = StringField("Nombre completo", validators=[DataRequired(), Length(max=160)])
    email = StringField("Correo", validators=[DataRequired(), Email(), Length(max=254)])
    role = SelectField("Rol", choices=ROLES, validators=[DataRequired()])
    enabled = BooleanField("Cuenta activa", default=True)
    password = PasswordField("Contraseña inicial (solo al crear)", validators=[Optional(), Length(min=8)])
    submit = SubmitField("Guardar")

class ResetForm(FlaskForm):
    password = PasswordField("Nueva contraseña", validators=[DataRequired(), Length(min=8)])
    submit = SubmitField("Restablecer contraseña")

class ConfirmForm(FlaskForm):
    submit = SubmitField("Confirmar")

def other_admin_count(exclude_id):
    return db.session.query(User).filter(User.id != exclude_id, User.role == "admin", User.enabled.is_(True)).count()

def conflict(username, email, exclude_id=None):
    query = db.session.query(User).filter(
        or_(func.lower(User.username) == username.lower(), func.lower(User.email) == email.lower()))
    if exclude_id is not None:
        query = query.filter(User.id != exclude_id)
    return query.first() is not None

@admin_bp.route("/users")
@admin_required
def users():
    q = request.args.get("q", "").strip()[:100]
    role = request.args.get("role", "")
    query = db.session.query(User)
    if q:
        term = f"%{q}%"
        query = query.filter(or_(User.username.ilike(term), User.full_name.ilike(term), User.email.ilike(term)))
    if role in dict(ROLES):
        query = query.filter(User.role == role)
    results = query.order_by(User.id.desc()).limit(500).all()
    return render_template("admin/users.html", users=results, q=q, role=role, roles=ROLES)

@admin_bp.route("/users/new", methods=["GET", "POST"])
@admin_required
def create_user():
    form = UserForm()
    if form.validate_on_submit():
        username = form.username.data.strip()
        email = form.email.data.strip().lower()
        name = form.full_name.data.strip()
        if not username or not email or not name or not form.password.data or len(form.password.data) < 8:
            form.password.errors.append("Se requiere una contraseña inicial de 8 caracteres como mínimo.")
        elif conflict(username, email):
            form.username.errors.append("El usuario o correo ya existe.")
        else:
            user = User(username=username, email=email, full_name=name,
                        role=form.role.data, enabled=form.enabled.data,
                        password_hash=generate_password_hash(form.password.data, method="scrypt"))
            db.session.add(user)
            db.session.commit()
            flash("Usuario creado correctamente.", "success")
            return redirect(url_for("admin.users"))
    return render_template("admin/user_form.html", form=form, heading="Nuevo usuario", creating=True)

@admin_bp.route("/users/<int:user_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_user(user_id):
    user = db.get_or_404(User, user_id)
    form = UserForm(obj=user)
    if form.validate_on_submit():
        username = form.username.data.strip()
        email = form.email.data.strip().lower()
        name = form.full_name.data.strip()
        if not username or not email or not name:
            form.full_name.errors.append("Completa todos los datos.")
        elif form.password.data:
            form.password.errors.append("Usa la opción Restablecer contraseña.")
        elif conflict(username, email, user.id):
            form.username.errors.append("El usuario o correo ya existe.")
        elif user.id == current_user.id and (form.role.data != "admin" or not form.enabled.data):
            form.role.errors.append("No puedes quitarte el acceso administrativo.")
        elif user.role == "admin" and user.enabled and (form.role.data != "admin" or not form.enabled.data) and other_admin_count(user.id) == 0:
            form.role.errors.append("Debe permanecer al menos un administrador activo.")
        else:
            user.username = username
            user.email = email
            user.full_name = name
            user.role = form.role.data
            user.enabled = form.enabled.data
            db.session.commit()
            flash("Usuario actualizado.", "success")
            return redirect(url_for("admin.users"))
    elif request.method == "GET":
        form.password.data = ""
    return render_template("admin/user_form.html", form=form, heading="Editar usuario", creating=False)

@admin_bp.route("/users/<int:user_id>/reset", methods=["GET", "POST"])
@admin_required
def reset_password(user_id):
    user = db.get_or_404(User, user_id)
    form = ResetForm()
    if form.validate_on_submit():
        user.password_hash = generate_password_hash(form.password.data, method="scrypt")
        db.session.commit()
        flash("Contraseña restablecida. Comunícala por un canal seguro.", "success")
        return redirect(url_for("admin.users"))
    return render_template("admin/reset.html", form=form, user=user)

@admin_bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@admin_required
def toggle_user(user_id):
    form = ConfirmForm()
    if not form.validate_on_submit():
        abort(400)
    user = db.get_or_404(User, user_id)
    if user.id == current_user.id or (user.role == "admin" and user.enabled and other_admin_count(user.id) == 0):
        flash("No puedes desactivar esta cuenta administrativa.", "danger")
    else:
        user.enabled = not user.enabled
        db.session.commit()
        flash("Estado de la cuenta actualizado.", "success")
    return redirect(url_for("admin.users"))
