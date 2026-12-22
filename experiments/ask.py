import sys
from dotenv import load_dotenv
from google import genai
from pathlib import Path

MODEL = "gemini-3.5-flash-lite"

if len(sys.argv) < 2:
    print('Usage: python -m experiments.ask "your question"')
    sys.exit(1)

question = sys.argv[1]
print("You asked:", question)

load_dotenv()
client = genai.Client()

SYSTEM_INSTRUCTION = """
You are an IT support assistant.
The users are not technical, so use simple words.
If the problem is unclear, ask one question before suggesting fixes.
Keep answers short
Only use the guide below. If it doesn't cover the problem, say so and suggest contacting IT support.
If you don't know or can't solve it, say so and suggest contacting IT support.
"""

try:
    guide = Path("guides/no-sound.md").read_text(encoding="utf-8")
except FileNotFoundError:
    print("Sorry, I can't answer right now. Please contact IT support.")
    print("(Developer note: guides/no-sound.md is missing.)")
    sys.exit(1)

try:
    interaction = client.interactions.create(
        model=MODEL,
        system_instruction=SYSTEM_INSTRUCTION + "\nGUIDE:\n" + guide,
        input=question,
    )
except Exception as error:
    print("Sorry, I can't answer right now. Please contact IT support.")
    print("(Developer note:", type(error).__name__, error, ")")
    sys.exit(1)

print(interaction.output_text)

usage = interaction.usage
print("---")
print("Input tokens:", usage.total_input_tokens)
print("Output tokens:", usage.total_output_tokens)