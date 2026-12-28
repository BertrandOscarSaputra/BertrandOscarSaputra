import json
import os
import random
import re

STATE_FILE = ".github/boss_state.json"
README_FILE = "README.md"
REPO = os.environ.get("GITHUB_REPOSITORY", "BertrandOscarSaputra/BertrandOscarSaputra")
ISSUE_TITLE = os.environ.get("ISSUE_TITLE", "").strip().lower()
ACTOR = os.environ.get("ISSUE_ACTOR", "challenger")

DEFAULT_STATE = {
    "boss_name": "Cyber-Frieza",
    "boss_hp": 100,
    "boss_max": 100,
    "player_hp": 100,
    "player_max": 100,
    "shield": False,
    "kills": 0,
    "log": [
        "A wild **Cyber-Frieza** appeared! Pick a move to start the fight."
    ],
}

def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return DEFAULT_STATE.copy()

def save_state(state):
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)

def hp_bar(current, maximum, full_char, empty_char="⬜", length=10):
    ratio = max(0, min(1, current / maximum))
    filled = round(ratio * length)
    return (full_char * filled) + (empty_char * (length - filled))

def render_block(state):
    boss_bar = hp_bar(state["boss_hp"], state["boss_max"], "🟥")
    player_bar = hp_bar(state["player_hp"], state["player_max"], "🟩")
    base = f"https://github.com/{REPO}/issues/new"

    def move_link(label, move):
        return f"[{label}]({base}?title=boss%7C{move}&body=Just+click+Submit+to+execute+your+move!)"

    log_lines = "\n".join(f"> {line}" for line in state["log"][-4:])

    return f"""<!-- BOSS-START -->
| **👾 {state['boss_name']}** *(K.O.s: {state['kills']})* | **⚔️ Challengers** |
| :---: | :---: |
| {boss_bar} `{state['boss_hp']}/{state['boss_max']}` | {player_bar} `{state['player_hp']}/{state['player_max']}` |

**Choose your move:**  
{move_link("👊 Punch (12-18)", "punch")} &nbsp;|&nbsp; {move_link("⚡ Hadouken (0 or 32)", "hadouken")} &nbsp;|&nbsp; {move_link("🛡️ Block", "block")} &nbsp;|&nbsp; {move_link("💚 Heal (+25)", "heal")}

**Battle Log:**
{log_lines}
<!-- BOSS-END -->"""

def process_turn(state, move):
    turn_msg = ""

    # Player turn
    if move == "punch":
        dmg = random.randint(12, 18)
        state["boss_hp"] = max(0, state["boss_hp"] - dmg)
        turn_msg = f"**@{ACTOR}** used **Punch** for `{dmg}` dmg!"
    elif move == "hadouken":
        if random.random() < 0.70:
            dmg = 32
            state["boss_hp"] = max(0, state["boss_hp"] - dmg)
            turn_msg = f"**@{ACTOR}** landed a **⚡ Hadouken** for `{dmg}` dmg!"
        else:
            turn_msg = f"**@{ACTOR}** fired a **⚡ Hadouken**, but it missed!"
    elif move == "block":
        state["shield"] = True
        turn_msg = f"**@{ACTOR}** raised a **🛡️ Shield** for the next hit!"
    elif move == "heal":
        heal = 25
        state["player_hp"] = min(state["player_max"], state["player_hp"] + heal)
        turn_msg = f"**@{ACTOR}** used **💚 Heal** and restored `{heal}` HP!"
    else:
        return None

    # Check boss defeat
    if state["boss_hp"] <= 0:
        state["kills"] += 1
        state["boss_hp"] = state["boss_max"]
        state["player_hp"] = state["player_max"]
        state["shield"] = False
        state["log"].append(turn_msg)
        state["log"].append(f"🏆 **K.O.!** @{ACTOR} defeated {state['boss_name']}! A new challenger approaches...")
        return state

    # Boss counterattack
    boss_dmg = random.randint(8, 16)
    if state["shield"]:
        boss_dmg = boss_dmg // 3
        state["shield"] = False
        turn_msg += f" Boss hit for `{boss_dmg}` (blocked!)."
    else:
        turn_msg += f" Boss countered for `{boss_dmg}`!"

    state["player_hp"] = max(0, state["player_hp"] - boss_dmg)
    state["log"].append(turn_msg)

    # Check player defeat
    if state["player_hp"] <= 0:
        state["player_hp"] = state["player_max"]
        state["boss_hp"] = state["boss_max"]
        state["shield"] = False
        state["log"].append("💀 **Challengers fell!** HP restored — rematch started!")

    state["log"] = state["log"][-6:]
    return state

def update_readme(state):
    with open(README_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    new_block = render_block(state)
    updated = re.sub(
        r"<!-- BOSS-START -->.*?<!-- BOSS-END -->",
        new_block,
        content,
        flags=re.DOTALL,
    )
    with open(README_FILE, "w", encoding="utf-8") as f:
        f.write(updated)

def main():
    if not ISSUE_TITLE.startswith("boss|"):
        return
    move = ISSUE_TITLE.split("|", 1)[1].strip()
    state = load_state()
    new_state = process_turn(state, move)
    if new_state is None:
        return
    save_state(new_state)
    update_readme(new_state)

if __name__ == "__main__":
    main()
