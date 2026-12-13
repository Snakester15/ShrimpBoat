import discord
from discord.ext import commands
import re
import csv
import io
import json
import os
from typing import Any, Dict, Optional
import traceback

#import settings
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(BASE_DIR, "config.json"), "r") as f:
    config = json.load(f)
#settings loaded from config.json
TOKEN = config["token"]
PREFIX = config.get("prefix", "^")
DB_FILE = os.path.join(BASE_DIR, config.get("db_file", "krillion_db.json"))
ERROR_DM_IDS = [int(uid) for uid in config.get("error_dm_ids", [])]
ADMIN_IDS = [int(uid) for uid in config.get("admin_ids", [])]

# Set up intents
intents = discord.Intents.default()
intents.message_content = True
intents.reactions = True

# Disable the default help command
bot = commands.Bot(command_prefix=PREFIX, intents=intents, help_command=None)

# --- BOT CONFIGURATION ---
VERSION_FILE = os.path.join(BASE_DIR, "VERSION")
if os.path.exists(VERSION_FILE):
    with open(VERSION_FILE, "r") as f:
        BOT_VERSION = f.read().strip()
else:
    BOT_VERSION = "0.0.0"

EMOJIS = {
    "🌟": "One in a Krillion",
    "🏮": "Deep Cut",
    "🦑": "Rare",
    "🐟": "Schooler",
    "🤡": "Too Clever",
    "🫧": "Plankton",
    "⬛": "No Answer"
}



# --- DATABASE HANDLING ---
def load_db() -> Dict[str, Any]:
    if os.path.exists(DB_FILE):
        with open(DB_FILE, "r") as f:
            return json.load(f)
    return {"_metadata": {"version": BOT_VERSION}}

def save_db():
    with open(DB_FILE, "w") as f:
        json.dump(db, f, indent=4)

db = load_db()
needs_version_warning = False



# Helper function to get the current state of ranks and titles
def get_leaderboard_state():
    ranks = {}
    over_thinker_id = None  
    slowest_captain_id = None
    
    max_clever = 0
    max_slow = 0
    
    stats = []
    for uid, data in db.items():
        if uid == "_metadata": continue
        scores = list(data["scores"].values())
        if not scores: continue
        
        total = sum(scores)
        stats.append((total, uid))
        
        clever_count = data["emojis"].get("🤡", 0)
        if clever_count > max_clever:
            max_clever = clever_count
            over_thinker_id = uid
            
        slow_count = data["emojis"].get("⬛", 0)
        if slow_count > max_slow:
            max_slow = slow_count
            slowest_captain_id = uid
            
    stats.sort(key=lambda x: x[0], reverse=True)
    for rank, (total, uid) in enumerate(stats, 1):
        ranks[uid] = rank
        
    return {
        "ranks": ranks,
        "over_thinker_id": over_thinker_id,
        "slowest_captain_id": slowest_captain_id
    }



