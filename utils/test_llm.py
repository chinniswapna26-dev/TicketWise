from utils.llm import get_llm, get_model_name


try:

    print("Testing TicketWise shared AI model...")

    print("Model:", get_model_name())

    llm = get_llm()

    response = llm.invoke(
        "You are TicketWise, an AI customer support "
        "assistant. Introduce yourself in two sentences."
    )

    print("\nShared AI model connected successfully!")

    print("\nAI Response:\n")

    print(response.content)

except Exception as error:

    print("Shared AI model connection failed.")

    print("Error type:", type(error).__name__)

    print("Error status:", getattr(error, "code", "Unknown"))