from pathlib import Path

from dotenv import load_dotenv

# Load the test settings before any test module imports the application, so
# app.core.settings works without a real .env (for example, in CI).
# Environment variables take priority over the .env file in pydantic-settings,
# so the tests never use the developer's local credentials.
load_dotenv(Path(__file__).resolve().parent.parent / ".env.test", override=True)
