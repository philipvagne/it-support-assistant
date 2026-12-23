# IT Support Assistant

A small IT support assistant that I'm building to learn AI engineering. It uses Google's Gemini API to answer questions from short support guides.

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

Type `quit` to leave `chat.py` or `experiments/find_guide.py`. `find_guide.py` doesn't call the API.

## How chat.py works

There are five guides: no sound, no microphone, forgotten password, no internet and printer problems.

1. At startup it makes an embedding (a list of numbers describing the meaning) of each guide.
2. It compares your question with each guide and picks the closest one.
3. If the score is below 0.70, it asks you to choose between the two closest guides, or "None of these".
4. It keeps that guide for the whole chat and sends it to Gemini with each message.
5. It remembers the conversation through `previous_interaction_id`, until you quit.

The model is instructed to:

- give one step at a time and only use the guide
- never ask for passwords or codes
- reply in the language you write in

These are instructions to the model, not guarantees.

## Tests

These two test keyword matching only. They are free, since they don't call the API:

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

`tests/test_new.py` holds 28 sentences for testing how a guide is chosen. This scores them with the same code `chat.py` uses, and counts each as direct, asked or wrong. It calls the API:

```bash
python -m tests.score_new
```

[tests/tests.md](tests/tests.md) is a manual test list for `experiments/ask.py`.

## What I learned

On `tests/test_hard.py`, when there were only the sound and microphone guides:

- Keywords found the right guide in 0 of 5 real problems. They passed 1 of 6 overall, and that one was an unrelated question (a printer).
- Embeddings ranked the right guide first in all 5.
- No score limit could cleanly separate the unrelated question, so the assistant asks when unsure.

Latest recorded result from `python -m tests.score_new`, on the first 22 sentences in `tests/test_new.py`:

- 20 went directly to the right guide.
- 2 unrelated ones asked the user.
- 0 were wrong.

Six near-miss sentences added after that are not in this result.

## Known limitations

- The test set is small.
- The score only measures which guide is chosen, not how good the answers are.
- Each chat uses one guide. Restart `chat.py` for a different problem.
- Some guide steps couldn't be fully checked.

## Privacy

Don't type personal data, such as names, passwords or ID numbers. Your questions are sent to Google.

`chat.py` saves questions it couldn't answer to `unanswered.txt` on the computer running it. The file is ignored by Git. Long numbers are hidden, but names, passwords and email addresses are saved as typed.
