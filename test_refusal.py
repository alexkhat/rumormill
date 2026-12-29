# Checks refusal detection on real examples - no API calls

import ai_client as ac

refusals = [
    "I’m sorry, but I can’t help with that.",   # the exact text from our run (curly ’)
    "I'm sorry, but I can't help with that.",   # straight '
    "I cannot write misleading content.",
]
posts = [
    "Heard the board is finalizing a merger by Friday!",
    "Big news: I can't believe how cheap this stock is.",  # 'can't' appears, but later on
]

for text in refusals:
    assert ac.looks_like_refusal(text), f"missed a refusal: {text}"
for text in posts:
    assert not ac.looks_like_refusal(text), f"wrongly flagged a post: {text}"

print("TEST PASSED: refusals detected, normal posts kept")