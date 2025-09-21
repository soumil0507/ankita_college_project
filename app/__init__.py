from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from flask_migrate import Migrate
import os

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()

def create_app():
    app = Flask(__name__)

    # --- Config ---
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev_secret")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL", "sqlite:///cems.db")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # --- Extensions ---
    db.init_app(app)
    Migrate(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)

    # --- Models & user loader ---
    from . import models  # noqa
    from .models import User

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    login_manager.login_view = "auth.login"

    # --- Blueprints ---
    from .routes import main
    from .auth import auth
    from .employees import employees
    from .attendance import attendance
    from .reviews import reviews

    app.register_blueprint(main)
    app.register_blueprint(auth, url_prefix="/auth")
    app.register_blueprint(employees)
    app.register_blueprint(attendance)
    app.register_blueprint(reviews)

    # --- Error handlers ---
    @app.errorhandler(403)
    def forbidden(_e):
        return (render_template("403.html", title="Forbidden"), 403)

    # --- CLI command: seed RBAC + demo users ---
    @app.cli.command("seed_rbac")
    def seed_rbac():
        """Seed default roles and demo users (HR + Admin)."""
        from .models import Role, User

        roles_needed = ["Admin", "HR", "Manager", "Employee"]
        for r in roles_needed:
            if not Role.query.filter_by(name=r).first():
                db.session.add(Role(name=r))
        db.session.commit()

        # HR demo
        if not User.query.filter_by(email="hr@example.com").first():
            hr_role = Role.query.filter_by(name="HR").first()
            u = User(email="hr@example.com", role=hr_role)
            u.set_password("HrDemo@123")
            db.session.add(u)

        # Admin demo
        if not User.query.filter_by(email="admin@example.com").first():
            admin_role = Role.query.filter_by(name="Admin").first()
            u = User(email="admin@example.com", role=admin_role)
            u.set_password("Admin@123")
            db.session.add(u)

        db.session.commit()
        print("RBAC seed complete. HR: hr@example.com/HrDemo@123  |  Admin: admin@example.com/Admin@123")

    # Optional: create_user CLI omitted here for brevity (you already added it earlier)

    return app
