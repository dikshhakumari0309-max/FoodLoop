from getpass import getpass
from werkzeug.security import generate_password_hash

from app import create_app
from app.extensions import db
from app.models import User


app = create_app()

with app.app_context():

    email = "dikshha.kumari@cmr.edu.in"

    existing_user = User.query.filter_by(email=email).first()

    if existing_user:
        print("This email already exists.")
        print("Existing role:", existing_user.role)

    else:
        password = input("Create your admin password: ")
        confirm_password = input ("Confirm your password: ")

        if len(password) < 8:
            print("Password must contain at least 8 characters.")

        elif password != confirm_password:
            print("Passwords do not match.")

        else:
            admin = User(
                name="Dikshha Kumari",
                email=email,
                password_hash=generate_password_hash(password),
                role="admin"
            )

            db.session.add(admin)
            db.session.commit()

            print("Admin account created successfully!")