from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from datetime import date, datetime

from .models import db, Attendance, Employee, Punch
from .forms import AttendanceForm
from .security import require_permission

attendance = Blueprint("attendance", __name__, url_prefix="/attendance")

@attendance.route("/")
@login_required
@require_permission("attendance:read")
def index():
    emp_id = request.args.get("employee_id", type=int)
    query = Attendance.query.order_by(Attendance.work_date.desc())
    if emp_id:
        query = query.filter(Attendance.employee_id == emp_id)
    items = query.limit(200).all()
    employees = Employee.query.order_by(Employee.first_name.asc()).all()
    return render_template("attendance/index.html", items=items, employees=employees, current_emp_id=emp_id, title="Attendance")

@attendance.route("/new", methods=["GET","POST"])
@login_required
def create():
    form = AttendanceForm()
    if form.validate_on_submit():
        target_emp_id = form.employee_id.data
        # permission check (Admin/HR or Manager for team)
        if not (
            current_user.can("attendance:write", target_employee_id=target_emp_id)
            or current_user.can("attendance:write-team", target_employee_id=target_emp_id)
        ):
            abort(403)
        a = Attendance(
            employee_id=form.employee_id.data,
            work_date=form.work_date.data,
            check_in=form.check_in.data,
            check_out=form.check_out.data,
            status=form.status.data,
            notes=form.notes.data
        )
        db.session.add(a)
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            flash("Could not save attendance (possibly duplicate date).", "danger")
            return render_template("attendance/form.html", form=form, title="New Attendance")
        flash("Attendance saved.", "success")
        return redirect(url_for("attendance.index", employee_id=a.employee_id))
    return render_template("attendance/form.html", form=form, title="New Attendance")

@attendance.route("/<int:id>/edit", methods=["GET","POST"])
@login_required
@require_permission("attendance:write", employee_id_getter=lambda kw: Attendance.query.get(kw.get("id")).employee_id if kw.get("id") else None)
def edit(id):
    a = Attendance.query.get_or_404(id)
    form = AttendanceForm(obj=a)
    if form.validate_on_submit():
        form.populate_obj(a)
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            flash("Could not update attendance.", "danger")
            return render_template("attendance/form.html", form=form, title="Edit Attendance")
        flash("Attendance updated.", "success")
        return redirect(url_for("attendance.index", employee_id=a.employee_id))
    return render_template("attendance/form.html", form=form, title="Edit Attendance")

@attendance.route("/<int:id>/delete", methods=["POST"])
@login_required
@require_permission("attendance:write", employee_id_getter=lambda kw: Attendance.query.get(kw.get("id")).employee_id if kw.get("id") else None)
def delete(id):
    a = Attendance.query.get_or_404(id)
    emp_id = a.employee_id
    db.session.delete(a)
    db.session.commit()
    flash("Attendance deleted.", "info")
    return redirect(url_for("attendance.index", employee_id=emp_id))

@attendance.route("/me")
@login_required
def my_attendance():
    if not current_user.employee_id:
        flash("No employee profile linked to your account.", "warning")
        return redirect(url_for("attendance.index"))
    items = Attendance.query.filter_by(employee_id=current_user.employee_id)\
        .order_by(Attendance.work_date.desc()).limit(200).all()
    return render_template("attendance/me.html", items=items, title="My Attendance")

# --- Multi-session self clock in/out using Punches ---

@attendance.route("/clock-in", methods=["POST"])
@login_required
def clock_in():
    if not current_user.employee_id:
        flash("No employee profile linked.", "warning")
        return redirect(url_for("attendance.index"))

    today = date.today()
    a = Attendance.query.filter_by(employee_id=current_user.employee_id, work_date=today).first()
    if not a:
        a = Attendance(employee_id=current_user.employee_id, work_date=today, status="Present")
        db.session.add(a)
        db.session.flush()

    open_punch = Punch.query.filter_by(attendance_id=a.id, end_time=None).order_by(Punch.id.desc()).first()
    if open_punch:
        flash("You already have an active session (clocked in).", "info")
        return redirect(url_for("attendance.my_attendance"))

    p = Punch(attendance_id=a.id, start_time=datetime.now().time().replace(second=0, microsecond=0))
    db.session.add(p)
    db.session.commit()
    flash("Clocked in (new session).", "success")
    return redirect(url_for("attendance.my_attendance"))

@attendance.route("/clock-out", methods=["POST"])
@login_required
def clock_out():
    if not current_user.employee_id:
        flash("No employee profile linked.", "warning")
        return redirect(url_for("attendance.index"))

    today = date.today()
    a = Attendance.query.filter_by(employee_id=current_user.employee_id, work_date=today).first()
    if not a:
        flash("You haven't clocked in today.", "warning")
        return redirect(url_for("attendance.my_attendance"))

    open_punch = Punch.query.filter_by(attendance_id=a.id, end_time=None).order_by(Punch.id.desc()).first()
    if not open_punch:
        flash("No active session to clock out.", "warning")
        return redirect(url_for("attendance.my_attendance"))

    open_punch.end_time = datetime.now().time().replace(second=0, microsecond=0)
    db.session.commit()
    flash("Clocked out.", "success")
    return redirect(url_for("attendance.my_attendance"))
