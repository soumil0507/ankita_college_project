"""reviews (self & HR)

Revision ID: 6e6de52f9f43
Revises: ebd5d3a042b6
Create Date: 2025-09-20 21:16:27.919399

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '6e6de52f9f43'
down_revision = 'ebd5d3a042b6'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    insp = sa.inspect(bind)

    if "reviews" not in insp.get_table_names():
        op.create_table(
            "reviews",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("employee_id", sa.Integer(), nullable=False),
            sa.Column("reviewer_user_id", sa.Integer(), nullable=True),
            sa.Column("review_type", sa.String(length=10), nullable=False),
            sa.Column("period_start", sa.Date(), nullable=False),
            sa.Column("period_end", sa.Date(), nullable=False),
            sa.Column("rating", sa.Integer(), nullable=True),
            sa.Column("strengths", sa.Text(), nullable=True),
            sa.Column("improvements", sa.Text(), nullable=True),
            sa.Column("goals", sa.Text(), nullable=True),
            sa.Column("status", sa.String(length=12), nullable=False, server_default="draft"),
            sa.Column("created_at", sa.DateTime(), nullable=True),
            sa.Column("updated_at", sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(["employee_id"], ["employees.id"], name="fk_reviews_employee_id_employees"),
            sa.ForeignKeyConstraint(["reviewer_user_id"], ["users.id"], name="fk_reviews_reviewer_user_id_users"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_reviews_employee_id", "reviews", ["employee_id"])
        op.create_index("ix_reviews_reviewer_user_id", "reviews", ["reviewer_user_id"])
        op.create_index("ix_reviews_review_type", "reviews", ["review_type"])
        op.create_index("ix_reviews_status", "reviews", ["status"])
        op.create_index("ix_reviews_emp_period", "reviews", ["employee_id", "period_start", "period_end"])
    else:
        # ensure indexes exist (idempotent)
        existing_indexes = {ix["name"] for ix in insp.get_indexes("reviews")}
        for name, cols in [
            ("ix_reviews_employee_id", ["employee_id"]),
            ("ix_reviews_reviewer_user_id", ["reviewer_user_id"]),
            ("ix_reviews_review_type", ["review_type"]),
            ("ix_reviews_status", ["status"]),
            ("ix_reviews_emp_period", ["employee_id", "period_start", "period_end"]),
        ]:
            if name not in existing_indexes:
                op.create_index(name, "reviews", cols)

def downgrade():
    bind = op.get_bind()
    insp = sa.inspect(bind)

    if "reviews" in insp.get_table_names():
        for name in ["ix_reviews_emp_period", "ix_reviews_status", "ix_reviews_review_type",
                     "ix_reviews_reviewer_user_id", "ix_reviews_employee_id"]:
            try:
                op.drop_index(name, table_name="reviews")
            except Exception:
                pass
        op.drop_table("reviews")