"""employee & attendance

Revision ID: bc71173e4ea9
Revises: c50375cdc5ea
Create Date: 2025-09-20 17:52:17.265698

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'bc71173e4ea9'
down_revision = 'c50375cdc5ea'
branch_labels = None
depends_on = None

def upgrade():
    bind = op.get_bind()
    insp = sa.inspect(bind)

    # --- Create attendance table (only if missing) ---
    if "attendance" not in insp.get_table_names():
        op.create_table(
            "attendance",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("employee_id", sa.Integer(), nullable=False),
            sa.Column("work_date", sa.Date(), nullable=False),
            sa.Column("check_in", sa.Time(), nullable=True),
            sa.Column("check_out", sa.Time(), nullable=True),
            sa.Column("status", sa.String(length=20), nullable=True),
            sa.Column("notes", sa.String(length=255), nullable=True),
            sa.ForeignKeyConstraint(
                ["employee_id"], ["employees.id"], name="fk_attendance_employee_id_employees"
            ),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("employee_id", "work_date", name="uq_attendance_emp_date"),
        )
        # create indexes
        op.create_index("ix_attendance_employee_id", "attendance", ["employee_id"])
        op.create_index("ix_attendance_work_date", "attendance", ["work_date"])
    else:
        # indexes may still be missing—ensure they exist
        existing_indexes = {ix["name"] for ix in insp.get_indexes("attendance")}
        if "ix_attendance_employee_id" not in existing_indexes:
            op.create_index("ix_attendance_employee_id", "attendance", ["employee_id"])
        if "ix_attendance_work_date" not in existing_indexes:
            op.create_index("ix_attendance_work_date", "attendance", ["work_date"])

    # --- Alter users: add employee_id + named FK (only if column missing) ---
    user_cols = {c["name"] for c in insp.get_columns("users")}
    if "employee_id" not in user_cols:
        with op.batch_alter_table("users", schema=None) as batch_op:
            batch_op.add_column(sa.Column("employee_id", sa.Integer(), nullable=True))
            batch_op.create_foreign_key(
                "fk_users_employee_id_employees", "employees", ["employee_id"], ["id"]
            )

def downgrade():
    bind = op.get_bind()
    insp = sa.inspect(bind)

    # --- Revert users change (only if present) ---
    user_cols = {c["name"] for c in insp.get_columns("users")}
    if "employee_id" in user_cols:
        with op.batch_alter_table("users", schema=None) as batch_op:
            # FK might not exist if it wasn't created
            try:
                batch_op.drop_constraint("fk_users_employee_id_employees", type_="foreignkey")
            except Exception:
                pass
            batch_op.drop_column("employee_id")

    # --- Drop attendance table and its indexes (only if present) ---
    if "attendance" in insp.get_table_names():
        # indexes may or may not exist—drop safely
        try:
            op.drop_index("ix_attendance_work_date", table_name="attendance")
        except Exception:
            pass
        try:
            op.drop_index("ix_attendance_employee_id", table_name="attendance")
        except Exception:
            pass
        op.drop_table("attendance")
