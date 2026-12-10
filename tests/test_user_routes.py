import os
import unittest

from flask import Blueprint, Flask
from flask_login import LoginManager, current_user

from app.models.models import Users
from app.routes.user_routes import user_bp
from app.services.DatabaseConnection import db

APP_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app")

# The login route redirects to main.index; a stub keeps url_for working
# without pulling the whole main blueprint (and its SQL Server models) in.
stub_main_bp = Blueprint("main", __name__)


@stub_main_bp.route("/index")
def index():
    return "index"


class UserRoutesTestCase(unittest.TestCase):
    USERNAME = "testuser1"
    PASSWORD = "testpass"

    def setUp(self):
        self.app = Flask(
            __name__,
            template_folder=os.path.join(APP_DIR, "templates"),
            static_folder=os.path.join(APP_DIR, "static"),
        )
        self.app.config.update({
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "SECRET_KEY": "test-secret-key",
        })
        db.init_app(self.app)

        login_manager = LoginManager()
        login_manager.init_app(self.app)
        login_manager.login_view = "user.login"  # same as create_app()

        @login_manager.user_loader
        def load_user(user_id):
            return db.session.get(Users, int(user_id))

        self.app.register_blueprint(user_bp)
        self.app.register_blueprint(stub_main_bp)
        self.client = self.app.test_client()

        with self.app.app_context():
            db.create_all()
            user = Users(username=self.USERNAME, firstname="Test", lastname="User1")
            user.password = self.PASSWORD  # hashed with bcrypt, like real users
            db.session.add(user)
            db.session.commit()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def _login(self, username=USERNAME, password=PASSWORD):
        return self.client.post("/", data={"username": username, "password": password})

    def test_register_new_user(self):
        response = self.client.post("/register", data={
            "username": "newuser1",
            "password": "newpass123",
            "firstname": "New",
            "lastname": "User1",
        })

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.location.endswith("/"))  # redirected to login

        with self.app.app_context():
            user = Users.query.filter_by(username="newuser1").first()
            self.assertIsNotNone(user)
            self.assertEqual(user.firstname, "New")
            self.assertTrue(user.check_password("newpass123"))
            self.assertEqual(Users.query.filter_by(username="newuser1").count(), 1)

    def test_register_duplicate_username(self):
        response = self.client.post("/register", data={
            "username": self.USERNAME,
            "password": "otherpass",
            "firstname": "Test",
            "lastname": "User",
        })

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Username already exists", response.data)
        with self.app.app_context():
            self.assertEqual(Users.query.filter_by(username=self.USERNAME).count(), 1)

    def test_login_success(self):
        with self.client:
            response = self._login()

            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.get_json(), {"redirect": "/index"})
            self.assertTrue(current_user.is_authenticated)

    def test_login_invalid_password(self):
        with self.client:
            response = self._login(password="wrongpass")

            self.assertEqual(response.status_code, 401)
            self.assertEqual(response.get_json(), {"warning": "Invalid username or password"})
            self.assertFalse(current_user.is_authenticated)

    def test_login_unknown_user(self):
        response = self._login(username="nobody")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.get_json(), {"warning": "Invalid username or password"})

    def test_logout(self):
        with self.client:
            self._login()
            response = self.client.get("/logout", follow_redirects=True)

            self.assertEqual(response.status_code, 200)
            self.assertIn(b"<title>Login</title>", response.data)
            self.assertFalse(current_user.is_authenticated)

    def test_profile_authenticated(self):
        self._login()

        response = self.client.get("/profile")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"<title>User Profile</title>", response.data)

    def test_profile_unauthenticated(self):
        response = self.client.get("/profile", follow_redirects=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"<title>Login</title>", response.data)

    def test_settings_authenticated(self):
        self._login()

        response = self.client.get("/settings")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"<title>Settings</title>", response.data)

    def test_settings_unauthenticated(self):
        response = self.client.get("/settings", follow_redirects=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"<title>Login</title>", response.data)


if __name__ == "__main__":
    unittest.main(verbosity=2)
