"""The window: sends what you type to assistant.py and shows what comes back.

The page in window.html calls Api.send, which returns "blocks" of text to show.
The rules are the same as in the terminal, because both use assistant.py.
"""
from pathlib import Path
import webview
from dotenv import load_dotenv
from google import genai
from assistant import Assistant
from retrieval import load_guides

# Found next to this file, so it works from any folder
PAGE = Path(__file__).parent / "window.html"

# Words that will become buttons, so they are not sent to the model
NOT_YET = ("ticket", "ny", "förslag")


def block(text, label="", style=""):
    """One box in the conversation. The style is a class in window.html."""
    return {"label": label, "text": text, "style": style}


def view(result):
    """Turn a Result from the assistant into what the window shows."""
    kind = result.kind
    blocks = []

    if kind == "questions":
        questions = result.items
        if len(questions) > 1:
            questions = [f"{number}. {q}" for number, q in enumerate(questions, start=1)]
        blocks.append(block("\n".join(questions), "FRÅGA UPPRINGAREN", "ask"))
        blocks.append(block(result.text, "TROLIGAST"))
    elif kind == "choose":
        titles = result.items + ["Ingen av dessa"]
        choices = [f"{number}. {title}" for number, title in enumerate(titles, start=1)]
        blocks.append(block("\n".join(choices),
                            "VILKEN GUIDE PASSAR BÄST? SKRIV SIFFRAN", "ask"))
    elif kind == "bad_number":
        blocks.append(block("Skriv en av siffrorna i listan."))
    elif kind == "outside_guides":
        blocks.append(block("Ingen guide vald. Skriv fler anteckningar.", style="warning"))
    elif kind == "solved":
        blocks.append(block("Löst."))
    elif kind == "escalate":
        blocks.append(block("Det finns ingen guide för detta. Eskalera ärendet.",
                            style="warning"))
    elif kind == "unreadable":
        blocks.append(block("Kunde inte läsa svaret. Skriv en anteckning för att försöka igen.",
                            style="warning"))
    elif kind == "error":
        blocks.append(error_block(result.text))

    # The title to show at the top, or None to leave it as it is
    guide = result.guide
    if guide == "none" or kind == "outside_guides":
        guide = "ingen"

    tokens = ""
    if result.usage:
        tokens = (f"tokens in: {result.usage.total_input_tokens}, "
                  f"out: {result.usage.total_output_tokens}")

    return {"blocks": blocks, "guide": guide, "tokens": tokens}


def error_block(detail):
    return block(f"Jag kan inte svara just nu.\n(Developer note: {detail})",
                 style="warning")


def start_assistant():
    """Connect to Gemini and read the guides. This takes a few seconds."""
    load_dotenv()
    client = genai.Client()
    guides = load_guides(client)
    if not guides:
        raise RuntimeError("No guides found")
    return Assistant(client, guides, tech=True)


class Api:
    """What the page is allowed to call."""

    def __init__(self):
        # The underscore keeps it hidden from the page
        self._assistant = None

    def send(self, text):
        if text.lower() in NOT_YET:
            return {"blocks": [block("Det kommandot finns inte i fönstret än.")],
                    "guide": None, "tokens": ""}

        # The guides are read at the first note, so the window opens at once
        if self._assistant is None:
            try:
                self._assistant = start_assistant()
            except Exception as error:
                return {"blocks": [error_block(f"{type(error).__name__} {error}")],
                        "guide": None, "tokens": ""}

        return view(self._assistant.note(text))


def main():
    webview.create_window(
        "IT-support",
        html=PAGE.read_text(encoding="utf-8"),
        js_api=Api(),
        width=700,
        height=700,
        min_size=(500, 450),
        text_select=True,  # so that answers can be copied
    )
    webview.start()  # waits here until the window is closed


if __name__ == "__main__":
    main()
