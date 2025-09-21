"""employee manager_id + manager team scope

Revision ID: ddd8ba592e8d
Revises: bc71173e4ea9
Create Date: 2025-09-20 18:03:38.330996

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'ddd8ba592e8d'
down_revision = 'bc71173e4ea9'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    insp = sa.inspect(bind)

    # Ensure column exists; add with a NAMED FK in batch mode
    emp_cols = {c["name"] for c in insp.get_columns("employees")}
    existing_fks = {fk["name"] for fk in insp.get_foreign_keys("employees")}
    existing_indexes = {ix["name"] for ix in insp.get_indexes("employees")}

    if "manager_id" not in emp_cols:
        with op.batch_alter_table("employees", schema=None) as batch_op:
            batch_op.add_column(sa.Column("manager_id", sa.Integer(), nullable=True))
            # self-referential FK must be NAMED in batch mode
            batch_op.create_foreign_key(
                "fk_employees_manager_id_employees",  # <-- name it!
                "employees",
                ["manager_id"],
                ["id"],
            )
        # Create index if missing (Alembic autogen wanted it)
        if "ix_employees_manager_id" not in existing_indexes:
            op.create_index("ix_employees_manager_id", "employees", ["manager_id"])
    else:
        # Column already exists (partial previous run). Make sure FK and index exist.
        if "fk_employees_manager_id_employees" not in existing_fks:
            with op.batch_alter_table("employees", schema=None) as batch_op:
                batch_op.create_foreign_key(
                    "fk_employees_manager_id_employees",
                    "employees",
                    ["manager_id"],
                    ["id"],
                )
        if "ix_employees_manager_id" not in existing_indexes:
            op.create_index("ix_employees_manager_id", "employees", ["manager_id"])


def downgrade():
    bind = op.get_bind()
    insp = sa.inspect(bind)

    emp_cols = {c["name"] for c in insp.get_columns("employees")}
    existing_fks = {fk["name"] for fk in insp.get_foreign_keys("employees")}
    existing_indexes = {ix["name"] for ix in insp.get_indexes("employees")}

    # Drop index (if any)
    if "ix_employees_manager_id" in existing_indexes:
        op.drop_index("ix_employees_manager_id", table_name="employees")

    # Drop FK then column (if present)
    if "manager_id" in emp_cols:
        with op.batch_alter_table("employees", schema=None) as batch_op:
            if "fk_employees_manager_id_employees" in existing_fks:
                batch_op.drop_constraint("fk_employees_manager_id_employees", type_="foreignkey")
            batch_op.drop_column("manager_id")