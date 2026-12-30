
from flask import Flask, render_template
from config import Config
from app.extensions import db, login_manager
from app.models import User


def create_app():
    app = Flask(
        __name__,
        template_folder="../templates",
        static_folder="../static"
    )

    app.config.from_object(Config)

    # Initialize database
    db.init_app(app)

    # Initialize login manager
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    # Homepage
    @app.route("/")
    def home():
        return render_template("index.html")

    # Authentication blueprint
    from app.auth.routes import auth
    app.register_blueprint(auth, url_prefix="/auth")

    # Volunteer blueprint
    from app.volunteer.routes import volunteer
    app.register_blueprint(volunteer, url_prefix="/volunteer")

    # Donor blueprint
    from app.donor.routes import donor
    app.register_blueprint(donor, url_prefix="/donor")

    # NGO blueprint
    from app.ngo.routes import ngo
    app.register_blueprint(ngo, url_prefix="/ngo")

    # Create missing database tables
    with app.app_context():
        db.create_all()
        print("FoodLoop database tables checked successfully!")

    return app


