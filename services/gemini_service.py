"""Gemini AI integration service."""

import google.generativeai as genai
from config import Config


class GeminiServiceError(Exception):
    """Raised when the Gemini AI service cannot answer or is misconfigured."""


class GeminiService:
    """Wraps Gemini AI requests and response parsing."""

    _configured = False
    _model = None

    @classmethod
    def configure(cls):
        if cls._configured:
            return

        api_key = Config.GEMINI_API_KEY
        if not api_key or api_key.strip() in ("", "your-gemini-api-key-here"):
            raise GeminiServiceError(
                "Gemini API key is not configured. Add GEMINI_API_KEY to your .env file."
            )

        genai.configure(api_key=api_key)
        cls._configured = True

    @classmethod
    def get_model(cls):
        cls.configure()

        if cls._model is None:
            cls._model = genai.GenerativeModel(Config.GEMINI_MODEL_NAME)

        return cls._model

    @classmethod
    def ask(cls, question, history=None):
        """Send a user question to Gemini and return the AI answer."""
        question = (question or "").strip()
        if not question:
            raise GeminiServiceError("Please provide a study question to send to Gemini.")

        model = cls.get_model()
        contents = []

        if history:
            contents.extend(history)

        contents.append({"role": "user", "parts": [question]})

        try:
            response = model.generate_content(contents)
            answer = cls._extract_response_text(response)
            if not answer:
                raise GeminiServiceError("Gemini returned an empty response.")
            return answer
        except Exception as exc:
            raise GeminiServiceError(str(exc)) from exc

    @staticmethod
    def _extract_response_text(response):
        if response is None:
            return ""

        if hasattr(response, "text") and response.text:
            return response.text

        if hasattr(response, "result"):
            result = response.result
            if result is not None:
                if hasattr(result, "text") and result.text:
                    return result.text
                if hasattr(result, "candidates") and result.candidates:
                    first = result.candidates[0]
                    return getattr(first, "content", str(first))

        if hasattr(response, "candidates") and response.candidates:
            first = response.candidates[0]
            return getattr(first, "content", str(first))

        return str(response)
