# Forces the give-up path: the AI is wrong 3 times in a row - no API calls

import ai_client as ac

trader = {"name": "Tess", "cash": 1000, "shares": 0}
price = 100
bad_reply = '{"action": "Buy", "amount": 3}'
_, error = ac.parse_decision(bad_reply)

# Each attempt's conversation = the previous one + the bad reply + our feedback
messages_1 = [{"role": "user", "content": ac.build_prompt(trader, price)}]
messages_2 = messages_1 + [
    {"role": "assistant", "content": bad_reply},
    {"role": "user", "content": ac.feedback_message(error)},
]
messages_3 = messages_2 + [
    {"role": "assistant", "content": bad_reply},
    {"role": "user", "content": ac.feedback_message(error)},
]

# Pretend these were recorded from a real AI that never gets it right
ac.replay_mode = True
ac.replay_queue.extend([
    {"trader": "Tess", "messages": messages_1, "reply": bad_reply},
    {"trader": "Tess", "messages": messages_2, "reply": bad_reply},
    {"trader": "Tess", "messages": messages_3, "reply": bad_reply},
])

result = ac.ai_decide(trader, price)
print("Result:", result)

assert result == ("hold", 0), "AI should give up and hold after 3 invalid replies"
assert len(ac.replay_queue) == 0, "every recorded reply should be used"
print("TEST PASSED: gave up safely after 3 invalid replies")