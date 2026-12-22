import sys
from dotenv import load_dotenv
from google import genai
from pathlib import Path

MODEL = "gemini-3.5-flash-lite"

SYSTEM_INSTRUCTION = """
You are an IT support assistant.
The users are not technical, so use simple words.
If the problem is unclear, ask one question before suggesting fixes.
Keep answers short
Only use the guide below. If it doesn't cover the problem, say so and suggest contacting IT support.
If you don't know or can't solve it, say so and suggest contacting IT support.
"""

# Setup: runs once
load_dotenv()
client = genai.Client()

guides = ""
for path in Path("guides").glob("*.md"):
    guides += path.read_text(encoding="utf-8") + "\n\n"

if guides == "":
    print("Sorry, I can't answer right now. Please contact IT support.")
    print("(Developer note: no guides found in guides/.)")
    sys.exit(1)

print("Describe your problem. Type 'quit' to exit.")

# Conversation: runs for every message
previous_id = None

while True:
    question = input("You: ").strip()

    if question == "":
        continue

    if question.lower() == "quit":
        break

    try:
        interaction = client.interactions.create(
            model=MODEL,
            system_instruction=SYSTEM_INSTRUCTION + "\nGUIDES:\n" + guides,
            input=question,
            previous_interaction_id=previous_id,
        )
    except Exception as error:
        print("Sorry, I can't answer right now. Please contact IT support.")
        print("(Developer note:", type(error).__name__, error, ")")
        continue

    previous_id = interaction.id
    print("Assistant:", interaction.output_text)
    print("(tokens in:", interaction.usage.total_input_tokens,
          "out:", interaction.usage.total_output_tokens, ")")

print("Goodbye!")