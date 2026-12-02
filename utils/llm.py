import os

from pathlib import Path
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI


# Load environment variables

load_dotenv(
    Path(__file__).resolve().parents[1] / ".env"
)


# Gemini configuration

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.1-flash-lite"
)


# Create shared AI model

def get_llm(temperature=0.2):

    if not GOOGLE_API_KEY:

        raise ValueError(
            "Google API key is missing in the .env file."
        )

    return ChatGoogleGenerativeAI(

        model=GEMINI_MODEL,

        google_api_key=GOOGLE_API_KEY,

        temperature=temperature,

        max_retries=2,

        timeout=60

    )


# Retrieve configured model name

def get_model_name():

    return GEMINI_MODEL