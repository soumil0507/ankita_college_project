from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required
from .forms import RegisterForm, LoginForm
from .models import User, Role, Employee, db
from . import db as _db

auth = Blueprint("auth", __name__)

def _derive_names(email: str):
    local = email.split("@")[0]
    parts = [p for p in local.replace(".", " ").replace("_"," ").split() if p]
    if len(parts) == 0:
        return "User", "Account"
    if len(parts) == 1:
        return parts[0].capitalize(), ""
    return parts[0].capitalize(), " ".join(w.capitalize() for w in parts[1:])

def _next_emp_code():
    last = db.session.query(Employee).order_by(Employee.id.desc()).first()
    next_id = (last.id + 1) if last else 1
    return f"EMP{next_id:04d}"

@auth.route("/register", methods=["GET", "POST"])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        email = form.email.data.lower()
        if User.query.filter_by(email=email).first():
            flash("Email already registered.", "warning")
            return redirect(url_for("auth.register"))

        # default role Employee
        role = Role.query.filter_by(name="Employee").first()
        if not role:
            role = Role(name="Employee")
            db.session.add(role); db.session.flush()

        user = User(email=email, role=role)
        user.set_password(form.password.data)
        db.session.add(user); db.session.flush()

        # auto create employee profile if not exists
        existing_emp = Employee.query.filter_by(email=email).first()
        if not existing_emp:
            fn, ln = _derive_names(email)
            emp = Employee(
                first_name=fn, last_name=ln or " ",
                employee_code=_next_emp_code(),
                email=email, department="", designation=""
            )
            db.session.add(emp); db.session.flush()
        else:
            emp = existing_emp

        user.employee_id = emp.id
        db.session.commit()

        flash("Registration successful. Please log in.", "success")
        return redirect(url_for("auth.login"))
    return render_template("auth/register.html", form=form, title="Register")

@auth.route("/login", methods=["GET", "POST"])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower()).first()
        if not user or not user.check_password(form.password.data):
            flash("Invalid email or password.", "danger")
            return redirect(url_for("auth.login"))
        login_user(user, remember=form.remember.data)
        flash("Welcome back!", "success")
        next_url = request.args.get("next") or url_for("main.dashboard")
        return redirect(next_url)
    return render_template("auth/login.html", form=form, title="Login")

@auth.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Logged out.", "info")
    return redirect(url_for("main.home"))
