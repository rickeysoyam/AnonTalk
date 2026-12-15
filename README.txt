Telebot | Private pilot only
Install Python 3.11 or newer. Extract the ZIP to a writable private folder.
Open Terminal there and run py bot.py (or python bot.py).
Paste your new @BotFather token at the hidden prompt. Press Enter.
Keep the terminal running. Ctrl+C exits. Only run one copy per token.
Use two Telegram accounts to /start. Use a third to test /next.
Search expires after about ten minutes. The last partner is skipped.
Restarting clears matches and queues. Messages from before startup are ignored.
The program stores only blocked ID pairs on disk in blocks.sqlite3.
Protect this file. Deleting it removes all blocks. Telegram keeps its own chat history.
Text can still reveal identity. No age checks, abuse review, rate limiting or
automatic filtering. Before public launch add reporting, human moderation,
spam limits, a privacy and deletion policy and appropriate age safeguards.
For hosting use one always-on Python worker with persistent storage and
BOT_TOKEN in its secret settings. No web server or pip packages required.
Run py test_bot.py for simulated checks.

Menu edition
The bot registers commands on startup. Use the default Telegram callback
mode and a fresh bot without custom language-specific menus.
Optional Windows PowerShell settings before py bot.py
$env:SUPPORT_USERNAME="YourSupportUsername"
$env:VIP_IDS="12345678,98765432"
Replace examples with your support account and invited numeric IDs.
Users can check their ID with /vip. Restart after changing the list.
VIP users are selected first when multiple eligible users are waiting.
No invoices, paid subscriptions or charges. /paysupport displays your contact.
/settings silences partner text notifications until restart.
/link shares a public username only after confirmation. It cannot prevent
someone typing their own personal details directly into the chat.
Upgrade by stopping the old bot and replacing its Python files in place.
Keep blocks.sqlite3. Never run two processes using one bot token.
