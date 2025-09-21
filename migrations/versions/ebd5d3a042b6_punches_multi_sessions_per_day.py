"""punches (multi sessions per day)

Revision ID: ebd5d3a042b6
Revises: ddd8ba592e8d
Create Date: 2025-09-20 19:10:09.633262

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'ebd5d3a042b6'
down_revision = 'ddd8ba592e8d'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    insp = sa.inspect(bind)

    if "punches" not in insp.get_table_names():
        op.create_table(
            "punches",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("attendance_id", sa.Integer(), nullable=False),
            sa.Column("start_time", sa.Time(), nullable=True),
            sa.Column("end_time", sa.Time(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(
                ["attendance_id"], ["attendance.id"],
                name="fk_punches_attendance_id_attendance"
            ),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_punches_attendance_id", "punches", ["attendance_id"])
    else:
        existing_indexes = {ix["name"] for ix in insp.get_indexes("punches")}
        if "ix_punches_attendance_id" not in existing_indexes:
            op.create_index("ix_punches_attendance_id", "punches", ["attendance_id"])

def downgrade():
    bind = op.get_bind()
    insp = sa.inspect(bind)

    if "punches" in insp.get_table_names():
        try:
            op.drop_index("ix_punches_attendance_id", table_name="punches")
        except Exception:
            pass
        op.drop_table("punches")