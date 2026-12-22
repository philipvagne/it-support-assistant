import re

KEYWORDS = {
    "no-sound.md": [
        "sound", "audio", "hear", "speaker", "speakers", "headset",
        "ljud", "ljudet", "hör", "högtalare", "högtalarna", "hörlurar", "hörlurarna",
    ],
    "no-microphone.md": [
        "microphone", "mic", "speak", "talk", "hear me", "headset",
        "mikrofon", "mikrofonen", "micken", "pratar", "hör mig",
    ],
}


def find_guide(question):
    question = question.lower()
    scores = {}

    for filename, words in KEYWORDS.items():
        score = 0
        for word in words:
            if re.search(r"\b" + word + r"\b", question):
                score += 1
        scores[filename] = score

    return scores


def choose_guide(scores):
    best = max(scores.values())

    if best == 0:
        return "none"

    winners = [name for name, score in scores.items() if score == best]

    if len(winners) > 1:
        return "tie"

    return winners[0]


if __name__ == "__main__":
    while True:
        question = input("Question: ").strip()

        if question.lower() == "quit":
            break

        scores = find_guide(question)
        print(scores, "->", choose_guide(scores))