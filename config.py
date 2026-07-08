"""
config.py
---------
Stores all application configuration settings.
Reads sensitive values from the .env file.
"""

import os
from dotenv import load_dotenv

# Load variables from .env file into environment
load_dotenv()


class Config:
    """Base configuration used by the Flask app."""

    # Secret key for session encryption — required by Flask
    SECRET_KEY = os.getenv("SECRET_KEY", "fallback-dev-key")

    # Path to SQLite database file
    DATABASE_PATH = os.path.join("database", "studybuddy.db")

    # Folder where uploaded PDFs are stored
    UPLOAD_FOLDER = "uploads"

    # Google Gemini API key
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

    # Maximum PDF upload size: 5 MB
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024

    # Gemini AI model to use for chat generation
    # Updated to a supported model name discovered via ModelService.ListModels
    GEMINI_MODEL_NAME = os.getenv("GEMINI_MODEL_NAME", "models/gemini-2.5-flash")

print("=" * 50)
print("SECRET_KEY:", repr(Config.SECRET_KEY))
print("GEMINI_API_KEY:", repr(Config.GEMINI_API_KEY))
print("=" * 50)