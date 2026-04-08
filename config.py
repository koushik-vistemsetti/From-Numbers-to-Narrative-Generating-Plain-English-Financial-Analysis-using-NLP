"""
Loads credentials from .env file.
"""

import os
import sys
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

def validate() -> bool:
    """Check that all required credentials are present."""
    missing = []
    if not GEMINI_API_KEY:
        missing.append("GEMINI_API_KEY")

    if missing:
        print("Missing credentials in .env file:")
        for var in missing:
            print(f"  - {var}")
        print("\nCopy .env.example to .env and fill in your values:")
        print("  cp .env.example .env")
        return False
    return True

if __name__ == "__main__":
    if validate():
        print("All credentials loaded successfully.")
    else:
        sys.exit(1)
