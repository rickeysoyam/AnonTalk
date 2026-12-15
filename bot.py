import getpass
import json
import os
import re
import sqlite3
import time
import urllib.request
from pathlib import Path

import secrets

commands = {
    "start": "🔎 Find a partner", "next": "⏭ Find a new partner",
    "stop": "🛑 Stop chatting", "block": "🚫 Block this partner",
    "paysupport": "💰 Payment support", "vip": "💎 Become a VIP",
    "link": "🔗 Send Telegram profile URL to your partner",
    "settings": "⚙️ Chat settings"
}
support = os.getenv("SUPPORT_USERNAME", "").strip().lstrip("@")
vip_ids = set(os.getenv("VIP_IDS", "").replace(" ", "").split(","))
pending = {}
muted = set()

def register():
    api("setMyCommands", commands=[dict(command=k, description=v) for k,v in commands.items()],
        scope={"type":"all_private_chats"})
    api("setChatMenuButton", menu_button={"type":"commands"})

def options(u, text, buttons):
    try:
        api("sendMessage", chat_id=u, text=text, protect_content=True,
            link_preview_options={"is_disabled":True},
            reply_markup={"inline_keyboard":[[dict(text=t,callback_data=d) for t,d in buttons]]})
    except Exception:
        send(u, "Menu unavailable. Please try again.")

def settings(u):
    state = "off" if u in muted else "on"
    options(u, f"Partner message sounds are {state}. Applies until bot restart. "
            "Profile sharing always requires confirmation.",
            [("🔔 Normal","normal"),("🔕 Silent","silent")])

def share(u, name):
    if u not in pairs:
        return send(u,"Find a partner first with /start.")
    if not name:
        return send(u,"Set a public username in Telegram Settings first.")
    key = secrets.token_hex(10)
    pending[u] = (key,pairs[u],name,time.monotonic()+60)
    options(u, f"Share https://t.me/{name} with this partner? They can identify and contact you outside the bot. Expires in 60 seconds.",
            [("Share my profile","yes:"+key),("Cancel","no:"+key)])

def callback(q):
    u = q["from"]["id"]
    data = q.get("data","")
    try:
        api("answerCallbackQuery",callback_query_id=q["id"])
    except Exception:
        return
    if data in ("normal","silent"):
        (muted.add if data=="silent" else muted.discard)(u)
        return send(u,"Partner messages set to "+data+".")
    action,_,key = data.partition(":")
    request = pending.get(u)
    if not request or request[0]!=key:
        return send(u,"Expired or already used.")
    _,partner,name,expires = pending.pop(u)
    if action!="yes":
        return send(u,"Sharing cancelled.")
    if time.monotonic()>=expires or pairs.get(u)!=partner or q["from"].get("username")!=name:
        return send(u,"Details changed or request expired. Use /link again.")
    ok = send(partner,"Your partner shared their profile: https://t.me/"+name)
    send(u,"Profile shared." if ok else "Delivery could not be confirmed.")


waiting = {}
pairs = {}
last = {}
notice = ("Private text only. Your partner sees no profile unless you share it. "
          "Telegram and the operator can access messages and IDs. Don't share personal details. "
          "No abuse or spam. /block saves both IDs locally to prevent rematching. "
          "/stop leaves. /next switches.")

def api(method, **data):
    req = urllib.request.Request("https://api.telegram.org/bot" + token + "/" + method,
                                 json.dumps(data).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=40) as response:
        return json.load(response)["result"]

def send(user, text):
    try:
        api("sendMessage", chat_id=user, text=text, protect_content=True,
            disable_notification=user in muted and text.startswith("Partner · "),
            link_preview_options={"is_disabled": True})
        return True
    except Exception:
        print("Delivery failed. Check connectivity or whether the recipient left.")
        return False

def end(user):
    pending.pop(user,None)
    other = pairs.pop(user, None)
    if other is not None:
        pending.pop(other,None)
        del pairs[other]
        last[user], last[other] = other, user
        send(other, "Chat ended. /start to search again.")
    waiting.pop(user, None)

