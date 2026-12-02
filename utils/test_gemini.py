import os

from pathlib import Path
from dotenv import load_dotenv
from google import genai


# Load environment variables

load_dotenv(
    Path(__file__).resolve().parents[1] / ".env"
)

api_key = os.getenv("GOOGLE_API_KEY")


if not api_key:

    print("Gemini API key is missing.")

else:

    try:

        client = genai.Client(api_key=api_key)

        print("Testing TicketWise AI response...")

        response = client.models.generate_content(

            model="gemini-3.1-flash-lite",

            contents=(
                "You are TicketWise, a professional "
                "customer support assistant. "
                "A customer asks: My order is delayed. "
                "What should I do? "
                "Provide a short and helpful response. "
                "Do not invent order details."
            )

        )

        print("\nGemini response generated successfully!")

        print("\nTicketWise AI Response:\n")

        print(response.text)

    except Exception as error:

        print("Gemini response generation failed.")

        print("Error type:", type(error).__name__)

        print("Error status:", getattr(error, "code", "Unknown"))

        print("Error message:", getattr(error, "message", "Unknown"))