# Helper function to format the leaderboard text
def build_leaderboard_text(sort_by="total"):
    if len(db) <= 1: # Only contains metadata
        return "No scores recorded yet!"

    stats = []
    
    max_cleaver = 0
    over_thinker = "None yet"
    
    max_slow = 0
    slowest_captain = "None yet"
    
    highest_overall_score = 0
    highest_overall_name = "None yet"

    deepest_dive_score = 0
    deepest_dive_name = "None yet"
    
    best_avg_score = 0
    efficient_captain_name = "None yet"
    
    for uid, data in db.items():
        if uid == "_metadata": continue
        name = data["name"]
        scores = list(data["scores"].values())
        if not scores: continue
        
        total = sum(scores)
        games = len(scores)
        avg = total / games
        high_score = max(scores)
        
        # 🎣 Check for Highest Overall Score
        if total > highest_overall_score:
            highest_overall_score = total
            highest_overall_name = name
            
        # ⚓ Check for Deepest Dive (Highest Single Score)
        if high_score > deepest_dive_score:
            deepest_dive_score = high_score
            deepest_dive_name = name
            
        # ⛵ Check for Efficient Captain
        if avg > best_avg_score:
            best_avg_score = avg
            efficient_captain_name = name
            
        best_emoji = ""
        best_count = 0
        for em, count in data["emojis"].items():
            if count > best_count:
                best_count = count
                best_emoji = em
                
        stats.append((total, name, best_emoji, games, high_score))
        
        cleaver_count = data["emojis"].get("🤡", 0)
        if cleaver_count > max_cleaver:
            max_cleaver = cleaver_count
            over_thinker = name
            
        slow_count = data["emojis"].get("⬛", 0)
        if slow_count > max_slow:
            max_slow = slow_count
            slowest_captain = name

    # Sort based on the requested leaderboard type
    if sort_by == "deepest":
        stats.sort(key=lambda x: x[4], reverse=True) # Sort by high_score
        title = "Oh uhh.. ya call?\n \n⚓ **Krillion Deeperboard** ⚓"
    else:
        stats.sort(key=lambda x: x[0], reverse=True) # Sort by total score
        title = "Oh uhh.. ya call?\n \n🏆 **Krillion Server Leaderboard** 🏆"
    
    msg = f"{title}\n"
    msg += "🌐 [Play Krillion!](https://krillion.io)\n\n"
    
    # Swap the top stat based on which leaderboard is being viewed
    if sort_by == "deepest":
        msg += f"🎣 **Highest Overall Score:** {highest_overall_name} - {highest_overall_score}\n"
    else:
        msg += f"⚓ **Deepest Dive:** {deepest_dive_name} - {deepest_dive_score}\n"
        
    msg += f"⛵ **Efficient Captain:** {efficient_captain_name} - {best_avg_score:.1f}\n"
    msg += f"🤓 **Over Thinker:** {over_thinker} - Over-thank {max_cleaver} times\n"
    msg += f"🧟 **Slowest Captain:** {slowest_captain} - {max_slow} Missed Bites\n\n\n"
    
    if sort_by == "deepest":
        msg += f"⚓ **Deepest Divers** ⚓\n\n"
    else:
        msg += f"🎣 **Highest Overall Score:** 🎣\n\n"
    
    for rank, (total, name, best_emoji, games, high_score) in enumerate(stats, 1):
        clean_name = name.strip() 
        display_emoji = f" {best_emoji}" if best_emoji else ""
        if sort_by == "deepest":
            msg += f"**{rank}. {clean_name}{display_emoji}: {high_score}**   Total Score: {total} | Total Dives: {games}\n"
        else:
            msg += f"**{rank}. {clean_name}{display_emoji}: {total}**   Deepest Dive: {high_score} | Total Dives: {games}\n"
        
    msg += "\n 🌐 [Play Krillion!](https://krillion.io)"
    return msg

def get_player_ranks(target_uid):
    total_list = []
    avg_list = []
    
    for uid, data in db.items():
        if uid == "_metadata": continue
        scores = list(data["scores"].values())
        if not scores: continue
        
        total = sum(scores)
        avg = total / len(scores)
        
        total_list.append((uid, total))
        avg_list.append((uid, avg))
        
    # Sort both lists highest to lowest
    total_list.sort(key=lambda x: x[1], reverse=True)
    avg_list.sort(key=lambda x: x[1], reverse=True)
    
    # Find the user's rank (1-indexed). Returns None if they aren't on the board yet.
    t_rank = next((i for i, v in enumerate(total_list, 1) if v[0] == target_uid), None)
    a_rank = next((i for i, v in enumerate(avg_list, 1) if v[0] == target_uid), None)
    
    return t_rank, a_rank

@bot.event
async def on_ready():
    global needs_version_warning
    if bot.user is not None:
        print(f'Logged in as {bot.user.name} - Version {BOT_VERSION}')
    
    # Check DB version against Bot version
    db_version = db.get("_metadata", {}).get("version", "1.0.0")
    if db_version != BOT_VERSION:
        needs_version_warning = True
        if "_metadata" not in db:
            db["_metadata"] = {}
        db["_metadata"]["version"] = BOT_VERSION
        save_db()

