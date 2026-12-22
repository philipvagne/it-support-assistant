from pathlib import Path
from dotenv import load_dotenv
from google import genai
from tests.test_hard import HARD_TESTS

MODEL = "gemini-embedding-2"

load_dotenv()
client = genai.Client()


def embed(text):
    result = client.models.embed_content(model=MODEL, contents=text)
    return result.embeddings[0].values


def similarity(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    length_a = sum(x * x for x in a) ** 0.5
    length_b = sum(y * y for y in b) ** 0.5
    return dot / (length_a * length_b)


guides = {}
for path in Path("guides").glob("*.md"):
    text = path.read_text(encoding="utf-8")
    guides[path.name] = embed("title: none | text: " + text)

for question, expected in HARD_TESTS:
    vector = embed("task: search result | query: " + question)
    print(question, "| expected", expected)

    for name, guide_vector in guides.items():
        print(f"   {name}: {similarity(vector, guide_vector):.3f}")