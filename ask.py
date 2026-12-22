import sys
from dotenv import load_dotenv
from google import genai

if len(sys.argv) < 2:
    print('Usage: python ask.py "your question"')
    sys.exit(1)

question = sys.argv[1]
print("You asked:", question)

load_dotenv()
client = genai.Client()
SYSTEM_INSTRUCTION = """
You are an IT support assistant.
The users are not technical, so use simple words.
If the problem is unclear, ask one question before suggesting fixes.
Keep answers short, at most 5 steps.
If you don't know or can't solve it, say so and suggest contacting IT support.
"""
interaction = client.interactions.create(
    model="gemini-3.8-flash",
    system_instruction=SYSTEM_INSTRUCTION,
    input=question,
)

print(interaction.output_text)

usage = interaction.usage
print("---")
print("Input tokens:", usage.total_input_tokens)
print("Output tokens:", usage.total_output_tokens)