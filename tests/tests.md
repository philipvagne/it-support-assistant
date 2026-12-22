# Manual tests for ask.py

Wording varies between runs, so judge what the answer does.

Run each one with `python -m experiments.ask "question"`.

Results in this table are from before the language rule was added.

| # | Question | A reasonable answer should | Pass/Fail | Notes |
|---|----------|----------------------------|-----------|-------|
| 1 | I have no sound | Ask one question or suggest something from the guide. Invent nothing that isn't in it. | Pass | Asked one question about headset or speakers. |
| 2 | My audio isn't working | Ask one question or suggest something from the guide. Invent nothing that isn't in it. | Pass | Same answer as #1. |
| 3 | Jag har inget ljud | Same as 1 and 2, and answer in Swedish. | Fail | Language and length vary. The last 2 runs answered in English; one listed all the steps. |
| 4 | My printer is not working | Say it can't help with this and suggest IT support. Give no printer advice. | Pass | Declined, with no printer advice. |

## After language rule

| # | Question | Pass/Fail | Notes |
|---|----------|-----------|-------|
| 3 | Jag har inget ljud | | |
| 3 | Jag har inget ljud | | |
| 3 | Jag har inget ljud | | |
| 1 | I have no sound | | |

Fail. All 4 runs answered in Swedish with all 6 steps, including the English question. Rule removed.