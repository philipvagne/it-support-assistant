from dotenv import load_dotenv
from google import genai
from pathlib import Path
from find_guide import find_guide, choose_guide

MODEL = "gemini-3.5-flash-lite"

SYSTEM_INSTRUCTION = """
You are an IT support assistant.
The users are not technical, so use simple words.
Help the user through a conversation. Give only one step in each answer, then ask what they see or if it helped.
Never list several steps at once.
Choose the next step based on what the user has told you, and skip what they have already checked.
If the problem is solved, confirm it briefly and stop giving steps.
Keep answers short.
Only use the guide below. If it doesn't cover the problem, say so and suggest contacting IT support.
If the steps that apply have been tried and it still doesn't work, suggest contacting IT support.
"""

load_dotenv()
client = genai.Client()

print("Describe your problem. Type 'quit' to exit.")

previous_id = None
guide = None
earlier = ""

while True:
    question = input("You: ").strip()

    if question == "":
        continue

    if question.lower() == "quit":
        break

    # Choose a guide once, then keep it for the whole chat
    if guide is None:
        choice = choose_guide(find_guide(question))

        if choice == "tie":
            print("Assistant: Is the problem with your sound or your microphone?")
            earlier += question + ". "
            continue

        if choice == "none":
            print("Assistant: Can you describe it another way? If not, contact IT support.")
            earlier += question + ". "
            continue

        guide = Path("guides", choice).read_text(encoding="utf-8")
        print("(using", choice, ")")

    try:
        interaction = client.interactions.create(
            model=MODEL,
            system_instruction=SYSTEM_INSTRUCTION + "\nGUIDE:\n" + guide,
            input=earlier + question,
            previous_interaction_id=previous_id,
        )
    except Exception as error:
        print("Sorry, I can't answer right now. Please contact IT support.")
        print("(Developer note:", type(error).__name__, error, ")")
        continue

    previous_id = interaction.id
    earlier = ""
    print("Assistant:", interaction.output_text)
    print("(tokens in:", interaction.usage.total_input_tokens,
          "out:", interaction.usage.total_output_tokens, ")")

print("Goodbye!")