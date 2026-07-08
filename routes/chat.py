from flask import Blueprint, render_template, request, redirect, url_for, session, jsonify

from database.database import get_connection
from modules.gemini import get_chat_response, GeminiError

chat_bp = Blueprint("chat", __name__, template_folder="../templates")


def get_current_user_id():
    return session.get("user_id")


def is_logged_in():
    return get_current_user_id() is not None


def query_chat_history(user_id):
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute(
        "SELECT role, message, created_at FROM chat_history WHERE user_id = ? ORDER BY id ASC",
        (user_id,),
    )
    rows = cursor.fetchall()
    connection.close()
    return rows


def build_conversation_history(user_id, limit=12):
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute(
        "SELECT role, message FROM chat_history WHERE user_id = ? ORDER BY id DESC LIMIT ?",
        (user_id, limit),
    )
    rows = cursor.fetchall()
    connection.close()

    history = []
    for row in reversed(rows):
        history.append({"role": row["role"], "parts": [row["message"]]})
    return history


def save_chat_message(user_id, role, message):
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute(
        "INSERT INTO chat_history (user_id, role, message) VALUES (?, ?, ?)",
        (user_id, role, message),
    )
    connection.commit()
    connection.close()


@chat_bp.route("/chat")
def chat_home():
    if not is_logged_in():
        return redirect(url_for("login"))

    user_id = get_current_user_id()
    chat_rows = query_chat_history(user_id)
    messages = [
        {"role": row["role"], "message": row["message"], "created_at": row["created_at"]}
        for row in chat_rows
    ]
    return render_template("chat.html", messages=messages)


@chat_bp.route("/chat/send", methods=["POST"])
def chat_send():
    if not is_logged_in():
        return jsonify({"success": False, "error": "Authentication required."}), 401

    payload = request.get_json(silent=True)
    if not payload or "message" not in payload:
        return jsonify({"success": False, "error": "Invalid request payload."}), 400

    question = (payload.get("message") or "").strip()
    if not question:
        return jsonify({"success": False, "error": "Please enter a message before sending."}), 400

    user_id = get_current_user_id()
    save_chat_message(user_id, "user", question)

    try:
        result = get_chat_response(question)

        if result["success"]:
            answer = result["response"]
            save_chat_message(user_id, "assistant", answer)

            return jsonify({
                "success": True,
                "response": answer
            })

        return jsonify(result), 500

    except GeminiError as exc:
        return jsonify({
            "success": False,
            "error": str(exc)
        }), 500

    except Exception as exc:
        return jsonify({
            "success": False,
            "error": str(exc)
        }), 500

@chat_bp.route("/chat/clear", methods=["POST"])
def chat_clear():
    """Clear all chat history for the current user."""
    if not is_logged_in():
        return jsonify({"success": False, "error": "Authentication required."}), 401

    user_id = get_current_user_id()

    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute("DELETE FROM chat_history WHERE user_id = ?", (user_id,))
        connection.commit()
        connection.close()

        # Return success to client
        return jsonify({"success": True})
    except Exception:
        return jsonify({"success": False, "error": "Failed to clear chat history."}), 500