# Check runs before any command to deliver the version warning once
@bot.check
async def version_warning_check(ctx):
    global needs_version_warning
    if needs_version_warning:
        await ctx.send(f"⚠️ **System Notice:** The bot has been updated to version `{BOT_VERSION}`, but loaded an older database. The database has been automatically upgraded, but please report any weirdness!")
        needs_version_warning = False
    return True

@bot.event
async def on_message(message):
    if message.author == bot.user:
        return

    if "Krillion #" in message.content:
        match = re.search(r"Krillion #(\d+)[^\n]*\n+(\d+)", message.content)
        
        if match:
            game_num = str(match.group(1)) # Cast to string for JSON compatibility
            score = int(match.group(2))
            user_id = str(message.author.id) # Cast to string for JSON compatibility
            user_name = message.author.display_name # Uses Server Nickname automatically

            #check for duplicates
            if user_id in db and game_num in db[user_id]["scores"]:
                await message.add_reaction("🤨")
                await message.reply(
                    f"*Squints at the ledger.* Hold on a second... this fish smells awfully familiar. "
                    f"You already logged Krillion #{game_num} today—tryin' to pad your stats while the captain's back is turned?"
                )
                await bot.process_commands(message)
                return
            
            # Keep your existing state logic for the titles
            old_state = get_leaderboard_state()
            old_over_thinker = old_state["over_thinker_id"]
            old_slowest = old_state["slowest_captain_id"]
            
            # Use the new rank checker for the up/down arrows
            old_t_rank, old_a_rank = get_player_ranks(user_id)

            if user_id not in db:
                db[user_id] = {
                    "name": user_name, 
                    "scores": {}, 
                    "emojis": {k: 0 for k in EMOJIS.keys()}
                }
                # New deckhand welcome message
                welcome_msg = f"Ahoy **{user_name}**, fresh meat on the deck! I've logged your first Krillion haul in the ledger. Let's see if you've got the sea legs to climb the leaderboard. 🦐⛵"
                await message.channel.send(welcome_msg)
            
            db[user_id]["scores"][game_num] = score
            db[user_id]["name"] = user_name

            for emoji in EMOJIS.keys():
                count = message.content.count(emoji)
                db[user_id]["emojis"][emoji] += count
                
            save_db() # Save changes to disk

            # Keep your existing state logic for the titles
            new_state = get_leaderboard_state()
            new_over_thinker = new_state["over_thinker_id"]
            new_slowest = new_state["slowest_captain_id"]
            
            # Check ranks after the save
            new_t_rank, new_a_rank = get_player_ranks(user_id)

            # --- Captain's Reactions ---
            await message.add_reaction("🎣")
            
            # Only check for movement if they had previous scores on the board
            if old_t_rank is not None and old_a_rank is not None and new_t_rank is not None and new_a_rank is not None:
                # Moved up in Total or Average
                if new_t_rank < old_t_rank or new_a_rank < old_a_rank: 
                    await message.add_reaction("✅")
                # Moved down in Total or Average
                if new_t_rank > old_t_rank or new_a_rank > old_a_rank: 
                    await message.add_reaction("🔻")

            if new_over_thinker == user_id and old_over_thinker != user_id: await message.add_reaction("🤓")
            if new_slowest == user_id and old_slowest != user_id: await message.add_reaction("🧟")

    await bot.process_commands(message)

@bot.event
async def on_raw_reaction_add(payload):
    if bot.user is None or payload.user_id == bot.user.id:
        return

    if str(payload.emoji) == "🎣":
        channel = bot.get_channel(payload.channel_id)
        try:
            if not isinstance(channel, discord.abc.Messageable):
                return
            message = await channel.fetch_message(payload.message_id)
        except discord.NotFound:
            return

        if "Krillion #" in message.content:
            lb_text = build_leaderboard_text()
            user = await bot.fetch_user(payload.user_id)
            try:
                await user.send(lb_text)
            except discord.Forbidden:
                pass 

# ================= PUBLIC COMMANDS =================