def search(user):
    if user in pairs:
        return send(user, "Already connected. /next or /stop")
    if user in waiting:
        return send(user, "Still searching. /stop to cancel.")
    if not send(user, notice + "\n\nLooking for a partner..."):
        return
    for other in sorted(waiting, key=lambda x: str(x) not in vip_ids):
        if last.get(user) == other or last.get(other) == user:
            continue
        if db.execute("SELECT 1 FROM blocks WHERE a=? AND b=?", sorted((user, other))).fetchone():
            continue
        del waiting[other]
        found = "Partner found! Say hello.\n/next · /stop · /block"
        if not send(other, found):
            continue
        if not send(user, found):
            send(other, "Partner unavailable. Try /start again.")
            return
        pairs[user], pairs[other] = other, user
        return
    waiting[user] = time.monotonic()

def handle(m):
    if m.get("chat", {}).get("type") != "private":
        return
    u = m["chat"]["id"]
    text = m.get("text", "").strip()
    cmd = text.split("@")[0].lower() if text.startswith("/") else ""
    if cmd == "/settings":
        return settings(u)
    if cmd == "/link":
        return share(u,m.get("from",{}).get("username"))
    if cmd in ("/vip","/paysupport"):
        contact = "Contact @"+support if support else "Support contact has not been configured."
        if cmd == "/paysupport":
            return send(u,"Payments are disabled. Never share payment codes. "+contact)
        if str(u) in vip_ids:
            return send(u,"💎 VIP active. Priority in the waiting queue.")
        return send(u,f"💎 VIP gives queue priority. Invite only, no payment required. Your ID is {u}. "+contact)
    if cmd == "/start":
        return search(u)
    if cmd == "/next":
        end(u)
        return search(u)
    if cmd == "/stop":
        end(u)
        return send(u, "Stopped. /start to search.")
    if cmd == "/block":
        if u not in pairs:
            return send(u, "Use /block during a chat.")
        with db:
            db.execute("INSERT OR IGNORE INTO blocks VALUES (?,?)", sorted((u, pairs[u])))
        end(u)
        return send(u, "Blocked. /start to search.")
    if cmd:
        return send(u, notice + "\n/start to search.")
    if u not in pairs:
        return send(u, "Still searching." if u in waiting else "Use /start to search.")
    if not text or len(text)>2000 or "forward_origin" in m or "via_bot" in m:
        return send(u, "Only original text up to 2,000 characters is supported.")
    if not send(pairs[u], "Partner · " + text):
        end(u)
        send(u, "Delivery failed. Chat closed. /start to retry.")

if __name__ == "__main__":
    token = (os.getenv("BOT_TOKEN") or getpass.getpass("Paste BotFather token (hidden): ")).strip()
    if not re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]+", token):
        raise SystemExit("Check your token.")
    db = sqlite3.connect(Path(__file__).with_name("blocks.sqlite3"))
    db.execute("CREATE TABLE IF NOT EXISTS blocks(a INTEGER,b INTEGER,PRIMARY KEY(a,b))")
    try:
        print("Running at https://t.me/" + api("getMe")["username"])
    except Exception:
        raise SystemExit("Check your token and internet connection.") from None
    register()
    started = time.time()
    offset = 0
    while True:
        try:
            updates = api("getUpdates", offset=offset, timeout=25, allowed_updates=["message","callback_query"])
        except Exception:
            print("Polling failed. Check connection, webhook and duplicate processes.")
            time.sleep(5)
            continue
        for user, since in list(waiting.items()):
            if time.monotonic() - since > 600:
                del waiting[user]
                send(user, "Search expired. /start to retry.")
        for update in updates:
            offset = update["update_id"] + 1
            if "callback_query" in update:
                callback(update["callback_query"])
                continue
            message = update.get("message", {})
            if message.get("date", 0) >= started:
                handle(message)
