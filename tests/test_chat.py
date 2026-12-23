"""Tests of the conversation in chat.py, with a fake Gemini client.

Run with: python -m tests.test_chat
No API calls are made and nothing is written to unanswered.txt.

The fake model decides its answer from words in the note:
  "okänt"      no guide covers the problem
  "funkar nu"  the problem is solved
  "oklart"     no guide is a clear match, so chat.py shows the list
"""
import contextlib
import io
import json
import runpy
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

CHAT = Path(__file__).parent.parent / "chat.py"


class FakeClient:
    """Stands in for genai.Client and remembers every call."""

    def __init__(self):
        self.calls = []
        self.interactions = types.SimpleNamespace(create=self.create)
        self.models = types.SimpleNamespace(embed_content=self.embed_content)

    def create(self, **request):
        self.calls.append(request)
        note = request["input"]
        answer = {
            "covered_by_guide": "okänt" not in note,
            "solved": "funkar nu" in note,
            "questions": ["Fråga?"],
            "likely_cause": "Orsak.",
            # Used when the call asks for a ticket note
            "problem": "Problem",
            "tested": [],
            "result": "unknown",
            "next_step": "Inget",
        }
        if "response_format" in request:
            reply = json.dumps(answer)
        else:
            # Plain text: normal mode, and general advice in technician mode
            reply = "[NO_GUIDE] Kontakta IT." if "okänt" in note else "Gör så här."
        return types.SimpleNamespace(
            id=f"id{len(self.calls)}",
            output_text=reply,
            usage=types.SimpleNamespace(total_input_tokens=0, total_output_tokens=0),
        )

    def embed_content(self, **request):
        unclear = "oklart" in str(request["contents"])
        values = [0.0, 1.0] if unclear else [1.0, 0.0]
        return types.SimpleNamespace(embeddings=[types.SimpleNamespace(values=values)])


class FakeLog(io.StringIO):
    """Keeps a log line in a list instead of writing it to the file."""

    def __init__(self, lines):
        super().__init__()
        self.lines = lines

    def close(self):
        # Drop the time, keep: reason, guide, first note, latest note
        self.lines.append(self.getvalue().strip().split(" | ")[1:])
        super().close()


def run_call(*notes, options=("--tech",)):
    """Type the notes into chat.py. Returns (screen text, log, API calls)."""
    client = FakeClient()
    log = []
    screen = io.StringIO()
    real_open = Path.open

    def open_file(path, *args, **kwargs):
        if path.name == "unanswered.txt":
            return FakeLog(log)
        return real_open(path, *args, **kwargs)

    genai = types.SimpleNamespace(Client=lambda: client)
    fake_modules = {
        "google": types.SimpleNamespace(genai=genai),
        "google.genai": genai,
        "dotenv": types.SimpleNamespace(load_dotenv=lambda: None),
    }

    with mock.patch.dict(sys.modules, fake_modules), \
            mock.patch.object(Path, "open", open_file), \
            mock.patch.object(sys, "argv", ["chat.py", *options]), \
            mock.patch("builtins.input", side_effect=[*notes, "quit"]), \
            contextlib.redirect_stdout(screen):
        runpy.run_path(str(CHAT), run_name="__main__")

    return screen.getvalue(), log, client.calls


def reasons(log):
    return [line[0] for line in log]


class TechnicianMode(unittest.TestCase):

    def test_solved_call_stops_asking(self):
        screen, log, calls = run_call("skrivaren strular", "det funkar nu")
        self.assertEqual(screen.count("FRÅGA UPPRINGAREN"), 1)
        self.assertIn("Löst.", screen)
        self.assertEqual(log, [])

    def test_ticket_does_not_change_memory(self):
        screen, log, calls = run_call("skrivaren strular", "ticket", "rätt skrivare vald")
        self.assertIn("UTKAST", screen)
        # The note after the ticket continues from the first note, not the ticket
        self.assertEqual(calls[2]["previous_interaction_id"], "id1")

    def test_suggestion_stays_in_memory(self):
        screen, log, calls = run_call("okänt fel", "förslag", "ticket")
        self.assertIn("EJ FRÅN EN GUIDE", screen)
        self.assertEqual(calls[2]["previous_interaction_id"], "id2")

    def test_log_has_the_problem_and_the_fix(self):
        screen, log, calls = run_call("okänt fel", "okänt, men omstart och det funkar nu")
        self.assertEqual(reasons(log), ["no_guide", "solved_no_guide"])
        self.assertEqual(log[1][3], "okänt, men omstart och det funkar nu")

    def test_none_of_these_stays_outside_the_guides(self):
        screen, log, calls = run_call("oklart fel", "3", "startade om", "oklart igen")
        self.assertEqual(screen.count("Which of these"), 1)
        # The model gets the first problem together with the next note
        self.assertEqual(calls[0]["input"], "oklart fel\nstartade om")
        self.assertEqual(reasons(log), ["none_chosen", "no_guide", "no_guide"])

    def test_new_call_clears_everything(self):
        screen, log, calls = run_call(
            "oklart fel", "3", "ny", "ticket", "oklart fel", "3",
            "ny", "skrivaren strular", "det funkar nu")
        self.assertIn("There is no call to write about yet.", screen)
        self.assertEqual(screen.count("Which of these"), 2)
        self.assertIsNone(calls[0]["previous_interaction_id"])
        self.assertNotIn("solved_no_guide", reasons(log))

        # Two calls in a row must each get their fix logged
        screen, log, calls = run_call(
            "okänt fel", "okänt, funkar nu", "ny", "okänt annat", "okänt, funkar nu")
        self.assertEqual(reasons(log).count("solved_no_guide"), 2)


class NormalMode(unittest.TestCase):

    def test_conversation_log_and_giving_up(self):
        screen, log, calls = run_call("skrivaren strular", "okänt fel", options=())
        self.assertIn("Assistant: Gör så här.", screen)
        self.assertIn("Assistant: Kontakta IT.", screen)
        self.assertNotIn("[NO_GUIDE]", screen)
        self.assertEqual(calls[1]["previous_interaction_id"], "id1")
        self.assertEqual(reasons(log), ["no_guide"])

        # "None of these" twice in normal mode ends with contacting IT support
        screen, log, calls = run_call("oklart fel", "3", "oklart igen", "3", options=())
        self.assertIn("explain the problem again", screen)
        self.assertIn("I can't help with this one", screen)
        self.assertEqual(reasons(log), ["none_chosen", "none_chosen"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
