from dotenv import load_dotenv
from google import genai
from retrieval import load_guides, rank_guides
from tests.test_new import NEW_TESTS

TITLES = {
    "no-sound.md": "No sound",
    "no-microphone.md": "No microphone",
    "forgot-password.md": "Forgotten password",
    "no-internet.md": "No internet",
    "printer.md": "Printer problems",
}

load_dotenv()
client = genai.Client()
guides = load_guides(client)

counts = {"DIRECT": 0, "ASKED": 0, "WRONG": 0}

for question, label in NEW_TESTS:
    ranked, confident = rank_guides(client, guides, question)

    if not confident:
        outcome = "ASKED"
    elif ranked[0]["title"] == TITLES.get(label):
        outcome = "DIRECT"
    else:
        outcome = "WRONG"

    counts[outcome] += 1
    print(f"{outcome:6} | expected {label} | {question}")

print(counts)