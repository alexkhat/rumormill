# Forces the give-up path: the AI is wrong 3 times in a row - no API calls

import ai_client as ac

trader = {"name": "Tess", "cash": 1000, "shares": 0}
price = 100
prompt = ac.build_prompt(trader, price)

bad_reply = '{"action": "Buy", "amount": 3}'
_, error = ac.parse_decision(bad_reply)

first_messages = [{"role": "user", "content": prompt}]
retry = ac.retry_messages(prompt, bad_reply, error)  # same bad reply, so both retries look the same

ac.replay_mode = True
ac.replay_queue.extend([
    {"trader": "Tess", "messages": first_messages, "reply": bad_reply},
    {"trader": "Tess", "messages": retry, "reply": bad_reply},
    {"trader": "Tess", "messages": retry, "reply": bad_reply},
])

result = ac.ai_decide(trader, price)
print("Result:", result)

assert result == ("hold", 0), "AI should give up and hold after 3 invalid replies"
assert len(ac.replay_queue) == 0, "every recorded reply should be used"
print("TEST PASSED: gave up safely after 3 invalid replies")