# Roadmap

## Goal
An IT support assistant that is good enough to show on my CV and portfolio. It's also how I'm learning AI engineering.

## To do, before it goes on the CV
- [ ] At least 5 guides, preferably more (candidates: forgotten password, no network, Teams)
- [ ] A larger test set, with new sentences for each guide that the settings weren't tuned on
- [ ] An automatic test of how chat.py chooses a guide
- [ ] A web interface I can link to, with the API key kept on the server and a limit on messages
- [ ] Add it to my CV and portfolio

## Decisions so far
- The assistant gives one step at a time and uses the user's answers to choose the next one
- If the best embedding score is below 0.70, it asks the user to choose a guide or "None of these"
- The 0.70 limit is a starting value, to check again when guides are added
- Keyword matching stays as a baseline for comparison
- Guides only contain steps I've checked myself
- Teams and other apps will be added later

## How I want to work
- Small steps, one change at a time, tested before and after
- I want to read and understand all code before committing it
- Low API budget: use the free key, and never enter personal data
