"""The terminal: reads what you type and shows what assistant.py returns."""
import sys
from dotenv import load_dotenv
from google import genai
from assistant import Assistant
from retrieval import load_guides

NO_GUIDE = "--no-guide" in sys.argv[1:]
TECH = "--tech" in sys.argv[1:] and not NO_GUIDE

SUGGEST_OFFER = "Skriv 'förslag' för allmänna råd utan guide."
SUGGEST_WARNING = "!! EJ FRÅN EN GUIDE - kontrollera innan du säger det"


def show_tokens(usage, guide=None):
    counts = ("tokens in:", usage.total_input_tokens,
              "out:", usage.total_output_tokens, ")")
    if guide:
        print("(guide:", guide, "|", *counts)
    else:
        print("(" + counts[0], *counts[1:])


def show_error(message, detail):
    print(message)
    print("(Developer note:", detail, ")")


def question_text(questions, likely_cause):
    if len(questions) == 1:
        ask = "FRÅGA UPPRINGAREN: " + questions[0]
    else:
        numbered = [f"{number}. {q}" for number, q in enumerate(questions, start=1)]
        ask = "\n".join(["FRÅGA UPPRINGAREN:"] + numbered)

    return ask + "\nTROLIGAST: " + likely_cause


def show(result):
    """Print one Result from the assistant."""
    kind = result.kind

    if kind == "choose":
        print("Assistant: Which of these fits best? Type the number.")
        for number, title in enumerate(result.items, start=1):
            print(f"  {number}. {title}")
        print(f"  {len(result.items) + 1}. None of these")
    elif kind == "bad_number":
        print("Assistant: Please type one of the numbers.")
    elif kind == "outside_guides":
        print("Assistant: No guide chosen. Add more notes, or type 'ny'.")
    elif kind == "give_up":
        print("Assistant: I can't help with this one. Please contact IT support.")
    elif kind == "explain_again":
        print("Assistant: OK, please explain the problem again in other words.")
    elif kind == "reply":
        print("Assistant:", result.text)
    elif kind == "questions":
        print(question_text(result.items, result.text))
    elif kind == "solved":
        print("Löst. Skriv 'ticket' för anteckning eller 'ny' för nytt samtal.")
    elif kind == "escalate":
        print("Det finns ingen guide för detta. Eskalera ärendet.")
    elif kind == "unreadable":
        print("Could not read the answer. Add a note to try again.")
    elif kind == "suggestion":
        print(SUGGEST_WARNING)
        print(result.text)
        show_tokens(result.usage, "none")
    elif kind == "no_offer":
        print("'förslag' only works right after it is offered.")
    elif kind == "ticket":
        print(result.text)
        show_tokens(result.usage)
    elif kind == "bad_ticket":
        print("Could not read the note. Type 'ticket' to try again.")
        show_tokens(result.usage)
    elif kind == "no_call":
        print("There is no call to write about yet.")
    elif kind == "new_call":
        print("New call.")
    elif kind == "ticket_error":
        show_error("Sorry, I can't draft the note right now.", result.text)
    elif kind in ("error", "suggest_error"):
        show_error("Sorry, I can't answer right now. Please contact IT support.",
                   result.text)

    if result.offer:
        print(SUGGEST_OFFER)

    # Answers to a note also say which guide was used
    if result.guide:
        show_tokens(result.usage, result.guide)


load_dotenv()
client = genai.Client()
guides = []

if NO_GUIDE:
    print("Mode: no guide (experiment)")
else:
    print("Mode: technician" if TECH else "Mode: guides")

    # Setup: read and embed every guide once
    guides = load_guides(client)

    if not guides:
        print("Sorry, I can't answer right now. Please contact IT support.")
        sys.exit(1)

if TECH:
    print("Type short notes about the call. 'ticket' drafts a note, "
          "'ny' starts a new call, 'quit' exits.")
else:
    print("Describe your problem. Type 'quit' to exit.")

assistant = Assistant(client, guides, tech=TECH, no_guide=NO_GUIDE)

# Words that are commands in technician mode
COMMANDS = {"förslag": assistant.suggest, "ticket": assistant.ticket,
            "ny": assistant.new_call}

while True:
    text = input("You: ").strip()

    if text == "":
        continue

    if text.lower() == "quit":
        break

    if TECH and text.lower() in COMMANDS:
        show(COMMANDS[text.lower()]())
    else:
        show(assistant.note(text))

print("Goodbye!")
