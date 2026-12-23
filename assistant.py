"""The decisions of the assistant: what happens when a note is typed.

Nothing here reads input or shows answers. Each action returns a Result, and
whoever asked (the terminal in chat.py, later a window) decides how to show it.
"""
import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from retrieval import rank_guides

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


@dataclass
class Result:
    """What happened. Only the fields that fit the kind are filled in."""
    kind: str
    text: str = ""    # an answer, a ticket note or an error message
    items: list = field(default_factory=list)  # questions or guide titles
    offer: bool = False    # general advice can be asked for now
    guide: str = None      # title of the guide that was used
    usage: object = None   # token counts from the API


class Assistant:
    """One conversation or call, and what it remembers."""

    def __init__(self, client, guides, tech=False, no_guide=False):
        self.client = client
        self.guides = guides
        self.tech = tech
        self.no_guide = no_guide
        self.reset()

    def reset(self):
        """Forget the conversation and the chosen guide."""
        self.previous_id = None
        self.guide = None
        self.options = []
        self.problem = ""
        self.first_problem = ""
        self.none_count = 0
        self.suggest_problem = ""  # set when general advice is offered
        self.outside_guides = False  # this call had something no guide covers
        self.fix_logged = False  # the fix is only logged once per call

    def new_call(self):
        self.reset()
        return Result("new_call")

    def take_offer(self):
        """The offer only lasts for the next action."""
        offered = self.suggest_problem
        self.suggest_problem = ""
        return offered

    def suggest(self):
        """General advice for a problem that no guide covers."""
        offered = self.take_offer()
        if not offered:
            return Result("no_offer")

        try:
            interaction = self.client.interactions.create(
                model=MODEL,
                system_instruction=SUGGEST_INSTRUCTION,
                input=offered,
                previous_interaction_id=self.previous_id,
            )
        except Exception as error:
            return Result("suggest_error", f"{type(error).__name__} {error}")

        # Keep the advice in the call's memory
        self.previous_id = interaction.id
        return Result("suggestion", interaction.output_text or "",
                      usage=interaction.usage)

    def ticket(self):
        """A draft note about the call. Nothing is sent or saved."""
        self.take_offer()
        if self.previous_id is None:
            return Result("no_call")

        try:
            # previous_id is not updated, so the note stays out of the call's memory
            interaction = self.client.interactions.create(
                model=MODEL,
                system_instruction=TICKET_INSTRUCTION,
                input="Skriv ärendeanteckningen för samtalet.",
                previous_interaction_id=self.previous_id,
                response_format=TICKET_FORMAT,
            )
        except Exception as error:
            return Result("ticket_error", f"{type(error).__name__} {error}")

        note = ticket_layout(interaction.output_text or "")
        if note is None:
            return Result("bad_ticket", usage=interaction.usage)
        return Result("ticket", note, usage=interaction.usage)

    def note(self, text):
        """A description, a note about the call, or a number from the guide list."""
        self.take_offer()
        if self.first_problem == "":
            self.first_problem = text

        try:
            if self.guide is None and self.options:
                # This is an answer to the list of guides
                numbers = [str(i + 1) for i in range(len(self.options))]

                if text in numbers:
                    self.guide = self.options[int(text) - 1]
                    text = self.problem
                elif text == str(len(self.options) + 1):
                    return self.none_of_these()
                else:
                    return Result("bad_number")

            elif (self.guide is None and not self.no_guide
                    and not self.outside_guides):
                ranked, confident = rank_guides(self.client, self.guides, text)

                if confident:
                    self.guide = ranked[0]
                else:
                    self.options = ranked[:2]
                    self.problem = text
                    return Result("choose",
                                  items=[g["title"] for g in self.options])

            return self.ask_model(text)
        except Exception as error:
            return Result("error", f"{type(error).__name__} {error}")

    def none_of_these(self):
        """No guide in the list fits."""
        log_unanswered("none_chosen", "", self.first_problem, self.problem)
        self.options = []
        self.none_count += 1

        if self.tech:
            self.suggest_problem = self.problem
            self.outside_guides = True
            return Result("outside_guides", offer=True)
        if self.none_count >= 2:
            return Result("give_up")
        return Result("explain_again")

    def ask_model(self, text):
        """Send the note to the model with the right instructions."""
        message = text
        if self.no_guide:
            instruction = NO_GUIDE_INSTRUCTION
        elif self.tech and self.guide is None:
            # "None of these" was chosen: the call stays outside the guides
            instruction = TECH_INSTRUCTION + "\nGUIDE:\nThere is no guide for this call."
            if self.previous_id is None:
                # The model hasn't seen the problem yet
                message = self.problem + "\n" + text
        elif self.tech:
            instruction = TECH_INSTRUCTION + "\nGUIDE:\n" + self.guide["text"]
        else:
            instruction = SYSTEM_INSTRUCTION + "\nGUIDE:\n" + self.guide["text"]

        # Only technician mode asks for JSON
        extra = {"response_format": TECH_FORMAT} if self.tech else {}

        interaction = self.client.interactions.create(
            model=MODEL,
            system_instruction=instruction,
            input=message,
            previous_interaction_id=self.previous_id,
            **extra,
        )

        self.previous_id = interaction.id
        title = "none" if self.guide is None else self.guide["title"]
        reply = interaction.output_text or ""

        if self.tech:
            result = self.handle_tech_reply(reply, title, text)
        else:
            if not self.no_guide and "[NO_GUIDE]" in reply:
                reply = reply.replace("[NO_GUIDE]", "").strip()
                log_unanswered("no_guide", title, self.first_problem, text)
            result = Result("reply", reply)

        result.guide = title
        result.usage = interaction.usage
        return result

    def handle_tech_reply(self, reply, title, text):
        """Log what needs logging and decide what the technician should see."""
        answer = read_tech_reply(reply)
        if answer is None:
            return Result("unreadable")

        if self.guide is None:
            answer["covered_by_guide"] = False
        covered = answer["covered_by_guide"]
        solved = answer["solved"]

        if not covered:
            # A fix in a call already logged only needs the solved_no_guide line
            if not (solved and self.outside_guides):
                log_unanswered("no_guide", title, self.first_problem, text)
            self.outside_guides = True
        # The note that solved it is what a new guide would need
        if solved and self.outside_guides and not self.fix_logged:
            log_unanswered("solved_no_guide", title, self.first_problem, text)
            self.fix_logged = True

        # A solved call needs no more questions, so they are ignored
        if solved:
            return Result("solved")
        if not covered:
            self.suggest_problem = text
            return Result("escalate", offer=True)
        return Result("questions", answer["likely_cause"],
                      items=answer["questions"])
