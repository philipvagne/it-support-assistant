import json
import re
import sys
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from retrieval import load_guides, rank_guides

MODEL = "gemini-3.5-flash-lite"
LOG_FILE = Path(__file__).parent / "unanswered.txt"

SYSTEM_INSTRUCTION = """
You are an IT support assistant.
The users are not technical, so use simple words.
Help the user through a conversation. Give only one step in each answer, then ask what they see or if it helped.
Never list several steps at once.
Choose the next step based on what the user has told you, and skip what they have already checked.
If the problem is solved, confirm it briefly and stop giving steps.
Keep answers short.
Never ask for passwords, PIN codes, login codes, personal ID numbers or bank details.
If the user types one, tell them not to share it, do not repeat it, and suggest changing that password.
Guides may have sections for different situations. Use the section that matches what the user already told you, and don't ask about things their description rules out.
Before the first step, check that the guide covers the user's actual problem. If it only covers something similar, say you don't have a guide for this and suggest contacting IT support.
Only use the guide below. If it doesn't cover the problem, say so and suggest contacting IT support.
If the guide doesn't cover the user's problem, start your reply with [NO_GUIDE].
If the steps that apply have been tried and it still doesn't work, suggest contacting IT support.
Reply in the language the user writes in: Swedish to Swedish, English to English. The language of the guide does not matter.
"""

# Experiment mode, used with --no-guide to compare answers
NO_GUIDE_INSTRUCTION = """
You are an IT support assistant for non-technical users, so use simple words.
Give only one step in each answer, then ask what they see. Keep answers short.
Don't ask about things the user's description already rules out.
Never ask for passwords, PIN codes, login codes, personal ID numbers or bank details. If the user types one, tell them not to share it and don't repeat it.
Don't suggest anything that could delete files or affect other people.
If you are unsure or can't solve it, suggest contacting IT support.
Reply in the language the user writes in.
"""

# Technician mode, used with --tech
TECH_INSTRUCTION = """
You help an IT support technician who is on a call.
The technician types short notes about what the caller says.

Write in Swedish, with menu names as written in the guide.
questions: 1 to 3 short questions the technician can read aloud, each about one thing only.
likely_cause: the most likely cause and what to try, 1-2 sentences.
covered_by_guide: Check whether the guide covers the caller's actual problem. If it only covers something similar, set covered_by_guide to false.
solved: true only if the technician has said that the problem is fixed.

Only use the guide below. Where it says to contact IT support, tell the technician to escalate.
Never ask for passwords, PIN codes, login codes or personal details.
"""

# The JSON the model must return in technician mode
TECH_FORMAT = {
    "type": "text",
    "mime_type": "application/json",
    "schema": {
        "type": "object",
        "properties": {
            "covered_by_guide": {"type": "boolean"},
            "solved": {"type": "boolean"},
            "questions": {"type": "array", "items": {"type": "string"},
                          "minItems": 1, "maxItems": 3},
            "likely_cause": {"type": "string"},
        },
        "required": ["covered_by_guide", "solved", "questions", "likely_cause"],
    },
}

# Technician mode fallback: general advice when there is no guide
SUGGEST_INSTRUCTION = """
You help an IT support technician.
Answer in Swedish.
Give up to three things to check, safest first, starting with checks that change nothing.
Say if you are unsure.
Never suggest anything that could delete data, change security settings or affect other users.
Never ask for passwords, PIN codes, login codes or personal details.
Say when to escalate.
"""
SUGGEST_OFFER = "Skriv 'förslag' för allmänna råd utan guide."
SUGGEST_WARNING = "!! EJ FRÅN EN GUIDE - kontrollera innan du säger det"

# Technician mode: the draft ticket note, made when the technician types 'ticket'
TICKET_INSTRUCTION = """
You write a draft ticket note for an IT support technician, in Swedish, about the call so far.
Use only what the technician typed as facts. The assistant's questions show what a short reply refers to, but its suggestions are not things that were tested.
problem: what the caller reported.
tested: only things that were actually checked and confirmed. Leave the list empty if nothing was.
result: "solved" or "not solved" only if the technician said so, otherwise "unknown".
next_step: what remains, or "Inget".
Leave out names, ID numbers and other personal details.
"""

TICKET_FORMAT = {
    "type": "text",
    "mime_type": "application/json",
    "schema": {
        "type": "object",
        "properties": {
            "problem": {"type": "string"},
            "tested": {"type": "array", "items": {"type": "string"}},
            "result": {"type": "string", "enum": ["solved", "not solved", "unknown"]},
            "next_step": {"type": "string"},
        },
        "required": ["problem", "tested", "result", "next_step"],
    },
}
TICKET_RESULTS = {"solved": "Löst", "not solved": "Inte löst", "unknown": "Okänt"}
TICKET_WARNING = "UTKAST - kontrollera innan du skickar"

