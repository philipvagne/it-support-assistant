import sys
from dotenv import load_dotenv
from google import genai
from pathlib import Path

MODEL = "gemini-3.5-flash-lite"
EMBED_MODEL = "gemini-embedding-2"
LIMIT = 0.70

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


def embed(text):
    result = client.models.embed_content(model=EMBED_MODEL, contents=text)
    return result.embeddings[0].values


def similarity(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    length_a = sum(x * x for x in a) ** 0.5
    length_b = sum(y * y for y in b) ** 0.5
    return dot / (length_a * length_b)


# Setup: read and embed every guide once
guides = []
for path in Path("guides").glob("*.md"):
    text = path.read_text(encoding="utf-8")
    title = text.splitlines()[0].lstrip("# ")
    guides.append({"title": title, "text": text,
                   "vector": embed("title: none | text: " + text)})

if not guides:
    print("Sorry, I can't answer right now. Please contact IT support.")
    sys.exit(1)

print("Describe your problem. Type 'quit' to exit.")

previous_id = None
guide = None
options = []
problem = ""
none_count = 0

while True:
    question = input("You: ").strip()

    if question == "":
        continue

    if question.lower() == "quit":
        break

    try:
        if guide is None and options:
            # The user is answering the list of choices
            numbers = [str(i + 1) for i in range(len(options))]
            none_number = str(len(options) + 1)

            if question in numbers:
                guide = options[int(question) - 1]
                question = problem
            elif question == none_number:
                options = []
                none_count += 1
                if none_count >= 2:
                    print("Assistant: I can't help with this one. Please contact IT support.")
                else:
                    print("Assistant: OK, please explain the problem again in other words.")
                continue
            else:
                print("Assistant: Please type one of the numbers.")
                continue

        elif guide is None:
            vector = embed("task: search result | query: " + question)
            ranked = sorted(guides, key=lambda g: similarity(vector, g["vector"]), reverse=True)

            if similarity(vector, ranked[0]["vector"]) >= LIMIT:
                guide = ranked[0]
            else:
                options = ranked[:2]
                problem = question
                print("Assistant: Which of these fits best? Type the number.")
                for number, option in enumerate(options, start=1):
                    print(f"  {number}. {option['title']}")
                print(f"  {len(options) + 1}. None of these")
                continue

        interaction = client.interactions.create(
            model=MODEL,
            system_instruction=SYSTEM_INSTRUCTION + "\nGUIDE:\n" + guide["text"],
            input=question,
            previous_interaction_id=previous_id,
        )
    except Exception as error:
        print("Sorry, I can't answer right now. Please contact IT support.")
        print("(Developer note:", type(error).__name__, error, ")")
        continue

    previous_id = interaction.id
    print("Assistant:", interaction.output_text)
    print("(guide:", guide["title"], "| tokens in:", interaction.usage.total_input_tokens,
          "out:", interaction.usage.total_output_tokens, ")")

print("Goodbye!")