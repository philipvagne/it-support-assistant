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
interaction = client.interactions.create(
    model="gemini-3.8-flash",
    input=question,
)

print(interaction.output_text)

usage = interaction.usage
print("---")
print("Input tokens:", usage.total_input_tokens)
print("Output tokens:", usage.total_output_tokens)