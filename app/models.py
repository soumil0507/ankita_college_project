from . import db
from flask_login import UserMixin
from datetime import date, datetime
from passlib.hash import bcrypt

# ---- RBAC: explicit permission map per role ----
ROLE_PERMISSIONS = {
    "Admin":   {"employees:read", "employees:write", "attendance:read", "attendance:write",
                "reviews:read", "reviews:write"},
    "HR":      {"employees:read", "employees:write", "attendance:read", "attendance:write",
                "reviews:read", "reviews:write"},
    "Manager": {"employees:read", "attendance:read", "attendance:write-team",
                # reviews: read-only for team (list pages not wired yet, but kept for future)
                "reviews:read-team"},
    # Employee can read & write ONLY their own employee record; attendance read only self; reviews self
    "Employee":{"employees:read-self", "employees:write-self", "attendance:read-self",
                "reviews:read-self", "reviews:write-self"},
}

class Role(db.Model):
    __tablename__ = "roles"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)

class Employee(db.Model):
    __tablename__ = "employees"
    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(120), nullable=False)
    last_name = db.Column(db.String(120), nullable=False)
    employee_code = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False)
    department = db.Column(db.String(120))
    designation = db.Column(db.String(120))
    date_joined = db.Column(db.Date, default=date.today)
    is_active = db.Column(db.Boolean, default=True)

    # direct manager (self-referential)
    manager_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=True, index=True)
    manager = db.relationship("Employee", remote_side=[id], backref=db.backref("subordinates", lazy="dynamic"))

    # attendance & reviews
    attendance_records = db.relationship("Attendance", back_populates="employee", cascade="all, delete-orphan")
    reviews = db.relationship("Review", back_populates="employee", cascade="all, delete-orphan")

class User(db.Model, UserMixin):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    role_id = db.Column(db.Integer, db.ForeignKey("roles.id"))
    role = db.relationship("Role")

    # link to employee profile (optional for Admin/HR; required for Employee/Manager)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"))
    employee = db.relationship("Employee", foreign_keys=[employee_id], uselist=False)

    def set_password(self, password: str):
        self.password_hash = bcrypt.using(rounds=12).hash(password)

    def check_password(self, password: str) -> bool:
        return bcrypt.verify(password, self.password_hash)

    def can(self, permission: str, target_employee_id: int | None = None) -> bool:
        role_name = self.role.name if self.role else "Employee"
        perms = ROLE_PERMISSIONS.get(role_name, set())
        if permission in perms:
            return True
        # self scope
        if permission.endswith("-self") and self.employee_id and target_employee_id:
            return self.employee_id == target_employee_id
        # team scope
        if permission.endswith("-team") and self.employee_id and target_employee_id:
            return self.is_manager_of(target_employee_id)
        return False

    def is_manager_of(self, employee_id: int) -> bool:
        if not self.employee_id:
            return False
        return db.session.query(Employee.id).filter(
            Employee.id == employee_id,
            Employee.manager_id == self.employee_id
        ).first() is not None

class Attendance(db.Model):
    __tablename__ = "attendance"
    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=False, index=True)
    work_date = db.Column(db.Date, nullable=False, index=True, default=date.today)

    # legacy single-pair fields (still usable for manual entries)
    check_in = db.Column(db.Time, nullable=True)
    check_out = db.Column(db.Time, nullable=True)

    status = db.Column(db.String(20), default="Present")
    notes = db.Column(db.String(255))

    employee = db.relationship("Employee", back_populates="attendance_records")

    # multi-session punches
    punches = db.relationship(
        "Punch",
        back_populates="attendance",
        cascade="all, delete-orphan",
        order_by="Punch.id.asc()",
        lazy="selectin",
    )

    __table_args__ = (
        db.UniqueConstraint("employee_id", "work_date", name="uq_attendance_emp_date"),
    )

    # ---- Helpers: computed effort for the day ----
    def total_seconds(self) -> int:
        total = 0
        for p in self.punches:
            if p.start_time:
                start_dt = datetime.combine(self.work_date, p.start_time)
                end_dt = datetime.combine(self.work_date, p.end_time) if p.end_time else datetime.now()
                if end_dt > start_dt:
                    total += int((end_dt - start_dt).total_seconds())
        if total == 0 and self.check_in and self.check_out:
            si = datetime.combine(self.work_date, self.check_in)
            so = datetime.combine(self.work_date, self.check_out)
            if so > si:
                total = int((so - si).total_seconds())
        return total

    def total_hhmm(self) -> str:
        secs = self.total_seconds()
        h = secs // 3600
        m = (secs % 3600) // 60
        return f"{h:02d}:{m:02d}"

class Punch(db.Model):
    __tablename__ = "punches"
    id = db.Column(db.Integer, primary_key=True)
    attendance_id = db.Column(db.Integer, db.ForeignKey("attendance.id"), nullable=False, index=True)
    start_time = db.Column(db.Time, nullable=True)
    end_time = db.Column(db.Time, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    attendance = db.relationship("Attendance", back_populates="punches")

class Review(db.Model):
    __tablename__ = "reviews"
    id = db.Column(db.Integer, primary_key=True)

    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=False, index=True)
    employee = db.relationship("Employee", back_populates="reviews")

    reviewer_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, index=True)  # who wrote it
    reviewer = db.relationship("User")

    # 'self' or 'hr'
    review_type = db.Column(db.String(10), nullable=False, index=True)  # choices: self, hr

    # period
    period_start = db.Column(db.Date, nullable=False)
    period_end   = db.Column(db.Date, nullable=False)

    # content
    rating = db.Column(db.Integer, nullable=True)  # 1..5
    strengths = db.Column(db.Text, nullable=True)
    improvements = db.Column(db.Text, nullable=True)
    goals = db.Column(db.Text, nullable=True)

    # workflow: draft/submitted/finalized
    status = db.Column(db.String(12), nullable=False, default="draft", index=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    __table_args__ = (
        db.Index("ix_reviews_emp_period", "employee_id", "period_start", "period_end"),
    )
