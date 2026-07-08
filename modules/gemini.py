"""
modules/gemini.py
-----------------
Integration with Google Gemini API for AI-powered features.
Handles chat, text generation, and content summarization.
"""

from google import genai
from config import Config


_CLIENT = None


class GeminiError(Exception):
    """Custom exception for Gemini API errors."""
    pass


def init_gemini():
    """
    Initialize the Gemini API with the API key.

    Why a separate init function?
    -----------------------------
    This separates API configuration from individual requests,
    making it easier to test, debug, and handle errors.

    Raises:
        GeminiError: If GEMINI_API_KEY is not set.
    """
    global _CLIENT

    api_key = Config.GEMINI_API_KEY

    if not api_key:
        raise GeminiError(
            "GEMINI_API_KEY is not set. "
            "Please add it to your .env file: GEMINI_API_KEY=your_key_here"
        )

    if _CLIENT is None:
        _CLIENT = genai.Client(api_key=api_key)

    return _CLIENT


def _extract_response_text(response):
    """Extract text content from a Gemini SDK response."""
    text = getattr(response, "text", None)
    if text:
        return text

    candidates = getattr(response, "candidates", None) or []
    for candidate in candidates:
        content = getattr(candidate, "content", None)
        parts = getattr(content, "parts", None) or []
        for part in parts:
            part_text = getattr(part, "text", None)
            if part_text:
                return part_text

    return ""


def get_chat_response(user_message):
    """
    Send a message to Gemini and get an AI response.

    This is used for the AI Chatbot feature — students can ask
    questions and get instant explanations.

    Args:
        user_message (str): The user's question or prompt.

    Returns:
        dict: Contains 'success' (bool) and either 'response' (str) or 'error' (str).

    Example:
        >>> result = get_chat_response("What is photosynthesis?")
        >>> if result['success']:
        ...     print(result['response'])
        ... else:
        ...     print(result['error'])
    """
    try:
        client = init_gemini()
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=user_message,
        )
        ai_response = _extract_response_text(response)

        return {
            "success": True,
            "response": ai_response,
        }

    except GeminiError as e:
        return {
            "success": False,
            "error": str(e),
        }

    except Exception as e:
        error_message = str(e)

        if "blocked" in error_message.lower() or "safety" in error_message.lower():
            return {
                "success": False,
                "error": "Your message was blocked by safety filters. Please rephrase and try again.",
            }
        elif "rate_limit" in error_message.lower() or "quota" in error_message.lower():
            return {
                "success": False,
                "error": "API rate limit reached. Please try again in a moment.",
            }
        elif "not found" in error_message.lower() or "model" in error_message.lower():
            return {
                "success": False,
                "error": error_message,
            }
        else:
            return {
                "success": False,
                "error": error_message,
            }


def generate_quiz(topic, num_questions=5):
    """
    Generate quiz questions on a given topic using Gemini.

    Args:
        topic (str): The subject to create quiz questions for.
        num_questions (int): Number of questions to generate (default: 5).

    Returns:
        dict: Contains 'success' (bool) and either 'quiz' (str) or 'error' (str).
    """
    try:
        client = init_gemini()

        prompt = f"""
        Generate {num_questions} multiple-choice quiz questions about: {topic}

        Format each question like this:
        Q1: Question text?
        a) Option A
        b) Option B
        c) Option C
        d) Option D
        Answer: X

        Make the questions educational and appropriately challenging for a student.
        """

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )

        return {
            "success": True,
            "quiz": _extract_response_text(response),
        }

    except Exception as e:
        return {
            "success": False,
            "error": f"Failed to generate quiz: {str(e)}",
        }


def summarize_text(text):
    """
    Summarize a given text using Gemini.

    This is used for the PDF Summarizer feature.

    Args:
        text (str): The text to summarize.

    Returns:
        dict: Contains 'success' (bool) and either 'summary' (str) or 'error' (str).
    """
    try:
        client = init_gemini()

        prompt = f"""
        Please provide a concise summary of the following text.
        Focus on the key points and main ideas:

        {text}

        Summary:
        """

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )

        return {
            "success": True,
            "summary": _extract_response_text(response),
        }

    except Exception as e:
        return {
            "success": False,
            "error": f"Failed to summarize text: {str(e)}",
        }


def create_study_plan(subject, duration_weeks, current_level):
    """
    Generate a personalized study plan using Gemini.

    Args:
        subject (str): The subject to study.
        duration_weeks (int): How many weeks to plan for.
        current_level (str): Current knowledge level (beginner, intermediate, advanced).

    Returns:
        dict: Contains 'success' (bool) and either 'plan' (str) or 'error' (str).
    """
    try:
        client = init_gemini()

        prompt = f"""
        Create a detailed {duration_weeks}-week study plan for {subject}.
        Current level: {current_level}

        Please structure it with:
        - Weekly breakdown
        - Key topics to cover
        - Recommended resources
        - Practice exercises
        - Assessment checkpoints
        """

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )

        return {
            "success": True,
            "plan": _extract_response_text(response),
        }

    except Exception as e:
        return {
            "success": False,
            "error": f"Failed to create study plan: {str(e)}",
        }
