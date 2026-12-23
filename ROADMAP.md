# Roadmap

## Goal
An IT support assistant that is good enough to show on my CV and portfolio. It's also how I'm learning AI engineering.

## To do, before it goes on the CV
- [x] At least 5 guides, preferably more (candidates: forgotten password, no network, Teams)
- [x] A larger test set, with new sentences for each guide that the settings weren't tuned on
- [x] An automatic test of how chat.py chooses a guide
- [ ] A web interface I can link to, with the API key kept on the server and a limit on messages
- [ ] Add it to my CV and portfolio
- [ ] Try "guide for facts, model decides the order" and compare it with the current version

## Before it could be a live service
- [ ] Group and count unanswered questions, to see which problems come up most
- [ ] Hand over to a person when the assistant can't help
- [ ] Privacy for the log: tell users it's saved, delete old entries, limit who can read it (GDPR)

## Decisions so far
- The assistant gives one step at a time and uses the user's answers to choose the next one
- If the best embedding score is below 0.70, it asks the user to choose a guide or "None of these"
- The 0.70 limit is a starting value, to check again when guides are added
- Keyword matching stays as a baseline for comparison
- Guides only contain steps I've checked myself
- Teams and other apps will be added later

## Open problems
- A quiet or noisy microphone isn't handled well: the assistant goes back to the basic checks
- Editing a guide can change which guide gets picked, so run tests.score_new after every guide change
- Embedding only the title and symptoms scored worse (6 direct, 3 asked, 1 wrong), so it was undone
- Adding a "skip steps" paragraph to the microphone guide made one sound sentence pick the wrong guide, so it was undone

## How I want to work
- Small steps, one change at a time, tested before and after
- I want to read and understand all code before committing it
- Low API budget: use the free key, and never enter personal data
