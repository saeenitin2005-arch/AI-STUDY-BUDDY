"""
app.py
------
Main entry point for the AI Study Buddy Flask application.
Creates the Flask app, loads configuration, and defines routes.
"""
from dotenv import load_dotenv

load_dotenv()
import os

print("Gemini Key:", os.getenv("GEMINI_API_KEY"))

from flask import Flask, jsonify, render_template, request, redirect, url_for, session

from config import Config
from database.database import init_db
from modules.user import create_user, authenticate_user, get_user_stats
from modules.gemini import get_chat_response, GeminiError
from routes.chat import chat_bp


def create_app():
    """
    Application factory — creates and configures the Flask app.

    Why use a factory?
    ------------------
    Separating app creation into a function makes testing easier
    and is the standard pattern in professional Flask projects.
    """
    # __name__ tells Flask where to find templates and static files
    app = Flask(__name__)

    # Load all settings from config.py (SECRET_KEY, DATABASE_PATH, etc.)
    app.config.from_object(Config)

    # Create the database file and tables when the app starts
    init_db()

    # Register feature blueprints for modular route organization
    app.register_blueprint(chat_bp)

    # ----- Helper Functions -----

    def is_logged_in():
        """
        Check if the current user is logged in.

        Returns:
            bool: True if 'user_id' is in the session, False otherwise.
        """
        return "user_id" in session

    def get_logged_in_user():
        """
        Get the username of the currently logged-in user.

        Returns:
            str or None: The username if logged in, None otherwise.
        """
        return session.get("username")

    # ----- Routes -----

    @app.route("/")
    def home():
        """
        Homepage — renders the main landing page (index.html).
        Uses render_template() to send HTML from the templates/ folder.
        """
        return render_template("index.html")

    @app.route("/register", methods=["GET", "POST"])
    def register():
        """
        Registration page and handler.

        GET: Show the registration form.
        POST: Process the registration form and create a new user.
        """
        if request.method == "GET":
            # Display the registration form
            return render_template("register.html")

        if request.method == "POST":
            # Get form data
            username = request.form.get("username", "").strip()
            email = request.form.get("email", "").strip()
            password = request.form.get("password", "")
            confirm_password = request.form.get("confirm_password", "")

            # Validation
            if not all([username, email, password, confirm_password]):
                return render_template("register.html", error="All fields are required.")

            if len(username) < 3:
                return render_template("register.html", error="Username must be at least 3 characters.")

            if len(password) < 6:
                return render_template("register.html", error="Password must be at least 6 characters.")

            if password != confirm_password:
                return render_template("register.html", error="Passwords do not match.")

            # Create the user
            result = create_user(username, email, password)

            if result["success"]:
                # Registration successful — redirect to login
                return redirect(url_for("login"))
            else:
                # Registration failed — show error
                return render_template("register.html", error=result["message"])

    @app.route("/login", methods=["GET", "POST"])
    def login():
        """
        Login page and handler.

        GET: Show the login form.
        POST: Process the login form and authenticate the user.
        """
        if request.method == "GET":
            # If already logged in, redirect to dashboard
            if is_logged_in():
                return redirect(url_for("dashboard"))
            return render_template("login.html")

        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")

            # Validate input
            if not username or not password:
                return render_template("login.html", error="Username and password are required.")

            # Authenticate the user
            user = authenticate_user(username, password)

            if user is None:
                # Either username doesn't exist or password is wrong
                # Don't tell which one for security reasons
                return render_template("login.html", error="Invalid username or password.")

            # Authentication successful — create a session
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["email"] = user["email"]

            # Redirect to dashboard
            return redirect(url_for("dashboard"))

    @app.route("/logout")
    def logout():
        """
        Log out the current user and clear the session.
        """
        session.clear()
        return redirect(url_for("home"))

    @app.route("/dashboard")
    def dashboard():
        """
        Dashboard — shown after login.
        Displays user stats and quick links to all features.
        """
        if not is_logged_in():
            return redirect(url_for("login"))

        username = get_logged_in_user()
        user_id = session.get("user_id")

        # Get user statistics
        stats = get_user_stats(user_id)

        return render_template("dashboard.html", username=username, stats=stats)

    @app.route("/chat")
    def chat():
        """
        AI Chat page — where users talk to the AI tutor.
        """
        if not is_logged_in():
            return redirect(url_for("login"))

        username = get_logged_in_user()
        return render_template("chat.html", username=username)

    @app.route("/api/chat", methods=["POST"])
    def api_chat():
        """
        API endpoint for AI chat.

        Expects JSON: {"message": "user question"}
        Returns JSON: {"success": bool, "response": "ai response" or "error": "error message"}
        """
        if not is_logged_in():
            return jsonify({"success": False, "error": "Not logged in"}), 401

        data = request.get_json()

        if not data or "message" not in data:
            return jsonify({"success": False, "error": "No message provided"}), 400

        user_message = data["message"].strip()

        if not user_message:
            return jsonify({"success": False, "error": "Message cannot be empty"}), 400

        # Get response from Gemini
        result = get_chat_response(user_message)

        return jsonify(result), 200 if result["success"] else 400

    @app.route("/api/gemini-test")
    def gemini_test():
        """
        Test endpoint to verify Gemini API is working.
        Only accessible when logged in, for debugging purposes.
        """
        if not is_logged_in():
            return jsonify({"success": False, "error": "Not logged in"}), 401

        # Test with a simple question
        result = get_chat_response("Say 'Hello from Gemini!' in exactly 5 words.")

        return jsonify(result)

    @app.route("/health")
    def health():
        """
        Health check endpoint — returns JSON so we can test the API easily.
        """
        return jsonify({
            "status": "ok",
            "message": "AI Study Buddy server is running",
        })

    return app


# Create the Flask application instance
app = create_app()


# This block runs ONLY when you execute: python app.py
if __name__ == "__main__":
    app.run(
        debug=True,       # Auto-reload on code changes + detailed error pages
        host="127.0.0.1", # Only accessible from your computer (safe for dev)
        port=5000,        # Standard Flask development port
    )