NO_GUIDE = "--no-guide" in sys.argv[1:]
TECH = "--tech" in sys.argv[1:] and not NO_GUIDE


def log_unanswered(reason, title, first, latest):
    """Add one line to unanswered.txt about a question we couldn't answer."""
    fields = [reason, title or "-", first, latest]
    # Keep each field on one line, and hide long numbers such as personal ID numbers
    fields = [re.sub(r"\d(?:-?\d){5,}", "[number]", " ".join(f.split())) for f in fields]
    time = datetime.now().strftime("%Y-%m-%d %H:%M")

    try:
        with LOG_FILE.open("a", encoding="utf-8", errors="replace") as file:
            file.write(" | ".join([time] + fields) + "\n")
    except OSError as error:
        print("(Developer note: could not write the log:", error, ")")


def read_tech_reply(text):
    """Return the model's JSON as a dict, or None if it can't be used."""
    try:
        answer = json.loads(text)
        valid = (isinstance(answer["covered_by_guide"], bool)
                 and isinstance(answer["solved"], bool)
                 and isinstance(answer["likely_cause"], str)
                 and isinstance(answer["questions"], list)
                 and len(answer["questions"]) > 0
                 and all(isinstance(q, str) for q in answer["questions"]))
    except (ValueError, KeyError, TypeError):
        return None
    return answer if valid else None


def tech_layout(answer):
    """Turn the model's answer into the text the technician sees."""
    # A solved call needs no more questions, so the code ignores them
    if answer["solved"]:
        return "Löst. Skriv 'ticket' för anteckning eller 'ny' för nytt samtal."

    if not answer["covered_by_guide"]:
        return "Det finns ingen guide för detta. Eskalera ärendet."

    questions = answer["questions"]
    if len(questions) == 1:
        ask = "FRÅGA UPPRINGAREN: " + questions[0]
    else:
        numbered = [f"{number}. {q}" for number, q in enumerate(questions, start=1)]
        ask = "\n".join(["FRÅGA UPPRINGAREN:"] + numbered)

    return ask + "\nTROLIGAST: " + answer["likely_cause"]


def suggest_without_guide(problem, previous_id):
    """Print general advice for a problem that no guide covers.

    Returns the new interaction id, so the advice stays in the call's memory.
    """
    try:
        interaction = client.interactions.create(
            model=MODEL,
            system_instruction=SUGGEST_INSTRUCTION,
            input=problem,
            previous_interaction_id=previous_id,
        )
    except Exception as error:
        print("Sorry, I can't answer right now. Please contact IT support.")
        print("(Developer note:", type(error).__name__, error, ")")
        return previous_id

    print(SUGGEST_WARNING)
    print(interaction.output_text or "")
    print("(guide: none | tokens in:", interaction.usage.total_input_tokens,
          "out:", interaction.usage.total_output_tokens, ")")
    return interaction.id


def ticket_layout(text):
    """Turn the model's JSON into a ticket note, or None if it can't be used."""
    try:
        note = json.loads(text)
        tested = note["tested"]
        lines = [
            TICKET_WARNING,
            "Ärende: " + note["problem"],
            "Testat:" if tested else "Testat: Inget bekräftat",
            *["  - " + item for item in tested],
            "Resultat: " + TICKET_RESULTS[note["result"]],
            "Nästa steg: " + note["next_step"],
        ]
    except (ValueError, KeyError, TypeError):
        return None
    return "\n".join(lines)


def draft_ticket(previous_id):
    """Print a draft note about the call. Nothing is sent or saved."""
    try:
        interaction = client.interactions.create(
            model=MODEL,
            system_instruction=TICKET_INSTRUCTION,
            input="Skriv ärendeanteckningen för samtalet.",
            previous_interaction_id=previous_id,
            response_format=TICKET_FORMAT,
        )
    except Exception as error:
        print("Sorry, I can't draft the note right now.")
        print("(Developer note:", type(error).__name__, error, ")")
        return

    note = ticket_layout(interaction.output_text or "")
    print(note or "Could not read the note. Type 'ticket' to try again.")
    print("(tokens in:", interaction.usage.total_input_tokens,
          "out:", interaction.usage.total_output_tokens, ")")


load_dotenv()
client = genai.Client()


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

previous_id = None
guide = None
options = []
problem = ""
first_problem = ""
none_count = 0
suggest_problem = ""  # set when 'förslag' is offered (technician mode)
outside_guides = False  # this call had something no guide covers
fix_logged = False  # the fix is only logged once per call

