from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from datetime import date

from .models import db, Review, Employee
from .review_forms import ReviewSelfForm, ReviewHRForm
from .security import require_permission

reviews = Blueprint("reviews", __name__, url_prefix="/reviews")

# -------- Employee: My reviews (with status filter) --------
@reviews.route("/my")
@login_required
def my_reviews():
    if not current_user.employee_id:
        flash("No employee profile linked.", "warning")
        return redirect(url_for("main.dashboard"))

    status = request.args.get("status", type=str)
    q = Review.query.filter_by(employee_id=current_user.employee_id)
    if status:
        q = q.filter(Review.status == status)

    items = q.order_by(Review.period_end.desc(), Review.created_at.desc()).all()
    return render_template("reviews/my.html", items=items, current_status=status, title="My Reviews")

@reviews.route("/self/new", methods=["GET","POST"])
@login_required
def self_new():
    if not current_user.employee_id:
        abort(403)
    form = ReviewSelfForm()
    if form.validate_on_submit():
        if not current_user.can("reviews:write-self", target_employee_id=current_user.employee_id):
            abort(403)
        r = Review(
            employee_id=current_user.employee_id,
            reviewer_user_id=current_user.id,
            review_type="self",
            period_start=form.period_start.data,
            period_end=form.period_end.data,
            rating=int(form.rating.data) if form.rating.data else None,
            strengths=form.strengths.data,
            improvements=form.improvements.data,
            goals=form.goals.data,
            status=form.status.data,
        )
        db.session.add(r)
        db.session.commit()
        flash("Self review saved.", "success")
        return redirect(url_for("reviews.my_reviews"))
    return render_template("reviews/form_self.html", form=form, title="New Self Review")

@reviews.route("/self/<int:id>/edit", methods=["GET","POST"])
@login_required
def self_edit(id):
    r = Review.query.get_or_404(id)
    if r.review_type != "self" or r.employee_id != current_user.employee_id:
        abort(403)
    if r.status == "finalized":
        flash("Finalized reviews cannot be edited.", "warning")
        return redirect(url_for("reviews.detail", id=r.id))

    form = ReviewSelfForm(obj=r)
    if r.rating:
        form.rating.data = str(r.rating)
    if form.validate_on_submit():
        r.period_start = form.period_start.data
        r.period_end = form.period_end.data
        r.rating = int(form.rating.data) if form.rating.data else None
        r.strengths = form.strengths.data
        r.improvements = form.improvements.data
        r.goals = form.goals.data
        r.status = form.status.data
        db.session.commit()
        flash("Self review updated.", "success")
        return redirect(url_for("reviews.detail", id=r.id))
    return render_template("reviews/form_self.html", form=form, title="Edit Self Review")

# -------- HR/Admin: All reviews (with status filter) --------
@reviews.route("/")
@login_required
@require_permission("reviews:read")
def index():
    emp_id = request.args.get("employee_id", type=int)
    status = request.args.get("status", type=str)

    q = Review.query
    if emp_id:
        q = q.filter(Review.employee_id == emp_id)
    if status:
        q = q.filter(Review.status == status)

    items = q.order_by(Review.period_end.desc(), Review.created_at.desc()).limit(300).all()
    employees = Employee.query.order_by(Employee.first_name.asc()).all()
    return render_template("reviews/index.html",
                           items=items, employees=employees,
                           current_emp_id=emp_id, current_status=status,
                           title="Reviews")

@reviews.route("/hr/new", methods=["GET","POST"])
@login_required
def hr_new():
    form = ReviewHRForm()
    if form.validate_on_submit():
        target_emp_id = form.employee_id.data
        if not current_user.can("reviews:write", target_employee_id=target_emp_id):
            abort(403)
        r = Review(
            employee_id=target_emp_id,
            reviewer_user_id=current_user.id,
            review_type="hr",
            period_start=form.period_start.data,
            period_end=form.period_end.data,
            rating=int(form.rating.data) if form.rating.data else None,
            strengths=form.strengths.data,
            improvements=form.improvements.data,
            goals=form.goals.data,
            status=form.status.data,
        )
        db.session.add(r)
        db.session.commit()
        flash("HR review saved.", "success")
        return redirect(url_for("reviews.detail", id=r.id))
    return render_template("reviews/form_hr.html", form=form, title="New HR Review")

@reviews.route("/hr/<int:id>/edit", methods=["GET","POST"])
@login_required
def hr_edit(id):
    r = Review.query.get_or_404(id)
    if r.review_type != "hr":
        abort(403)
    if not current_user.can("reviews:write", target_employee_id=r.employee_id):
        abort(403)

    form = ReviewHRForm(obj=r)
    form.employee_id.data = r.employee_id
    if r.rating:
        form.rating.data = str(r.rating)
    if form.validate_on_submit():
        r.employee_id = form.employee_id.data
        r.period_start = form.period_start.data
        r.period_end = form.period_end.data
        r.rating = int(form.rating.data) if form.rating.data else None
        r.strengths = form.strengths.data
        r.improvements = form.improvements.data
        r.goals = form.goals.data
        r.status = form.status.data
        db.session.commit()
        flash("HR review updated.", "success")
        return redirect(url_for("reviews.detail", id=r.id))
    return render_template("reviews/form_hr.html", form=form, title="Edit HR Review")

# -------- Shared: Review detail (everyone with read perms) --------
@reviews.route("/<int:id>")
@login_required
@require_permission("reviews:read", employee_id_getter=lambda kw: Review.query.get(kw.get("id")).employee_id if kw.get("id") else None)
def detail(id):
    r = Review.query.get_or_404(id)
    # Employees can view their own (self + HR); HR/Admin can view all.
    # Managers could view team in the future using reviews:read-team.
    return render_template("reviews/detail.html", r=r, title=f"Review #{r.id}")
