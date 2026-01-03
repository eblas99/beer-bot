import discord
import json
import re
import os

TOKEN = os.environ["DISCORD_TOKEN"]
DATA_FILE = "beer_data.json"

intents = discord.Intents.default()
intents.message_content = True
client = discord.Client(intents=intents)

NUM_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10
}

# ------------------ Helpers ------------------

def load_data():
    if not os.path.exists(DATA_FILE):
        return {"users": {}, "group": {"beers": 0, "shots": 0}}
    try:
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    except json.JSONDecodeError:
        return {"users": {}, "group": {"beers": 0, "shots": 0}}

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

def plural(n, word):
    return f"{n} {word}" + ("" if n == 1 else "s")

def extract_counts(raw_msg):
    msg = raw_msg.lower()
    msg = msg.replace("beer bot", "").strip()
    remove = "remove" in msg
    beers = 0
    shots = 0

    beer_mentioned = bool(re.search(r"\bbeer\b", msg))
    shot_mentioned = bool(re.search(r"\bshot\b", msg))

    # Numeric
    beers += sum(map(int, re.findall(r"(\d+)\s*beers?", msg)))
    shots += sum(map(int, re.findall(r"(\d+)\s*shots?", msg)))

    # Words
    for w in re.findall(r"\b(one|two|three|four|five|six|seven|eight|nine|ten)\b\s*beers?", msg):
        beers += NUM_WORDS[w]
    for w in re.findall(r"\b(one|two|three|four|five|six|seven|eight|nine|ten)\b\s*shots?", msg):
        shots += NUM_WORDS[w]

    # Default to 1 if mentioned but no number
    if beer_mentioned and beers == 0:
        beers = 1
    if shot_mentioned and shots == 0:
        shots = 1

    return beers, shots, remove

# ------------------ Discord Events ------------------

@client.event
async def on_ready():
    print(f"Logged in as {client.user}")

@client.event
async def on_message(message):
    if message.author.bot:
        return

    content = message.content.lower()
    if "beer bot" not in content:
        return

    data = load_data()
    user_id = str(message.author.id)
    username = message.author.display_name

    if user_id not in data["users"]:
        data["users"][user_id] = {"name": username, "beers": 0, "shots": 0}

    # -------- SHOW TOTALS --------
    if any(cmd in content for cmd in ["show totals", "totals", "total"]):
        # Do NOT modify any counts here!
        totals_msg = []
        for u in data["users"].values():
            totals_msg.append(f"{u['name']}: {plural(u['beers'], 'beer')} and {plural(u['shots'], 'shot')}")
        group_totals = f"🏟️ Group: {plural(data['group']['beers'], 'beer')} and {plural(data['group']['shots'], 'shot')}"
        await message.channel.send("📊 " + "\n".join(totals_msg) + f"\n{group_totals}")
        return

    # -------- RESET --------
    if "reset everyone" in content:
        data = {"users": {}, "group": {"beers": 0, "shots": 0}}
        save_data(data)
        await message.channel.send("🚨 All beer and shot totals have been reset.")
        return

    # -------- ADD / REMOVE --------
    beers, shots, remove = extract_counts(content)
    if beers == 0 and shots == 0:
        await message.channel.send(
            "I didn’t catch any beers or shots.\nExample: `beer bot i had 2 beers and 1 shot`"
        )
        return

    user = data["users"][user_id]
    if remove:
        user["beers"] = max(0, user["beers"] - beers)
        user["shots"] = max(0, user["shots"] - shots)
        action = "removed"
    else:
        user["beers"] += beers
        user["shots"] += shots
        action = "added"

    # Recompute group totals
    data["group"]["beers"] = sum(u["beers"] for u in data["users"].values())
    data["group"]["shots"] = sum(u["shots"] for u in data["users"].values())

    save_data(data)

    # -------- Send Messages --------
    await message.channel.send(
        f"🍺 {username} {action} {plural(beers, 'beer')} and {plural(shots, 'shot')}.\n"
        f"Total: {plural(user['beers'], 'beer')} and {plural(user['shots'], 'shot')}."
    )

    await message.channel.send(
        f"🏟️ Group total is now {plural(data['group']['beers'], 'beer')} and {plural(data['group']['shots'], 'shot')}."
    )

# ------------------ Run ------------------

client.run(TOKEN)