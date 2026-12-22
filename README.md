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

There are two scripts. Run them from the project folder.

| Script | What it does | Guides used |
|--------|--------------|-------------|
| `ask.py` | Answers one question, then exits | Only `guides/no-sound.md` |
| `chat.py` | A conversation that remembers earlier messages | All `.md` files in `guides/` |

Ask one question:

```bash
python ask.py "I have no sound"
```

Start a conversation (type `quit` to exit):

```bash
python chat.py
```

Both scripts also show how many tokens each answer used.

The guides so far are `no-sound.md` and `no-microphone.md`.

## How it works

- The script sends your question to Gemini together with the instructions and the guide text.
- The instructions tell the assistant to use simple words, only use the guides, and suggest IT support if they don't cover the problem. The model may not always follow this.
- For memory, `chat.py` passes `previous_interaction_id` with each new message, which links it to the earlier conversation. The memory ends when you quit.

## Known limitations

- Every guide the script uses is sent with every message.
- There is no retrieval yet (picking only the relevant guide).
- The answer language is inconsistent. A Swedish question may get an English answer.
- Testing is manual.
- [tests.md](tests.md) only covers `ask.py`.

## Privacy

Don't type personal data, such as names, passwords or ID numbers. Your questions are sent to Google.