while True:
    question = input("You: ").strip()

    if question == "":
        continue

    if question.lower() == "quit":
        break

    # The offer only lasts for the next thing typed
    offered_problem = suggest_problem
    suggest_problem = ""

    if TECH and question.lower() == "förslag":
        if offered_problem:
            previous_id = suggest_without_guide(offered_problem, previous_id)
        else:
            print("'förslag' only works right after it is offered.")
        continue

    if TECH and question.lower() == "ticket":
        # previous_id is not updated, so the note stays out of the call's memory
        if previous_id is None:
            print("There is no call to write about yet.")
        else:
            draft_ticket(previous_id)
        continue

    if TECH and question.lower() == "ny":
        # New call: forget the conversation and the chosen guide
        previous_id = None
        guide = None
        options = []
        problem = ""
        first_problem = ""
        none_count = 0
        outside_guides = False
        fix_logged = False
        print("New call.")
        continue

    if first_problem == "":
        first_problem = question

    try:
        if guide is None and options:
            # The user is answering the list of choices
            numbers = [str(i + 1) for i in range(len(options))]
            none_number = str(len(options) + 1)

            if question in numbers:
                guide = options[int(question) - 1]
                question = problem
            elif question == none_number:
                log_unanswered("none_chosen", "", first_problem, problem)
                options = []
                none_count += 1
                if TECH:
                    print("Assistant: No guide chosen. Add more notes, or type 'ny'.")
                    print(SUGGEST_OFFER)
                    suggest_problem = problem
                    outside_guides = True
                elif none_count >= 2:
                    print("Assistant: I can't help with this one. Please contact IT support.")
                else:
                    print("Assistant: OK, please explain the problem again in other words.")
                continue
            else:
                print("Assistant: Please type one of the numbers.")
                continue

        elif guide is None and not NO_GUIDE and not outside_guides:
            ranked, confident = rank_guides(client, guides, question)

            if confident:
                guide = ranked[0]
            else:
                options = ranked[:2]
                problem = question
                print("Assistant: Which of these fits best? Type the number.")
                for number, option in enumerate(options, start=1):
                    print(f"  {number}. {option['title']}")
                print(f"  {len(options) + 1}. None of these")
                continue

        message = question
        if NO_GUIDE:
            instruction = NO_GUIDE_INSTRUCTION
        elif TECH and guide is None:
            # "None of these" was chosen: the call stays outside the guides
            instruction = TECH_INSTRUCTION + "\nGUIDE:\nThere is no guide for this call."
            if previous_id is None:
                # The model hasn't seen the problem yet
                message = problem + "\n" + question
        elif TECH:
            instruction = TECH_INSTRUCTION + "\nGUIDE:\n" + guide["text"]
        else:
            instruction = SYSTEM_INSTRUCTION + "\nGUIDE:\n" + guide["text"]

        # Only technician mode asks for JSON
        extra = {"response_format": TECH_FORMAT} if TECH else {}

        interaction = client.interactions.create(
            model=MODEL,
            system_instruction=instruction,
            input=message,
            previous_interaction_id=previous_id,
            **extra,
        )
    except Exception as error:
        print("Sorry, I can't answer right now. Please contact IT support.")
        print("(Developer note:", type(error).__name__, error, ")")
        continue

    previous_id = interaction.id
    reply = interaction.output_text or ""
    title = "none" if guide is None else guide["title"]

    if TECH:
        answer = read_tech_reply(reply)
        if answer is None:
            reply = "Could not read the answer. Add a note to try again."
        else:
            if guide is None:
                answer["covered_by_guide"] = False
            if not answer["covered_by_guide"]:
                # A fix in a call already logged only needs the solved_no_guide line
                if not (answer["solved"] and outside_guides):
                    log_unanswered("no_guide", title, first_problem, question)
                outside_guides = True
            # The note that solved it is what a new guide would need
            if answer["solved"] and outside_guides and not fix_logged:
                log_unanswered("solved_no_guide", title, first_problem, question)
                fix_logged = True
            reply = tech_layout(answer)
            if not answer["covered_by_guide"] and not answer["solved"]:
                reply += "\n" + SUGGEST_OFFER
                suggest_problem = question
    elif not NO_GUIDE and "[NO_GUIDE]" in reply:
        reply = reply.replace("[NO_GUIDE]", "").strip()
        log_unanswered("no_guide", title, first_problem, question)

    if TECH:
        print(reply)
    else:
        print("Assistant:", reply)
    print("(guide:", title, "| tokens in:", interaction.usage.total_input_tokens,
          "out:", interaction.usage.total_output_tokens, ")")

print("Goodbye!")