from experiments.find_guide import find_guide, choose_guide

TESTS = [
    ("My microphone doesn't work", "no-microphone.md"),
    ("I have no sound", "no-sound.md"),
    ("Others can't hear me", "tie"),
    ("My headset is broken", "tie"),
    ("I can't open Microsoft Word", "none"),
    ("My speakers are silent", "no-sound.md"),
    ("Mikrofonen funkar inte", "no-microphone.md"),
    ("Ingen hör mig", "tie"),
]

passed = 0

for question, expected in TESTS:
    result = choose_guide(find_guide(question))

    if result == expected:
        passed += 1
        print("PASS:", question)
    else:
        print("FAIL:", question, "| expected", expected, "| got", result)

print(f"{passed} of {len(TESTS)} passed")