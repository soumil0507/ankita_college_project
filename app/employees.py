from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from .models import db, Employee
from .forms import EmployeeForm
from .security import require_permission

employees = Blueprint("employees", __name__, url_prefix="/employees")

@employees.route("/")
@login_required
@require_permission("employees:read")
def index():
    q = request.args.get("q", "").strip()
    query = Employee.query
    if q:
        like = f"%{q}%"
        query = query.filter(
            (Employee.first_name.ilike(like)) |
            (Employee.last_name.ilike(like)) |
            (Employee.employee_code.ilike(like)) |
            (Employee.email.ilike(like))
        )
    items = query.order_by(Employee.first_name.asc()).all()
    return render_template("employees/index.html", items=items, q=q, title="Employees")

@employees.route("/new", methods=["GET","POST"])
@login_required
@require_permission("employees:write")
def create():
    form = EmployeeForm()
    if form.validate_on_submit():
        e = Employee(
            first_name=form.first_name.data,
            last_name=form.last_name.data,
            employee_code=form.employee_code.data,
            email=form.email.data.lower(),
            department=form.department.data,
            designation=form.designation.data,
            date_joined=form.date_joined.data,
            is_active=form.is_active.data or False
        )
        db.session.add(e); db.session.commit()
        flash("Employee created.", "success")
        return redirect(url_for("employees.index"))
    return render_template("employees/form.html", form=form, title="New Employee")

@employees.route("/<int:id>/edit", methods=["GET","POST"])
@login_required
@require_permission("employees:write", employee_id_getter=lambda kw: kw.get("id"))
def edit(id):
    e = Employee.query.get_or_404(id)
    form = EmployeeForm(obj=e)
    if form.validate_on_submit():
        form.populate_obj(e)
        e.email = e.email.lower()
        db.session.commit()
        flash("Employee updated.", "success")
        return redirect(url_for("employees.index"))
    return render_template("employees/form.html", form=form, title=f"Edit {e.first_name}")

@employees.route("/<int:id>/delete", methods=["POST"])
@login_required
@require_permission("employees:write", employee_id_getter=lambda kw: kw.get("id"))
def delete(id):
    e = Employee.query.get_or_404(id)
    db.session.delete(e)
    db.session.commit()
    flash("Employee deleted.", "info")
    return redirect(url_for("employees.index"))

@employees.route("/me")
@login_required
def me():
    # self view: employees:read-self handled in template or by link
    if not current_user.employee_id:
        flash("No employee profile linked to your account.", "warning")
        return redirect(url_for("employees.index"))
    e = Employee.query.get_or_404(current_user.employee_id)
    return render_template("employees/detail.html", item=e, title="My Profile")
