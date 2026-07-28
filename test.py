import os
from instagrapi import Client
from dotenv import load_dotenv

load_dotenv()

cl = Client()
cl.load_settings("session.json")
cl.login(os.getenv("INSTAGRAM_USERNAME"), os.getenv("INSTAGRAM_PASSWORD"))

threads = cl.direct_threads(amount=5)
for thread in threads:
    messages = cl.direct_messages(thread.id, amount=20)
    for msg in messages:
        if msg.item_type == "xma_clip":
            print("=== XMA CLIP FOUND ===")
            print(dir(msg))
            print("---")
            print(msg.__dict__)
            print("======================")
            break