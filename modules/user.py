"""
modules/user.py
---------------
User management and password hashing logic.
"""

from werkzeug.security import generate_password_hash, check_password_hash
from database.database import get_connection


def hash_password(password):
    """
    Hash a plain text password using Werkzeug's secure hashing.

    Why do we hash passwords?
    -------------------------
    Never store passwords as plain text! If a hacker gets your database,
    they can immediately access every user account. Hashing converts
    passwords into a one-way code — even we cannot reverse it to get
    the original password.

    Args:
        password (str): The plain text password from the user.

    Returns:
        str: A secure hash of the password.
    """
    return generate_password_hash(password)


def verify_password(password_hash, password):
    """
    Check if a plain text password matches a stored hash.

    Args:
        password_hash (str): The hash stored in the database.
        password (str): The plain text password to check.

    Returns:
        bool: True if the password is correct, False otherwise.
    """
    return check_password_hash(password_hash, password)


def create_user(username, email, password):
    """
    Create a new user account and save it to the database.

    Why a separate function?
    -------------------------
    Keeping database operations in one place makes the code easier
    to test and maintain. We call this the "service layer" pattern.

    Args:
        username (str): The username (must be unique).
        email (str): The user's email (must be unique).
        password (str): The plain text password to hash and store.

    Returns:
        dict or str: A success message if created, or an error message
                     if the username/email already exists.
    """
    connection = get_connection()
    cursor = connection.cursor()

    # Hash the password before storing
    password_hash = hash_password(password)

    try:
        cursor.execute(
            """
            INSERT INTO users (username, email, password_hash)
            VALUES (?, ?, ?)
            """,
            (username, email, password_hash),
        )
        connection.commit()

        # Get the user ID that was just created
        user_id = cursor.lastrowid

        # Initialize stats for this user
        init_user_stats(user_id)

        return {"success": True, "message": "User created successfully"}

    except Exception as e:
        # SQLite will throw an error if username or email already exists (UNIQUE constraint)
        error_str = str(e).lower()
        if "unique constraint failed" in error_str:
            if "username" in error_str:
                return {"success": False, "message": "Username already exists"}
            elif "email" in error_str:
                return {"success": False, "message": "Email already exists"}
        return {"success": False, "message": "Registration failed"}

    finally:
        connection.close()


def get_user_by_username(username):
    """
    Retrieve a user from the database by username.

    Args:
        username (str): The username to search for.

    Returns:
        dict or None: The user record if found, None otherwise.
    """
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
    user = cursor.fetchone()
    connection.close()

    return user


def authenticate_user(username, password):
    """
    Check if a username/password combination is correct.

    This is what happens during login:
    1. Look up the user by username
    2. Compare the password they typed with the stored hash
    3. Return the user data if credentials are correct

    Args:
        username (str): The username to check.
        password (str): The plain text password to verify.

    Returns:
        dict or None: The user record if authenticated, None otherwise.
    """
    user = get_user_by_username(username)

    if user is None:
        # Username does not exist
        return None

    # user is a sqlite3.Row object, which is dict-like
    # Check if the password matches the stored hash
    if verify_password(user["password_hash"], password):
        return user
    else:
        # Password is incorrect
        return None


def init_user_stats(user_id):
    """
    Create initial stats entry for a new user.

    Args:
        user_id (int): The user's ID.

    Returns:
        dict: Success/error message.
    """
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO user_stats (user_id, total_chats, total_quizzes, total_pdfs, total_flashcards)
            VALUES (?, 0, 0, 0, 0)
            """,
            (user_id,),
        )
        connection.commit()
        return {"success": True}
    except Exception as e:
        return {"success": False, "error": str(e)}
    finally:
        connection.close()


def get_user_stats(user_id):
    """
    Retrieve user statistics and activity data.

    Args:
        user_id (int): The user's ID.

    Returns:
        dict: User stats (chats, quizzes, PDFs, flashcards, etc.)
    """
    connection = get_connection()
    cursor = connection.cursor()

    # Get user stats
    cursor.execute("SELECT * FROM user_stats WHERE user_id = ?", (user_id,))
    stats = cursor.fetchone()

    # Get chat count
    cursor.execute("SELECT COUNT(*) as count FROM chat_history WHERE user_id = ? AND role = 'user'", (user_id,))
    chat_count = cursor.fetchone()["count"]

    # Get quiz count
    cursor.execute("SELECT COUNT(*) as count FROM quizzes WHERE user_id = ?", (user_id,))
    quiz_count = cursor.fetchone()["count"]

    connection.close()

    if stats:
        return {
            "total_chats": chat_count,
            "total_quizzes": quiz_count,
            "total_pdfs": stats["total_pdfs"],
            "total_flashcards": stats["total_flashcards"],
            "last_activity": stats["last_activity"],
        }
    else:
        return {
            "total_chats": 0,
            "total_quizzes": 0,
            "total_pdfs": 0,
            "total_flashcards": 0,
            "last_activity": None,
        }


