# Sends one real retry message (the new single-message shape) to IFM

import os
import ai_client as ac

trader = {"name": "Tess", "cash": 1000, "shares": 0}
prompt = ac.build_prompt(trader, 100)
bad_reply = '{"action": "Buy", "amount": 3}'
_, error = ac.parse_decision(bad_reply)

messages = ac.retry_messages(prompt, bad_reply, error)
print("SENDING:\n" + messages[0]["content"] + "\n")
response = ac.get_client().chat.completions.create(model=os.getenv("IFM_MODEL"), messages=messages)
print("IFM REPLIED:", response.choices[0].IFM_MODELmessage.content.strip())