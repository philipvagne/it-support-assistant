# IT Support Assistant

A small Python project for learning AI engineering: an assistant that answers IT support questions using Google's Gemini API.

## Setup (Git Bash on Windows)

1. Create the virtual environment (skip if `.venv` already exists):

   ```bash
   python -m venv .venv
   ```

2. Install the dependencies:

   ```bash
   ./.venv/Scripts/python.exe -m pip install -r requirements.txt
   ```

3. Create a file named `.env` in this folder with your API key:

   ```
   GEMINI_API_KEY=your-key-here
   ```

   `.env` is listed in `.gitignore`, so it won't be committed. Never share this key.

## Running

Once you've written `ask.py`:

```bash
./.venv/Scripts/python.exe ask.py
```