@bot.command(name="help")
async def custom_help(ctx):

    msg = "Listen up, swab. I'm the captain of this here Krillion trawler, and my job is to weigh your daily haul. "
    msg += "You toss your game scores on deck, and I tally the totals. I track your overall score, your single best day on the "
    msg += "water, and I count every piece of bycatch—every squid, plankton, and weird glowing fish you drag up—to figure "
    msg += "out who's a master angler and who's just over-thinking the chum. Now get to work, here are your commands:\n\n"
    msg += "🦐 **Crew Commands** 🦐\n"
    msg += f"`{PREFIX}mycatch` - Pull up your personal fishing log. Shows your total dives, high score, and a breakdown of every critter you've hauled aboard.\n"
    msg += f"`{PREFIX}leaderboard` - Inspect the ship's manifest. Shows the crew rankings sorted by total weight (Total Score) so we know who's earning their keep.\n"
    msg += f"`{PREFIX}deeperboard` - Look at the deep-sea records. Shows the crew rankings sorted by who survived the single deepest dive (Highest Single Score).\n"
    msg += f"`{PREFIX}manifest` - See where you belong on my boat. This divides the crew up by their most common catch, separating the true Leviathan Hunters from the Minnow Scoopers.\n"
    msg += "\n*(Tip: Add an 'h' after any of these to drop the manifest right on the poop deck instead of me sliding it under your cabin door!)*\n"

    msg += "\n🧭 **Navigator Commands** 🧭️\n"
    msg += f"`{PREFIX}export` - Pack the entire ship's ledger into a CSV crate so you can haul it ashore to Excel.\n"
    msg += f"`{PREFIX}recount [number]` - Sweep the deck for missed catches. Scans the last [number] of messages in case I was asleep at the wheel.\n"
    msg += f"`{PREFIX}scuttletheship` - Scuttle the ship and toss the ledger overboard. Wipes all data permanently. Do not touch unless you mean it.\n"
    msg += f"`{PREFIX}version` - Displays the current hull build and recent patch notes from the dry dock.\n"
    msg += "\nAlso, when you toss your catch on deck, I'll hook it with a 🎣 so you know I ain't sleeping at the wheel. If your haul is heavy enough to actually bump you up the ship's ranks, I'll stamp it with a ✅. Means you're earning your keep and doing the captain proud."

    try:
        await ctx.author.send(msg)
        await ctx.message.add_reaction("📬")
    except discord.Forbidden:
        await ctx.send("I tried to send you the commands, but your DMs are closed!")

@bot.command(name="mycatch")
async def mycatch(ctx, location: Optional[str] = None):
    user_id = str(ctx.author.id)
    if user_id in db and db[user_id]["scores"]:
        games = len(db[user_id]["scores"])
        total = sum(db[user_id]["scores"].values())
        avg = total / games
        high = max(db[user_id]["scores"].values())
        
        msg = (
            f"Oh uhh.. ya call?\n \n📊 **Krillion Stats for {ctx.author.display_name}**\n"
            f"- **Total Dives:** {games}\n"
            f"- **High Score:** {high}\n"
            f"- **Average Score:** {avg:.1f}\n\n"
            f"**Your Catch Record:**\n"
        )
        for emoji, name in EMOJIS.items():
            count = db[user_id]["emojis"][emoji]
            msg += f"{emoji} {name}: {count}\n"
            
        # Check if the user added 'h'
        if location and location.lower() == "h":
            await ctx.send(msg)
        else:
            try:
                await ctx.author.send(msg)
                await ctx.message.add_reaction("📬")
            except discord.Forbidden:
                await ctx.send(f"Your DMs are closed! Please enable DMs from server members, or type `{PREFIX}mycatch h` to post it here.")
    else:
        await ctx.send("I don't have any Krillion scores recorded for you yet!")

@bot.command(name="leaderboard")
async def leaderboard(ctx, location: Optional[str] = None):
    lb_text = build_leaderboard_text()
    
    # Check if the user added 'h'
    if location and location.lower() == "h":
        await ctx.send(lb_text)
    else:
        try:
            await ctx.author.send(lb_text)
            await ctx.message.add_reaction("📬")
        except discord.Forbidden:
            await ctx.send("Your cabin door is locked tight, swab! I can't hand you the ledger. Unbolt your door (enable server DMs), or toss an 'h' on the end of that command and I'll dump the manifest right here on the deck.")

