# IT Support Assistant

A small IT support assistant that I'm building to learn AI engineering. It uses Google's Gemini API to help with computer problems, one step at a time, using five short guides. It can help a user directly, or help a support technician during a call ([technician mode](#technician-mode)). The guides:

- No sound
- No microphone
- Forgotten password
- No internet
- Printer problems

## Setup (Git Bash on Windows)

Run these commands in the project folder.

1. Create the virtual environment (skip if `.venv` already exists):

   ```bash
   python -m venv .venv
   ```

2. Activate it. Do this in every new terminal. You should see `(.venv)`.

   ```bash
   source .venv/Scripts/activate
   ```

3. Install the dependencies:

   ```bash
   python -m pip install -r requirements.txt
   ```

4. Create a file named `.env` in the project folder with your API key:

   ```
   GEMINI_API_KEY=your-key-here
   ```

   `.env` is listed in `.gitignore`, so it won't be committed. Never share this key.

## Running

Run the scripts from the project folder.

| Script | What it does |
|--------|--------------|
| `experiments/ask.py` | Answers one question using only `guides/no-sound.md`, then exits |
| `chat.py` | A conversation that picks a guide from `guides/` |
| `experiments/find_guide.py` | The earlier keyword version, kept as a baseline. `chat.py` doesn't use it |

```bash
python -m experiments.ask "I have no sound"
```

```bash
python chat.py
```

```bash
python -m experiments.find_guide
```

Type `quit` to leave `chat.py` or `experiments/find_guide.py`. `find_guide.py` only knows the sound and microphone guides, and doesn't call the API.

### Comparing without guides

```bash
python chat.py --no-guide
```

This is an experiment mode for comparing answers with and without guides. It picks no guide and logs nothing. The model gets a shorter set of instructions of its own, so a difference in the answers may not come from the guide alone.

## How the code is split

| File | What it does |
|------|--------------|
| `chat.py` | The terminal: reads what you type and shows the result |
| `assistant.py` | The decisions: what happens with a note, what is remembered and what is logged |
| `retrieval.py` | Reads the guides and picks the closest one |
| `app.py` | The window: sends your note to `assistant.py` and prepares what to show |
| `window.html` | The window's layout and style, and the script that draws the conversation |

`assistant.py` doesn't read input or show answers. It returns a result, so that another interface, such as a window, can use the same rules.

## The window (in progress)

```bash
python app.py
```

The window runs technician mode. Type a note and press Enter or `Skicka`. Your notes, the questions to ask (`FRÅGA UPPRINGAREN`) and the likely cause (`TROLIGAST`) are shown as separate blocks, with the guide's name at the top. When it is unsure which guide fits, type the number from the list. It uses the same rules and log as `chat.py`, and calls the API in the same way. The guides are read at your first note, so that one takes longer.

Not in the window yet: `Ticket`, `Nytt samtal` and `förslag`. To start a new call, close the window and open it again, or use `python chat.py --tech` for all the commands.

## How it works

This describes the normal mode.

1. At startup it makes an embedding (a list of numbers describing the meaning) of each guide.
2. It compares your question with each guide and picks the closest one.
3. If the score is below 0.70, it asks you to choose between the two closest guides, or "None of these". The second time you pick "None of these", it tells you to contact IT support.
4. It keeps that guide for the whole chat and sends it to Gemini with each message.
5. It remembers the conversation through `previous_interaction_id`, until you quit.

The model is instructed to:

- give one step at a time and only use the guide
- say so if the guide doesn't cover your problem, and suggest IT support
- never ask for passwords or codes
- reply in the language you write in

These are instructions to the model, not guarantees.

## Technician mode

```bash
python chat.py --tech
```

For an IT support technician on a call, typing short notes about what the caller says. It picks a guide in the same way and remembers the call.

| You type | What happens |
|----------|--------------|
| A short note | Questions to ask and the likely cause |
| `förslag` | General advice, only right after it is offered |
| `ticket` | A draft ticket note about the call |
| `ny` | Starts a new call |
| `quit` | Exits |

- The model returns structured data, and the code lays it out in Swedish: one to three questions to ask the caller (`FRÅGA UPPRINGAREN`) and the most likely cause and what to try (`TROLIGAST`).
- When your note says the problem is fixed, it shows `Löst` and stops asking questions.
- If the model says the guide doesn't cover the problem, it tells you to escalate.
- When there is no guide, or you pick "None of these", you can type `förslag` right away for general advice. It starts with a warning that it is **not from a guide**, so check it before you say it. The advice stays in the call's memory.
- After "None of these" the call stays outside the guides: later notes don't show the guide list again, and you get no questions to read out. Type `ny` to start over.
- Type `ny` to start a new call. This clears the memory and the chosen guide.

### Ticket note

`ticket` drafts a note in Swedish with the problem, what was tested, the result and the next step. It is marked as a draft to check before sending. Nothing is sent or saved.

The model is told to count only what you typed as facts, to leave out names and ID numbers, and to mark the result as unknown unless you said how it went. These are instructions, not guarantees, so read the note before you use it.

## Log of unanswered questions

The assistant adds a line to `unanswered.txt` when:

- you pick "None of these" (`none_chosen`),
- the model says there is no guide for it (`no_guide`). In normal mode it marks its reply with `[NO_GUIDE]`, which is removed before you see it, or
- in technician mode, a call that went outside the guides gets solved (`solved_no_guide`). The line holds your note about the fix, to help write a new guide. It is logged once per call.

Each line has the date and time, the reason, the guide (if any), your first message and your latest message. For "None of these", the latest one is the description that led to the list.

## Tests

This tests the conversation: in technician mode the memory, the log and what happens when a call is solved or has no guide, and in normal mode the replies, the log and giving up. It uses a fake Gemini client, so it needs no API key and costs nothing. It checks what the code does with an answer, not how good Gemini's answers are:

```bash
python -m tests.test_chat
```

The next two test keyword matching only. They don't call the API:

```bash
python -m tests.test_find_guide
```

```bash
python -m tests.test_hard
```

This one prints embedding scores for the `tests/test_hard.py` sentences. It calls the API:

```bash
python -m experiments.embed_guide
```

`tests/test_new.py` holds 41 sentences for testing how a guide is chosen. This scores them with the same code `chat.py` uses, and counts each as direct, asked or wrong. It calls the API:

```bash
python -m tests.score_new
```

[tests/tests.md](tests/tests.md) is a manual test list for `experiments/ask.py`. Running those questions calls the API.

## What I learned

On `tests/test_hard.py`, when there were only the sound and microphone guides:

- Keywords found the right guide in 0 of 5 real problems. They passed 1 of 6 overall, and that one was an unrelated question (a printer).
- Embeddings ranked the right guide first in all 5.
- No score limit could cleanly separate the unrelated question, so the assistant asks when unsure.

Latest result from `python -m tests.score_new`, on 41 sentences:

- 33 went directly to the right guide.
- 8 asked the user to choose. 7 of them are unrelated problems.
- 0 were wrong.

This measures guide choice only. Not all the sentences are unseen: some have influenced the guides, and one was relabelled from unrelated to printer after the printer guide was extended.

## Known limitations

- The test set is small, and not all of it is unseen.
- The score doesn't measure how good the answers are.
- The 0.70 limit was chosen early on, from six sentences.
- The automatic tests of the conversation use a fake model, so they don't show how good Gemini's answers are.
- The window has no automatic tests.
- Whether a problem is solved, or covered by a guide, is the model's judgement.
- Each chat or call uses one guide. For a different problem, restart `chat.py`, or type `ny` in technician mode.
- Some guide steps couldn't be fully checked.

## Privacy

Don't type personal data, such as names, passwords or ID numbers. Your questions and call notes are sent to Google.

The log of unanswered questions stays in `unanswered.txt` on the computer running `chat.py`. The file is ignored by Git. Numbers with six or more digits (hyphens allowed) are hidden, but names, passwords and email addresses are saved as typed.
