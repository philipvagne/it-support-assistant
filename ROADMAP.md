# Roadmap

## Goal
An assistant that helps an IT support technician during a call. The current end-user chat stays as a second mode. It's also how I'm learning AI engineering, and I want to show it on my CV and portfolio.

Target: a first showable version in about two weeks (from 23 December 2026). Quality matters more than the date.

## Phases

### 1. Technician mode
- [ ] Suggest questions to ask the caller
- [ ] Suggest likely causes
- [ ] Give the steps to try
- [ ] Say when to escalate
- [ ] Show which guide the answer came from
- [ ] Later: try Google Search grounding so suggestions come with sources, after checking the cost

### 2. Ticket note
- [ ] Draft the problem
- [ ] Draft what was tried and the result
- [ ] The technician reviews and approves it before it is sent or copied

### 3. Content
- [ ] Windows and Microsoft 365 guides: Outlook, Teams, two-step login, slow computer
- [ ] Active Directory tasks, tested in a practice lab
- [ ] Note the official source for each guide

### 4. Tests
- [ ] Test the quality of answers, not only guide choice

### 5. Interface
- [ ] A web page in its own window, using pywebview
- [ ] Possibly online later, with the API key kept on the server and a limit on messages

### 6. Showcase
- [ ] README
- [ ] Screenshots
- [ ] Demo video
- [ ] CV and portfolio

## Before it could be a live service
- [ ] Group and count unanswered questions, to see which problems come up most
- [ ] Hand over to a person when the assistant can't help
- [ ] Privacy for the log: tell users it's saved, delete old entries, limit who can read it (GDPR)

## Rules
- Guides only contain checked steps
- Never enter a caller's personal data

## Decisions so far
- In the end-user chat, the assistant gives one step at a time and uses the user's answers to choose the next one
- If the best embedding score is below 0.70, it asks the user to choose a guide or "None of these"
- The 0.70 limit is a starting value, to check again when guides are added
- Keyword matching stays as a baseline for comparison

## Open problems
- Some steps in the current guides couldn't be fully checked
- Editing a guide can change which guide gets picked, so run tests.score_new after every guide change
- Embedding only the title and symptoms scored worse (6 direct, 3 asked, 1 wrong), so it was undone
- Adding a "skip steps" paragraph to the microphone guide made one sound sentence pick the wrong guide, so it was undone

## How I want to work
- Small steps, one change at a time, tested before and after
- I want to read and understand all code before committing it
- Low API budget: use the free key