@bot.command(name="deeperboard")
async def deeperboard(ctx, location: Optional[str] = None):
    # Pass "deepest" to trigger the single-round sorting
    lb_text = build_leaderboard_text("deepest")
    
    if location and location.lower() == "h":
        await ctx.send(lb_text)
    else:
        try:
            await ctx.author.send(lb_text)
            await ctx.message.add_reaction("📬")
        except discord.Forbidden:
            await ctx.send("Your cabin door is locked tight, swab! I can't hand you the ledger. Unbolt your door (enable server DMs), or toss an 'h' on the end of that command and I'll dump the manifest right here on the deck.")

@bot.command(name="manifest")
async def manifest(ctx, location: Optional[str] = None):
    """Sorts the crew into categories based on their most caught emoji."""
    if len(db) <= 1:
        await ctx.send("The deck is empty! No scores recorded yet.")
        return

    # Define the captain's categories in order from best to worst
    categories = {
        "🌟": {"title": "🌟 **Leviathan Hunters**", "desc": "The absolute legends hauling up monsters from the abyss.", "members": []},
        "🏮": {"title": "🏮 **Trench Trawlers**", "desc": "The grit-toothed sailors scraping the darkest trenches.", "members": []},
        "🦑": {"title": "🦑 **Kraken Wranglers**", "desc": "Pulling up solid, uncommon cephalopods.", "members": []},
        "🐟": {"title": "🐟 **Minnow Scoopers**", "desc": "The bread-and-butter deckhands doing the bare minimum with a net.", "members": []},
        "🤡": {"title": "🤡 **Clownfish Catchers**", "desc": "The over-thinkers using trick bait to catch a laugh instead of a meal.", "members": []},
        "🫧": {"title": "🫧 **Scum Skimmers**", "desc": "Dragging their nets through the surface puddles.", "members": []},
        "⬛": {"title": "⬛ **Empty Nets**", "desc": "Sleeping at the wheel while the fish swim right by.", "members": []}
    }

    # Sort each crew member into their main category
    for uid, data in db.items():
        if uid == "_metadata": continue
        name = data["name"].strip()
        scores = data["scores"]
        if not scores: continue
        
        # Find their signature catch
        best_emoji = ""
        best_count = 0
        for em, count in data["emojis"].items():
            if count > best_count:
                best_count = count
                best_emoji = em
                
        # If they've actually caught something, add them to that roster
        if best_emoji and best_count > 0:
            categories[best_emoji]["members"].append(name)

    # Build the ship's roster message
    msg = "Oh uhh.. ya call?\n \n📜 **Ship's Roster by Specialty** 📜\n\n"
    
    # Loop through the emojis in the exact order we defined above
    for em in ["🌟", "🏮", "🦑", "🐟", "🤡", "🫧", "⬛"]:
        cat = categories[em]
        if cat["members"]:
            msg += f"{cat['title']}\n"
            msg += f"*{cat['desc']}*\n"
        
        
            # Join all the names together with commas and indent with a blockquote
            msg += "> " + ", ".join(cat["members"]) + "\n\n"
            
    # Check if they used 'h' to post it in the channel
    if location and location.lower() == "h":
        await ctx.send(msg)
    else:
        try:
            await ctx.author.send(msg)
            # Only react if the command was sent in a server channel
            if ctx.guild:
                await ctx.message.add_reaction("📬")
        except discord.Forbidden:
            await ctx.send(f"Cabin door's locked! Enable DMs or type `{PREFIX}manifest h` to nail it to the mainmast here.")

# ================= ADMIN COMMANDS =================
def is_bot_admin():
    async def predicate(ctx: commands.Context) -> bool:
        if ctx.author.id in ADMIN_IDS:
            return True
        if isinstance(ctx.author, discord.Member) and ctx.author.guild_permissions.administrator:
            return True
        return False
    return commands.check(predicate)

