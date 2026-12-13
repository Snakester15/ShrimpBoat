# 🦐 Shrimp Boat Captain (`sbcbot`)

Bot for keeping track of [krillion.io](https://krillion.io) scores for me and my friends. I know some coding, but 99.9% is done with AI.

I also had no idea how GitHub works, but it seemed like a convenient way to push updates to my server.

> *"I do these things not because they are easy, but because I thought they were going to be easy."*

---



## Installation Guide (proxmpx Alpine Linux community script + OpenRC) ##


### 1. Create Your Discord Bot ###

1. Go to the [Discord Developer Portal](https://discord.com/developers/applications) and create a **New Application**.
2. Open the **Bot** tab:
   * Click **Reset Token** and copy your **Bot Token** (keep this secret).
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
3. **Initial Admin Discord User ID** – paste your numeric User ID.
4. **Error log DMs** – choose whether that admin should get crash logs via DM (`Y`/`n`).
5. **Start `sbcbot` now** – choose `Y` to launch it right away.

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

### Adding More Admins or Error-DM Users
Edit `/root/sbc/config.json` and add Discord User IDs to `"admin_ids"` or `"error_dm_ids"`, then restart the bot:

```sh
rc-service sbcbot restart
```
