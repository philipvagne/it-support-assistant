from experiments.find_guide import find_guide, choose_guide

HARD_TESTS = [
    ("Everything on my computer is completely silent", "no-sound.md"),
    ("My colleagues say I'm just moving my lips in meetings", "no-microphone.md"),
    ("Videon spelas men det är helt tyst", "no-sound.md"),
    ("Kollegorna säger att jag är helt tyst i mötet", "no-microphone.md"),
    ("My headphones are dead", "no-sound.md"),
    ("The printer won't print anything", "none"),
]

if __name__ == "__main__":
    passed = 0

    for question, expected in HARD_TESTS:
        result = choose_guide(find_guide(question))

        if result == expected:
            passed += 1
            print("PASS:", question)
        else:
            print("FAIL:", question, "| expected", expected, "| got", result)

    print(f"{passed} of {len(HARD_TESTS)} passed")