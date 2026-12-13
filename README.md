# 🦐 Shrimp Boat Captain (`sbcbot`)

Bot for keeping track of [krillion.io](https://krillion.io) scores for me and my friends. I know some coding, but 99.9% is done with various flavors of Gemini AI and the i just review and tweak things.

I also had no idea how GitHub works, but it seemed like a convenient way to push updates to my server.

> *"I do things not because they are easy, but because I thought they were going to be easy."*

---



## Installation Guide (Alpine Linux + OpenRC) ##
*These are the steps for installing the bot on an Alpine Linux container running on a Proxmox server. These instructions may or may not work on other setups. OpenRC is used to run the bot as a service and on reboot. This also makes it easier to run multiple discord bot or other services on a single container.*

---

### 1. Create Your Discord Bot ###

1. Go to the [Discord Developer Portal](https://discord.com/developers/applications) and create a **New Application**.
2. Open the **Bot** tab:
   * Click **Reset Token** and copy your **Bot Token** - *keep this secret.* Don't be an idiot and upload it like i did. If you accidentaly do just click reset token again and change it in the generated config.json
   * Scroll down to **Privileged Gateway Intents** and enable **Message Content Intent** (required so the bot can read `Krillion.io` scores and commands).
3. Open **OAuth2 → URL Generator**:
   * Check **`bot`**.
   * Under Bot Permissions, check: **View Channels**, **Send Messages**, **Read Message History**, **Add Reactions**, and **Attach Files**.
   * Copy the generated URL at the bottom, open it in your browser, and invite the bot to your Discord server.
4. Get your **Discord User ID**: in Discord, open **User Settings → Advanced → Developer Mode (ON)**, then right-click your username → **Copy User ID**.

---

### 2. Install Prerequisites on Your Server ###
Log into your Alpine Linux server as `root` and install Git, Python, and pip:

```sh
apk update
apk add git python3 py3-pip
```
*(If `pip` ever needs to compile a dependency from source on Alpine, also run `apk add build-base python3-dev`.)*

---

### 3. Download and Run Setup
Clone the repository into `/root/sbc` (`update.sh` expects this folder path):

```sh
git clone https://github.com/Snakester15/ShrimpBoat.git /root/sbc
cd /root/sbc
chmod +x setup.sh
./setup.sh
```

The setup script will ask you for:
1. **Discord Bot Token** – paste the token from Step 1.
2. **Command Prefix** – press Enter for the default (`^`), or type your own.
3. **Initial Admin Discord User ID** – paste your numeric User ID. More can be added later.
4. **Error log DMs** – choose whether that admin should get crash logs via DM (`Y`/`n`).
5. **Start `sbcbot` now** – choose `Y` to launch it right away.
All these settings can be changed later in the config.json file

`setup.sh` will automatically create the Python virtual environment, install dependencies, write `config.json`, register the OpenRC service (`/etc/init.d/sbcbot`) to start on boot, and start the bot. 

---

### 4. Verify It's Running
Check the service status:

```sh
rc-service sbcbot status
```

It should say `status: started`. In Discord, type `^help` (or your custom prefix + `help`) to see all available commands.

---

## Managing & Updating the Bot

### Updating to the Latest Release
Whenever a new release is available on GitHub, run:

```sh
/root/sbc/update.sh
```

### Start / Stop / Restart / Logs
```sh
rc-service sbcbot start
rc-service sbcbot stop
rc-service sbcbot restart
rc-service sbcbot status
```
Logs are saved to `/var/log/sbcbot.log`.

### Adding More Admins, Error-DM Users, or other settings
Edit `/root/sbc/config.json` then restart the bot:

```sh
rc-service sbcbot restart
```
For multiple admins seperate them by commas.

---

## Settings / Commands

### Public Commands (available to everyone)
*(Located in sbc.py on lines 355–502.)*


For commands marked with `h` (here), the bot sends the response in a DM by default to keep channels tidy. Adding h after the command (for example, ^leaderboard h) posts the output publicly in the current channel instead.

* `^help` (line 355)
Sends you a DM listing all available commands and a summary of how scoring works. Replied in the channel if your DMs are closed.

* `^mycatch` [h] (line 382)
Displays your personal stats: total games played, highest single score, average score, and total counts for each emoji category.

* `^leaderboard` [h] (line 414)
Displays the server rankings sorted by total cumulative score, along with server-wide highlights (highest single score, best average score, most 🤡, and most ⬛).

* `^deeperboard` [h] (line 428)
Displays the same server rankings and highlights, but sorted by highest single-game score instead of total score.

* `^manifest` [h] (line 442)
Groups all players into specialty tiers based on whichever emoji appears most often in their recorded games (ordered from 🌟 down to ⬛).

---

### Admin Commands (Server Administrators & admin_ids only)
*(Protected by the check on line 505, defined on lines 514–583.)*


* `^version` (line 516)
Shows the currently running bot version (VERSION file) and the version stored in the database metadata.

* `^export` (line 524)
Generates and uploads a krillion_export.csv spreadsheet containing every player's User ID, display name, games played, total score, average score, and individual emoji totals.

* `^recount` [limit] (line 550)
Scans the last [limit] messages in the current channel (defaults to 500 if no number is given) and records any missed Krillion # results whose game numbers aren't already saved for that user.

* `^scuttletheship` (line 579)
Permanently clears all player scores and emoji stats from the database, resetting it to an empty state. (Runs immediately with no confirmation prompt.)

---

### Automatic Behaviors (no command needed)

* Score logging (line 255, on_message): Watches messages containing Krillion # followed by a score, saves the score and emoji counts for that game number, welcomes first-time players, and rejects duplicate game numbers from the same user with a 🤨 reaction.

* Status reactions (lines 312–326): Adds 🎣 when a score is logged, ✅ or 🔻 if the player's total or average rank moved up or down, 🤓 if they took the lead in 🤡, and 🧟 if they took the lead in ⬛.

* Reaction leaderboard shortcut (line 331, on_raw_reaction_add): Clicking the 🎣 reaction on any logged Krillion # post sends the current leaderboard to you via DM.

---

### config.json Settings
*(Loaded on lines 16–20 of sbc.py from config.json lines 1–7.)*

* `token` (string, required)
Your Discord bot's secret authentication token from the Discord Developer Portal. Never share or commit this to GitHub.

* `prefix` (string, optional — defaults to "^")
The character or string required before bot commands (for example, "^" or "!").

* `db_file` (string, optional — defaults to "krillion_db.json")
The filename or path for the JSON file where all player scores and emoji counts are stored. Relative names are placed in the same directory as sbc.py; absolute paths are also supported.

* `error_dm_ids` (array of integers, optional — defaults to [])
List of Discord User IDs that receive a DM containing the Python error traceback whenever an unexpected command or event error occurs. Leave empty ([]) to disable error DMs.

* `admin_ids` (array of integers, optional — defaults to [])
List of Discord User IDs granted access to all bot admin commands (version, export, recount, scuttletheship), even in DMs or without a Discord server Administrator role.

Example config.json (starting at line 1):
```json
{
    "token": "yMTIzNDU2Nzg5MDEyMzQ1Njc4.example.discord-bot-token",
    "prefix": "^",
    "db_file": "krillion_db.json",
    "error_dm_ids": [123456789012345678],
    "admin_ids": [123456789012345678, 987654321098765432]
}
```
(Note: After editing config.json, restart the bot with rc-service sbcbot restart so the new settings take effect.)
