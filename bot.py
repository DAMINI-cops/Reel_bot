import time, random, os, json, re
from pathlib import Path
from instagrapi import Client
from instagrapi.exceptions import LoginRequired, TwoFactorRequired
from google import genai
from dotenv import load_dotenv

load_dotenv()

model = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

EMOJI_MAP = {
    "funny":     "😂",
    "wholesome": "🥰",
    "fire":      "🔥",
    "sad":       "😢",
    "relatable": "😭",
    "wow":       "😮",
    "love":      "❤️",
    "hype":      "👏",
    "cringe":    "😬",
    "cool":      "😎"
}

ALREADY_REACTED_FILE = "reacted.json"

def load_reacted():
    if Path(ALREADY_REACTED_FILE).exists():
        with open(ALREADY_REACTED_FILE) as f:
            return set(json.load(f))
    return set()

def save_reacted(reacted_set):
    with open(ALREADY_REACTED_FILE, "w") as f:
        json.dump(list(reacted_set), f)

def human_delay(min_s=10, max_s=30):
    delay = random.uniform(min_s, max_s)
    print(f"  Waiting {delay:.1f}s...")
    time.sleep(delay)

def analyze_reel(caption, song, comments):
    try:
        prompt = f"""Analyze this Instagram reel. Reply with exactly ONE word from this list:
funny, wholesome, fire, sad, relatable, wow, love, hype, cringe, cool

Caption: {caption or 'none'}
Song: {song or 'none'}
Comments: {comments or 'none'}

One word only, nothing else."""
        response = model.models.generate_content(model="gemini-2.0-flash", contents=prompt)
        vibe = response.text.strip().lower()
        for key in EMOJI_MAP:
            if key in vibe:
                vibe = key
                break
        emoji = EMOJI_MAP.get(vibe, "🔥")
        print(f"  Vibe detected: {vibe} → {emoji}")
        return emoji
    except Exception as e:
        print(f"  AI error: {e}, defaulting to 🔥")
        return "🔥"

def get_media_id_from_xma(msg):
    try:
        raw = str(msg.__dict__)
        match = re.search(r'media_igid["\']?\s*:\s*["\']?(\d+)', raw)
        if match:
            return match.group(1)
    except:
        pass
    return None

def get_reel_context(cl, media_id):
    try:
        info = cl.media_info(media_id)
        caption = info.caption_text or ""
        song = ""
        try:
            song = (info.music_metadata.music_info.music_asset_info.display_artist
                    + " - " +
                    info.music_metadata.music_info.music_asset_info.title)
        except:
            pass
        comments = ""
        try:
            raw = cl.media_comments(media_id, amount=5)
            comments = " | ".join([c.text for c in raw])
        except:
            pass
        return caption, song, comments
    except Exception as e:
        print(f"  Could not fetch reel info: {e}")
        return "", "", ""

def login(cl):
    username = os.getenv("INSTAGRAM_USERNAME")
    password = os.getenv("INSTAGRAM_PASSWORD")
    session_file = "session.json"

    if Path(session_file).exists():
        print("Loading saved session...")
        try:
            cl.load_settings(session_file)
            cl.login(username, password)
            cl.dump_settings(session_file)
            print("Session restored.")
            return
        except LoginRequired:
            print("Session expired, logging in fresh...")

    try:
        cl.login(username, password)
    except TwoFactorRequired:
        code = input("Enter your Instagram 2FA code: ").strip()
        cl.login(username, password, verification_code=code)

    cl.dump_settings(session_file)
    print("Logged in and session saved.")

def run():
    cl = Client()
    cl.delay_range = [8, 20]

    login(cl)

    reacted = load_reacted()
    print(f"\nPreviously reacted to {len(reacted)} reels. Scanning DMs...\n")

    threads = cl.direct_threads(amount=20)
    count = 0

    for thread in threads:
        if count >= 15:
            print("Reached 15 reactions for this run. Stopping safely.")
            break

        try:
            messages = cl.direct_messages(thread.id, amount=40)
        except Exception as e:
            print(f"Could not read thread: {e}")
            continue

        for msg in messages:
            if count >= 15:
                break

            if msg.item_type not in ["clip", "xma_clip"]:
                continue
            if str(msg.user_id) == str(cl.user_id):
                continue

            # get media id
            media_id = None
            if msg.item_type == "xma_clip":
                media_id = get_media_id_from_xma(msg)
            else:
                try:
                    media_id = str(msg.clip.pk)
                except:
                    pass

            if not media_id:
                print("  Could not extract media ID, skipping.")
                continue

            if media_id in reacted:
                print(f"  Already reacted to {media_id}, skipping.")
                continue

            print(f"\nReel found: {media_id}")
            caption, song, comments = get_reel_context(cl, media_id)
            emoji = analyze_reel(caption, song, comments)

            try:
                cl.media_like(media_id)
                reacted.add(media_id)
                save_reacted(reacted)
                count += 1
                print(f"  Reacted with {emoji} ✓ ({count}/15 this run)")
                human_delay(12, 35)
            except Exception as e:
                print(f"  Could not react: {e}")

        human_delay(5, 12)

    print(f"\nDone. Reacted to {count} new reels this run.")

if __name__ == "__main__":
    run()