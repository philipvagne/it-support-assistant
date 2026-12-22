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
| `ask.py` | Answers one question using only `guides/no-sound.md`, then exits |
| `chat.py` | A conversation that picks a guide from `guides/` |
| `find_guide.py` | The earlier keyword version, kept as a baseline. `chat.py` doesn't use it |

```bash
python ask.py "I have no sound"
```

```bash
python chat.py
```

```bash
python find_guide.py
```

Type `quit` to leave `chat.py` or `find_guide.py`. `find_guide.py` doesn't call the API.

## How chat.py works

1. At startup it makes an embedding (a list of numbers describing the meaning) of each guide.
2. It compares your question with each guide and picks the closest one.
3. If the score is below 0.70, it asks you to choose between the two closest guides, or "None of these".
4. It keeps that guide for the whole chat and sends it to Gemini with each message.
5. It remembers the conversation through `previous_interaction_id`, until you quit.

The model is told to give one step at a time and to only use the guide. It may not always follow this.

## Tests

These two test keyword matching only. They are free, since they don't call the API:

```bash
python test_find_guide.py
```

```bash
python test_hard.py
```

This one prints embedding scores for the `test_hard.py` sentences. It calls the API:

```bash
python embed_guide.py
```

[tests.md](tests.md) is a manual test list for `ask.py`.

## What I learned

On `test_hard.py`:

- Keywords found the right guide in 0 of 5 real problems. They passed 1 of 6 overall, and that one was an unrelated question (a printer).
- Embeddings ranked the right guide first in all 5.
- No score limit could cleanly separate the unrelated question, so the assistant asks when unsure.

## Known limitations

- There are only two guides: no sound and no microphone.
- The test set is very small.
- The 0.70 limit was chosen from the same six sentences in `test_hard.py`.
- There is no automatic test of `chat.py`.
- Each chat uses one guide. Restart `chat.py` for a different problem.
- The answer language is inconsistent.

## Privacy

Don't type personal data, such as names, passwords or ID numbers. Your questions are sent to Google.