@bot.command(name="version")
@is_bot_admin()
async def bot_version(ctx):
    db_ver = db.get("_metadata", {}).get("version", "unknown")
    await ctx.send(
        f"⚓ **Ship's Hull Stamp:** Running **Shrimp Boat Captain v{BOT_VERSION}** "
        f"(Ledger v{db_ver}). All hands on deck!"
    )
@bot.command(name="export")
@is_bot_admin()
async def export_db(ctx):
    output = io.StringIO()
    writer = csv.writer(output)
    
    headers = ["User ID", "Name", "Games Played", "Total Score", "Average Score"] + list(EMOJIS.values())
    writer.writerow(headers)
    
    for uid, data in db.items():
        if uid == "_metadata": continue
        scores = list(data["scores"].values())
        games = len(scores)
        total = sum(scores)
        avg = round(total / games, 2) if games > 0 else 0
        
        row = [uid, data["name"], games, total, avg]
        for emoji in EMOJIS.keys():
            row.append(data["emojis"][emoji])
            
        writer.writerow(row)
        
    output.seek(0)
    file = discord.File(fp=io.BytesIO(output.getvalue().encode('utf-8')), filename="krillion_export.csv")
    await ctx.send("📊 Here is the database export:", file=file)

@bot.command(name="recount")
@is_bot_admin()
async def recount(ctx, limit: int = 500):
    await ctx.send(f"Scanning the last {limit} messages for missed Krillion scores...")
    count = 0
    
    async for msg in ctx.channel.history(limit=limit):
        if msg.author == bot.user:
            continue
            
        if "Krillion #" in msg.content:
            match = re.search(r"Krillion #(\d+)[^\n]*\n+(\d+)", msg.content)
            if match:
                game_num = str(match.group(1))
                score = int(match.group(2))
                uid = str(msg.author.id)
                
                if uid not in db:
                    db[uid] = {"name": msg.author.display_name, "scores": {}, "emojis": {k: 0 for k in EMOJIS.keys()}}
                    
                if game_num not in db[uid]["scores"]:
                    db[uid]["scores"][game_num] = score
                    for emoji in EMOJIS.keys():
                        db[uid]["emojis"][emoji] += msg.content.count(emoji)
                    count += 1
                    
    save_db()
    await ctx.send(f"✅ Rescan complete! Added {count} missing scores.")

@bot.command(name="scuttletheship")
@is_bot_admin()
async def scuttletheship(ctx):
    db.clear()
    db["_metadata"] = {"version": BOT_VERSION}
    save_db()
    await ctx.send("⚠️ The database has been completely wiped.")

async def send_error_dm(source: str, tb_text: str) -> None:
    if bot.is_closed() or not ERROR_DM_IDS:
        return

    # Keep the end of the traceback so the DM stays under Discord's 2000-character limit
    if len(tb_text) > 1500:
        tb_text = "...\n" + tb_text[-1500:]

    msg = (
        f"🚨 **Mayday, Cap'n!** Something snapped in the rigging ({source}):\n"
        f"```py\n{tb_text}\n```"
    )

    for uid in ERROR_DM_IDS:
        try:
            user = bot.get_user(uid) or await bot.fetch_user(uid)
            await user.send(msg)
        except Exception as dm_err:
            print(f"Failed to send error DM to {uid}: {dm_err}")

@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        return
    if isinstance(error, commands.CheckFailure):
        await ctx.send("❌ You do not have the required permissions to use this command.")
        return
    if isinstance(error, commands.BadArgument):
        await ctx.send(f"❌ That argument don't look right, swab! Check `{PREFIX}help` and try again.")
        return

    actual_error = error.original if isinstance(error, commands.CommandInvokeError) else error
    tb_text = "".join(traceback.format_exception(type(actual_error), actual_error, actual_error.__traceback__))
    print(f"Command error in {ctx.command}:\n{tb_text}")
    await send_error_dm(f"Command: {ctx.command}", tb_text)

@bot.event
async def on_error(event, *args, **kwargs):
    tb_text = traceback.format_exc()
    print(f"Event error in {event}:\n{tb_text}")
    await send_error_dm(f"Event: {event}", tb_text)
bot.run(TOKEN)
