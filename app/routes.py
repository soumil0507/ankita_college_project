from flask import Blueprint, render_template
from flask_login import login_required, current_user
from datetime import date

from .models import db, Employee, Attendance

main = Blueprint("main", __name__)

@main.route("/")
def home():
    return render_template("home.html", title="Welcome")

@main.route("/dashboard")
@login_required
def dashboard():
    role = (current_user.role.name if current_user.role else "Employee")
    today = date.today()

    ctx = {"role": role, "today": today}

    if role in ("Admin", "HR"):
        ctx["total_employees"] = Employee.query.count()
        ctx["today_attendance_count"] = Attendance.query.filter_by(work_date=today).count()
        ctx["latest"] = Attendance.query.order_by(Attendance.work_date.desc()).limit(10).all()

    elif role == "Manager" and current_user.employee_id:
        team = Employee.query.filter_by(manager_id=current_user.employee_id).all()
        team_ids = [e.id for e in team]
        ctx["team_count"] = len(team_ids)
        ctx["today_attendance_count"] = (
            Attendance.query.filter(Attendance.work_date == today, Attendance.employee_id.in_(team_ids)).count()
            if team_ids else 0
        )
        ctx["latest"] = (
            Attendance.query.filter(Attendance.employee_id.in_(team_ids)).order_by(Attendance.work_date.desc()).limit(10).all()
            if team_ids else []
        )

    else:  # Employee
        if current_user.employee_id:
            ctx["my_latest"] = Attendance.query.filter_by(employee_id=current_user.employee_id)\
                                .order_by(Attendance.work_date.desc()).limit(10).all()
            ctx["today_record"] = Attendance.query.filter_by(
                employee_id=current_user.employee_id, work_date=today
            ).first()
        else:
            ctx["my_latest"] = []
            ctx["today_record"] = None

    return render_template("dashboard.html", **ctx, title="Dashboard")
