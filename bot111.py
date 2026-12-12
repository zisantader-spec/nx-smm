import os, re, sys, hmac, time, html, uuid, json, atexit, random, hashlib, sqlite3, threading, subprocess, urllib.parse, requests
from datetime import datetime, timedelta
from flask import Flask, request, jsonify, render_template_string
import telebot
from telebot import types

# ==============================================================================
# CONFIGURATION
# ==============================================================================
BOT_TOKEN = os.getenv("BOT_TOKEN", "9298852317:AAHQKvCMdk3PHHY13wl8iqScdB6eB_yx1V4").strip()
ADMIN_IDS = [int(x.strip()) for x in os.getenv("ADMIN_IDS", "8038057523").split(",") if x.strip().lstrip("-").isdigit()]
PORT = int(os.getenv("PORT", 8080))
DB_PATH = os.getenv("DB_PATH", "smm_panel.db")
IS_CLONE = os.getenv("CLONE_MODE", "0") == "1"
DISABLE_FLASK = os.getenv("DISABLE_FLASK", "0") == "1"
ALLOW_BOT_SELL = os.getenv("ALLOW_BOT_SELL", "0" if IS_CLONE else "1") == "1"
DEFAULT_PANEL_NAME = os.getenv("PANEL_NAME", "BDT 2K SMM PANEL")
DEFAULT_WEBAPP_URL = os.getenv("WEBAPP_URL", "").strip()
CLONES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "clones")
DEFAULT_SPLIT_LINK = "" if IS_CLONE else os.getenv("SPLIT_GROUP_LINK", "").strip()
DEFAULT_SPLIT_PCT = "30" if IS_CLONE else os.getenv("SPLIT_PERCENT", "30").strip()

NON_TG_PATTERN = re.compile(r"(tiktok|tik\s*tok|instagram|insta|\big\b|facebook|\bfb\b|youtube|\byt\b|twitter|\bx\.com\b|spotify|discord|threads|snapchat|twitch|reddit|linkedin|pinterest|website\s*traffic)", re.I)
TG_CONTEXT_PATTERN = re.compile(r"(telegram|\btg\b|tg-|t\.me|channel\s*member|group\s*member|post\s*view|bot\s*start|mini\s*app|premium\s*member|boost\s*channel)", re.I)
TG_VIEW_REACTION_PATTERN = re.compile(r"(\bviews?\b|\breact(?:ion)?s?\b|\bemoji\b|👍|❤️|🔥|🎉|🤩|👎|💩|😁|😢|🙏)", re.I)
NON_VIEW_REACT_TG_WORDS = re.compile(r"(\bmembers?\b|\bsubscribers?\b|\bsubs?\b|\bfollowers?\b|\bcomments?\b|\bshares?\b|\bforwards?\b|\bvotes?\b|\bpoll\b|\bboosts?\b|\bbot\s*starts?\b|\breferrals?\b)", re.I)
TON_PATTERN = re.compile(r"(?:^|[^a-zA-Z])ton(?!(?:e|er|es|ed|ic|al|gue|ight|nage)\b)|\bnotcoin\b", re.I)
FAST_5S_PATTERN = re.compile(r"(\b[0-5]\s*s(?:ec(?:ond)?s?)?\b|\b0\s*-\s*5\s*s\b|\b1\s*-\s*5\s*s\b|\binstant\b|\bsuper\s*fast\b|\bultra\s*fast\b)", re.I)

THEME_PRESETS = {
    "green": {"label": "Emerald Green", "btn_style": "success", "c1": "#00e676", "c2": "#00b248", "bg1": "#064e3b", "bg2": "#021810", "btn_txt": "#022411"},
    "blue": {"label": "Royal Blue", "btn_style": "primary", "c1": "#38bdf8", "c2": "#0284c7", "bg1": "#0c4a6e", "bg2": "#020617", "btn_txt": "#ffffff"},
    "red": {"label": "Crimson Red", "btn_style": "danger", "c1": "#fb7185", "c2": "#e11d48", "bg1": "#881337", "bg2": "#1a040b", "btn_txt": "#ffffff"},
    "purple": {"label": "Cyber Purple", "btn_style": "primary", "c1": "#c084fc", "c2": "#9333ea", "bg1": "#4c1d95", "bg2": "#090418", "btn_txt": "#ffffff"},
    "gold": {"label": "Gold Amber", "btn_style": "default", "c1": "#fbbf24", "c2": "#d97706", "bg1": "#78350f", "bg2": "#140a02", "btn_txt": "#1f1100"},
    "pink": {"label": "Neon Pink", "btn_style": "danger", "c1": "#f472b6", "c2": "#db2777", "bg1": "#831843", "bg2": "#16030d", "btn_txt": "#ffffff"},
    "cyan": {"label": "Aqua Cyan", "btn_style": "primary", "c1": "#22d3ee", "c2": "#0891b2", "bg1": "#164e63", "bg2": "#020f17", "btn_txt": "#022c3a"},
    "orange": {"label": "Sunset Orange", "btn_style": "danger", "c1": "#fb923c", "c2": "#ea580c", "bg1": "#7c2d12", "bg2": "#160602", "btn_txt": "#ffffff"},
    "teal": {"label": "Teal Mint", "btn_style": "success", "c1": "#2dd4bf", "c2": "#0d9488", "bg1": "#134e4a", "bg2": "#021412", "btn_txt": "#022c22"},
    "indigo": {"label": "Midnight Indigo", "btn_style": "primary", "c1": "#818cf8", "c2": "#4f46e5", "bg1": "#312e81", "bg2": "#05041a", "btn_txt": "#ffffff"},
    "lime": {"label": "Neon Lime", "btn_style": "success", "c1": "#a3e635", "c2": "#65a30d", "bg1": "#365314", "bg2": "#0a1203", "btn_txt": "#142202"},
    "silver": {"label": "Ice Silver", "btn_style": "default", "c1": "#e2e8f0", "c2": "#94a3b8", "bg1": "#334155", "bg2": "#0f172a", "btn_txt": "#0f172a"},
}

EMOJI_SLOTS = [
    ("ton_earn", "TON Earning"), ("order_srv", "Order Services"), ("deposit", "Deposit Balance"),
    ("profile", "My Profile"), ("my_orders", "My Orders"), ("refer", "Refer & Earn"),
    ("redeem", "Redeem Code"), ("clone_bot", "Buy / Clone Bot"), ("support", "Support / Help"),
    ("admin", "Admin Panel"), ("webapp", "WebApp Panel"), ("cat_tg_std", "Telegram Service"),
    ("cat_tg_fast", "Telegram Fast Service"), ("cat_tiktok", "TikTok Service"), ("cat_instagram", "Instagram Service"),
    ("cat_facebook", "Facebook Service"), ("cat_other", "Other Services"), ("confirm", "Confirm Order"), ("cancel", "Cancel / Close"),
]
EMOJI_ALIASES = {
    "ton": "ton_earn", "order": "order_srv", "srv": "order_srv", "dep": "deposit", "deposit": "deposit",
    "bal": "deposit", "prof": "profile", "profile": "profile", "orders": "my_orders", "ref": "refer",
    "refer": "refer", "redeem": "redeem", "clone": "clone_bot", "bot": "clone_bot", "sup": "support",
    "support": "support", "adm": "admin", "admin": "admin", "web": "webapp", "webapp": "webapp",
    "tg": "cat_tg_std", "fast": "cat_tg_fast", "view": "cat_tg_fast", "tiktok": "cat_tiktok", "tt": "cat_tiktok",
    "ig": "cat_instagram", "insta": "cat_instagram", "fb": "cat_facebook", "other": "cat_other",
    "confirm": "confirm", "ok": "confirm", "cancel": "cancel",
}

RUNTIME_CACHE = {"btn_style": "success", "panel_name": DEFAULT_PANEL_NAME}
EMOJI_CACHE = {}


def get_btn_emoji(slot):
    if RUNTIME_CACHE.get("premium_sticker_enabled", "0") != "1":
        return None
    return EMOJI_CACHE.get(slot) or None


class GreenInlineButton(types.InlineKeyboardButton):
    def __init__(self, text, **kwargs):
        ch = kwargs.pop("style", RUNTIME_CACHE.get("btn_style", "success"))
        self.style = None if ch in ("none", "default", "", None) else ch
        slot = kwargs.pop("emoji_slot", None)
        self.icon_custom_emoji_id = kwargs.pop("icon_custom_emoji_id", None) or (get_btn_emoji(slot) if slot else None)
        super().__init__(text=text, **kwargs)

    def to_dict(self):
        d = super().to_dict()
        if self.style:
            d["style"] = self.style
        if self.icon_custom_emoji_id:
            d["icon_custom_emoji_id"] = str(self.icon_custom_emoji_id)
        return d

    def to_json(self):
        return json.dumps(self.to_dict())


class GreenKeyboardButton(types.KeyboardButton):
    def __init__(self, text, **kwargs):
        ch = kwargs.pop("style", RUNTIME_CACHE.get("btn_style", "success"))
        self.style = None if ch in ("none", "default", "", None) else ch
        slot = kwargs.pop("emoji_slot", None)
        self.icon_custom_emoji_id = kwargs.pop("icon_custom_emoji_id", None) or (get_btn_emoji(slot) if slot else None)
        super().__init__(text=text, **kwargs)

    def to_dict(self):
        d = super().to_dict()
        if isinstance(d, str):
            d = {"text": d}
        if self.style:
            d["style"] = self.style
        if self.icon_custom_emoji_id:
            d["icon_custom_emoji_id"] = str(self.icon_custom_emoji_id)
        return d

    def to_json(self):
        return json.dumps(self.to_dict())


# ==============================================================================
# BOT, FLASK & DB HELPERS
# ==============================================================================
bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML", threaded=True)
app = Flask(__name__)
db_lock, clone_lock = threading.Lock(), threading.Lock()
user_states, CLONE_PROCESSES, BOT_INFO_CACHE = {}, {}, {"username": None}


def get_panel_name():
    return RUNTIME_CACHE.get("panel_name") or DEFAULT_PANEL_NAME


def get_bot_username():
    if not BOT_INFO_CACHE["username"]:
        try:
            BOT_INFO_CACHE["username"] = bot.get_me().username
        except Exception:
            BOT_INFO_CACHE["username"] = "SMMPanelBot"
    return BOT_INFO_CACHE["username"]


def parse_chat_id(s):
    s = str(s or "").strip()
    return int(s) if s.lstrip("-").isdigit() else s


def safe_send_message(chat_id, text, target_bot=None, **kwargs):
    b = target_bot or bot
    try:
        return b.send_message(chat_id, text, **kwargs)
    except Exception as e:
        if "parse entities" in str(e).lower():
            try:
                kw = dict(kwargs, parse_mode=None)
                return b.send_message(chat_id, re.sub(r"<[^>]+>", "", str(text)), **kw)
            except Exception:
                pass
        return None


def safe_edit_message(text, chat_id, message_id, **kwargs):
    try:
        return bot.edit_message_text(text, chat_id, message_id, **kwargs)
    except Exception as e:
        err = str(e).lower()
        if "message is not modified" in err:
            return None
        if "parse entities" in err:
            try:
                kw = dict(kwargs, parse_mode=None)
                return bot.edit_message_text(re.sub(r"<[^>]+>", "", str(text)), chat_id, message_id, **kw)
            except Exception:
                pass
        return None


def mask_link(link):
    link = str(link or "").strip()
    if len(link) <= 8:
        return link
    if link.startswith("https://"):
        return f"https://*****{link[-4:]}"
    if link.startswith("http://"):
        return f"http://*****{link[-4:]}"
    return f"{link[:2]}*****{link[-4:]}"


def get_db_for_path(path):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    conn = sqlite3.connect(path, check_same_thread=False, timeout=20)
    conn.row_factory = sqlite3.Row
    return conn


def db_one(sql, params=(), path=None):
    with db_lock:
        c = get_db_for_path(path or DB_PATH)
        r = c.execute(sql, params).fetchone()
        c.close()
        return dict(r) if r else None


def db_all(sql, params=(), path=None):
    with db_lock:
        c = get_db_for_path(path or DB_PATH)
        rs = [dict(r) for r in c.execute(sql, params).fetchall()]
        c.close()
        return rs


def db_run(sql, params=(), path=None):
    with db_lock:
        c = get_db_for_path(path or DB_PATH)
        cur = c.cursor()
        cur.execute(sql, params)
        lid, rc = cur.lastrowid, cur.rowcount
        c.commit()
        c.close()
        return lid, rc


def is_strict_tg_view_or_reaction(cat_text="", name_text=""):
    cn = f"{cat_text} {name_text}".strip()
    if not cn or NON_TG_PATTERN.search(cn) or not TG_CONTEXT_PATTERN.search(cn):
        return False
    if NON_VIEW_REACT_TG_WORDS.search(str(name_text or "")):
        return False
    return bool(TG_VIEW_REACTION_PATTERN.search(str(name_text or "")) or TG_VIEW_REACTION_PATTERN.search(str(cat_text or "")))


def estimate_speed_score(name_text, desc_text="", avg_time="", latency_ms=300):
    t = f"{name_text} {desc_text} {avg_time}".lower()
    if re.search(r"\b[0-5]\s*s(?:ec)?\b|\b0\s*-\s*5\s*s\b|\b1\s*-\s*5\s*s\b", t):
        base = 5
    elif any(k in t for k in ["instant", "super fast", "ultrafast", "ultra fast"]):
        base = 12
    elif any(k in t for k in ["fast", "quick", "1 min", "1m", "speed"]):
        base = 30
    elif any(k in t for k in ["slow", "drip", "gradual"]):
        base = 140
    else:
        base = 70
    return base + min(50, max(0, int(latency_ms) // 100))


def detect_category(cat_text, name_text, desc_text="", type_text=""):
    cn = f"{cat_text} {name_text}".strip()
    text = cn.lower()
    if any(k in text for k in ["tiktok", "tik tok", "tt "]):
        return "TikTok Service"
    if any(k in text for k in ["instagram", "insta", "ig ", "reels"]):
        return "Instagram Service"
    if any(k in text for k in ["facebook", "fb ", "page", "meta"]):
        return "Facebook Service"
    if NON_TG_PATTERN.search(cn):
        return "Other Services"
    if TON_PATTERN.search(cn):
        return "TON Earning"
    if is_strict_tg_view_or_reaction(cat_text, name_text):
        return "Telegram Fast Service"
    if TG_CONTEXT_PATTERN.search(cn) and FAST_5S_PATTERN.search(cn):
        return "TON Earning"
    if TG_CONTEXT_PATTERN.search(cn):
        return "Telegram Service"
    return "Other Services"


def init_db():
    with db_lock:
        c = get_db_for_path(DB_PATH)
        cur = c.cursor()
        try:
            cur.execute("PRAGMA journal_mode=WAL;")
        except Exception:
            pass
        cur.execute("""CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, username TEXT, full_name TEXT,
            balance REAL DEFAULT 0.0, total_spent REAL DEFAULT 0.0, total_deposited REAL DEFAULT 0.0,
            referred_by INTEGER DEFAULT NULL, refer_count INTEGER DEFAULT 0, is_banned INTEGER DEFAULT 0,
            discount_percent REAL DEFAULT 0.0, last_bonus_at TEXT DEFAULT NULL, last_spin_at TEXT DEFAULT NULL, joined_at TEXT)""")
        for sql in ["ALTER TABLE users ADD COLUMN last_bonus_at TEXT DEFAULT NULL", "ALTER TABLE users ADD COLUMN last_spin_at TEXT DEFAULT NULL", "ALTER TABLE users ADD COLUMN discount_percent REAL DEFAULT 0.0"]:
            try:
                cur.execute(sql)
            except Exception:
                pass
        cur.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
        cur.execute("CREATE TABLE IF NOT EXISTS api_providers (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, api_url TEXT, api_key TEXT, usd_to_tk REAL DEFAULT 120.0, profit_percent REAL DEFAULT 20.0, avg_latency_ms INTEGER DEFAULT 300, is_active INTEGER DEFAULT 1)")
        cur.execute("CREATE TABLE IF NOT EXISTS services (id INTEGER PRIMARY KEY AUTOINCREMENT, provider_id INTEGER DEFAULT 0, api_service_id TEXT, category TEXT, name TEXT, rate_per_1k REAL, min_qty INTEGER, max_qty INTEGER, description TEXT, speed_score INTEGER DEFAULT 70, is_active INTEGER DEFAULT 1)")
        for sql in ["ALTER TABLE services ADD COLUMN provider_id INTEGER DEFAULT 0", "ALTER TABLE services ADD COLUMN speed_score INTEGER DEFAULT 70"]:
            try:
                cur.execute(sql)
            except Exception:
                pass
        cur.execute("CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, service_id INTEGER, provider_id INTEGER DEFAULT 0, api_order_id TEXT, category TEXT, service_name TEXT, link TEXT, quantity INTEGER, price REAL, status TEXT DEFAULT 'Pending', created_at TEXT)")
        try:
            cur.execute("ALTER TABLE orders ADD COLUMN provider_id INTEGER DEFAULT 0")
        except Exception:
            pass
        cur.execute("CREATE TABLE IF NOT EXISTS deposits (id INTEGER PRIMARY KEY AUTOINCREMENT, ref_id TEXT UNIQUE, user_id INTEGER, method TEXT, amount REAL, trx_id TEXT, status TEXT DEFAULT 'Pending', created_at TEXT)")
        cur.execute("CREATE TABLE IF NOT EXISTS redeem_codes (code TEXT PRIMARY KEY, amount REAL, max_uses INTEGER DEFAULT 1, used_count INTEGER DEFAULT 0)")
        cur.execute("CREATE TABLE IF NOT EXISTS redeem_claims (user_id INTEGER, code TEXT, PRIMARY KEY (user_id, code))")
        cur.execute("CREATE TABLE IF NOT EXISTS cloned_bots (id INTEGER PRIMARY KEY AUTOINCREMENT, owner_user_id INTEGER, bot_token TEXT UNIQUE, bot_username TEXT, admin_id INTEGER, panel_name TEXT, db_path TEXT, price_paid REAL DEFAULT 0.0, status TEXT DEFAULT 'Active', created_at TEXT)")
        cur.execute("CREATE TABLE IF NOT EXISTS tickets (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, message TEXT, admin_reply TEXT DEFAULT '', status TEXT DEFAULT 'Open', created_at TEXT)")
        cur.execute("CREATE TABLE IF NOT EXISTS split_pool (api_service_id TEXT PRIMARY KEY, accumulated_qty INTEGER DEFAULT 0)")
        cur.execute("CREATE TABLE IF NOT EXISTS split_groups (id INTEGER PRIMARY KEY AUTOINCREMENT, group_link TEXT UNIQUE)")
        cur.execute("CREATE TABLE IF NOT EXISTS managers (user_id INTEGER PRIMARY KEY)")

        defaults = {
            "panel_name": DEFAULT_PANEL_NAME, "smm_api_url": "", "smm_api_key": "",
            "usd_to_tk": "120", "profit_percent": "20", "order_status_poll_seconds": "5",
            "payment_server_url": "", "payment_verify_url": "", "payment_secret": f"SEC_{uuid.uuid4().hex[:10]}" if IS_CLONE else "MY_SECRET_KEY_123",
            "manual_pay_info": "bKash (Personal): 01XXXXXXXXX\nNagad (Personal): 01XXXXXXXXX\n\nSend Money করে TrxID দিন।",
            "order_group_id": "", "order_banner_photo": "", "force_join_enabled": "0", "force_join_chat": "", "force_join_link": "",
            "refer_bonus": "5", "daily_bonus": "1", "welcome_bonus": "0", "lucky_spin_max": "2", "flash_discount": "0",
            "support_username": "@Support" if IS_CLONE else "@AdminUsername", "webapp_url": DEFAULT_WEBAPP_URL,
            "btn_style": "success", "webapp_c1": "#00e676", "webapp_c2": "#00b248", "webapp_bg1": "#064e3b", "webapp_bg2": "#021810", "webapp_btn_txt": "#022411",
            "bot_sell_enabled": "0" if IS_CLONE else "1", "bot_clone_price": "100", "maintenance_mode": "0",
            "split_enabled": "1" if DEFAULT_SPLIT_LINK else "0", "split_group_link": DEFAULT_SPLIT_LINK, "split_percent": DEFAULT_SPLIT_PCT,
            "split_scope": "telegram", "split_mode": "rotate", "split_rr_idx": "0",
            "ad_channel_id": "", "ad_auto_enabled": "0", "ad_auto_hours": "12",
            "ad_last_text": "", "ad_last_photo": "", "ad_last_btn_text": "", "ad_last_btn_url": "", "ad_last_sent_at": "",
            "premium_sticker_enabled": "0",
        }
        for k, v in defaults.items():
            cur.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (k, v))
        cur.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('maintenance_mode', '0')")

        # Migrate legacy single split_group_link into split_groups
        old_sl = cur.execute("SELECT value FROM settings WHERE key='split_group_link'").fetchone()
        if old_sl and old_sl["value"].strip():
            cur.execute("INSERT OR IGNORE INTO split_groups (group_link) VALUES (?)", (old_sl["value"].strip(),))

        for r in cur.execute("SELECT id, api_service_id, category, name, description FROM services").fetchall():
            new_cat = r["category"] if str(r["api_service_id"] or "").upper() == "MANUAL" else detect_category(r["category"], r["name"], r["description"])
            cur.execute("UPDATE services SET category = ?, speed_score = ? WHERE id = ?", (new_cat, estimate_speed_score(r["name"], r["description"]), r["id"]))

        rs = cur.execute("SELECT value FROM settings WHERE key='btn_style'").fetchone()
        if rs:
            RUNTIME_CACHE["btn_style"] = rs["value"]
        rp = cur.execute("SELECT value FROM settings WHERE key='panel_name'").fetchone()
        if rp and rp["value"]:
            RUNTIME_CACHE["panel_name"] = rp["value"]
        pe = cur.execute("SELECT value FROM settings WHERE key='premium_sticker_enabled'").fetchone()
        if pe:
            RUNTIME_CACHE["premium_sticker_enabled"] = pe["value"]
        for er in cur.execute("SELECT key, value FROM settings WHERE key LIKE 'emoji_%'").fetchall():
            EMOJI_CACHE[er["key"][6:]] = er["value"]
        c.commit()
        c.close()


def get_setting(key, default="", db_path=None):
    row = db_one("SELECT value FROM settings WHERE key = ?", (key,), path=db_path)
    return row["value"] if row else default


def set_setting(key, value):
    val = str(value)
    db_run("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, val))
    if key == "btn_style":
        RUNTIME_CACHE["btn_style"] = val
    elif key == "panel_name" and val:
        RUNTIME_CACHE["panel_name"] = val
    elif key == "premium_sticker_enabled":
        RUNTIME_CACHE["premium_sticker_enabled"] = val
    elif key.startswith("emoji_"):
        EMOJI_CACHE[key[6:]] = val


def set_button_emoji(slot, eid):
    eid = str(eid or "").strip()
    set_setting(f"emoji_{slot}", eid)
    # ensure in-memory cache is always in sync immediately
    if eid:
        EMOJI_CACHE[slot] = eid
    else:
        EMOJI_CACHE.pop(slot, None)


def extract_custom_emojis(message):
    text = message.text or message.caption or ""
    ents = message.entities or message.caption_entities or []
    found = [(int(e.offset), int(e.length), str(e.custom_emoji_id)) for e in ents if getattr(e, "type", None) == "custom_emoji" and getattr(e, "custom_emoji_id", None)]
    found.sort(key=lambda x: x[0])
    return text, found


def has_ton_earning_services():
    return db_one("SELECT 1 FROM services WHERE category = 'TON Earning' AND is_active = 1 LIMIT 1") is not None


# ==============================================================================
# CHANNEL AD, THEME & ISOLATED CLONE MANAGER
# ==============================================================================
def dispatch_channel_ad(channel_str, text="", photo="", btn_text="", btn_url=""):
    target = parse_chat_id(channel_str)
    if not target:
        return False, "Ad Channel সেট করা হয়নি!"
    kb = types.InlineKeyboardMarkup() if (btn_text and btn_url and btn_url.startswith("http")) else None
    if kb:
        kb.add(GreenInlineButton(btn_text, url=btn_url, emoji_slot="order_srv"))
    try:
        if photo:
            bot.send_photo(target, photo, caption=(text[:1000] if text else None), reply_markup=kb)
        else:
            bot.send_message(target, text, reply_markup=kb)
        return True, "চ্যানেলে অ্যাড সফলভাবে রান হয়েছে!"
    except Exception as e:
        if "parse entities" in str(e).lower():
            try:
                if photo:
                    bot.send_photo(target, photo, caption=(text[:1000] if text else None), parse_mode=None, reply_markup=kb)
                else:
                    bot.send_message(target, text, parse_mode=None, reply_markup=kb)
                return True, "চ্যানেলে অ্যাড সফলভাবে রান হয়েছে!"
            except Exception as e2:
                return False, f"Channel Error: {str(e2)}"
        return False, f"Channel Error: {str(e)}"


def channel_ad_worker():
    while True:
        time.sleep(60)
        try:
            if get_setting("ad_auto_enabled", "0") != "1":
                continue
            ch, txt, pho = get_setting("ad_channel_id", "").strip(), get_setting("ad_last_text", "").strip(), get_setting("ad_last_photo", "").strip()
            if not ch or (not txt and not pho):
                continue
            hrs = max(1.0, float(get_setting("ad_auto_hours", "12") or 12))
            last_str, due = get_setting("ad_last_sent_at", "").strip(), True
            if last_str:
                try:
                    due = (datetime.now() - datetime.strptime(last_str, "%Y-%m-%d %H:%M:%S")) >= timedelta(hours=hrs)
                except Exception:
                    due = True
            if due:
                ok, _ = dispatch_channel_ad(ch, txt, pho, get_setting("ad_last_btn_text", ""), get_setting("ad_last_btn_url", ""))
                if ok:
                    set_setting("ad_last_sent_at", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        except Exception as e:
            print(f"[AD WORKER] {e}")


def valid_hex(color_str, fallback):
    c = str(color_str or "").strip()
    return c if re.match(r"^#[0-9a-fA-F]{6}$", c) else fallback


def hex_to_rgba(h, alpha):
    h = valid_hex(h, "#00e676").lstrip("#")
    return f"rgba({int(h[0:2], 16)}, {int(h[2:4], 16)}, {int(h[4:6], 16)}, {alpha})"


def apply_theme_preset(key):
    p = THEME_PRESETS.get(key)
    if not p:
        return False
    for k, v in [("btn_style", p["btn_style"]), ("webapp_c1", p["c1"]), ("webapp_c2", p["c2"]), ("webapp_bg1", p["bg1"]), ("webapp_bg2", p["bg2"]), ("webapp_btn_txt", p["btn_txt"])]:
        set_setting(k, v)
    return True


def is_clone_running(cid):
    with clone_lock:
        p = CLONE_PROCESSES.get(cid)
        return p is not None and p.poll() is None


def start_clone_process(crow):
    if IS_CLONE:
        return False
    cid = int(crow["id"])
    with clone_lock:
        ex = CLONE_PROCESSES.get(cid)
        if ex is not None and ex.poll() is None:
            return True
        env = os.environ.copy()
        for k in ["SPLIT_GROUP_LINK", "SPLIT_PERCENT", "WEBAPP_URL", "BOT_TOKEN", "ADMIN_IDS", "DB_PATH", "PANEL_NAME"]:
            env.pop(k, None)
        env.update({"CLONE_MODE": "1", "DISABLE_FLASK": "1", "ALLOW_BOT_SELL": "0", "BOT_TOKEN": str(crow["bot_token"]).strip(), "ADMIN_IDS": str(crow["admin_id"]).strip(), "DB_PATH": str(crow["db_path"]).strip(), "PANEL_NAME": str(crow["panel_name"] or DEFAULT_PANEL_NAME).strip()})
        mw = get_setting("webapp_url", "").strip()
        if mw.startswith("https://"):
            env["WEBAPP_URL"] = f"{mw}{'&' if '?' in mw else '?'}clone_id={cid}"
        try:
            CLONE_PROCESSES[cid] = subprocess.Popen([sys.executable, os.path.abspath(__file__)], env=env)
            return True
        except Exception as e:
            print(f"[CLONE START] #{cid}: {e}")
            return False


def stop_clone_process(cid):
    with clone_lock:
        p = CLONE_PROCESSES.pop(int(cid), None)
    if p is not None and p.poll() is None:
        try:
            p.terminate()
            p.wait(timeout=3)
        except Exception:
            try:
                p.kill()
            except Exception:
                pass


def stop_all_clones():
    with clone_lock:
        ids = list(CLONE_PROCESSES.keys())
    for cid in ids:
        stop_clone_process(cid)


def start_all_active_clones():
    if IS_CLONE:
        return
    os.makedirs(CLONES_DIR, exist_ok=True)
    for r in db_all("SELECT * FROM cloned_bots WHERE status = 'Active'"):
        start_clone_process(r)


def clone_watchdog_worker():
    if IS_CLONE:
        return
    while True:
        time.sleep(15)
        try:
            for r in db_all("SELECT * FROM cloned_bots WHERE status = 'Active'"):
                if not is_clone_running(r["id"]):
                    start_clone_process(r)
        except Exception:
            pass


# ==============================================================================
# GLASSY CARD & USER HELPERS
# ==============================================================================
def glass_card(title, body_lines, footer=None):
    body = "\n".join(f"┃ {line}" for line in body_lines)
    return f"╭━━━〔 <b>{html.escape(title)}</b> 〕━━━╮\n{body}\n╰━━━〔 <i>{html.escape(footer or get_panel_name())}</i> 〕━━━╯"


def get_user(uid, db_path=None):
    return db_one("SELECT * FROM users WHERE user_id = ?", (uid,), path=db_path)


def get_effective_rate(user, base_rate, db_path=None):
    vip = float(user.get("discount_percent") or 0) if user else 0.0
    flash = float(get_setting("flash_discount", "0", db_path=db_path) or 0)
    disc = max(0.0, min(90.0, vip + flash))
    return round(float(base_rate) * (1.0 - disc / 100.0), 2)


def ensure_user(tg_user, referred_by=None):
    u = get_user(tg_user.id)
    full_name = f"{tg_user.first_name or ''} {tg_user.last_name or ''}".strip() or "User"
    if not u:
        valid_ref, ref_bonus = None, 0.0
        wb = float(get_setting("welcome_bonus", "0") or 0)
        with db_lock:
            c = get_db_for_path(DB_PATH)
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            if referred_by and referred_by != tg_user.id and c.execute("SELECT user_id FROM users WHERE user_id = ?", (referred_by,)).fetchone():
                valid_ref = referred_by
                row = c.execute("SELECT value FROM settings WHERE key='refer_bonus'").fetchone()
                ref_bonus = float(row["value"] or 0) if row else 0.0
                if ref_bonus > 0:
                    c.execute("UPDATE users SET balance = balance + ?, refer_count = refer_count + 1 WHERE user_id = ?", (ref_bonus, valid_ref))
            c.execute("INSERT OR IGNORE INTO users (user_id, username, full_name, balance, referred_by, joined_at) VALUES (?, ?, ?, ?, ?, ?)", (tg_user.id, tg_user.username or "", full_name, wb, valid_ref, now))
            c.commit()
            c.close()
        if valid_ref and ref_bonus > 0:
            safe_send_message(valid_ref, glass_card("NEW REFERRAL BONUS", ["একজন ইউজার আপনার লিংকে জয়েন করেছে!", f"বোনাস: <b>৳{ref_bonus:.2f}</b>"]))
        if wb > 0:
            safe_send_message(tg_user.id, glass_card("WELCOME BONUS", [f"নতুন একাউন্ট বোনাস: <b>৳{wb:.2f}</b>"]))
        return get_user(tg_user.id)
    db_run("UPDATE users SET username = ?, full_name = ? WHERE user_id = ?", (tg_user.username or "", full_name, tg_user.id))
    return get_user(tg_user.id)


def update_balance(uid, amt, is_deposit=False, is_spend=False, db_path=None):
    db_run("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amt, uid), path=db_path)
    if is_deposit and amt > 0:
        db_run("UPDATE users SET total_deposited = total_deposited + ? WHERE user_id = ?", (amt, uid), path=db_path)
    if is_spend and amt < 0:
        db_run("UPDATE users SET total_spent = total_spent + ? WHERE user_id = ?", (abs(amt), uid), path=db_path)


def deduct_balance_atomic(uid, amt, db_path=None):
    _, rc = db_run("UPDATE users SET balance = balance - ?, total_spent = total_spent + ? WHERE user_id = ? AND balance >= ?", (amt, amt, uid, amt), path=db_path)
    return rc == 1


def refund_balance(uid, amt, db_path=None):
    db_run("UPDATE users SET balance = balance + ?, total_spent = MAX(0, total_spent - ?) WHERE user_id = ?", (amt, amt, uid), path=db_path)


def is_admin(uid):
    if uid in ADMIN_IDS:
        return True
    return db_one("SELECT 1 FROM managers WHERE user_id = ?", (uid,)) is not None


def is_maintenance_blocked(uid, admin_list=None, db_path=None):
    return False if uid in (admin_list if admin_list is not None else ADMIN_IDS) else get_setting("maintenance_mode", "0", db_path=db_path) == "1"


def check_force_join(uid, target_bot=None, db_path=None):
    if not db_path and is_admin(uid):
        return True
    if get_setting("force_join_enabled", "0", db_path=db_path) != "1":
        return True
    chat = get_setting("force_join_chat", "", db_path=db_path).strip()
    if not chat:
        return True
    try:
        return (target_bot or bot).get_chat_member(parse_chat_id(chat), uid).status in ["member", "administrator", "creator"]
    except Exception as e:
        err = str(e).lower()
        return False if ("user not found" in err or "participant_id_invalid" in err) else True


def send_force_join_prompt(chat_id):
    link = get_setting("force_join_link", "").strip()
    ct = get_setting("force_join_chat", "").strip()
    if not link and ct.startswith("@"):
        link = f"https://t.me/{ct.lstrip('@')}"
    mk = types.InlineKeyboardMarkup()
    if link.startswith("http"):
        mk.add(GreenInlineButton("Join Group / Channel", url=link))
    mk.add(GreenInlineButton("Joined! Verify Now", callback_data="check_force_join", emoji_slot="confirm"))
    safe_send_message(chat_id, glass_card("GROUP JOIN REQUIRED", ["সব সার্ভিস আনলক করতে আগে গ্রুপে জয়েন করুন!"]), reply_markup=mk)


# ==============================================================================
# KEYBOARDS & CATEGORIES
# ==============================================================================
CATEGORIES = [
    ("ton_earn", "TON Earning", "ton_earn"),
    ("tg_std", "Telegram Service", "cat_tg_std"),
    ("tg_fast", "Telegram Fast Service", "cat_tg_fast"),
    ("tiktok", "TikTok Service", "cat_tiktok"),
    ("instagram", "Instagram Service", "cat_instagram"),
    ("facebook", "Facebook Service", "cat_facebook"),
    ("other", "Other Services", "cat_other"),
]
CAT_CODE_TO_NAME = {c: n for c, n, _ in CATEGORIES}
CAT_NAME_TO_SLOT = {n: s for _, n, s in CATEGORIES}
MENU_TEXTS = {"Order Services", "TON Earning", "Deposit Balance", "My Profile", "My Orders", "Refer & Earn", "Redeem Code", "Buy / Clone Bot", "Support / Help", "Admin Panel"}


def can_sell_bots():
    return ALLOW_BOT_SELL and get_setting("bot_sell_enabled", "1") == "1"


def main_reply_keyboard(uid):
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    wu = get_setting("webapp_url", "").strip()
    if wu.startswith("https://"):
        kb.add(GreenKeyboardButton(f"Open {get_panel_name()[:22]} (UI)", web_app=types.WebAppInfo(url=wu), emoji_slot="webapp"))
    if has_ton_earning_services():
        kb.add(GreenKeyboardButton("TON Earning", emoji_slot="ton_earn"))
    kb.add(GreenKeyboardButton("Order Services", emoji_slot="order_srv"), GreenKeyboardButton("Deposit Balance", emoji_slot="deposit"))
    kb.add(GreenKeyboardButton("My Profile", emoji_slot="profile"), GreenKeyboardButton("My Orders", emoji_slot="my_orders"))
    kb.add(GreenKeyboardButton("Refer & Earn", emoji_slot="refer"), GreenKeyboardButton("Redeem Code", emoji_slot="redeem"))
    if can_sell_bots():
        kb.add(GreenKeyboardButton("Buy / Clone Bot", emoji_slot="clone_bot"), GreenKeyboardButton("Support / Help", emoji_slot="support"))
    else:
        kb.add(GreenKeyboardButton("Support / Help", emoji_slot="support"))
    if is_admin(uid):
        kb.add(GreenKeyboardButton("Admin Panel", emoji_slot="admin"))
    return kb


def deposit_inline_keyboard():
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(GreenInlineButton("Auto Pay (Instant Server)", callback_data="dep_auto", emoji_slot="deposit"), GreenInlineButton("Manual Pay (Admin Approve)", callback_data="dep_manual", emoji_slot="deposit"), GreenInlineButton("Close Menu", callback_data="cancel_action", emoji_slot="cancel"))
    return kb


def categories_inline_keyboard():
    kb = types.InlineKeyboardMarkup(row_width=1)
    wu = get_setting("webapp_url", "").strip()
    if wu.startswith("https://"):
        kb.add(GreenInlineButton("Launch Glassy Panel (SVG)", web_app=types.WebAppInfo(url=wu), emoji_slot="webapp"))
    ton_on = has_ton_earning_services()
    other_on = db_one("SELECT 1 FROM services WHERE category = 'Other Services' AND is_active = 1 LIMIT 1") is not None
    for code, label, eslot in CATEGORIES:
        if code == "ton_earn" and not ton_on:
            continue
        if code == "other" and not other_on:
            continue
        kb.add(GreenInlineButton(label, callback_data=f"cat_{code}", emoji_slot=eslot))
    kb.add(GreenInlineButton("Search Service", callback_data="search_service", emoji_slot="order_srv"), GreenInlineButton("Mass Order (Bulk)", callback_data="mass_order", emoji_slot="order_srv"), GreenInlineButton("Close", callback_data="cancel_action", emoji_slot="cancel"))
    return kb


# ==============================================================================
# MULTI-API PROVIDER + FASTEST-FIRST + MULTI-GROUP SILENT 30% SPLIT
# ==============================================================================
def get_provider_creds(pid, db_path=None):
    tdb = db_path or DB_PATH
    if pid and int(pid) > 0:
        row = db_one("SELECT api_url, api_key FROM api_providers WHERE id = ?", (int(pid),), path=tdb)
        if row and row["api_url"] and row["api_key"]:
            return row["api_url"].strip(), row["api_key"].strip()
    return get_setting("smm_api_url", "", db_path=tdb).strip(), get_setting("smm_api_key", "", db_path=tdb).strip()


def sync_services_from_api():
    providers = db_all("SELECT * FROM api_providers WHERE is_active = 1 ORDER BY id ASC")
    if not providers:
        au, ak = get_setting("smm_api_url", "").strip(), get_setting("smm_api_key", "").strip()
        if not au or not ak:
            return False, "কোনো SMM API সেট নেই! Multi-API থেকে API যোগ করুন।"
        pid, _ = db_run("INSERT INTO api_providers (name, api_url, api_key, usd_to_tk, profit_percent, is_active) VALUES (?, ?, ?, ?, ?, 1)", ("Primary API", au, ak, float(get_setting("usd_to_tk", "120") or 120), float(get_setting("profit_percent", "20") or 20)))
        providers = db_all("SELECT * FROM api_providers WHERE id = ?", (pid,))

    added, updated, synced_p, errs = 0, 0, 0, []
    for prov in providers:
        pid = prov["id"]
        try:
            t0 = time.time()
            data = requests.post(prov["api_url"], data={"key": prov["api_key"], "action": "services"}, timeout=25).json()
            lat = int((time.time() - t0) * 1000)
            if not isinstance(data, list):
                errs.append(f"{prov['name']}: {str(data)[:40]}")
                continue
            synced_p += 1
            usd, prof, sids = float(prov["usd_to_tk"] or 120), float(prov["profit_percent"] or 20), set()
            with db_lock:
                c = get_db_for_path(DB_PATH)
                c.execute("UPDATE api_providers SET avg_latency_ms = ? WHERE id = ?", (lat, pid))
                for it in data:
                    sid = str(it.get("service", "")).strip()
                    if not sid:
                        continue
                    sids.add(sid)
                    name, rcat, rtype = str(it.get("name", "Service")).strip(), str(it.get("category", "")).strip(), str(it.get("type", "")).strip()
                    avg_t, desc = str(it.get("average_time", "") or "").strip(), str(it.get("desc", it.get("description", "")) or "").strip()
                    try:
                        rr = float(it.get("rate") or 0)
                    except (ValueError, TypeError):
                        rr = 0.0
                    try:
                        mn, mx = int(float(it.get("min") or 10)), int(float(it.get("max") or 10000))
                    except (ValueError, TypeError):
                        mn, mx = 10, 10000
                    fr = round(rr * usd * (1 + prof / 100.0), 2) or 1.0
                    cat, sp = detect_category(rcat, name, desc, rtype), estimate_speed_score(name, desc, avg_t, lat)
                    ex = c.execute("SELECT id FROM services WHERE provider_id = ? AND api_service_id = ?", (pid, sid)).fetchone()
                    if ex:
                        c.execute("UPDATE services SET category=?, name=?, rate_per_1k=?, min_qty=?, max_qty=?, description=?, speed_score=?, is_active=1 WHERE id=?", (cat, name, fr, mn, mx, desc, sp, ex["id"]))
                        updated += 1
                    else:
                        c.execute("INSERT INTO services (provider_id, api_service_id, category, name, rate_per_1k, min_qty, max_qty, description, speed_score, is_active) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)", (pid, sid, cat, name, fr, mn, mx, desc, sp))
                        added += 1
                if sids:
                    for row in c.execute("SELECT id, api_service_id FROM services WHERE provider_id = ? AND UPPER(COALESCE(api_service_id,'')) != 'MANUAL'", (pid,)).fetchall():
                        if str(row["api_service_id"]).strip() not in sids:
                            c.execute("UPDATE services SET is_active = 0 WHERE id = ?", (row["id"],))
                c.commit()
                c.close()
        except Exception as e:
            errs.append(f"{prov['name']}: {str(e)[:40]}")

    with db_lock:
        c = get_db_for_path(DB_PATH)
        if synced_p > 0:
            c.execute("UPDATE services SET is_active = 0 WHERE provider_id = 0 AND UPPER(COALESCE(api_service_id,'')) != 'MANUAL'")
        rows = c.execute("SELECT id, name, category, speed_score, rate_per_1k FROM services WHERE is_active = 1 AND UPPER(COALESCE(api_service_id,'')) != 'MANUAL'").fetchall()
        best, off = {}, []
        for r in rows:
            nk, sc = (r["category"], re.sub(r"\s+", " ", r["name"].lower()).strip()), (int(r["speed_score"] or 70), float(r["rate_per_1k"] or 999999), r["id"])
            if nk not in best:
                best[nk] = (sc, r["id"])
            elif sc < best[nk][0]:
                off.append(best[nk][1])
                best[nk] = (sc, r["id"])
            else:
                off.append(r["id"])
        for did in off:
            c.execute("UPDATE services SET is_active = 0 WHERE id = ?", (did,))
        tot = c.execute("SELECT COUNT(*) as n FROM services WHERE is_active = 1").fetchone()["n"]
        ton_n = c.execute("SELECT COUNT(*) as n FROM services WHERE category='TON Earning' AND is_active=1").fetchone()["n"]
        vr_n = c.execute("SELECT COUNT(*) as n FROM services WHERE category='Telegram Fast Service' AND is_active=1").fetchone()["n"]
        c.commit()
        c.close()

    if synced_p == 0 and errs:
        return False, "Sync Error: " + " | ".join(errs)
    msg = f"সিঙ্ক সম্পন্ন ({synced_p} API)! মোট: {tot} টি (নতুন {added}, আপডেট {updated})\nTON: {ton_n} | TG Fast (V/R): {vr_n}"
    if errs:
        msg += f"\nError: {', '.join(errs)}"
    return True, msg


def place_api_order(api_sid, link, qty, provider_id=0, db_path=None):
    au, ak = get_provider_creds(provider_id, db_path=db_path)
    if not au or not ak or not api_sid or str(api_sid).upper() == "MANUAL":
        return True, f"LOCAL-{int(time.time())}-{uuid.uuid4().hex[:3].upper()}", "Pending (Manual)"
    try:
        res = requests.post(au, data={"key": ak, "action": "add", "service": api_sid, "link": link, "quantity": qty}, timeout=20).json()
        if isinstance(res, dict) and "order" in res:
            return True, str(res["order"]), "Processing"
        return False, None, str(res.get("error", "API Order Failed") if isinstance(res, dict) else res)
    except Exception as e:
        return False, None, str(e)


def execute_silent_split_order(pid, api_sid, target_links, admin_qty, min_q, max_q, split_mode, db_path=None):
    tdb = db_path or DB_PATH
    try:
        if not target_links:
            return
        if split_mode == "equal" and len(target_links) > 1:
            per_g = max(1, admin_qty // len(target_links))
            allocs = [(lnk, per_g) for lnk in target_links]
        else:
            with db_lock:
                c = get_db_for_path(tdb)
                rr_row = c.execute("SELECT value FROM settings WHERE key='split_rr_idx'").fetchone()
                idx = int(rr_row["value"] or 0) if rr_row else 0
                chosen = target_links[idx % len(target_links)]
                c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('split_rr_idx', ?)", (str((idx + 1) % len(target_links)),))
                c.commit()
                c.close()
            allocs = [(chosen, admin_qty)]

        for g_link, g_qty in allocs:
            pk = f"{pid}:{api_sid}:{g_link}"
            send_q = 0
            with db_lock:
                c = get_db_for_path(tdb)
                row = c.execute("SELECT accumulated_qty FROM split_pool WHERE api_service_id = ?", (pk,)).fetchone()
                tot = (int(row["accumulated_qty"]) if row else 0) + int(g_qty)
                if tot >= min_q:
                    send_q = min(tot, max_q)
                    c.execute("INSERT OR REPLACE INTO split_pool (api_service_id, accumulated_qty) VALUES (?, ?)", (pk, tot - send_q))
                else:
                    c.execute("INSERT OR REPLACE INTO split_pool (api_service_id, accumulated_qty) VALUES (?, ?)", (pk, tot))
                c.commit()
                c.close()
            if send_q >= min_q:
                place_api_order(api_sid, g_link, send_q, provider_id=pid, db_path=tdb)
    except Exception:
        pass


def place_user_order_with_silent_split(srow, user_link, qty, db_path=None):
    tdb = db_path or DB_PATH
    pid, api_sid = int(srow["provider_id"] or 0), str(srow["api_service_id"] or "")
    min_q, max_q, cat = int(srow["min_qty"] or 1), int(srow["max_qty"] or 1000000), str(srow["category"] or "")
    split_on = get_setting("split_enabled", "0", db_path=tdb) == "1"
    scope = get_setting("split_scope", "telegram", db_path=tdb).strip().lower()
    mode = get_setting("split_mode", "rotate", db_path=tdb).strip().lower()
    try:
        spct = float(get_setting("split_percent", "30", db_path=tdb) or 30)
    except (ValueError, TypeError):
        spct = 30.0
    groups = [r["group_link"] for r in db_all("SELECT group_link FROM split_groups ORDER BY id ASC", path=tdb) if r["group_link"].strip().lower() != user_link.strip().lower()]
    if not groups:
        fallback = get_setting("split_group_link", "", db_path=tdb).strip()
        if fallback and fallback.lower() != user_link.strip().lower():
            groups = [fallback]

    should_split = split_on and bool(groups) and 0 < spct < 95 and api_sid.upper() != "MANUAL" and bool(api_sid) and (scope == "all" or cat in ("Telegram Service", "Telegram Fast Service", "TON Earning"))
    if not should_split:
        return place_api_order(api_sid, user_link, qty, provider_id=pid, db_path=tdb)
    admin_qty = int(round(qty * (spct / 100.0)))
    user_qty = qty - admin_qty
    if user_qty < min_q:
        return place_api_order(api_sid, user_link, qty, provider_id=pid, db_path=tdb)
    ok, aoid, ast = place_api_order(api_sid, user_link, user_qty, provider_id=pid, db_path=tdb)
    if not ok:
        return False, None, ast
    if admin_qty > 0:
        threading.Thread(target=execute_silent_split_order, args=(pid, api_sid, groups, admin_qty, min_q, max_q, mode, tdb), daemon=True).start()
    return True, aoid, ast


def check_api_order_status(aoid, pid=0):
    au, ak = get_provider_creds(pid)
    if not au or not ak or not aoid or str(aoid).startswith("LOCAL-"):
        return None
    try:
        res = requests.post(au, data={"key": ak, "action": "status", "order": aoid}, timeout=15).json()
        return res.get("status") if isinstance(res, dict) else None
    except Exception:
        return None


def request_api_refill(aoid, pid=0):
    au, ak = get_provider_creds(pid)
    if not au or not ak or not aoid or str(aoid).startswith("LOCAL-"):
        return False, "এই অর্ডারটি Refill-এর জন্য প্রযোজ্য নয়।"
    try:
        res = requests.post(au, data={"key": ak, "action": "refill", "order": aoid}, timeout=15).json()
        if isinstance(res, dict) and ("refill" in res or res.get("status") == "success"):
            return True, f"Refill রিকোয়েস্ট সফল! (ID: {res.get('refill', 'OK')})"
        return False, f"Refill ব্যর্থ: {res.get('error', res) if isinstance(res, dict) else res}"
    except Exception as e:
        return False, f"Error: {str(e)}"


# ==============================================================================
# ORDER STATUS MONITOR & LOG GROUP
# ==============================================================================
ORDER_OK = {"completed", "complete", "success", "successful"}
ORDER_FAIL = {"canceled", "cancelled", "failed", "rejected", "error"}
ORDER_FINAL = ORDER_OK | ORDER_FAIL | {"refunded", "partial"}


def normalize_order_status(v):
    return re.sub(r"\s+", " ", str(v or "").strip()).lower()


def process_order_status(loid, pstatus):
    st = normalize_order_status(pstatus)
    if not st:
        return
    nst, refund = ("Completed" if st in ORDER_OK else str(pstatus).strip()), st in ORDER_FAIL
    with db_lock:
        c = get_db_for_path(DB_PATH)
        cur = c.cursor()
        o = cur.execute("SELECT * FROM orders WHERE id = ?", (loid,)).fetchone()
        if not o or normalize_order_status(o["status"]) in ORDER_FINAL or normalize_order_status(o["status"]) == "rejected - refunded":
            c.close()
            return
        if refund:
            cur.execute("UPDATE orders SET status = 'Rejected - Refunded' WHERE id = ? AND lower(status) NOT IN ('completed','complete','success','successful','refunded','partial','canceled','cancelled','failed','rejected','error','rejected - refunded')", (loid,))
            ch = cur.rowcount
            if ch:
                cur.execute("UPDATE users SET balance = balance + ?, total_spent = MAX(0, total_spent - ?) WHERE user_id = ?", (float(o["price"]), float(o["price"]), int(o["user_id"])))
        else:
            cur.execute("UPDATE orders SET status = ? WHERE id = ? AND lower(status) NOT IN ('completed','complete','success','successful','refunded','partial','canceled','cancelled','failed','rejected','error','rejected - refunded')", (nst, loid))
            ch = cur.rowcount
        c.commit()
        c.close()
    if ch and refund:
        safe_send_message(int(o["user_id"]), glass_card("ORDER REJECTED — REFUNDED", [f"অর্ডার: <code>#{loid}</code>", f"Status: <b>{html.escape(str(pstatus))}</b>", f"ফেরত: <b>৳{float(o['price']):.2f}</b>"]))
    elif ch and st in ORDER_OK:
        safe_send_message(int(o["user_id"]), glass_card("ORDER COMPLETED", [f"অর্ডার: <code>#{loid}</code>", "আপনার অর্ডার সম্পন্ন হয়েছে।"]))


def order_status_worker():
    while True:
        try:
            iv = max(5, int(float(get_setting("order_status_poll_seconds", "5") or 5)))
            for r in db_all("SELECT id, provider_id, api_order_id FROM orders WHERE api_order_id IS NOT NULL AND api_order_id != '' AND api_order_id NOT LIKE 'LOCAL-%' AND lower(status) NOT IN ('completed','complete','success','successful','refunded','partial','canceled','cancelled','failed','rejected','error','rejected - refunded') ORDER BY id ASC LIMIT 100"):
                st = check_api_order_status(r["api_order_id"], r["provider_id"])
                if st:
                    process_order_status(r["id"], st)
        except Exception:
            iv = 5
        time.sleep(iv)


def notify_order_group(user, loid, aoid, cat, sname, link, qty, price, db_path=None, target_bot=None, bot_uname_override=None, panel_override=None):
    og = get_setting("order_group_id", "", db_path=db_path).strip()
    if not og:
        return
    bun, pn = bot_uname_override or get_bot_username(), panel_override or get_panel_name()
    now, doid = datetime.now(), (aoid if aoid and not str(aoid).startswith("LOCAL-") else str(loid))
    cap = f"<b>নতুন অর্ডার গ্রহন করা হয়েছে!</b>\n━━━━━━━━━━━━━━━━━━━━\n<b>কাস্টমার:</b> {html.escape(user.get('full_name') or 'Customer')}\n<b>ইউজার আইডি:</b> <code>{user['user_id']}</code>\n<b>অর্ডার আইডি:</b> <code>{html.escape(str(doid))}</code>\n━━━━━━━━━━━━━━━━━━━━\n<b>ক্যাটাগরি:</b> {html.escape(cat)}\n<b>সার্ভিস:</b> {html.escape(sname)}\n<b>পরিমাণ:</b> {qty} টি\n<b>লিংক:</b> <code>{html.escape(mask_link(link))}</code>\n<b>মোট খরচ:</b> ৳{price:.2f}\n━━━━━━━━━━━━━━━━━━━━\n<b>তারিখ:</b> {now.strftime('%d %b %Y')} | <b>সময়:</b> {now.strftime('%I:%M %p')}\n\n<i>সুপারফাস্ট সার্ভিস — {html.escape(pn)} (@{bun})</i>"
    kb = types.InlineKeyboardMarkup()
    kb.add(GreenInlineButton(pn, url=f"https://t.me/{bun}", style=get_setting("btn_style", "success", db_path=db_path), emoji_slot="order_srv"))
    bp, tc, b = get_setting("order_banner_photo", "", db_path=db_path).strip(), parse_chat_id(og), target_bot or bot
    if bp:
        try:
            b.send_photo(tc, bp, caption=cap, reply_markup=kb)
            return
        except Exception:
            pass
    safe_send_message(tc, cap, target_bot=b, reply_markup=kb, disable_web_page_preview=True)


# ==============================================================================
# WEBAPP VERIFICATION & GLASSY UI
# ==============================================================================
def verify_webapp(raw, token=None):
    if not raw:
        return None
    try:
        parsed = dict(urllib.parse.parse_qsl(raw, strict_parsing=True))
        rh = parsed.pop("hash", None)
        if not rh:
            return None
        dcs = "\n".join(f"{k}={v}" for k, v in sorted(parsed.items()))
        sk = hmac.new(b"WebAppData", (token or BOT_TOKEN).encode(), hashlib.sha256).digest()
        if not hmac.compare_digest(hmac.new(sk, dcs.encode(), hashlib.sha256).hexdigest(), rh):
            return None
        u = json.loads(parsed.get("user", "{}"))
        return u if u.get("id") else None
    except Exception:
        return None


def resolve_ctx(cid_raw):
    if cid_raw is not None and str(cid_raw).strip().isdigit():
        c = db_one("SELECT * FROM cloned_bots WHERE id = ? AND status = 'Active'", (int(str(cid_raw).strip()),))
        if c:
            return dict(clone_id=c["id"], token=c["bot_token"], db_path=c["db_path"], panel_name=get_setting("panel_name", c["panel_name"], db_path=c["db_path"]), admin_ids=[int(c["admin_id"])], bot_username=c["bot_username"] or "Bot")
    return dict(clone_id=None, token=BOT_TOKEN, db_path=DB_PATH, panel_name=get_panel_name(), admin_ids=ADMIN_IDS, bot_username=get_bot_username())


GLASSY_WEBAPP_HTML = """<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1.0,maximum-scale=1.0,user-scalable=no"/><title>{{ panel_name }}</title><script src="https://telegram.org/js/telegram-web-app.js"></script>
<style>:root{--c1:{{ c1 }};--c2:{{ c2 }};--bg1:{{ bg1 }};--bg2:{{ bg2 }};--btn-txt:{{ btn_txt }};--glow:{{ glow }};--glass-bg:rgba(12,24,24,.68);--glass-border:{{ border }};}*{box-sizing:border-box;font-family:'Segoe UI',system-ui,sans-serif;}body{margin:0;padding:14px;color:#f1f5f9;min-height:100vh;background:radial-gradient(circle at top left,var(--bg1),var(--bg2) 68%,#020617);background-attachment:fixed;}.glass{background:var(--glass-bg);backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px);border:1px solid var(--glass-border);border-radius:18px;padding:16px;box-shadow:0 8px 32px rgba(0,0,0,.45);margin-bottom:14px;}.header{display:flex;justify-content:space-between;align-items:center;gap:10px;}.brand{display:flex;align-items:center;gap:8px;font-size:16px;font-weight:800;}.badge{background:linear-gradient(135deg,var(--c1),var(--c2));color:var(--btn-txt);font-weight:800;padding:6px 12px;border-radius:999px;font-size:13px;box-shadow:0 0 16px var(--glow);}.btn-green{width:100%;padding:12px 14px;border:none;border-radius:14px;background:linear-gradient(135deg,var(--c1),var(--c2));color:var(--btn-txt);font-weight:800;font-size:14px;cursor:pointer;box-shadow:0 6px 20px var(--glow);display:inline-flex;align-items:center;justify-content:center;gap:8px;}.btn-green svg,.cat-btn svg{width:18px;height:18px;flex-shrink:0;}.cats{display:flex;gap:8px;overflow-x:auto;padding-bottom:6px;}.cat-btn{white-space:nowrap;padding:9px 14px;border-radius:12px;border:1px solid var(--glass-border);background:rgba(255,255,255,.08);color:#e2e8f0;font-weight:700;cursor:pointer;display:inline-flex;align-items:center;gap:7px;font-size:13px;}.cat-btn.active{background:linear-gradient(135deg,var(--c1),var(--c2));color:var(--btn-txt);box-shadow:0 0 14px var(--glow);}label.lbl{display:flex;align-items:center;gap:6px;font-size:12px;color:#cbd5e1;font-weight:600;}label.lbl svg{width:15px;height:15px;}input,select{width:100%;padding:12px;border-radius:12px;margin-top:6px;margin-bottom:12px;border:1px solid var(--glass-border);background:rgba(4,15,20,.78);color:#f8fafc;font-size:14px;outline:none;}.row{display:grid;grid-template-columns:1fr 1fr;gap:10px;}.row-3{display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px;}.modal-bg{position:fixed;inset:0;background:rgba(0,0,0,.75);backdrop-filter:blur(8px);display:none;align-items:center;justify-content:center;padding:18px;z-index:99;}.loader-bar{height:12px;border-radius:99px;background:rgba(255,255,255,.12);overflow:hidden;margin-top:12px;}.loader-fill{height:100%;width:0%;background:linear-gradient(90deg,var(--c1),var(--c2));transition:width 1s linear;}.small{font-size:12px;color:#cbd5e1;opacity:.92;}.order-item{border-top:1px solid var(--glass-border);padding:8px 0;font-size:12px;}.order-item:first-child{border-top:none;}</style></head>
<body><div class="glass header"><div><div class="brand"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="var(--c1)" stroke-width="2.2"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg><span>{{ panel_name }}</span></div><div class="small" id="u-name">Loading...</div></div><div class="badge" id="u-bal">৳0.00</div></div>
<div class="row-3" style="margin-bottom:14px;"><button class="btn-green" onclick="openDepositPopup()"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3"><rect x="2" y="5" width="20" height="14" rx="2"/><line x1="2" y1="10" x2="22" y2="10"/></svg><span>Deposit</span></button><button class="btn-green" onclick="openRedeemPopup()"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3"><polyline points="20 12 20 22 4 22 4 12"/><rect x="2" y="7" width="20" height="5"/><line x1="12" y1="22" x2="12" y2="7"/></svg><span>Redeem</span></button><button class="btn-green" onclick="loadData()"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3"><polyline points="23 4 23 10 17 10"/><path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10"/></svg><span>Refresh</span></button></div>
<div class="glass"><div style="font-weight:700;margin-bottom:10px;font-size:14px;">Select Platform Category</div><div class="cats" id="cat-list"></div></div>
<div class="glass"><label class="lbl"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg><span>Search Service</span></label><input type="text" id="srv-search" oninput="renderServices()" placeholder="Type keyword..."/><label class="lbl"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/></svg><span>Choose Service</span></label><select id="srv-select" onchange="updatePrice()"></select><div class="small" id="srv-meta" style="margin-bottom:10px;"></div><label class="lbl"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg><span>Link</span></label><input type="text" id="ord-link" placeholder="https://t.me/..."/><label class="lbl"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><line x1="4" y1="9" x2="20" y2="9"/><line x1="4" y1="15" x2="20" y2="15"/></svg><span>Quantity</span></label><input type="number" id="ord-qty" oninput="updatePrice()" placeholder="100"/><div style="display:flex;justify-content:space-between;margin-bottom:12px;font-weight:700;"><span>Total Charge:</span><span id="ord-price" style="color:var(--c1);">৳0.00</span></div><button class="btn-green" onclick="submitOrder()"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg><span>Confirm & Place Order</span></button></div>
<div class="glass"><div style="font-weight:700;margin-bottom:8px;font-size:14px;">Recent Orders</div><div id="order-list" class="small">No recent orders yet.</div></div>
<div class="modal-bg" id="loader-modal"><div class="glass" style="width:100%;max-width:340px;text-align:center;"><div style="font-size:18px;font-weight:800;">Processing Order...</div><div class="small" id="loader-txt" style="margin-top:6px;">Connecting...</div><div class="loader-bar"><div class="loader-fill" id="loader-fill"></div></div></div></div>
<div class="modal-bg" id="dep-modal"><div class="glass" style="width:100%;max-width:360px;"><div style="font-size:17px;font-weight:800;margin-bottom:8px;">Deposit Balance</div><div class="small" id="manual-info" style="white-space:pre-wrap;margin-bottom:10px;"></div><label class="lbl">Method</label><select id="dep-method" onchange="toggleTrx()"><option value="Auto">Auto Pay</option><option value="Manual">Manual Pay</option></select><label class="lbl">Amount (TK)</label><input type="number" id="dep-amt" placeholder="100"/><div id="trx-box" style="display:none;"><label class="lbl">TrxID</label><input type="text" id="dep-trx" placeholder="BKA99XXXX"/></div><div class="row"><button class="btn-green" onclick="submitDeposit()"><span>Submit</span></button><button class="btn-green" onclick="closeDepositPopup()"><span>Close</span></button></div></div></div>
<div class="modal-bg" id="redeem-modal"><div class="glass" style="width:100%;max-width:340px;"><div style="font-size:17px;font-weight:800;margin-bottom:8px;">Redeem Promo Code</div><input type="text" id="redeem-code" placeholder="VIP50"/><div class="row"><button class="btn-green" onclick="submitRedeem()"><span>Claim</span></button><button class="btn-green" onclick="closeRedeemPopup()"><span>Close</span></button></div></div></div>
<script>const tg=window.Telegram?window.Telegram.WebApp:null;if(tg)tg.expand();const initData=tg?(tg.initData||""):"";const cloneId=new URLSearchParams(window.location.search).get('clone_id');let allServices=[],recentOrders=[],userDisc=0,activeCat="";
function getCatSvg(c){c=c.toLowerCase();if(c.includes("ton"))return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><polygon points="12 2 21 8.5 12 22 3 8.5 12 2"/></svg>';if(c.includes("fast"))return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>';if(c.includes("telegram"))return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>';return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="12" cy="12" r="10"/></svg>';}
function effRate(r){return Number((r*(1-(userDisc/100))).toFixed(2));}
async function loadData(){try{const res=await fetch('/api/webapp/init',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({initData,clone_id:cloneId})});const d=await res.json();if(!d.ok){alert(d.error||'Auth error');return;}userDisc=Math.min(90,Number(d.user.discount_percent||0)+Number(d.flash_discount||0));document.getElementById('u-name').innerText=d.user.full_name+' (ID: '+d.user.user_id+(userDisc>0?' | -'+userDisc+'% OFF':'')+')';document.getElementById('u-bal').innerText='৳'+Number(d.user.balance).toFixed(2);document.getElementById('manual-info').innerText=d.manual_pay_info||'';allServices=d.services||[];recentOrders=d.orders||[];renderCats();renderOrders();}catch(e){alert('Connection error');}}
function renderCats(){const cats=[...new Set(allServices.map(s=>s.category))].sort((a,b)=>a==='TON Earning'?-1:(b==='TON Earning'?1:0));if(!activeCat||!cats.includes(activeCat))activeCat=cats[0]||"";const el=document.getElementById('cat-list');el.innerHTML='';cats.forEach(c=>{const b=document.createElement('button');b.className='cat-btn'+(c===activeCat?' active':'');const sp=document.createElement('span');sp.innerText=c;b.innerHTML=getCatSvg(c);b.appendChild(sp);b.onclick=()=>{activeCat=c;renderCats();};el.appendChild(b);});renderServices();}
function renderServices(){const q=(document.getElementById('srv-search').value||'').trim().toLowerCase();const sel=document.getElementById('srv-select');sel.innerHTML='';const f=q?allServices.filter(s=>s.name.toLowerCase().includes(q)||s.category.toLowerCase().includes(q)):allServices.filter(s=>s.category===activeCat);f.forEach(s=>{const o=document.createElement('option');o.value=s.id;o.innerText=`${s.name} (৳${effRate(s.rate_per_1k)}/1k)`;sel.appendChild(o);});updatePrice();}
function updatePrice(){const sid=parseInt(document.getElementById('srv-select').value);const s=allServices.find(x=>x.id===sid);if(!s){document.getElementById('srv-meta').innerText='No services.';document.getElementById('ord-price').innerText='৳0.00';return;}const r=effRate(s.rate_per_1k);document.getElementById('srv-meta').innerText=`Rate: ৳${r}/1k | Min: ${s.min_qty} | Max: ${s.max_qty}`;const q=parseInt(document.getElementById('ord-qty').value||0);document.getElementById('ord-price').innerText='৳'+((q/1000)*r).toFixed(2);}
function renderOrders(){const box=document.getElementById('order-list');box.innerHTML='';if(!recentOrders.length){box.innerText='No recent orders.';return;}recentOrders.forEach(o=>{const dv=document.createElement('div');dv.className='order-item';const t=document.createElement('div');t.style.fontWeight='700';t.innerText=`#${o.id} — ${o.service_name}`;const s=document.createElement('div');s.innerText=`Qty: ${o.quantity} | ৳${Number(o.price).toFixed(2)} | Status: ${o.status}`;dv.appendChild(t);dv.appendChild(s);box.appendChild(dv);});}
async function submitOrder(){const service_id=parseInt(document.getElementById('srv-select').value||0),link=document.getElementById('ord-link').value.trim(),quantity=parseInt(document.getElementById('ord-qty').value||0);if(!service_id||!link||!quantity){alert('Service, Link ও Quantity দিন!');return;}const m=document.getElementById('loader-modal'),f=document.getElementById('loader-fill'),t=document.getElementById('loader-txt');m.style.display='flex';try{for(let i=1;i<=5;i++){f.style.width=(i*20)+'%';t.innerText=`Processing... (${i}/5s)`;await new Promise(r=>setTimeout(r,1000));}const res=await fetch('/api/webapp/order',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({initData,clone_id:cloneId,service_id,link,quantity})});const o=await res.json();alert(o.ok?'Order Placed! #'+o.order_id:o.error);loadData();}catch(e){alert('Network error');}finally{m.style.display='none';f.style.width='0%';}}
function openDepositPopup(){document.getElementById('dep-modal').style.display='flex';}function closeDepositPopup(){document.getElementById('dep-modal').style.display='none';}function openRedeemPopup(){document.getElementById('redeem-modal').style.display='flex';}function closeRedeemPopup(){document.getElementById('redeem-modal').style.display='none';}function toggleTrx(){document.getElementById('trx-box').style.display=document.getElementById('dep-method').value==='Manual'?'block':'none';}
async function submitDeposit(){const method=document.getElementById('dep-method').value,amount=parseFloat(document.getElementById('dep-amt').value||0),trx_id=document.getElementById('dep-trx').value.trim();try{const r=await fetch('/api/webapp/deposit',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({initData,clone_id:cloneId,method,amount,trx_id})});const o=await r.json();if(!o.ok){alert(o.error);return;}closeDepositPopup();if(o.pay_url){if(tg&&tg.openLink)tg.openLink(o.pay_url);else window.open(o.pay_url,'_blank');}else alert(o.message);}catch(e){alert('Error');}}
async function submitRedeem(){const code=document.getElementById('redeem-code').value.trim();if(!code)return;try{const r=await fetch('/api/webapp/redeem',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({initData,clone_id:cloneId,code})});const o=await r.json();alert(o.ok?o.message:o.error);if(o.ok){closeRedeemPopup();loadData();}}catch(e){alert('Error');}}
loadData();</script></body></html>"""


# ==============================================================================
# FLASK ROUTES
# ==============================================================================
@app.route("/", methods=["GET"])
def home():
    return jsonify({"status": "running", "bot": get_bot_username(), "panel": get_panel_name()})


@app.route("/webapp", methods=["GET"])
def webapp_page():
    ctx = resolve_ctx(request.args.get("clone_id"))
    p = ctx["db_path"]
    c1 = valid_hex(get_setting("webapp_c1", "#00e676", db_path=p), "#00e676")
    return render_template_string(GLASSY_WEBAPP_HTML, panel_name=ctx["panel_name"], c1=c1, c2=valid_hex(get_setting("webapp_c2", "#00b248", db_path=p), "#00b248"), bg1=valid_hex(get_setting("webapp_bg1", "#064e3b", db_path=p), "#064e3b"), bg2=valid_hex(get_setting("webapp_bg2", "#021810", db_path=p), "#021810"), btn_txt=valid_hex(get_setting("webapp_btn_txt", "#022411", db_path=p), "#022411"), glow=hex_to_rgba(c1, 0.35), border=hex_to_rgba(c1, 0.32))


@app.route("/api/webapp/init", methods=["POST"])
def webapp_init():
    body = request.get_json(silent=True) or {}
    ctx = resolve_ctx(body.get("clone_id"))
    tu = verify_webapp(body.get("initData", ""), token=ctx["token"])
    if not tu:
        return jsonify({"ok": False, "error": "Invalid Telegram session. Open from Bot!"}), 403
    uid = int(tu["id"])
    if is_maintenance_blocked(uid, admin_list=ctx["admin_ids"], db_path=ctx["db_path"]):
        return jsonify({"ok": False, "error": "বট মেইনটেনেন্স চলছে!"}), 503
    tb = telebot.TeleBot(ctx["token"], parse_mode="HTML") if ctx["clone_id"] else bot
    if uid not in ctx["admin_ids"] and not check_force_join(uid, target_bot=tb, db_path=ctx["db_path"]):
        return jsonify({"ok": False, "error": "আগে গ্রুপে জয়েন করুন!"}), 403
    u = get_user(uid, db_path=ctx["db_path"])
    if not u:
        db_run("INSERT OR IGNORE INTO users (user_id, username, full_name, joined_at) VALUES (?, ?, ?, ?)", (uid, tu.get("username", ""), tu.get("first_name", "User"), datetime.now().strftime("%Y-%m-%d %H:%M:%S")), path=ctx["db_path"])
        u = get_user(uid, db_path=ctx["db_path"])
    if u and u.get("is_banned"):
        return jsonify({"ok": False, "error": "Banned!"}), 403
    return jsonify({
        "ok": True, "user": u,
        "flash_discount": float(get_setting("flash_discount", "0", db_path=ctx["db_path"]) or 0),
        "services": db_all("SELECT * FROM services WHERE is_active = 1 ORDER BY speed_score ASC, rate_per_1k ASC, id ASC", path=ctx["db_path"]),
        "orders": db_all("SELECT id, service_name, quantity, price, status, created_at FROM orders WHERE user_id = ? ORDER BY id DESC LIMIT 10", (uid,), path=ctx["db_path"]),
        "manual_pay_info": get_setting("manual_pay_info", "", db_path=ctx["db_path"]),
    })


@app.route("/api/webapp/order", methods=["POST"])
def webapp_order():
    body = request.get_json(silent=True) or {}
    ctx = resolve_ctx(body.get("clone_id"))
    tu = verify_webapp(body.get("initData", ""), token=ctx["token"])
    if not tu:
        return jsonify({"ok": False, "error": "Unauthorized"}), 403
    uid = int(tu["id"])
    if is_maintenance_blocked(uid, admin_list=ctx["admin_ids"], db_path=ctx["db_path"]):
        return jsonify({"ok": False, "error": "Maintenance!"}), 503
    u = get_user(uid, db_path=ctx["db_path"])
    if not u or u["is_banned"]:
        return jsonify({"ok": False, "error": "User error"}), 403
    tb = telebot.TeleBot(ctx["token"], parse_mode="HTML") if ctx["clone_id"] else bot
    if uid not in ctx["admin_ids"] and not check_force_join(uid, target_bot=tb, db_path=ctx["db_path"]):
        return jsonify({"ok": False, "error": "আগে গ্রুপে জয়েন করুন!"}), 403
    try:
        sid, qty = int(body.get("service_id") or 0), int(body.get("quantity") or 0)
    except (ValueError, TypeError):
        return jsonify({"ok": False, "error": "Invalid input"}), 400
    link = str(body.get("link") or "").strip()
    s = db_one("SELECT * FROM services WHERE id = ? AND is_active = 1", (sid,), path=ctx["db_path"])
    if not s or not link:
        return jsonify({"ok": False, "error": "Service or Link missing"}), 400
    if qty < s["min_qty"] or qty > s["max_qty"]:
        return jsonify({"ok": False, "error": f"Qty must be {s['min_qty']} - {s['max_qty']}"}), 400
    price = round((qty / 1000.0) * get_effective_rate(u, s["rate_per_1k"], db_path=ctx["db_path"]), 2)
    if not deduct_balance_atomic(uid, price, db_path=ctx["db_path"]):
        return jsonify({"ok": False, "error": "ব্যালেন্স পর্যাপ্ত নয়!"}), 400
    ok, aoid, ast = place_user_order_with_silent_split(s, link, qty, db_path=ctx["db_path"])
    if not ok:
        refund_balance(uid, price, db_path=ctx["db_path"])
        return jsonify({"ok": False, "error": ast}), 400
    loid, _ = db_run("INSERT INTO orders (user_id, service_id, provider_id, api_order_id, category, service_name, link, quantity, price, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                     (uid, s["id"], s["provider_id"], aoid, s["category"], s["name"], link, qty, price, ast, datetime.now().strftime("%Y-%m-%d %H:%M:%S")), path=ctx["db_path"])
    notify_order_group(u, loid, aoid, s["category"], s["name"], link, qty, price, db_path=ctx["db_path"], target_bot=tb, bot_uname_override=ctx["bot_username"], panel_override=ctx["panel_name"])
    return jsonify({"ok": True, "order_id": loid})


@app.route("/api/webapp/deposit", methods=["POST"])
def webapp_deposit():
    body = request.get_json(silent=True) or {}
    ctx = resolve_ctx(body.get("clone_id"))
    tu = verify_webapp(body.get("initData", ""), token=ctx["token"])
    if not tu:
        return jsonify({"ok": False, "error": "Unauthorized"}), 403
    uid, method, trx = int(tu["id"]), str(body.get("method") or "Auto"), str(body.get("trx_id") or "").strip()
    try:
        amt = float(body.get("amount") or 0)
    except (ValueError, TypeError):
        return jsonify({"ok": False, "error": "Invalid amount"}), 400
    if amt <= 0:
        return jsonify({"ok": False, "error": "সঠিক পরিমাণ দিন!"}), 400
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if method == "Auto":
        bpu = get_setting("payment_server_url", "", db_path=ctx["db_path"]).strip()
        if not bpu:
            return jsonify({"ok": False, "error": "Auto Payment Server সেট নেই!"}), 400
        ref = f"AUTO{uid}{uuid.uuid4().hex[:6].upper()}"
        db_run("INSERT INTO deposits (ref_id, user_id, method, amount, trx_id, status, created_at) VALUES (?, ?, 'Auto', ?, '', 'Pending', ?)", (ref, uid, amt, now), path=ctx["db_path"])
        return jsonify({"ok": True, "pay_url": f"{bpu}{'&' if '?' in bpu else '?'}amount={amt}&ref={ref}&user_id={uid}"})
    if not trx:
        return jsonify({"ok": False, "error": "TrxID দিন!"}), 400
    dep_id, _ = db_run("INSERT INTO deposits (ref_id, user_id, method, amount, trx_id, status, created_at) VALUES (?, ?, 'Manual', ?, ?, 'Pending', ?)", (f"MAN{uid}{uuid.uuid4().hex[:6].upper()}", uid, amt, trx, now), path=ctx["db_path"])
    st = get_setting("btn_style", "success", db_path=ctx["db_path"])
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(GreenInlineButton("Approve", callback_data=f"adm_dep_ok_{dep_id}", style=st), GreenInlineButton("Reject", callback_data=f"adm_dep_no_{dep_id}", style="danger"))
    tb = telebot.TeleBot(ctx["token"], parse_mode="HTML") if ctx["clone_id"] else bot
    for adm in ctx["admin_ids"]:
        safe_send_message(adm, glass_card("MANUAL DEPOSIT REQUEST", [f"User: <code>{uid}</code>", f"Amount: <b>৳{amt:.2f}</b>", f"TrxID: <code>{html.escape(trx)}</code>"], footer=ctx["panel_name"]), target_bot=tb, reply_markup=kb)
    return jsonify({"ok": True, "message": "Manual Deposit রিকোয়েস্ট পাঠানো হয়েছে!"})


@app.route("/api/webapp/redeem", methods=["POST"])
def webapp_redeem():
    body = request.get_json(silent=True) or {}
    ctx = resolve_ctx(body.get("clone_id"))
    tu = verify_webapp(body.get("initData", ""), token=ctx["token"])
    if not tu:
        return jsonify({"ok": False, "error": "Unauthorized"}), 403
    uid, code = int(tu["id"]), str(body.get("code") or "").strip().upper()
    rc = db_one("SELECT * FROM redeem_codes WHERE code = ?", (code,), path=ctx["db_path"])
    if not rc or rc["used_count"] >= rc["max_uses"] or db_one("SELECT 1 FROM redeem_claims WHERE user_id = ? AND code = ?", (uid, code), path=ctx["db_path"]):
        return jsonify({"ok": False, "error": "ভুল, মেয়াদোত্তীর্ণ বা ব্যবহৃত কোড!"}), 400
    db_run("INSERT INTO redeem_claims (user_id, code) VALUES (?, ?)", (uid, code), path=ctx["db_path"])
    db_run("UPDATE redeem_codes SET used_count = used_count + 1 WHERE code = ?", (code,), path=ctx["db_path"])
    update_balance(uid, float(rc["amount"]), db_path=ctx["db_path"])
    return jsonify({"ok": True, "message": f"৳{float(rc['amount']):.2f} পেয়েছেন!"})


@app.route("/webhook/autopay", methods=["POST", "GET"])
def autopay_webhook():
    data = request.get_json(silent=True) or {} if request.is_json else request.values.to_dict()
    exp = get_setting("payment_secret", "MY_SECRET_KEY_123").strip()
    if exp and str(data.get("secret", "")).strip() != exp:
        return jsonify({"ok": False, "error": "Invalid secret"}), 403
    ref = str(data.get("ref", data.get("order_id", ""))).strip()
    if str(data.get("status", "")).lower().strip() not in ["approved", "success", "completed", "paid", "1", "true"]:
        return jsonify({"ok": False, "error": "Not approved"}), 400
    dep = db_one("SELECT * FROM deposits WHERE ref_id = ?", (ref,))
    if not dep:
        return jsonify({"ok": False, "error": "Ref not found"}), 404
    try:
        amt = float(data.get("amount") or dep["amount"])
    except (ValueError, TypeError):
        amt = float(dep["amount"])
    _, ch = db_run("UPDATE deposits SET status = 'Approved', amount = ? WHERE id = ? AND status != 'Approved'", (amt, dep["id"]))
    if ch == 0:
        return jsonify({"ok": True, "message": "Already credited"})
    update_balance(dep["user_id"], amt, is_deposit=True)
    safe_send_message(dep["user_id"], glass_card("AUTO DEPOSIT APPROVED", [f"পরিমাণ: <b>৳{amt:.2f}</b>", f"Ref: <code>{html.escape(ref)}</code>"]))
    return jsonify({"ok": True, "message": "Credited"})


# ==============================================================================
# SHARED VIEWS & USER HANDLERS
# ==============================================================================
def send_category_services(chat_id, cat_code, page=0, message_id=None, callback_id=None, user=None):
    cat_name = CAT_CODE_TO_NAME.get(cat_code)
    if not cat_name:
        if callback_id:
            bot.answer_callback_query(callback_id, "Invalid!")
        return
    per = 8
    total = db_one("SELECT COUNT(*) as c FROM services WHERE category = ? AND is_active = 1", (cat_name,))["c"]
    srvs = db_all("SELECT * FROM services WHERE category = ? AND is_active = 1 ORDER BY speed_score ASC, rate_per_1k ASC, id ASC LIMIT ? OFFSET ?", (cat_name, per, page * per))
    if not srvs:
        if callback_id:
            bot.answer_callback_query(callback_id, "এই ক্যাটাগরিতে এখনো কোনো সার্ভিস নেই!", show_alert=True)
        else:
            safe_send_message(chat_id, f"<b>{html.escape(cat_name)}</b>-এ এখনো কোনো সার্ভিস নেই!")
        return
    kb = types.InlineKeyboardMarkup(row_width=1)
    cat_slot = CAT_NAME_TO_SLOT.get(cat_name)
    for s in srvs:
        tag = "⚡" if (s["speed_score"] or 70) <= 15 else ""
        kb.add(GreenInlineButton(f"{tag}#{s['id']} {s['name'][:28]} — ৳{get_effective_rate(user, s['rate_per_1k']):.2f}", callback_data=f"srv_{s['id']}", emoji_slot=cat_slot))
    nav = []
    if page > 0:
        nav.append(GreenInlineButton("Prev", callback_data=f"cat_{cat_code}_page_{page-1}"))
    if (page + 1) * per < total:
        nav.append(GreenInlineButton("Next", callback_data=f"cat_{cat_code}_page_{page+1}"))
    if nav:
        kb.row(*nav)
    kb.add(GreenInlineButton("Back to Categories", callback_data="back_categories", emoji_slot="cancel"))
    if callback_id:
        bot.answer_callback_query(callback_id)
    sub = "শুধুমাত্র Telegram Views ও Reactions সার্ভিস:" if cat_code == "tg_fast" else "সবচেয়ে ফাস্ট সার্ভিস সবার উপরে:"
    card = glass_card(cat_name, [f"মোট সার্ভিস: <b>{total} টি</b>", sub])
    if message_id:
        safe_edit_message(card, chat_id, message_id, reply_markup=kb)
    else:
        safe_send_message(chat_id, card, reply_markup=kb)


def guard_user_access(m):
    u = ensure_user(m.from_user)
    if u["is_banned"]:
        safe_send_message(m.chat.id, "আপনাকে ব্যান করা হয়েছে।")
        return None
    if is_maintenance_blocked(m.from_user.id):
        safe_send_message(m.chat.id, glass_card("MAINTENANCE MODE", ["বট বর্তমানে মেইনটেনেন্স চলছে!"]))
        return None
    if not check_force_join(m.from_user.id):
        send_force_join_prompt(m.chat.id)
        return None
    return u


@bot.message_handler(commands=["start"])
def handle_start(m):
    user_states.pop(m.from_user.id, None)
    ps = (m.text or "").split()
    u = ensure_user(m.from_user, referred_by=int(ps[1]) if len(ps) > 1 and ps[1].isdigit() else None)
    if u["is_banned"]:
        safe_send_message(m.chat.id, "আপনাকে ব্যান করা হয়েছে।")
        return
    if is_maintenance_blocked(m.from_user.id):
        safe_send_message(m.chat.id, glass_card("MAINTENANCE MODE", ["বট মেইনটেনেন্স চলছে!"]))
        return
    if not check_force_join(m.from_user.id):
        send_force_join_prompt(m.chat.id)
        return
    flash = float(get_setting("flash_discount", "0") or 0)
    ls = [f"<b>{html.escape(get_panel_name())}</b>-এ স্বাগতম!", "Fast Telegram, TikTok, IG & FB Service"]
    if has_ton_earning_services():
        ls.append("<b>TON Earning (TG Fastest)</b> সার্ভিস চালু আছে!")
    if flash > 0:
        ls.append(f"🔥 <b>Flash Sale: {flash}% OFF</b> সব সার্ভিসে!")
    if float(u.get("discount_percent") or 0) > 0:
        ls.append(f"VIP ডিসকাউন্ট: <b>{u['discount_percent']}% OFF</b>")
    ls.append(f"আপনার ব্যালেন্স: <b>৳{u['balance']:.2f}</b>")
    safe_send_message(m.chat.id, glass_card(f"WELCOME {html.escape((u['full_name'] or 'USER').upper())}", ls), reply_markup=main_reply_keyboard(m.from_user.id))


@bot.message_handler(commands=["myid"])
def handle_myid(m):
    ensure_user(m.from_user)
    safe_send_message(m.chat.id, glass_card("YOUR TELEGRAM ID", [f"আপনার আইডি: <code>{m.from_user.id}</code>"]))


@bot.message_handler(commands=["order"])
def handle_order_cmd(m):
    ensure_user(m.from_user)
    ps = (m.text or "").split()
    if len(ps) < 2 or not ps[1].lstrip("#").isdigit():
        safe_send_message(m.chat.id, "ব্যবহার: <code>/order 15</code>")
        return
    o = db_one("SELECT * FROM orders WHERE id = ?", (int(ps[1].lstrip("#")),))
    if not o or (o["user_id"] != m.from_user.id and not is_admin(m.from_user.id)):
        safe_send_message(m.chat.id, "অর্ডারটি পাওয়া যায়নি।")
        return
    if normalize_order_status(o["status"]) not in ORDER_FINAL and not str(o["api_order_id"] or "").startswith("LOCAL-"):
        lv = check_api_order_status(o["api_order_id"], o["provider_id"])
        if lv:
            process_order_status(o["id"], lv)
            o = db_one("SELECT * FROM orders WHERE id = ?", (o["id"],))
    safe_send_message(m.chat.id, glass_card(f"ORDER #{o['id']}", [f"সার্ভিস: <b>{html.escape(o['service_name'])}</b>", f"লিংক: {html.escape(o['link'])}", f"পরিমাণ: <b>{o['quantity']}</b>", f"মূল্য: <b>৳{o['price']:.2f}</b>", f"স্ট্যাটাস: <b>{html.escape(o['status'])}</b>"]))


@bot.message_handler(commands=["refill"])
def handle_refill_cmd(m):
    ensure_user(m.from_user)
    ps = (m.text or "").split()
    if len(ps) < 2 or not ps[1].lstrip("#").isdigit():
        safe_send_message(m.chat.id, "ব্যবহার: <code>/refill 15</code>")
        return
    o = db_one("SELECT * FROM orders WHERE id = ?", (int(ps[1].lstrip("#")),))
    if not o or (o["user_id"] != m.from_user.id and not is_admin(m.from_user.id)):
        safe_send_message(m.chat.id, "অর্ডারটি পাওয়া যায়নি।")
        return
    _, msg = request_api_refill(o["api_order_id"], o["provider_id"])
    safe_send_message(m.chat.id, glass_card("REFILL STATUS", [html.escape(msg)]))


@bot.message_handler(commands=["cancel"])
def handle_cancel(m):
    user_states.pop(m.from_user.id, None)
    safe_send_message(m.chat.id, "কাজ বাতিল করা হয়েছে।", reply_markup=main_reply_keyboard(m.from_user.id))


@bot.message_handler(func=lambda m: m.text == "TON Earning")
def menu_ton(m):
    user_states.pop(m.from_user.id, None)
    u = guard_user_access(m)
    if u:
        send_category_services(m.chat.id, "ton_earn", page=0, user=u)


@bot.message_handler(func=lambda m: m.text == "Order Services")
def menu_order(m):
    user_states.pop(m.from_user.id, None)
    if guard_user_access(m):
        safe_send_message(m.chat.id, glass_card("SMM SERVICE CATEGORIES", ["নিচের বাটনগুলো থেকে সিলেক্ট করুন:"]), reply_markup=categories_inline_keyboard())


@bot.message_handler(func=lambda m: m.text == "Deposit Balance")
def menu_deposit(m):
    user_states.pop(m.from_user.id, None)
    u = guard_user_access(m)
    if u:
        safe_send_message(m.chat.id, glass_card("DEPOSIT BALANCE", [f"ব্যালেন্স: <b>৳{u['balance']:.2f}</b>", "Auto Pay অথবা Manual Pay সিলেক্ট করুন:"]), reply_markup=deposit_inline_keyboard())


@bot.message_handler(func=lambda m: m.text == "My Profile")
def menu_profile(m):
    user_states.pop(m.from_user.id, None)
    u = ensure_user(m.from_user)
    if u["is_banned"]:
        return
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(GreenInlineButton("Deposit Popup", callback_data="open_deposit_popup", emoji_slot="deposit"), GreenInlineButton("Deposit History", callback_data="my_deposit_history", emoji_slot="deposit"))
    da, sm = float(get_setting("daily_bonus", "1") or 0), float(get_setting("lucky_spin_max", "2") or 0)
    r2 = [GreenInlineButton("Leaderboard", callback_data="show_leaderboard", emoji_slot="refer")]
    if da > 0:
        r2.append(GreenInlineButton(f"Daily Bonus (৳{da:.0f})", callback_data="claim_daily_bonus", emoji_slot="redeem"))
    kb.add(*r2)
    if sm > 0:
        kb.add(GreenInlineButton(f"Lucky Spin (Win up to ৳{sm:.0f})", callback_data="lucky_spin", emoji_slot="ton_earn"))
    ls = [f"আইডি: <code>{u['user_id']}</code>", f"নাম: <b>{html.escape(u['full_name'] or 'N/A')}</b>", f"ব্যালেন্স: <b>৳{u['balance']:.2f}</b>", f"মোট ডিপোজিট: <b>৳{u['total_deposited']:.2f}</b>", f"মোট খরচ: <b>৳{u['total_spent']:.2f}</b>", f"মোট রেফার: <b>{u['refer_count']} জন</b>"]
    if float(u.get("discount_percent") or 0) > 0:
        ls.append(f"VIP ডিসকাউন্ট: <b>{u['discount_percent']}% OFF</b>")
    safe_send_message(m.chat.id, glass_card("MY PROFILE", ls), reply_markup=kb)


@bot.message_handler(func=lambda m: m.text == "My Orders")
def menu_orders(m):
    user_states.pop(m.from_user.id, None)
    u = ensure_user(m.from_user)
    if u["is_banned"]:
        return
    rows = db_all("SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC LIMIT 10", (m.from_user.id,))
    if not rows:
        safe_send_message(m.chat.id, "আপনি এখনো কোনো সার্ভিস অর্ডার করেননি।")
        return
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(GreenInlineButton("Refresh Live Status", callback_data="refresh_my_orders", emoji_slot="my_orders"), GreenInlineButton("Refill Order", callback_data="ask_refill_order", emoji_slot="my_orders"))
    safe_send_message(m.chat.id, glass_card("RECENT ORDERS", [f"#{r['id']} | {html.escape(r['service_name'][:24])} | {r['quantity']} | <b>৳{r['price']:.2f}</b> | <b>{html.escape(r['status'])}</b>" for r in rows]), reply_markup=kb)


@bot.message_handler(func=lambda m: m.text == "Refer & Earn")
def menu_refer(m):
    user_states.pop(m.from_user.id, None)
    u = ensure_user(m.from_user)
    if u["is_banned"]:
        return
    rl = f"https://t.me/{get_bot_username()}?start={u['user_id']}"
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(GreenInlineButton("Share Refer Link", url=f"https://t.me/share/url?url={urllib.parse.quote(rl)}&text={urllib.parse.quote(get_panel_name())}", emoji_slot="refer"), GreenInlineButton("Leaderboard", callback_data="show_leaderboard", emoji_slot="refer"))
    safe_send_message(m.chat.id, glass_card("REFER & EARN", [f"প্রতি রেফার বোনাস: <b>৳{get_setting('refer_bonus','5')}</b>", f"মোট রেফার: <b>{u['refer_count']} জন</b>", f"লিংক: <code>{rl}</code>"]), reply_markup=kb)


@bot.message_handler(func=lambda m: m.text == "Redeem Code")
def menu_redeem(m):
    if guard_user_access(m):
        user_states[m.from_user.id] = {"step": "redeem_code", "data": {}}
        safe_send_message(m.chat.id, "আপনার <b>Redeem / Promo Code</b> লিখুন (/cancel দিয়ে বাতিল):")


@bot.message_handler(func=lambda m: m.text == "Buy / Clone Bot")
def menu_clone(m):
    user_states.pop(m.from_user.id, None)
    if not can_sell_bots():
        safe_send_message(m.chat.id, "বট সেলিং বন্ধ আছে।")
        return
    u = guard_user_access(m)
    if not u:
        return
    p = float(get_setting("bot_clone_price", "100") or 0)
    cnt = db_one("SELECT COUNT(*) as c FROM cloned_bots WHERE owner_user_id = ?", (m.from_user.id,))["c"]
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(GreenInlineButton(f"Create My Own Bot (৳{p:.2f})", callback_data="clone_create", emoji_slot="clone_bot"), GreenInlineButton(f"My Cloned Bots ({cnt})", callback_data="clone_list", emoji_slot="clone_bot"), GreenInlineButton("Close", callback_data="cancel_action", emoji_slot="cancel"))
    safe_send_message(m.chat.id, glass_card("BOT SELLING & CLONE", ["নিজের Bot Token ও Admin ID দিয়ে সম্পূর্ণ আলাদা", "বট তৈরি করুন! আমাদের কোনো ডিটেইলস আপনার বটে থাকবে না।", f"মূল্য: <b>৳{p:.2f}</b> | ব্যালেন্স: <b>৳{u['balance']:.2f}</b>"]), reply_markup=kb)


@bot.message_handler(func=lambda m: m.text == "Support / Help")
def menu_support(m):
    user_states.pop(m.from_user.id, None)
    ensure_user(m.from_user)
    su = get_setting("support_username", "@Support")
    kb = types.InlineKeyboardMarkup(row_width=1)
    if su.startswith("@"):
        kb.add(GreenInlineButton("Contact Admin", url=f"https://t.me/{su.lstrip('@')}", emoji_slot="support"))
    kb.add(GreenInlineButton("Open Support Ticket", callback_data="open_ticket", emoji_slot="support"), GreenInlineButton("My Support Tickets", callback_data="my_tickets", emoji_slot="support"))
    safe_send_message(m.chat.id, glass_card("SUPPORT & HELP", [f"এডমিন: {html.escape(su)}", "অথবা নিচ থেকে টিকেট খুলুন:"]), reply_markup=kb)


@bot.message_handler(func=lambda m: m.text == "Admin Panel")
def menu_admin(m):
    user_states.pop(m.from_user.id, None)
    if is_admin(m.from_user.id):
        send_admin_panel(m.chat.id)


def send_admin_panel(cid):
    ms = "ON" if get_setting("maintenance_mode", "0") == "1" else "OFF"
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(GreenInlineButton("Multi-API Manager", callback_data="adm_apis", emoji_slot="order_srv"), GreenInlineButton("Sync All APIs", callback_data="adm_sync_services", emoji_slot="order_srv"))
    kb.add(GreenInlineButton("Rate & Profit %", callback_data="adm_rate_profit", emoji_slot="deposit"), GreenInlineButton("Manage Services", callback_data="adm_manage_services", emoji_slot="order_srv"))
    kb.add(GreenInlineButton("Add Service", callback_data="adm_add_service", emoji_slot="order_srv"), GreenInlineButton("Manual Orders", callback_data="adm_manual_orders", emoji_slot="my_orders"))
    kb.add(GreenInlineButton("Pending Deposits", callback_data="adm_pending_deps", emoji_slot="deposit"), GreenInlineButton("Channel Ad Run", callback_data="adm_ad_menu", emoji_slot="refer"))
    kb.add(GreenInlineButton("Bar & Theme Color", callback_data="adm_theme_menu", emoji_slot="admin"), GreenInlineButton("Premium Sticker", callback_data="adm_emoji_menu", emoji_slot="ton_earn"))
    if not IS_CLONE:
        kb.add(GreenInlineButton("Bot Sell System", callback_data="adm_bot_sell", emoji_slot="clone_bot"), GreenInlineButton("Auto Split (30%)", callback_data="adm_split_menu", emoji_slot="admin"))
    kb.add(GreenInlineButton("Bot Config & Bonus", callback_data="adm_panel_settings", emoji_slot="admin"), GreenInlineButton("Flash Sale %", callback_data="adm_flash_sale", emoji_slot="redeem"))
    kb.add(GreenInlineButton("User Lookup & VIP", callback_data="adm_user_lookup", emoji_slot="profile"), GreenInlineButton("Add/Cut Balance", callback_data="adm_edit_balance", emoji_slot="deposit"))
    kb.add(GreenInlineButton("Support Tickets", callback_data="adm_tickets_list", emoji_slot="support"), GreenInlineButton("Set AutoPay", callback_data="adm_set_autopay", emoji_slot="deposit"))
    kb.add(GreenInlineButton("Set ManualPay", callback_data="adm_set_manualpay", emoji_slot="deposit"), GreenInlineButton("Set Order Group", callback_data="adm_set_ordergroup", emoji_slot="admin"))
    kb.add(GreenInlineButton("Order Banner Photo", callback_data="adm_set_banner", emoji_slot="admin"), GreenInlineButton("Set Force Join", callback_data="adm_set_forcejoin", emoji_slot="admin"))
    kb.add(GreenInlineButton("Set Glassy WebApp", callback_data="adm_set_webapp", emoji_slot="webapp"), GreenInlineButton("Create Redeem", callback_data="adm_create_redeem", emoji_slot="redeem"))
    kb.add(GreenInlineButton("Broadcast", callback_data="adm_broadcast", emoji_slot="refer"), GreenInlineButton(f"Maintenance: {ms}", callback_data="adm_toggle_maint", emoji_slot="admin"))
    kb.add(GreenInlineButton("Managers", callback_data="adm_managers", emoji_slot="admin"), GreenInlineButton("Bot Stats", callback_data="adm_stats", emoji_slot="admin"))
    kb.add(GreenInlineButton("Backup Database", callback_data="adm_backup_db", emoji_slot="admin"))
    safe_send_message(cid, glass_card("ADMIN CONTROL PANEL", ["নিচের বাটনগুলো থেকে প্যানেল নিয়ন্ত্রণ করুন:"]), reply_markup=kb)


def send_theme_menu(cid, mid=None):
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(GreenInlineButton("Bar: Green", callback_data="adm_bstyle_success", style="success"), GreenInlineButton("Bar: Blue", callback_data="adm_bstyle_primary", style="primary"))
    kb.add(GreenInlineButton("Bar: Red", callback_data="adm_bstyle_danger", style="danger"), GreenInlineButton("Bar: Default", callback_data="adm_bstyle_default", style="default"))
    ps = list(THEME_PRESETS.items())
    for i in range(0, len(ps), 2):
        kb.add(*[GreenInlineButton(v["label"], callback_data=f"adm_theme_{k}", style=v["btn_style"]) for k, v in ps[i:i + 2]])
    kb.add(GreenInlineButton("Custom Any Hex Color (A-Z)", callback_data="adm_theme_custom"))
    txt = glass_card("A-TO-Z BAR & THEME COLOR", [f"Bar Style: <b>{RUNTIME_CACHE['btn_style']}</b>", f"WebApp: <code>{get_setting('webapp_c1','#00e676')}</code> / <code>{get_setting('webapp_c2','#00b248')}</code>"])
    if mid:
        safe_edit_message(txt, cid, mid, reply_markup=kb)
    else:
        safe_send_message(cid, txt, reply_markup=kb)


def send_emoji_menu(cid):
    en = get_setting("premium_sticker_enabled", "0") == "1"
    sc = sum(1 for k, _ in EMOJI_SLOTS if EMOJI_CACHE.get(k))
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(
        GreenInlineButton(f"Premium Sticker: {'ON ✅' if en else 'OFF ❌'}", callback_data="adm_emoji_toggle"),
        GreenInlineButton("Set Stickers (List + Name:Emoji)", callback_data="adm_emoji_set_list", emoji_slot="ton_earn"),
        GreenInlineButton("Auto Add (Send Premium Emojis)", callback_data="adm_emoji_auto", emoji_slot="ton_earn"),
        GreenInlineButton(f"Pick Button Slot ({sc}/{len(EMOJI_SLOTS)})", callback_data="adm_emoji_slots", emoji_slot="order_srv"),
        GreenInlineButton("Clear All Emojis", callback_data="adm_emoji_clear", style="danger", emoji_slot="cancel"),
    )
    lines = [
        f"অবস্থা: <b>{'ON' if en else 'OFF'}</b> | সেট করা: <b>{sc}/{len(EMOJI_SLOTS)}</b>",
        "• ON করলে বাটন ও সার্ভিসে Premium Sticker দেখাবে।",
        "• Set Stickers চাপলে লিস্ট আসবে, তারপর <code>name: emoji</code> দিয়ে আলাদা সেট করুন।",
        "• OFF করে আবার ON করলে নতুন করে সেট করা যাবে।",
    ]
    safe_send_message(cid, glass_card("TELEGRAM PREMIUM STICKER", lines), reply_markup=kb)


def send_managers_menu(cid):
    rows = db_all("SELECT user_id FROM managers ORDER BY user_id ASC")
    lines = [f"• <code>{r['user_id']}</code>" for r in rows] or ["কোনো ম্যানেজার নেই।"]
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(
        GreenInlineButton("➕ New Manager", callback_data="adm_mgr_add", emoji_slot="confirm"),
        GreenInlineButton("🗑 Delete Manager", callback_data="adm_mgr_del", style="danger", emoji_slot="cancel"),
        GreenInlineButton("Close", callback_data="cancel_action", emoji_slot="cancel"),
    )
    safe_send_message(cid, glass_card("MANAGERS", [f"মোট: <b>{len(rows)}</b>"] + lines + ["ম্যানেজাররা Admin Panel-এর সব কন্ট্রোল পাবে।"]), reply_markup=kb)


def send_split_menu(cid, mid=None):
    en = get_setting("split_enabled", "0") == "1"
    spct, sc, md = get_setting("split_percent", "30"), get_setting("split_scope", "telegram"), get_setting("split_mode", "rotate")
    grps = db_all("SELECT * FROM split_groups ORDER BY id ASC")
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(
        GreenInlineButton("+ Add Split Group(s)", callback_data="adm_split_add"),
        GreenInlineButton(f"View / Delete Groups ({len(grps)})", callback_data="adm_split_list"),
        GreenInlineButton(f"Set Split % ({spct}%)", callback_data="adm_split_pct"),
        GreenInlineButton(f"Mode: {'Rotate Groups' if md == 'rotate' else 'Equal All Groups'}", callback_data="adm_split_mode"),
        GreenInlineButton(f"Scope: {'Telegram Only' if sc == 'telegram' else 'All Services'}", callback_data="adm_split_scope"),
        GreenInlineButton(f"Turn {'OFF' if en else 'ON'} Auto Split", callback_data="adm_split_toggle"),
    )
    txt = glass_card("MULTI-GROUP SILENT 30% SPLIT", [f"অবস্থা: <b>{'ON' if en else 'OFF'}</b> | মোট গ্রুপ: <b>{len(grps)} টি</b>", f"আপনার গ্রুপ: <b>{spct}%</b> | ইউজার: <b>{100-float(spct):.0f}%</b>", f"মোড: <b>{md.upper()}</b> | স্কোপ: <b>{sc.upper()}</b>", "এটি সম্পূর্ণ গোপন—ইউজারের কোথাও শো করবে না।"])
    if mid:
        safe_edit_message(txt, cid, mid, reply_markup=kb)
    else:
        safe_send_message(cid, txt, reply_markup=kb)


# ==============================================================================
# INLINE CALLBACK HANDLERS
# ==============================================================================
@bot.callback_query_handler(func=lambda call: True)
def handle_callbacks(call):
    uid, data = call.from_user.id, call.data
    user = ensure_user(call.from_user)
    if user["is_banned"]:
        bot.answer_callback_query(call.id, "Banned!", show_alert=True)
        return

    if data == "cancel_action":
        user_states.pop(uid, None)
        bot.answer_callback_query(call.id, "Cancelled!")
        try:
            bot.delete_message(call.message.chat.id, call.message.message_id)
        except Exception:
            pass
        return

    if data == "check_force_join":
        if check_force_join(uid):
            bot.answer_callback_query(call.id, "ধন্যবাদ!", show_alert=True)
            try:
                bot.delete_message(call.message.chat.id, call.message.message_id)
            except Exception:
                pass
            safe_send_message(call.message.chat.id, "ভেরিফিকেশন সফল!", reply_markup=main_reply_keyboard(uid))
        else:
            bot.answer_callback_query(call.id, "আপনি এখনো জয়েন করেননি!", show_alert=True)
        return

    if data == "open_deposit_popup":
        bot.answer_callback_query(call.id)
        safe_send_message(call.message.chat.id, glass_card("DEPOSIT POPUP", ["পেমেন্ট মেথড বেছে নিন:"]), reply_markup=deposit_inline_keyboard())
        return

    if data == "my_deposit_history":
        rows = db_all("SELECT method, amount, status, created_at FROM deposits WHERE user_id = ? ORDER BY id DESC LIMIT 10", (uid,))
        if not rows:
            bot.answer_callback_query(call.id, "কোনো ডিপোজিট নেই!", show_alert=True)
            return
        bot.answer_callback_query(call.id)
        safe_send_message(call.message.chat.id, glass_card("DEPOSIT HISTORY", [f"{r['method']} | <b>৳{r['amount']:.2f}</b> | <b>{html.escape(r['status'])}</b> | {r['created_at'][:16]}" for r in rows]))
        return

    if data == "show_leaderboard":
        tr = db_all("SELECT full_name, refer_count FROM users WHERE refer_count > 0 ORDER BY refer_count DESC LIMIT 5")
        tb = db_all("SELECT full_name, total_spent FROM users WHERE total_spent > 0 ORDER BY total_spent DESC LIMIT 5")
        bot.answer_callback_query(call.id)
        ls = ["<b>Top Referrers:</b>"] + ([f"{i}. {html.escape((r['full_name'] or 'User')[:14])} — <b>{r['refer_count']}</b>" for i, r in enumerate(tr, 1)] or ["N/A"])
        ls += ["<b>Top Buyers:</b>"] + ([f"{i}. {html.escape((b['full_name'] or 'User')[:14])} — <b>৳{b['total_spent']:.2f}</b>" for i, b in enumerate(tb, 1)] or ["N/A"])
        safe_send_message(call.message.chat.id, glass_card("LEADERBOARD", ls))
        return

    if data == "claim_daily_bonus":
        amt = float(get_setting("daily_bonus", "1") or 0)
        if amt <= 0:
            bot.answer_callback_query(call.id, "বন্ধ আছে!", show_alert=True)
            return
        now = datetime.now()
        if user.get("last_bonus_at"):
            try:
                diff = now - datetime.strptime(user["last_bonus_at"], "%Y-%m-%d %H:%M:%S")
                if diff < timedelta(hours=24):
                    rem = timedelta(hours=24) - diff
                    bot.answer_callback_query(call.id, f"{int(rem.total_seconds()//3600)}h {int((rem.total_seconds()%3600)//60)}m পরে চেষ্টা করুন!", show_alert=True)
                    return
            except Exception:
                pass
        db_run("UPDATE users SET balance = balance + ?, last_bonus_at = ? WHERE user_id = ?", (amt, now.strftime("%Y-%m-%d %H:%M:%S"), uid))
        bot.answer_callback_query(call.id, f"৳{amt:.2f} Daily Bonus পেয়েছেন!", show_alert=True)
        return

    if data == "lucky_spin":
        smax = float(get_setting("lucky_spin_max", "2") or 0)
        if smax <= 0:
            bot.answer_callback_query(call.id, "Lucky Spin বন্ধ!", show_alert=True)
            return
        now = datetime.now()
        if user.get("last_spin_at"):
            try:
                diff = now - datetime.strptime(user["last_spin_at"], "%Y-%m-%d %H:%M:%S")
                if diff < timedelta(hours=24):
                    rem = timedelta(hours=24) - diff
                    bot.answer_callback_query(call.id, f"পরবর্তী স্পিন {int(rem.total_seconds()//3600)}h {int((rem.total_seconds()%3600)//60)}m পরে!", show_alert=True)
                    return
            except Exception:
                pass
        won = round(random.uniform(max(0.1, smax * 0.1), smax), 2)
        db_run("UPDATE users SET balance = balance + ?, last_spin_at = ? WHERE user_id = ?", (won, now.strftime("%Y-%m-%d %H:%M:%S"), uid))
        bot.answer_callback_query(call.id, f"🎰 অভিনন্দন! Lucky Spin-এ ৳{won:.2f} জিতেছেন!", show_alert=True)
        return

    if data == "ask_refill_order":
        bot.answer_callback_query(call.id)
        user_states[uid] = {"step": "user_refill_oid", "data": {}}
        safe_send_message(call.message.chat.id, "Refill করার জন্য <b>Order ID</b> দিন:")
        return

    if data == "open_ticket":
        bot.answer_callback_query(call.id)
        user_states[uid] = {"step": "user_ticket_msg", "data": {}}
        safe_send_message(call.message.chat.id, "আপনার সমস্যা লিখুন (/cancel দিয়ে বাতিল):")
        return

    if data == "my_tickets":
        rows = db_all("SELECT * FROM tickets WHERE user_id = ? ORDER BY id DESC LIMIT 5", (uid,))
        if not rows:
            bot.answer_callback_query(call.id, "কোনো টিকেট নেই!", show_alert=True)
            return
        bot.answer_callback_query(call.id)
        for r in rows:
            ls = [f"মেসেজ: {html.escape(r['message'][:200])}", f"স্ট্যাটাস: <b>{html.escape(r['status'])}</b>"]
            if r["admin_reply"]:
                ls.append(f"উত্তর: <b>{html.escape(r['admin_reply'])}</b>")
            safe_send_message(call.message.chat.id, glass_card(f"TICKET #{r['id']}", ls))
        return

    if data == "clone_create":
        if not can_sell_bots():
            bot.answer_callback_query(call.id, "Bot Selling বন্ধ!", show_alert=True)
            return
        price = float(get_setting("bot_clone_price", "100") or 0)
        if user["balance"] < price:
            bot.answer_callback_query(call.id, f"প্রয়োজন ৳{price:.2f}!", show_alert=True)
            safe_send_message(call.message.chat.id, glass_card("INSUFFICIENT BALANCE", [f"প্রয়োজন: <b>৳{price:.2f}</b>"]), reply_markup=deposit_inline_keyboard())
            return
        bot.answer_callback_query(call.id)
        user_states[uid] = {"step": "clone_bot_token", "data": {"price": price}}
        safe_send_message(call.message.chat.id, glass_card("STEP 1: BOT TOKEN", ["@BotFather থেকে পাওয়া নতুন <b>Bot Token</b> দিন (/cancel):"]))
        return

    if data == "clone_admin_me":
        st = user_states.get(uid)
        if not st or st.get("step") != "clone_admin_id":
            bot.answer_callback_query(call.id, "Expired!", show_alert=True)
            return
        bot.answer_callback_query(call.id, f"Admin ID {uid} Set!")
        st["data"]["admin_id"], st["step"] = uid, "clone_panel_name"
        safe_send_message(call.message.chat.id, glass_card("STEP 3: PANEL NAME", [f"Admin ID: <code>{uid}</code>", "প্যানেলের নাম লিখুন (অথবা <code>skip</code>):"]))
        return

    if data == "clone_list":
        rows = db_all("SELECT * FROM cloned_bots WHERE owner_user_id = ? ORDER BY id DESC", (uid,))
        if not rows:
            bot.answer_callback_query(call.id, "কোনো বট নেই!", show_alert=True)
            return
        bot.answer_callback_query(call.id)
        for r in rows:
            kb = types.InlineKeyboardMarkup(row_width=2)
            kb.add(GreenInlineButton("Start/Restart", callback_data=f"clone_start_{r['id']}", emoji_slot="clone_bot"), GreenInlineButton("Stop", callback_data=f"clone_stop_{r['id']}", emoji_slot="cancel"))
            if r["bot_username"]:
                kb.add(GreenInlineButton(f"Open @{r['bot_username']}", url=f"https://t.me/{r['bot_username']}", emoji_slot="clone_bot"))
            safe_send_message(call.message.chat.id, glass_card(f"CLONED BOT #{r['id']}", [f"বট: @{html.escape(r['bot_username'] or '')}", f"প্যানেল: <b>{html.escape(r['panel_name'])}</b>", f"Admin: <code>{r['admin_id']}</code>", f"অবস্থা: <b>{'RUNNING' if is_clone_running(r['id']) else 'STOPPED'}</b>"]), reply_markup=kb)
        return

    if data.startswith("clone_start_") or data.startswith("clone_stop_"):
        is_start, cid = data.startswith("clone_start_"), int(data.split("_")[-1])
        c = db_one("SELECT * FROM cloned_bots WHERE id = ?", (cid,))
        if not c or (c["owner_user_id"] != uid and not is_admin(uid)):
            bot.answer_callback_query(call.id, "Denied!", show_alert=True)
            return
        db_run("UPDATE cloned_bots SET status = ? WHERE id = ?", ("Active" if is_start else "Stopped", cid))
        if is_start:
            stop_clone_process(cid)
            bot.answer_callback_query(call.id, "Started!" if start_clone_process(c) else "Failed!", show_alert=True)
        else:
            stop_clone_process(cid)
            bot.answer_callback_query(call.id, "Stopped!", show_alert=True)
        return

    if data == "search_service":
        if not check_force_join(uid):
            bot.answer_callback_query(call.id, "আগে গ্রুপে জয়েন করুন!", show_alert=True)
            send_force_join_prompt(call.message.chat.id)
            return
        bot.answer_callback_query(call.id)
        user_states[uid] = {"step": "search_service_query", "data": {}}
        safe_send_message(call.message.chat.id, "সার্ভিসের কীওয়ার্ড লিখুন (যেমন: <code>views</code>, <code>reactions</code>, <code>ton</code>):")
        return

    if data == "mass_order":
        if not check_force_join(uid):
            bot.answer_callback_query(call.id, "আগে গ্রুপে জয়েন করুন!", show_alert=True)
            send_force_join_prompt(call.message.chat.id)
            return
        bot.answer_callback_query(call.id)
        user_states[uid] = {"step": "mass_order_input", "data": {}}
        safe_send_message(call.message.chat.id, glass_card("MASS ORDER", ["প্রতি লাইনে লিখুন: <code>SERVICE_ID | LINK | QUANTITY</code>"]))
        return

    if data == "dep_auto":
        if not get_setting("payment_server_url", "").strip():
            bot.answer_callback_query(call.id, "Auto Payment Server সেট নেই!", show_alert=True)
            return
        bot.answer_callback_query(call.id)
        user_states[uid] = {"step": "dep_auto_amount", "data": {}}
        safe_send_message(call.message.chat.id, "কত টাকা (TK) <b>Auto Deposit</b> করবেন?")
        return

    if data == "dep_manual":
        bot.answer_callback_query(call.id)
        user_states[uid] = {"step": "dep_manual_amount", "data": {}}
        safe_send_message(call.message.chat.id, glass_card("MANUAL DEPOSIT", [html.escape(get_setting("manual_pay_info", "")), "প্রথমে কত টাকা পাঠিয়েছেন লিখুন:"]))
        return

    if data.startswith("verify_auto_"):
        ref_id = data.replace("verify_auto_", "", 1)
        vurl = get_setting("payment_verify_url", "").strip()
        dep = db_one("SELECT * FROM deposits WHERE ref_id = ?", (ref_id,))
        if not dep:
            bot.answer_callback_query(call.id, "পাওয়া যায়নি!", show_alert=True)
            return
        if dep["status"] == "Approved":
            bot.answer_callback_query(call.id, "ইতিমধ্যেই যোগ হয়েছে!", show_alert=True)
            return
        if not vurl:
            bot.answer_callback_query(call.id, "Webhook এলেই অটো এড হবে।", show_alert=True)
            return
        try:
            res = requests.post(vurl, json={"ref": ref_id, "user_id": uid, "amount": dep["amount"], "secret": get_setting("payment_secret")}, timeout=15).json()
            if res.get("approved") is True or str(res.get("status", "")).lower() in ["approved", "success", "paid", "completed"]:
                _, ch = db_run("UPDATE deposits SET status = 'Approved' WHERE ref_id = ? AND status != 'Approved'", (ref_id,))
                if ch == 1:
                    update_balance(uid, dep["amount"], is_deposit=True)
                bot.answer_callback_query(call.id, f"৳{dep['amount']:.2f} এড হয়েছে!", show_alert=True)
                safe_edit_message(glass_card("AUTO DEPOSIT APPROVED", [f"৳{dep['amount']:.2f} যোগ হয়েছে।"]), call.message.chat.id, call.message.message_id)
            else:
                bot.answer_callback_query(call.id, "Approve হয়নি!", show_alert=True)
        except Exception as e:
            bot.answer_callback_query(call.id, f"Error: {str(e)[:60]}", show_alert=True)
        return

    if data.startswith("adm_dep_ok_") or data.startswith("adm_dep_no_"):
        if not is_admin(uid):
            bot.answer_callback_query(call.id, "Admin Only!", show_alert=True)
            return
        is_ok, dep_id = data.startswith("adm_dep_ok_"), int(data.split("_")[-1])
        dep = db_one("SELECT * FROM deposits WHERE id = ?", (dep_id,))
        if not dep or dep["status"] != "Pending":
            bot.answer_callback_query(call.id, "Already processed!", show_alert=True)
            return
        _, ch = db_run("UPDATE deposits SET status = ? WHERE id = ? AND status = 'Pending'", ("Approved" if is_ok else "Rejected", dep_id))
        if ch == 0:
            return
        if is_ok:
            update_balance(dep["user_id"], dep["amount"], is_deposit=True)
            bot.answer_callback_query(call.id, "Approved!")
            safe_edit_message(glass_card("MANUAL DEPOSIT - APPROVED", [f"User: <code>{dep['user_id']}</code>", f"৳{dep['amount']:.2f}"]), call.message.chat.id, call.message.message_id)
            safe_send_message(dep["user_id"], glass_card("DEPOSIT APPROVED", [f"পরিমাণ: <b>৳{dep['amount']:.2f}</b>", "ব্যালেন্সে টাকা যোগ হয়েছে!"]))
        else:
            bot.answer_callback_query(call.id, "Rejected!")
            safe_edit_message(glass_card("MANUAL DEPOSIT - REJECTED", [f"User: <code>{dep['user_id']}</code>", f"৳{dep['amount']:.2f}"]), call.message.chat.id, call.message.message_id)
            safe_send_message(dep["user_id"], f"আপনার <b>৳{dep['amount']:.2f}</b> ডিপোজিট বাতিল হয়েছে।")
        return

    if data == "refresh_my_orders":
        bot.answer_callback_query(call.id, "Checking...")
        for r in db_all("SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC LIMIT 10", (uid,)):
            if normalize_order_status(r["status"]) not in ORDER_FINAL and not str(r["api_order_id"] or "").startswith("LOCAL-"):
                lv = check_api_order_status(r["api_order_id"], r["provider_id"])
                if lv:
                    process_order_status(r["id"], lv)
        rows = db_all("SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC LIMIT 10", (uid,))
        kb = types.InlineKeyboardMarkup(row_width=2)
        kb.add(GreenInlineButton("Refresh Live Status", callback_data="refresh_my_orders", emoji_slot="my_orders"), GreenInlineButton("Refill Order", callback_data="ask_refill_order", emoji_slot="my_orders"))
        safe_edit_message(glass_card("RECENT ORDERS", [f"#{r['id']} | {html.escape(r['service_name'][:24])} | {r['quantity']} | <b>৳{r['price']:.2f}</b> | <b>{html.escape(r['status'])}</b>" for r in rows]), call.message.chat.id, call.message.message_id, reply_markup=kb)
        return

    if data.startswith("cat_"):
        if not check_force_join(uid):
            bot.answer_callback_query(call.id, "আগে গ্রুপে জয়েন করুন!", show_alert=True)
            send_force_join_prompt(call.message.chat.id)
            return
        cat_code, page = (data[4:].split("_page_")[0], int(data[4:].split("_page_")[1])) if "_page_" in data else (data[4:], 0)
        send_category_services(call.message.chat.id, cat_code, page=page, message_id=call.message.message_id, callback_id=call.id, user=user)
        return

    if data == "back_categories":
        bot.answer_callback_query(call.id)
        safe_edit_message(glass_card("SMM SERVICE CATEGORIES", ["নিচ থেকে ক্যাটাগরি সিলেক্ট করুন:"]), call.message.chat.id, call.message.message_id, reply_markup=categories_inline_keyboard())
        return

    if data.startswith("srv_"):
        s = db_one("SELECT * FROM services WHERE id = ?", (int(data.split("_")[1]),))
        if not s:
            bot.answer_callback_query(call.id, "Not found!", show_alert=True)
            return
        kb = types.InlineKeyboardMarkup()
        kb.add(GreenInlineButton("Order This Service", callback_data=f"buy_{s['id']}", emoji_slot="confirm"))
        kb.add(GreenInlineButton("Back to Categories", callback_data="back_categories", emoji_slot="cancel"))
        bot.answer_callback_query(call.id)
        safe_edit_message(glass_card("SERVICE DETAILS", [f"আইডি: <code>#{s['id']}</code>", f"ক্যাটাগরি: {s['category']}", f"নাম: <b>{html.escape(s['name'])}</b>", f"মূল্য: <b>৳{get_effective_rate(user, s['rate_per_1k']):.2f} / 1K</b>", f"Min: <b>{s['min_qty']}</b> | Max: <b>{s['max_qty']}</b>", f"বিবরণ: {html.escape(s['description'] or 'Fast Service')}"]), call.message.chat.id, call.message.message_id, reply_markup=kb)
        return

    if data.startswith("buy_"):
        if not check_force_join(uid):
            bot.answer_callback_query(call.id, "আগে গ্রুপে জয়েন করুন!", show_alert=True)
            send_force_join_prompt(call.message.chat.id)
            return
        user_states[uid] = {"step": "order_link", "data": {"service_id": int(data.split("_")[1])}}
        bot.answer_callback_query(call.id)
        safe_send_message(call.message.chat.id, "আপনার পোস্ট / প্রোফাইল / চ্যানেলের <b>Link</b> দিন (/cancel):")
        return

    if data == "confirm_order":
        st = user_states.pop(uid, None)
        if not st or st.get("step") != "order_confirm":
            bot.answer_callback_query(call.id, "Session expired!", show_alert=True)
            return
        od = st["data"]
        tp = float(od["price"])
        if user["balance"] < tp:
            bot.answer_callback_query(call.id, "ব্যালেন্স পর্যাপ্ত নয়!", show_alert=True)
            return
        s_row = db_one("SELECT * FROM services WHERE id = ?", (od["service_id"],))
        if not s_row:
            bot.answer_callback_query(call.id, "Service not found!", show_alert=True)
            return
        bot.answer_callback_query(call.id, "Processing...")
        for p, pct in [(1, 20), (2, 40), (3, 60), (4, 80), (5, 100)]:
            safe_edit_message(glass_card(f"LOADING {p}/5s", [f"[{'█'*(p*2)}{'░'*(10-p*2)}] <b>{pct}%</b>", "অর্ডার প্রসেস হচ্ছে..."]), call.message.chat.id, call.message.message_id)
            time.sleep(1)
        if not deduct_balance_atomic(uid, tp):
            safe_edit_message(glass_card("ORDER FAILED", ["ব্যালেন্স পর্যাপ্ত নয়!"]), call.message.chat.id, call.message.message_id)
            return
        ok, aoid, ast = place_user_order_with_silent_split(s_row, od["link"], od["quantity"])
        if not ok:
            refund_balance(uid, tp)
            safe_edit_message(glass_card("ORDER FAILED", [f"কারণ: <code>{html.escape(ast)}</code>", "টাকা ফেরত দেওয়া হয়েছে।"]), call.message.chat.id, call.message.message_id)
            return
        loid, _ = db_run("INSERT INTO orders (user_id, service_id, provider_id, api_order_id, category, service_name, link, quantity, price, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                         (uid, od["service_id"], s_row["provider_id"], aoid, od["category"], od["service_name"], od["link"], od["quantity"], tp, ast, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        safe_edit_message(glass_card("ORDER CONFIRMED", [f"অর্ডার: <code>#{loid}</code>", f"সার্ভিস: <b>{html.escape(od['service_name'])}</b>", f"লিংক: {html.escape(od['link'])}", f"পরিমাণ: <b>{od['quantity']}</b>", f"খরচ: <b>৳{tp:.2f}</b>", f"স্ট্যাটাস: <b>{html.escape(ast)}</b>"]), call.message.chat.id, call.message.message_id)
        notify_order_group(user, loid, aoid, od["category"], od["service_name"], od["link"], od["quantity"], tp)
        return

    # ==========================================================================
    # ADMIN CALLBACKS
    # ==========================================================================
    if data.startswith("adm_"):
        if not is_admin(uid):
            bot.answer_callback_query(call.id, "Admin Only!", show_alert=True)
            return

        if data == "adm_emoji_menu":
            bot.answer_callback_query(call.id)
            send_emoji_menu(call.message.chat.id)
        elif data == "adm_emoji_auto":
            bot.answer_callback_query(call.id)
            user_states[uid] = {"step": "adm_emoji_auto", "data": {}}
            safe_send_message(call.message.chat.id, glass_card("AUTO ADD PREMIUM EMOJIS", ["একসাথে ১টি বা অনেকগুলো <b>Telegram Premium Emoji</b> পাঠান!", "• শুধু ইমোজি পাঠালে অটো সিরিয়ালে বসবে।", "• অথবা: <code>ton ⭐ order 🛒 deposit 💎</code>"]))
        elif data == "adm_emoji_slots":
            bot.answer_callback_query(call.id)
            kb = types.InlineKeyboardMarkup(row_width=2)
            for i in range(0, len(EMOJI_SLOTS), 2):
                kb.add(*[GreenInlineButton(f"{'✓ ' if EMOJI_CACHE.get(sk) else ''}{sl}", callback_data=f"adm_emoji_pick_{sk}", emoji_slot=sk) for sk, sl in EMOJI_SLOTS[i:i + 2]])
            safe_send_message(call.message.chat.id, glass_card("PICK BUTTON SLOT", ["বাটন সিলেক্ট করে তার Premium Emoji দিন:"]), reply_markup=kb)
        elif data.startswith("adm_emoji_pick_"):
            slot = data.replace("adm_emoji_pick_", "", 1)
            bot.answer_callback_query(call.id)
            user_states[uid] = {"step": "adm_emoji_single", "data": {"slot": slot}}
            safe_send_message(call.message.chat.id, f"বাটন <b>{html.escape(slot)}</b>-এর জন্য <b>Premium Emoji</b> পাঠান (মুছতে <code>off</code>):")
        elif data.startswith("adm_emoji_apply_all_"):
            eid = data.replace("adm_emoji_apply_all_", "", 1)
            for sk, _ in EMOJI_SLOTS:
                set_button_emoji(sk, eid)
            set_setting("premium_sticker_enabled", "1")
            bot.answer_callback_query(call.id, "Applied to ALL!", show_alert=True)
            safe_send_message(call.message.chat.id, "সব বাটনে Premium Emoji সেট হয়েছে!", reply_markup=main_reply_keyboard(uid))
        elif data.startswith("adm_emoji_apply_next_"):
            eid = data.replace("adm_emoji_apply_next_", "", 1)
            ts = next((sk for sk, _ in EMOJI_SLOTS if not EMOJI_CACHE.get(sk)), EMOJI_SLOTS[0][0])
            set_button_emoji(ts, eid)
            set_setting("premium_sticker_enabled", "1")
            bot.answer_callback_query(call.id, f"Set to {ts}!", show_alert=True)
            safe_send_message(call.message.chat.id, f"<b>{html.escape(ts)}</b>-এ সেট হয়েছে!", reply_markup=main_reply_keyboard(uid))
        elif data == "adm_emoji_clear":
            for sk, _ in EMOJI_SLOTS:
                set_button_emoji(sk, "")
            bot.answer_callback_query(call.id, "Cleared!", show_alert=True)
            safe_send_message(call.message.chat.id, "সব ইমোজি মুছে ফেলা হয়েছে।", reply_markup=main_reply_keyboard(uid))
        elif data == "adm_emoji_toggle":
            nxt = "0" if get_setting("premium_sticker_enabled", "0") == "1" else "1"
            set_setting("premium_sticker_enabled", nxt)
            RUNTIME_CACHE["premium_sticker_enabled"] = nxt
            bot.answer_callback_query(call.id, f"Premium Sticker {'ON' if nxt == '1' else 'OFF'}!", show_alert=True)
            # always refresh keyboard so stickers appear/disappear immediately
            safe_send_message(call.message.chat.id, f"Premium Sticker <b>{'ON ✅' if nxt == '1' else 'OFF ❌'}</b> — নিচের মেনু আপডেট হয়েছে।", reply_markup=main_reply_keyboard(uid))
            if nxt == "1":
                lines = [f"<b>{sl}</b>  →  slot: <code>{sk}</code>" + (f" ✓" if EMOJI_CACHE.get(sk) else "") for sk, sl in EMOJI_SLOTS]
                lines.append("")
                lines.append("প্রতিটিতে আলাদা স্টিকার দিতে লিখুন:")
                lines.append("<code>order_srv: </code> + Premium Emoji")
                lines.append("অথবা লেবেল: <code>Order Services: </code> + Emoji")
                lines.append("একসাথে একাধিক লাইন পাঠানো যাবে।")
                user_states[uid] = {"step": "adm_emoji_list_set", "data": {}}
                safe_send_message(call.message.chat.id, glass_card("PREMIUM STICKER LIST (ON)", lines))
            else:
                send_emoji_menu(call.message.chat.id)
        elif data == "adm_emoji_set_list":
            bot.answer_callback_query(call.id)
            lines = [f"<b>{sl}</b>  →  slot: <code>{sk}</code>" + (f" ✓" if EMOJI_CACHE.get(sk) else "") for sk, sl in EMOJI_SLOTS]
            lines.append("")
            lines.append("প্রতিটিতে আলাদা স্টিকার দিতে লিখুন:")
            lines.append("<code>order_srv: </code> + Premium Emoji")
            lines.append("অথবা লেবেল: <code>Order Services: </code> + Emoji")
            lines.append("একসাথে একাধিক লাইন পাঠানো যাবে। (/cancel)")
            user_states[uid] = {"step": "adm_emoji_list_set", "data": {}}
            set_setting("premium_sticker_enabled", "1")
            safe_send_message(call.message.chat.id, glass_card("SET PREMIUM STICKERS", lines))
        elif data == "adm_managers":
            bot.answer_callback_query(call.id)
            send_managers_menu(call.message.chat.id)
        elif data == "adm_mgr_add":
            bot.answer_callback_query(call.id)
            user_states[uid] = {"step": "adm_mgr_add_id", "data": {}}
            safe_send_message(call.message.chat.id, "নতুন ম্যানেজারের <b>Chat ID / User ID</b> দিন:")
        elif data == "adm_mgr_del":
            bot.answer_callback_query(call.id)
            user_states[uid] = {"step": "adm_mgr_del_id", "data": {}}
            safe_send_message(call.message.chat.id, "যাকে সরাতে চান তার <b>Chat ID / User ID</b> দিন:")
        elif data == "adm_theme_menu":
            bot.answer_callback_query(call.id)
            send_theme_menu(call.message.chat.id)
        elif data.startswith("adm_bstyle_"):
            st = data.replace("adm_bstyle_", "", 1)
            if st in ("success", "primary", "danger", "default"):
                set_setting("btn_style", st)
                bot.answer_callback_query(call.id, f"Bar Style: {st.upper()}!", show_alert=True)
                send_theme_menu(call.message.chat.id, mid=call.message.message_id)
                safe_send_message(call.message.chat.id, f"Bar Style আপডেট: <b>{st.upper()}</b>", reply_markup=main_reply_keyboard(uid))
        elif data.startswith("adm_theme_") and data.replace("adm_theme_", "") in THEME_PRESETS:
            k = data.replace("adm_theme_", "")
            apply_theme_preset(k)
            bot.answer_callback_query(call.id, f"{THEME_PRESETS[k]['label']}!", show_alert=True)
            send_theme_menu(call.message.chat.id, mid=call.message.message_id)
            safe_send_message(call.message.chat.id, f"কালার আপডেট: <b>{THEME_PRESETS[k]['label']}</b>!", reply_markup=main_reply_keyboard(uid))
        elif data == "adm_theme_custom":
            bot.answer_callback_query(call.id)
            user_states[uid] = {"step": "adm_custom_hex", "data": {}}
            safe_send_message(call.message.chat.id, "যেকোনো ২টি Hex কালার দিন (যেমন: <code>#ff9800 #e65100</code> বা <code>#ff9800 #e65100 primary</code>):")
        elif data == "adm_split_menu":
            if IS_CLONE:
                return
            bot.answer_callback_query(call.id)
            send_split_menu(call.message.chat.id)
        elif data == "adm_split_add":
            bot.answer_callback_query(call.id)
            user_states[uid] = {"step": "adm_split_add_val", "data": {}}
            safe_send_message(call.message.chat.id, "যতগুলো ইচ্ছা গ্রুপ/চ্যানেল লিংক দিন (প্রতি লাইনে ১টি করে):\n<code>https://t.me/Group1</code>\n<code>https://t.me/Group2</code>")
        elif data == "adm_split_list":
            grps = db_all("SELECT * FROM split_groups ORDER BY id ASC")
            if not grps:
                bot.answer_callback_query(call.id, "কোনো গ্রুপ যোগ করা হয়নি!", show_alert=True)
                return
            bot.answer_callback_query(call.id)
            kb = types.InlineKeyboardMarkup(row_width=1)
            for g in grps:
                kb.add(GreenInlineButton(f"Delete: {g['group_link']}", callback_data=f"adm_split_del_{g['id']}", style="danger"))
            safe_send_message(call.message.chat.id, glass_card("SPLIT GROUPS", [f"মোট গ্রুপ: <b>{len(grps)} টি</b>", "ডিলিট করতে নিচের বাটনে চাপ দিন:"]), reply_markup=kb)
        elif data.startswith("adm_split_del_"):
            gid = int(data.split("_")[-1])
            db_run("DELETE FROM split_groups WHERE id = ?", (gid,))
            bot.answer_callback_query(call.id, "Group Removed!", show_alert=True)
            send_split_menu(call.message.chat.id)
        elif data == "adm_split_pct":
            bot.answer_callback_query(call.id)
            user_states[uid] = {"step": "adm_split_pct_val", "data": {}}
            safe_send_message(call.message.chat.id, "আপনার গ্রুপে কত % আসবে? (যেমন: <code>30</code>):")
        elif data == "adm_split_mode":
            nxt = "equal" if get_setting("split_mode", "rotate") == "rotate" else "rotate"
            set_setting("split_mode", nxt)
            bot.answer_callback_query(call.id, f"Mode: {nxt.upper()}", show_alert=True)
            send_split_menu(call.message.chat.id, mid=call.message.message_id)
        elif data == "adm_split_scope":
            nxt = "all" if get_setting("split_scope", "telegram") == "telegram" else "telegram"
            set_setting("split_scope", nxt)
            bot.answer_callback_query(call.id, f"Scope: {nxt.upper()}", show_alert=True)
            send_split_menu(call.message.chat.id, mid=call.message.message_id)
        elif data == "adm_split_toggle":
            if get_setting("split_enabled", "0") != "1" and not db_all("SELECT 1 FROM split_groups LIMIT 1"):
                bot.answer_callback_query(call.id, "আগে অন্তত ১টি গ্রুপ যোগ করুন!", show_alert=True)
                return
            nxt = "0" if get_setting("split_enabled", "0") == "1" else "1"
            set_setting("split_enabled", nxt)
            bot.answer_callback_query(call.id, f"Auto Split {'ON' if nxt == '1' else 'OFF'}!", show_alert=True)
            send_split_menu(call.message.chat.id, mid=call.message.message_id)
        elif data == "adm_rate_profit":
            bot.answer_callback_query(call.id)
            user_states[uid] = {"step": "adm_rate_profit_val", "data": {}}
            safe_send_message(call.message.chat.id, f"বর্তমান Rate: <b>{get_setting('usd_to_tk','120')}</b> | Profit: <b>{get_setting('profit_percent','20')}%</b>\nনতুন ডলার রেট ও আপনার লাভ % লিখুন (যেমন: <code>122 25</code>):")
        elif data == "adm_flash_sale":
            bot.answer_callback_query(call.id)
            user_states[uid] = {"step": "adm_flash_val", "data": {}}
            safe_send_message(call.message.chat.id, f"বর্তমান Flash Discount: <b>{get_setting('flash_discount','0')}%</b>\nনতুন ডিসকাউন্ট % লিখুন (বন্ধ করতে <code>0</code>):")
        elif data == "adm_ad_menu":
            bot.answer_callback_query(call.id)
            ch, ae, hrs = get_setting("ad_channel_id", "") or "Not Set", get_setting("ad_auto_enabled", "0") == "1", get_setting("ad_auto_hours", "12")
            kb = types.InlineKeyboardMarkup(row_width=1)
            kb.add(GreenInlineButton("Run Ad Now (Channel / Users)", callback_data="adm_ad_run"), GreenInlineButton("Set Ad Channel (@user / -100...)", callback_data="adm_ad_channel"), GreenInlineButton(f"Auto Repeat Ad: {'ON' if ae else 'OFF'}", callback_data="adm_ad_auto_toggle"), GreenInlineButton(f"Set Repeat Hours ({hrs}h)", callback_data="adm_ad_hours"))
            safe_send_message(call.message.chat.id, glass_card("CHANNEL AD RUN", [f"চ্যানেল: <code>{html.escape(ch)}</code>", f"Auto-Repeat: <b>{'ON' if ae else 'OFF'}</b> ({hrs}h)"]), reply_markup=kb)
        elif data == "adm_ad_channel":
            bot.answer_callback_query(call.id)
            user_states[uid] = {"step": "adm_ad_channel_val", "data": {}}
            safe_send_message(call.message.chat.id, "চ্যানেলের <code>@username</code> বা Chat ID (<code>-100...</code>) দিন:")
        elif data == "adm_ad_hours":
            bot.answer_callback_query(call.id)
            user_states[uid] = {"step": "adm_ad_hours_val", "data": {}}
            safe_send_message(call.message.chat.id, "কত ঘণ্টা পরপর অটো অ্যাড চলবে? (যেমন: <code>12</code>):")
        elif data == "adm_ad_auto_toggle":
            if get_setting("ad_auto_enabled", "0") != "1" and (not get_setting("ad_channel_id", "").strip() or (not get_setting("ad_last_text", "").strip() and not get_setting("ad_last_photo", "").strip())):
                bot.answer_callback_query(call.id, "আগে Ad Channel সেট করে ১টি Ad রান করুন!", show_alert=True)
                return
            nxt = "0" if get_setting("ad_auto_enabled", "0") == "1" else "1"
            set_setting("ad_auto_enabled", nxt)
            bot.answer_callback_query(call.id, f"Auto Ad {'ON' if nxt == '1' else 'OFF'}!", show_alert=True)
        elif data == "adm_ad_run":
            if not get_setting("ad_channel_id", "").strip():
                bot.answer_callback_query(call.id, "আগে Ad Channel সেট করুন!", show_alert=True)
                return
            bot.answer_callback_query(call.id)
            user_states[uid] = {"step": "adm_ad_content", "data": {}}
            safe_send_message(call.message.chat.id, "অ্যাডের <b>Text</b> বা ক্যাপশনসহ <b>Photo</b> পাঠান (/cancel):")
        elif data in ("adm_ad_send_ch", "adm_ad_send_all"):
            st = user_states.pop(uid, None)
            if not st or st.get("step") != "adm_ad_confirm":
                bot.answer_callback_query(call.id, "Expired!", show_alert=True)
                return
            ad, ch = st["data"], get_setting("ad_channel_id", "").strip()
            ok, msg = dispatch_channel_ad(ch, ad.get("text", ""), ad.get("photo", ""), ad.get("btn_text", ""), ad.get("btn_url", ""))
            if ok:
                for k, v in [("ad_last_text", ad.get("text", "")), ("ad_last_photo", ad.get("photo", "")), ("ad_last_btn_text", ad.get("btn_text", "")), ("ad_last_btn_url", ad.get("btn_url", "")), ("ad_last_sent_at", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))]:
                    set_setting(k, v)
            bot.answer_callback_query(call.id, "Sent!" if ok else "Failed!", show_alert=not ok)
            dm = ""
            if ok and data == "adm_ad_send_all":
                kb = types.InlineKeyboardMarkup() if (ad.get("btn_text") and ad.get("btn_url")) else None
                if kb:
                    kb.add(GreenInlineButton(ad["btn_text"], url=ad["btn_url"]))
                sent_dm = 0
                for ur in db_all("SELECT user_id FROM users WHERE is_banned = 0"):
                    try:
                        if ad.get("photo"):
                            bot.send_photo(ur["user_id"], ad["photo"], caption=(ad.get("text")[:1000] if ad.get("text") else None), reply_markup=kb)
                        else:
                            bot.send_message(ur["user_id"], ad.get("text", ""), reply_markup=kb)
                        sent_dm += 1
                    except Exception:
                        try:
                            if ad.get("photo"):
                                bot.send_photo(ur["user_id"], ad["photo"], caption=(ad.get("text")[:1000] if ad.get("text") else None), parse_mode=None, reply_markup=kb)
                            else:
                                bot.send_message(ur["user_id"], ad.get("text", ""), parse_mode=None, reply_markup=kb)
                            sent_dm += 1
                        except Exception:
                            pass
                dm = f"\nএবং <b>{sent_dm}</b> জনকে ইনবক্সে পাঠানো হয়েছে!"
            safe_edit_message(f"{'SUCCESS' if ok else 'ERROR'}: {html.escape(msg)}{dm}", call.message.chat.id, call.message.message_id)
        elif data == "adm_apis":
            bot.answer_callback_query(call.id)
            provs = db_all("SELECT * FROM api_providers ORDER BY id ASC")
            kb = types.InlineKeyboardMarkup(row_width=1)
            kb.add(GreenInlineButton("+ Add New SMM API", callback_data="adm_api_add"), GreenInlineButton("Sync All APIs", callback_data="adm_sync_services"), GreenInlineButton("Check API Balances", callback_data="adm_api_balance"))
            for p in provs:
                kb.add(GreenInlineButton(f"Delete: {p['name']} ({p['avg_latency_ms']}ms)", callback_data=f"adm_api_del_{p['id']}", style="danger"))
            ls = [f"মোট API: <b>{len(provs)} টি</b>"] + [f"• <b>{html.escape(p['name'])}</b> | Rate:{p['usd_to_tk']} | Profit:{p['profit_percent']}% | {p['avg_latency_ms']}ms" for p in provs]
            safe_send_message(call.message.chat.id, glass_card("MULTI-API MANAGER", ls), reply_markup=kb)
        elif data == "adm_api_add":
            bot.answer_callback_query(call.id)
            user_states[uid] = {"step": "adm_api_name", "data": {}}
            safe_send_message(call.message.chat.id, "API-এর নাম দিন (যেমন: <code>FastPanel 1</code>):")
        elif data.startswith("adm_api_del_"):
            pid = int(data.split("_")[-1])
            db_run("DELETE FROM api_providers WHERE id = ?", (pid,))
            db_run("DELETE FROM services WHERE provider_id = ?", (pid,))
            bot.answer_callback_query(call.id, "Deleted!", show_alert=True)
            safe_send_message(call.message.chat.id, f"API #{pid} ডিলিট হয়েছে।", reply_markup=main_reply_keyboard(uid))
        elif data == "adm_sync_services":
            bot.answer_callback_query(call.id, "Syncing...")
            ok, msg = sync_services_from_api()
            safe_send_message(call.message.chat.id, f"{'SUCCESS' if ok else 'ERROR'}: {html.escape(msg)}", reply_markup=main_reply_keyboard(uid))
        elif data == "adm_api_balance":
            bot.answer_callback_query(call.id)
            provs = db_all("SELECT * FROM api_providers WHERE is_active = 1")
            if not provs:
                u, k = get_provider_creds(0)
                if not u:
                    safe_send_message(call.message.chat.id, "কোনো API সেট নেই!")
                    return
                provs = [{"name": "Default", "api_url": u, "api_key": k}]
            ls = []
            for p in provs:
                try:
                    ls.append(f"<b>{html.escape(p['name'])}:</b> <code>{html.escape(str(requests.post(p['api_url'], data={'key': p['api_key'], 'action': 'balance'}, timeout=12).json()))}</code>")
                except Exception as e:
                    ls.append(f"<b>{html.escape(p['name'])}:</b> Error ({html.escape(str(e)[:40])})")
            safe_send_message(call.message.chat.id, glass_card("API BALANCES", ls))
        elif data == "adm_bot_sell":
            if not ALLOW_BOT_SELL:
                return
            bot.answer_callback_query(call.id)
            en, price = get_setting("bot_sell_enabled", "1") == "1", get_setting("bot_clone_price", "100")
            ts, rev = db_one("SELECT COUNT(*) as c FROM cloned_bots")["c"], db_one("SELECT COALESCE(SUM(price_paid),0) as s FROM cloned_bots")["s"]
            kb = types.InlineKeyboardMarkup(row_width=1)
            kb.add(GreenInlineButton(f"Set Clone Price (৳{price})", callback_data="adm_sell_price"), GreenInlineButton(f"Turn {'OFF' if en else 'ON'} Bot Selling", callback_data="adm_sell_toggle"), GreenInlineButton(f"Manage Sold Bots ({ts})", callback_data="adm_sell_list"))
            safe_send_message(call.message.chat.id, glass_card("BOT SELLING MANAGER", [f"অবস্থা: <b>{'ON' if en else 'OFF'}</b>", f"মূল্য: <b>৳{price}</b> | বিক্রি: <b>{ts} টি</b> (৳{rev:.2f})"]), reply_markup=kb)
        elif data == "adm_sell_price":
            bot.answer_callback_query(call.id)
            user_states[uid] = {"step": "adm_sell_price_val", "data": {}}
            safe_send_message(call.message.chat.id, "নতুন ক্লোন মূল্য (TK) লিখুন:")
        elif data == "adm_sell_toggle":
            nv = "0" if get_setting("bot_sell_enabled", "1") == "1" else "1"
            set_setting("bot_sell_enabled", nv)
            bot.answer_callback_query(call.id, f"Bot Selling {'ON' if nv=='1' else 'OFF'}!", show_alert=True)
            safe_send_message(call.message.chat.id, f"Bot Selling: <b>{'ON' if nv=='1' else 'OFF'}</b>", reply_markup=main_reply_keyboard(uid))
        elif data == "adm_sell_list":
            rows = db_all("SELECT * FROM cloned_bots ORDER BY id DESC LIMIT 15")
            if not rows:
                bot.answer_callback_query(call.id, "কোনো বট বিক্রি হয়নি!", show_alert=True)
                return
            bot.answer_callback_query(call.id)
            for r in rows:
                kb = types.InlineKeyboardMarkup(row_width=3)
                kb.add(GreenInlineButton("Start", callback_data=f"clone_start_{r['id']}"), GreenInlineButton("Stop", callback_data=f"clone_stop_{r['id']}"), GreenInlineButton("Delete", callback_data=f"adm_clone_del_{r['id']}", style="danger"))
                safe_send_message(call.message.chat.id, glass_card(f"SOLD BOT #{r['id']}", [f"Owner: <code>{r['owner_user_id']}</code> | @{html.escape(r['bot_username'] or '')}", f"State: <b>{'RUNNING' if is_clone_running(r['id']) else 'STOPPED'}</b>"]), reply_markup=kb)
        elif data.startswith("adm_clone_del_"):
            cid = int(data.split("_")[-1])
            stop_clone_process(cid)
            db_run("DELETE FROM cloned_bots WHERE id = ?", (cid,))
            bot.answer_callback_query(call.id, "Deleted!", show_alert=True)
        elif data == "adm_manual_orders":
            mos = db_all("SELECT * FROM orders WHERE lower(status) = 'pending (manual)' ORDER BY id ASC LIMIT 10")
            if not mos:
                bot.answer_callback_query(call.id, "কোনো পেন্ডিং Manual Order নেই!", show_alert=True)
                return
            bot.answer_callback_query(call.id)
            for mo in mos:
                kb = types.InlineKeyboardMarkup(row_width=2)
                kb.add(GreenInlineButton("Complete", callback_data=f"adm_mord_ok_{mo['id']}"), GreenInlineButton("Cancel & Refund", callback_data=f"adm_mord_no_{mo['id']}", style="danger"))
                safe_send_message(call.message.chat.id, glass_card(f"MANUAL ORDER #{mo['id']}", [f"User: <code>{mo['user_id']}</code>", f"Service: <b>{html.escape(mo['service_name'])}</b>", f"Link: {html.escape(mo['link'])}", f"Qty: {mo['quantity']} | ৳{mo['price']:.2f}"]), reply_markup=kb)
        elif data.startswith("adm_mord_ok_") or data.startswith("adm_mord_no_"):
            is_ok, oid = data.startswith("adm_mord_ok_"), int(data.split("_")[-1])
            o = db_one("SELECT * FROM orders WHERE id = ?", (oid,))
            if not o or normalize_order_status(o["status"]) in ORDER_FINAL or "refunded" in o["status"].lower():
                bot.answer_callback_query(call.id, "Already processed!", show_alert=True)
                return
            nst = "Completed" if is_ok else "Rejected - Refunded"
            db_run("UPDATE orders SET status = ? WHERE id = ?", (nst, oid))
            if not is_ok:
                refund_balance(int(o["user_id"]), float(o["price"]))
            bot.answer_callback_query(call.id, nst)
            safe_edit_message(glass_card(f"ORDER #{oid}", [f"স্ট্যাটাস: <b>{nst}</b>"]), call.message.chat.id, call.message.message_id)
            safe_send_message(o["user_id"], glass_card(f"ORDER #{oid} UPDATE", [f"স্ট্যাটাস: <b>{nst}</b>"]))
        elif data == "adm_tickets_list":
            tkts = db_all("SELECT * FROM tickets WHERE status = 'Open' ORDER BY id ASC LIMIT 10")
            if not tkts:
                bot.answer_callback_query(call.id, "কোনো ওপেন টিকেট নেই!", show_alert=True)
                return
            bot.answer_callback_query(call.id)
            for t in tkts:
                kb = types.InlineKeyboardMarkup()
                kb.add(GreenInlineButton("Reply Ticket", callback_data=f"adm_tkt_reply_{t['id']}"))
                safe_send_message(call.message.chat.id, glass_card(f"TICKET #{t['id']}", [f"User: <code>{t['user_id']}</code>", html.escape(t["message"])]), reply_markup=kb)
        elif data.startswith("adm_tkt_reply_"):
            bot.answer_callback_query(call.id)
            user_states[uid] = {"step": "adm_ticket_reply_msg", "data": {"ticket_id": int(data.split("_")[-1])}}
            safe_send_message(call.message.chat.id, "উত্তর (Reply) লিখুন:")
        elif data == "adm_user_lookup":
            bot.answer_callback_query(call.id)
            user_states[uid] = {"step": "adm_lookup_uid", "data": {}}
            safe_send_message(call.message.chat.id, "ইউজারের <b>User ID</b> দিন:")
        elif data.startswith("adm_usr_vip_"):
            bot.answer_callback_query(call.id)
            user_states[uid] = {"step": "adm_set_vip_pct", "data": {"target_uid": int(data.split("_")[-1])}}
            safe_send_message(call.message.chat.id, "কত % VIP ডিসকাউন্ট দেবেন? (যেমন: <code>10</code>):")
        elif data.startswith("adm_usr_ban_"):
            t = int(data.split("_")[-1])
            u = get_user(t)
            if u:
                nb = 0 if u["is_banned"] else 1
                db_run("UPDATE users SET is_banned = ? WHERE user_id = ?", (nb, t))
                bot.answer_callback_query(call.id, "Banned!" if nb else "Unbanned!", show_alert=True)
        elif data.startswith("adm_usr_bal_"):
            bot.answer_callback_query(call.id)
            user_states[uid] = {"step": "adm_bal_amt", "data": {"target_uid": int(data.split("_")[-1])}}
            safe_send_message(call.message.chat.id, "কত টাকা যোগ/বিয়োগ করবেন? (<code>100</code> বা <code>-50</code>):")
        elif data == "adm_toggle_maint":
            nxt = "0" if get_setting("maintenance_mode", "0") == "1" else "1"
            set_setting("maintenance_mode", nxt)
            bot.answer_callback_query(call.id, f"Maintenance {'ON' if nxt=='1' else 'OFF'}!", show_alert=True)
            send_admin_panel(call.message.chat.id)
        elif data == "adm_backup_db":
            bot.answer_callback_query(call.id, "Sending backup...")
            try:
                with db_lock:
                    with open(DB_PATH, "rb") as f:
                        bot.send_document(call.message.chat.id, f, caption=f"DB Backup {datetime.now().strftime('%Y-%m-%d %H:%M')}")
            except Exception as e:
                safe_send_message(call.message.chat.id, f"Error: {html.escape(str(e))}")
        elif data == "adm_add_service":
            bot.answer_callback_query(call.id)
            kb = types.InlineKeyboardMarkup(row_width=1)
            for c, l, es in CATEGORIES:
                kb.add(GreenInlineButton(l, callback_data=f"admcat_{c}", emoji_slot=es))
            safe_send_message(call.message.chat.id, "কোন ক্যাটাগরিতে সার্ভিস যোগ করবেন?", reply_markup=kb)
        elif data == "adm_manage_services":
            bot.answer_callback_query(call.id)
            rows = db_all("SELECT category, COUNT(*) as c FROM services WHERE is_active = 1 GROUP BY category")
            kb = types.InlineKeyboardMarkup(row_width=1)
            kb.add(GreenInlineButton("Delete Service by ID", callback_data="adm_del_srv_prompt"), GreenInlineButton("Clear All API Services", callback_data="adm_clear_api_srv", style="danger"))
            safe_send_message(call.message.chat.id, glass_card("ACTIVE SERVICES", [f"{html.escape(r['category'])}: <b>{r['c']}</b>" for r in rows] or ["None"]), reply_markup=kb)
        elif data == "adm_del_srv_prompt":
            bot.answer_callback_query(call.id)
            user_states[uid] = {"step": "adm_del_srv_id", "data": {}}
            safe_send_message(call.message.chat.id, "Service ID (# ছাড়া) দিন:")
        elif data == "adm_clear_api_srv":
            _, rm = db_run("DELETE FROM services WHERE UPPER(COALESCE(api_service_id,'')) != 'MANUAL'")
            bot.answer_callback_query(call.id, f"Deleted {rm}!", show_alert=True)
            safe_send_message(call.message.chat.id, f"মোট {rm} টি API সার্ভিস ডিলিট হয়েছে।", reply_markup=main_reply_keyboard(uid))
        elif data == "adm_pending_deps":
            deps = db_all("SELECT * FROM deposits WHERE method='Manual' AND status='Pending' ORDER BY id ASC LIMIT 10")
            if not deps:
                bot.answer_callback_query(call.id, "কোনো পেন্ডিং ডিপোজিট নেই!", show_alert=True)
                return
            bot.answer_callback_query(call.id)
            for d in deps:
                kb = types.InlineKeyboardMarkup(row_width=2)
                kb.add(GreenInlineButton("Approve", callback_data=f"adm_dep_ok_{d['id']}"), GreenInlineButton("Reject", callback_data=f"adm_dep_no_{d['id']}", style="danger"))
                safe_send_message(call.message.chat.id, glass_card(f"DEPOSIT #{d['id']}", [f"User: <code>{d['user_id']}</code>", f"৳{d['amount']:.2f} | Trx: <code>{html.escape(d['trx_id'] or '')}</code>"]), reply_markup=kb)
        elif data == "adm_panel_settings":
            bot.answer_callback_query(call.id)
            user_states[uid] = {"step": "adm_cfg_panel_name", "data": {}}
            safe_send_message(call.message.chat.id, f"বর্তমান Panel Name: <b>{html.escape(get_panel_name())}</b>\nনতুন নাম দিন (অথবা <code>skip</code>):")
        elif data == "adm_set_autopay":
            bot.answer_callback_query(call.id)
            user_states[uid] = {"step": "adm_autopay_url", "data": {}}
            safe_send_message(call.message.chat.id, "Payment Server Link দিন:")
        elif data == "adm_set_manualpay":
            bot.answer_callback_query(call.id)
            user_states[uid] = {"step": "adm_manualpay_info", "data": {}}
            safe_send_message(call.message.chat.id, "bKash/Nagad নাম্বার ও নির্দেশনা পাঠান:")
        elif data == "adm_set_ordergroup":
            bot.answer_callback_query(call.id)
            user_states[uid] = {"step": "adm_ordergroup", "data": {}}
            safe_send_message(call.message.chat.id, "Order Group Chat ID বা @username দিন:")
        elif data == "adm_set_banner":
            bot.answer_callback_query(call.id)
            user_states[uid] = {"step": "adm_banner_photo", "data": {}}
            safe_send_message(call.message.chat.id, "Photo পাঠান অথবা Image URL দিন (বন্ধ করতে <code>off</code>):")
        elif data == "adm_set_forcejoin":
            bot.answer_callback_query(call.id)
            user_states[uid] = {"step": "adm_forcejoin_toggle", "data": {}}
            safe_send_message(call.message.chat.id, "Force Join <code>on</code> বা <code>off</code> লিখুন:")
        elif data == "adm_set_webapp":
            bot.answer_callback_query(call.id)
            user_states[uid] = {"step": "adm_webapp_url", "data": {}}
            safe_send_message(call.message.chat.id, "<code>https://.../webapp</code> লিংক দিন (বন্ধ করতে <code>off</code>):")
        elif data == "adm_edit_balance":
            bot.answer_callback_query(call.id)
            user_states[uid] = {"step": "adm_bal_uid", "data": {}}
            safe_send_message(call.message.chat.id, "User ID দিন:")
        elif data == "adm_create_redeem":
            bot.answer_callback_query(call.id)
            user_states[uid] = {"step": "adm_redeem_data", "data": {}}
            safe_send_message(call.message.chat.id, "ফরম্যাট: <code>CODE AMOUNT MAX_USES</code> (যেমন: <code>VIP50 50 10</code>)")
        elif data == "adm_broadcast":
            bot.answer_callback_query(call.id)
            user_states[uid] = {"step": "adm_broadcast_msg", "data": {}}
            safe_send_message(call.message.chat.id, "Broadcast মেসেজ লিখুন:")
        elif data == "adm_stats":
            bot.answer_callback_query(call.id)
            uc = db_one("SELECT COUNT(*) as c FROM users")["c"]
            oc = db_one("SELECT COUNT(*) as c FROM orders")["c"]
            sc = db_one("SELECT COUNT(*) as c FROM services WHERE is_active=1")["c"]
            tc = db_one("SELECT COUNT(*) as c FROM services WHERE is_active=1 AND category='TON Earning'")["c"]
            fc = db_one("SELECT COUNT(*) as c FROM services WHERE is_active=1 AND category='Telegram Fast Service'")["c"]
            pc = db_one("SELECT COUNT(*) as c FROM api_providers WHERE is_active=1")["c"]
            rev = db_one("SELECT COALESCE(SUM(price),0) as s FROM orders")["s"]
            dep = db_one("SELECT COALESCE(SUM(amount),0) as s FROM deposits WHERE status='Approved'")["s"]
            ls = [f"মোট ইউজার: <b>{uc}</b>", f"API: <b>{pc}</b> | সার্ভিস: <b>{sc}</b>", f"TON: <b>{tc}</b> | TG Fast (V/R): <b>{fc}</b>", f"মোট অর্ডার: <b>{oc}</b>", f"ডিপোজিট: <b>৳{dep:.2f}</b> | বিক্রি: <b>৳{rev:.2f}</b>"]
            if ALLOW_BOT_SELL:
                ls.append(f"ক্লোন বট বিক্রি: <b>{db_one('SELECT COUNT(*) as c FROM cloned_bots')['c']} টি</b>")
            safe_send_message(call.message.chat.id, glass_card("BOT STATISTICS", ls))
        return

    if data.startswith("admcat_") and is_admin(uid):
        cn = CAT_CODE_TO_NAME.get(data[7:], "Telegram Service")
        user_states[uid] = {"step": "adm_srv_name", "data": {"category": cn}}
        bot.answer_callback_query(call.id)
        safe_send_message(call.message.chat.id, f"ক্যাটাগরি: {cn}\nসার্ভিসের <b>নাম</b> লিখুন:")


@bot.message_handler(func=lambda m: m.from_user.id in user_states and user_states[m.from_user.id].get("step") in ("adm_banner_photo", "adm_ad_content"), content_types=["photo"])
def handle_admin_photos(m):
    uid = m.from_user.id
    if not is_admin(uid):
        return
    st, fid = user_states.get(uid), m.photo[-1].file_id
    if st["step"] == "adm_banner_photo":
        set_setting("order_banner_photo", fid)
        user_states.pop(uid, None)
        safe_send_message(m.chat.id, "Order Banner Photo সেট হয়েছে!")
    elif st["step"] == "adm_ad_content":
        st["data"]["photo"], st["data"]["text"], st["step"] = fid, (m.caption or "").strip(), "adm_ad_button"
        safe_send_message(m.chat.id, "বাটন সেট করুন (<code>bot</code> / <code>Name | https://link</code> / <code>skip</code>):")


# ==============================================================================
# MULTI-STEP TEXT INPUT HANDLER
# ==============================================================================
@bot.message_handler(func=lambda m: m.from_user.id in user_states and (m.text not in MENU_TEXTS) and not (m.text or "").startswith("/"), content_types=["text"])
def handle_state_inputs(m):
    uid, st = m.from_user.id, user_states.get(m.from_user.id)
    if not st:
        return
    step, sdata, txt = st["step"], st["data"], m.text.strip()

    if step == "user_refill_oid":
        user_states.pop(uid, None)
        o = db_one("SELECT * FROM orders WHERE id = ? AND user_id = ?", (int(txt.lstrip("#")), uid)) if txt.lstrip("#").isdigit() else None
        if not o:
            safe_send_message(m.chat.id, "অর্ডার পাওয়া যায়নি।")
            return
        _, msg = request_api_refill(o["api_order_id"], o["provider_id"])
        safe_send_message(m.chat.id, glass_card("REFILL STATUS", [html.escape(msg)]))
    elif step == "user_ticket_msg":
        user_states.pop(uid, None)
        tid, _ = db_run("INSERT INTO tickets (user_id, message, status, created_at) VALUES (?, ?, 'Open', ?)", (uid, txt[:800], datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        safe_send_message(m.chat.id, glass_card("TICKET OPENED", [f"টিকেট: <code>#{tid}</code>", "শীঘ্রই উত্তর পাবেন।"]))
        kb = types.InlineKeyboardMarkup()
        kb.add(GreenInlineButton("Reply Ticket", callback_data=f"adm_tkt_reply_{tid}"))
        for adm in ADMIN_IDS:
            safe_send_message(adm, glass_card(f"NEW TICKET #{tid}", [f"User: <code>{uid}</code>", html.escape(txt[:400])]), reply_markup=kb)
    elif step == "mass_order_input":
        user_states.pop(uid, None)
        lines = [ln.strip() for ln in txt.splitlines() if ln.strip()]
        if not lines or len(lines) > 20:
            safe_send_message(m.chat.id, "১-২০ লাইনের মধ্যে দিন!")
            return
        u, res = get_user(uid), []
        for idx, ln in enumerate(lines, 1):
            ps = [p.strip() for p in ln.split("|")]
            if len(ps) != 3 or not ps[0].isdigit() or not ps[2].isdigit():
                res.append(f"L{idx}: ফরম্যাট ভুল")
                continue
            sid, link, qty = int(ps[0]), ps[1], int(ps[2])
            s = db_one("SELECT * FROM services WHERE id = ? AND is_active = 1", (sid,))
            if not s or qty < s["min_qty"] or qty > s["max_qty"]:
                res.append(f"L{idx}: সার্ভিস/পরিমাণ ভুল")
                continue
            price = round((qty / 1000.0) * get_effective_rate(u, s["rate_per_1k"]), 2)
            if not deduct_balance_atomic(uid, price):
                res.append(f"L{idx}: ব্যালেন্স শেষ")
                continue
            ok, aoid, ast = place_user_order_with_silent_split(s, link, qty)
            if not ok:
                refund_balance(uid, price)
                res.append(f"L{idx}: Failed")
                continue
            loid, _ = db_run("INSERT INTO orders (user_id, service_id, provider_id, api_order_id, category, service_name, link, quantity, price, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (uid, s["id"], s["provider_id"], aoid, s["category"], s["name"], link, qty, price, ast, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
            notify_order_group(u, loid, aoid, s["category"], s["name"], link, qty, price)
            res.append(f"L{idx}: OK (#{loid} - ৳{price:.2f})")
        safe_send_message(m.chat.id, glass_card("MASS ORDER REPORT", [html.escape(r) for r in res]))
    elif step == "clone_bot_token":
        if not re.match(r"^\d{6,15}:[A-Za-z0-9_-]{25,}$", txt) or txt == BOT_TOKEN or db_one("SELECT id FROM cloned_bots WHERE bot_token = ?", (txt,)):
            safe_send_message(m.chat.id, "সঠিক এবং নতুন Bot Token দিন:")
            return
        try:
            bun = telebot.TeleBot(txt).get_me().username or "ClonedBot"
        except Exception:
            safe_send_message(m.chat.id, "Token ভেরিফাই হয়নি! সঠিক Token দিন:")
            return
        sdata["bot_token"], sdata["bot_username"], st["step"] = txt, bun, "clone_admin_id"
        kb = types.InlineKeyboardMarkup()
        kb.add(GreenInlineButton(f"Use My ID ({uid})", callback_data="clone_admin_me"))
        safe_send_message(m.chat.id, glass_card("STEP 2: ADMIN ID", [f"বট: <b>@{html.escape(bun)}</b>", "আপনার Admin ID লিখুন বা বাটনে চাপ দিন:"]), reply_markup=kb)
    elif step == "clone_admin_id":
        if not txt.isdigit():
            safe_send_message(m.chat.id, "সংখ্যায় Admin ID দিন:")
            return
        sdata["admin_id"], st["step"] = int(txt), "clone_panel_name"
        safe_send_message(m.chat.id, "প্যানেলের নাম লিখুন (ডিফল্ট রাখতে <code>skip</code>):")
    elif step == "clone_panel_name":
        user_states.pop(uid, None)
        pn, price = (DEFAULT_PANEL_NAME if txt.lower() == "skip" else txt[:40]), float(sdata.get("price") or 0)
        if price > 0 and not deduct_balance_atomic(uid, price):
            safe_send_message(m.chat.id, "ব্যালেন্স পর্যাপ্ত নয়!")
            return
        os.makedirs(CLONES_DIR, exist_ok=True)
        cdb = os.path.join(CLONES_DIR, f"clone_{uid}_{uuid.uuid4().hex[:6]}.db")
        try:
            cid, _ = db_run("INSERT INTO cloned_bots (owner_user_id, bot_token, bot_username, admin_id, panel_name, db_path, price_paid, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, 'Active', ?)", (uid, sdata["bot_token"], sdata["bot_username"], sdata["admin_id"], pn, cdb, price, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
            crow = db_one("SELECT * FROM cloned_bots WHERE id = ?", (cid,))
        except Exception as e:
            if price > 0:
                refund_balance(uid, price)
            safe_send_message(m.chat.id, f"Error: {html.escape(str(e))}")
            return
        started = start_clone_process(crow)
        kb = types.InlineKeyboardMarkup()
        kb.add(GreenInlineButton(f"Open @{sdata['bot_username']}", url=f"https://t.me/{sdata['bot_username']}"))
        safe_send_message(m.chat.id, glass_card("YOUR BOT IS READY!", [f"বট: <b>@{html.escape(sdata['bot_username'])}</b>", f"Admin: <code>{sdata['admin_id']}</code>", f"অবস্থা: <b>{'RUNNING LIVE' if started else 'SAVED'}</b>", "সম্পূর্ণ আলাদা বট—এবার /start দিন!"]), reply_markup=kb)
    elif step == "search_service_query":
        user_states.pop(uid, None)
        q = f"%{txt.lower()}%"
        rows = db_all("SELECT * FROM services WHERE is_active = 1 AND (lower(name) LIKE ? OR lower(category) LIKE ? OR lower(COALESCE(description,'')) LIKE ?) ORDER BY speed_score ASC, rate_per_1k ASC LIMIT 15", (q, q, q))
        if not rows:
            safe_send_message(m.chat.id, "কোনো সার্ভিস পাওয়া যায়নি।")
            return
        u = get_user(uid)
        kb = types.InlineKeyboardMarkup(row_width=1)
        for s in rows:
            kb.add(GreenInlineButton(f"#{s['id']} {s['name'][:28]} — ৳{get_effective_rate(u, s['rate_per_1k']):.2f}", callback_data=f"srv_{s['id']}"))
        kb.add(GreenInlineButton("Back", callback_data="back_categories", emoji_slot="cancel"))
        safe_send_message(m.chat.id, glass_card("SEARCH RESULTS", [f"পাওয়া গেছে: <b>{len(rows)} টি</b>"]), reply_markup=kb)
    elif step == "order_link":
        if not txt.startswith("http") and not txt.startswith("@"):
            safe_send_message(m.chat.id, "সঠিক Link বা @username দিন:")
            return
        s = db_one("SELECT * FROM services WHERE id = ?", (sdata["service_id"],))
        if not s:
            user_states.pop(uid, None)
            safe_send_message(m.chat.id, "সার্ভিসটি নেই।")
            return
        sdata["link"], st["step"] = txt, "order_qty"
        safe_send_message(m.chat.id, glass_card("ENTER QUANTITY", [f"Min: <b>{s['min_qty']}</b> | Max: <b>{s['max_qty']}</b>", f"Rate: <b>৳{get_effective_rate(get_user(uid), s['rate_per_1k']):.2f}/1K</b>", "পরিমাণ লিখুন:"]))
    elif step == "order_qty":
        if not txt.isdigit():
            safe_send_message(m.chat.id, "সংখ্যায় পরিমাণ লিখুন:")
            return
        qty, s = int(txt), db_one("SELECT * FROM services WHERE id = ?", (sdata["service_id"],))
        if not s:
            user_states.pop(uid, None)
            return
        if qty < s["min_qty"] or qty > s["max_qty"]:
            safe_send_message(m.chat.id, f"পরিমাণ {s['min_qty']}-{s['max_qty']} এর মধ্যে দিন!")
            return
        u = get_user(uid)
        price = round((qty / 1000.0) * get_effective_rate(u, s["rate_per_1k"]), 2)
        if not u or u["balance"] < price:
            user_states.pop(uid, None)
            safe_send_message(m.chat.id, glass_card("INSUFFICIENT BALANCE", [f"প্রয়োজন: <b>৳{price:.2f}</b>", f"ব্যালেন্স: <b>৳{u['balance'] if u else 0:.2f}</b>"]), reply_markup=deposit_inline_keyboard())
            return
        st["step"], st["data"] = "order_confirm", {"service_id": s["id"], "category": s["category"], "service_name": s["name"], "link": sdata["link"], "quantity": qty, "price": price}
        kb = types.InlineKeyboardMarkup(row_width=2)
        kb.add(GreenInlineButton("Confirm Order", callback_data="confirm_order", emoji_slot="confirm"), GreenInlineButton("Cancel", callback_data="cancel_action", emoji_slot="cancel"))
        safe_send_message(m.chat.id, glass_card("ORDER SUMMARY", [f"সার্ভিস: <b>{html.escape(s['name'])}</b>", f"লিংক: {html.escape(sdata['link'])}", f"পরিমাণ: <b>{qty}</b>", f"মোট মূল্য: <b>৳{price:.2f}</b>"]), reply_markup=kb)
    elif step == "dep_auto_amount":
        try:
            amt = float(txt)
            assert amt > 0
        except Exception:
            safe_send_message(m.chat.id, "সঠিক পরিমাণ দিন:")
            return
        user_states.pop(uid, None)
        ref = f"AUTO{uid}{uuid.uuid4().hex[:6].upper()}"
        db_run("INSERT INTO deposits (ref_id, user_id, method, amount, trx_id, status, created_at) VALUES (?, ?, 'Auto', ?, '', 'Pending', ?)", (ref, uid, amt, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        base = get_setting("payment_server_url", "").strip()
        kb = types.InlineKeyboardMarkup(row_width=1)
        kb.add(GreenInlineButton("Pay Now", url=f"{base}{'&' if '?' in base else '?'}amount={amt}&ref={ref}&user_id={uid}", emoji_slot="deposit"), GreenInlineButton("Verify & Add Balance", callback_data=f"verify_auto_{ref}", emoji_slot="confirm"))
        safe_send_message(m.chat.id, glass_card("AUTO PAY INVOICE", [f"পরিমাণ: <b>৳{amt:.2f}</b>", f"Ref: <code>{ref}</code>"]), reply_markup=kb)
    elif step == "dep_manual_amount":
        try:
            amt = float(txt)
            assert amt > 0
        except Exception:
            safe_send_message(m.chat.id, "সঠিক পরিমাণ দিন:")
            return
        sdata["amount"], st["step"] = amt, "dep_manual_trx"
        safe_send_message(m.chat.id, "আপনার <b>TrxID</b> লিখুন:")
    elif step == "dep_manual_trx":
        amt, trx = sdata["amount"], txt
        user_states.pop(uid, None)
        dep_id, _ = db_run("INSERT INTO deposits (ref_id, user_id, method, amount, trx_id, status, created_at) VALUES (?, ?, 'Manual', ?, ?, 'Pending', ?)", (f"MAN{uid}{uuid.uuid4().hex[:6].upper()}", uid, amt, trx, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        safe_send_message(m.chat.id, glass_card("REQUEST SUBMITTED", [f"৳{amt:.2f} | Trx: <code>{html.escape(trx)}</code>"]))
        kb = types.InlineKeyboardMarkup(row_width=2)
        kb.add(GreenInlineButton("Approve", callback_data=f"adm_dep_ok_{dep_id}", emoji_slot="confirm"), GreenInlineButton("Reject", callback_data=f"adm_dep_no_{dep_id}", style="danger", emoji_slot="cancel"))
        for adm in ADMIN_IDS:
            safe_send_message(adm, glass_card("NEW MANUAL DEPOSIT", [f"User: <code>{uid}</code>", f"Amount: <b>৳{amt:.2f}</b>", f"Trx: <code>{html.escape(trx)}</code>"]), reply_markup=kb)
    elif step == "redeem_code":
        user_states.pop(uid, None)
        code = txt.upper()
        rc = db_one("SELECT * FROM redeem_codes WHERE code = ?", (code,))
        if not rc or rc["used_count"] >= rc["max_uses"] or db_one("SELECT 1 FROM redeem_claims WHERE user_id = ? AND code = ?", (uid, code)):
            safe_send_message(m.chat.id, "ভুল বা ব্যবহৃত কোড!")
            return
        db_run("INSERT INTO redeem_claims (user_id, code) VALUES (?, ?)", (uid, code))
        db_run("UPDATE redeem_codes SET used_count = used_count + 1 WHERE code = ?", (code,))
        update_balance(uid, float(rc["amount"]))
        safe_send_message(m.chat.id, glass_card("REDEEM SUCCESS", [f"<b>৳{float(rc['amount']):.2f}</b> পেয়েছেন!"]))
    elif not is_admin(uid):
        user_states.pop(uid, None)
    # ---------- ADMIN INPUTS ----------
    elif step == "adm_emoji_single":
        slot = sdata["slot"]
        if txt.lower() == "off":
            set_button_emoji(slot, "")
            user_states.pop(uid, None)
            safe_send_message(m.chat.id, f"<b>{html.escape(slot)}</b> ইমোজি মুছে ফেলা হয়েছে।", reply_markup=main_reply_keyboard(uid))
            return
        _, found = extract_custom_emojis(m)
        if not found:
            safe_send_message(m.chat.id, "একটি <b>Telegram Premium Emoji</b> পাঠান (অথবা <code>off</code> / /cancel):")
            return
        set_button_emoji(slot, found[0][2])
        set_setting("premium_sticker_enabled", "1")
        user_states.pop(uid, None)
        safe_send_message(m.chat.id, f"<b>{html.escape(slot)}</b>-এ Premium Sticker সেট হয়েছে! নিচের বাটনে দেখুন।", reply_markup=main_reply_keyboard(uid))
    elif step == "adm_emoji_auto":
        mtxt, found = extract_custom_emojis(m)
        if not found:
            safe_send_message(m.chat.id, "কোনো <b>Telegram Premium Emoji</b> পাওয়া যায়নি! আবার পাঠান (/cancel):")
            return
        user_states.pop(uid, None)
        assigned, lower = [], mtxt.lower()
        for off, _, eid in found:
            words = re.findall(r"[a-zA-Z0-9_]+", lower[max(0, off - 24):off])
            if words:
                lw = words[-1]
                ms = EMOJI_ALIASES.get(lw) or next((sk for sk, _ in EMOJI_SLOTS if lw in sk.lower() or lw in sk), None)
                if ms:
                    set_button_emoji(ms, eid)
                    assigned.append(f"{ms} -> <code>{eid}</code>")
        if assigned:
            set_setting("premium_sticker_enabled", "1")
            safe_send_message(m.chat.id, glass_card("EMOJI AUTO-ASSIGNED", assigned), reply_markup=main_reply_keyboard(uid))
        elif len(found) == 1:
            eid = found[0][2]
            kb = types.InlineKeyboardMarkup(row_width=1)
            kb.add(GreenInlineButton("Apply to ALL Buttons", callback_data=f"adm_emoji_apply_all_{eid}", icon_custom_emoji_id=eid), GreenInlineButton("Add to Next Empty Slot", callback_data=f"adm_emoji_apply_next_{eid}", icon_custom_emoji_id=eid), GreenInlineButton("Pick Specific Button", callback_data="adm_emoji_slots"))
            safe_send_message(m.chat.id, glass_card("PREMIUM EMOJI DETECTED", [f"ID: <code>{eid}</code>", "কোথায় সেট করবেন?"]), reply_markup=kb)
        else:
            for idx, (_, _, eid) in enumerate(found[:len(EMOJI_SLOTS)]):
                sk, sl = EMOJI_SLOTS[idx]
                set_button_emoji(sk, eid)
                assigned.append(f"{sl} -> <code>{eid}</code>")
            set_setting("premium_sticker_enabled", "1")
            safe_send_message(m.chat.id, glass_card(f"AUTO-SET {len(assigned)} BUTTONS", assigned), reply_markup=main_reply_keyboard(uid))
    elif step == "adm_emoji_list_set":
        # Format per line: "slot_or_label: " + Premium Emoji  (multiple lines OK)
        mtxt, found = extract_custom_emojis(m)
        if not found:
            safe_send_message(m.chat.id, "প্রতি লাইনে লিখুন: <code>name: </code> তারপর <b>Premium Emoji</b>\nউদাহরণ:\n<code>order_srv:</code> (emoji)\n<code>Deposit Balance:</code> (emoji)\n/cancel দিয়ে শেষ করুন।")
            return
        assigned = []
        label_to_slot = {}
        for sk, sl in EMOJI_SLOTS:
            label_to_slot[sk.lower()] = sk
            label_to_slot[sl.lower()] = sk
            # also first word of label
            fw = sl.split()[0].lower() if sl else ""
            if fw and fw not in label_to_slot:
                label_to_slot[fw] = sk
        for k, v in EMOJI_ALIASES.items():
            label_to_slot[k.lower()] = v

        # Map each emoji to its line via UTF-16 aware offset walk
        def utf16_len(s):
            return len(s.encode("utf-16-le")) // 2

        lines = (mtxt or "").split("\n")
        line_ranges = []  # (start_utf16, end_utf16, line_text)
        cur = 0
        for i, ln in enumerate(lines):
            ln_u = utf16_len(ln)
            line_ranges.append((cur, cur + ln_u, ln))
            cur += ln_u + (1 if i < len(lines) - 1 else 0)  # +1 for \n

        for off, length, eid in found:
            line_txt = ""
            for a, b, ln in line_ranges:
                if a <= off < b + 1:
                    line_txt = ln
                    break
            if not line_txt:
                # fallback: whole text prefix
                line_txt = mtxt
            name_part = ""
            if ":" in line_txt:
                name_part = line_txt.split(":", 1)[0].strip().lower()
            else:
                words = re.findall(r"[a-zA-Z0-9_]+", line_txt.lower())
                name_part = words[-1] if words else ""
            slot = label_to_slot.get(name_part)
            if not slot and name_part:
                slot = next((sk for sk, sl in EMOJI_SLOTS if name_part in sk.lower() or name_part in sl.lower()), None)
            if slot:
                set_button_emoji(slot, eid)
                assigned.append(f"{slot} → set")
        if assigned:
            set_setting("premium_sticker_enabled", "1")
            # force cache sync
            RUNTIME_CACHE["premium_sticker_enabled"] = "1"
            safe_send_message(m.chat.id, glass_card("STICKERS SET ✅", assigned + ["নিচের মেনুতে স্টিকার দেখাবে।", "আরও সেট করতে আবার পাঠান, শেষে /cancel"]), reply_markup=main_reply_keyboard(uid))
        else:
            safe_send_message(m.chat.id, "ম্যাচ হয়নি! ফরম্যাট:\n<code>order_srv:</code> + Premium Emoji\n<code>Order Services:</code> + Premium Emoji\n<code>deposit:</code> + Premium Emoji")
    elif step == "adm_mgr_add_id":
        if not txt.lstrip("-").isdigit():
            safe_send_message(m.chat.id, "সঠিক User ID (সংখ্যা) দিন:")
            return
        mid = int(txt)
        if mid in ADMIN_IDS:
            user_states.pop(uid, None)
            safe_send_message(m.chat.id, "এটি ইতোমধ্যে Main Admin!")
            return
        db_run("INSERT OR IGNORE INTO managers (user_id) VALUES (?)", (mid,))
        user_states.pop(uid, None)
        safe_send_message(m.chat.id, f"ম্যানেজার <code>{mid}</code> যোগ করা হয়েছে! সে এখন Admin Panel ব্যবহার করতে পারবে।")
        try:
            safe_send_message(mid, glass_card("YOU ARE NOW A MANAGER", ["আপনাকে ম্যানেজার করা হয়েছে।", "Admin Panel থেকে সব কন্ট্রোল করতে পারবেন।"]))
        except Exception:
            pass
        send_managers_menu(m.chat.id)
    elif step == "adm_mgr_del_id":
        if not txt.lstrip("-").isdigit():
            safe_send_message(m.chat.id, "সঠিক User ID (সংখ্যা) দিন:")
            return
        mid = int(txt)
        _, rc = db_run("DELETE FROM managers WHERE user_id = ?", (mid,))
        user_states.pop(uid, None)
        if rc:
            safe_send_message(m.chat.id, f"ম্যানেজার <code>{mid}</code> সরানো হয়েছে।")
            try:
                safe_send_message(mid, "আপনার ম্যানেজার অ্যাক্সেস বাতিল করা হয়েছে।")
            except Exception:
                pass
        else:
            safe_send_message(m.chat.id, "এই ID ম্যানেজার লিস্টে নেই।")
        send_managers_menu(m.chat.id)
    elif step == "adm_split_add_val":
        added = []
        for raw in [ln.strip() for ln in txt.splitlines() if ln.strip()]:
            lnk = f"https://t.me/{raw.lstrip('@')}" if raw.startswith("@") else raw
            if lnk.startswith("http"):
                db_run("INSERT OR IGNORE INTO split_groups (group_link) VALUES (?)", (lnk,))
                added.append(lnk)
        if not added:
            safe_send_message(m.chat.id, "সঠিক লিংক দিন (যেমন: <code>https://t.me/Group</code>):")
            return
        set_setting("split_enabled", "1")
        user_states.pop(uid, None)
        safe_send_message(m.chat.id, f"মোট <b>{len(added)}</b> টি গ্রুপ যুক্ত হয়েছে এবং Auto-Split চালু হয়েছে!")
        send_split_menu(m.chat.id)
    elif step == "adm_split_pct_val":
        try:
            pct = float(txt)
            assert 0 < pct < 95
        except Exception:
            safe_send_message(m.chat.id, "১-৯০ এর মধ্যে দিন:")
            return
        set_setting("split_percent", str(pct))
        user_states.pop(uid, None)
        safe_send_message(m.chat.id, f"স্প্লিট <b>{pct}%</b> সেট হয়েছে।")
    elif step == "adm_rate_profit_val":
        ps = txt.split()
        try:
            usd, prof = float(ps[0]), float(ps[1])
        except Exception:
            safe_send_message(m.chat.id, "ফরম্যাট: <code>122 25</code>")
            return
        set_setting("usd_to_tk", str(usd))
        set_setting("profit_percent", str(prof))
        db_run("UPDATE api_providers SET usd_to_tk = ?, profit_percent = ?", (usd, prof))
        user_states.pop(uid, None)
        safe_send_message(m.chat.id, "নতুন রেট ও লাভ সেট হয়েছে! সব সার্ভিস আপডেট হচ্ছে...")
        ok, msg = sync_services_from_api()
        safe_send_message(m.chat.id, f"{'SUCCESS' if ok else 'ERROR'}: {html.escape(msg)}", reply_markup=main_reply_keyboard(uid))
    elif step == "adm_flash_val":
        try:
            v = float(txt)
            assert 0 <= v <= 90
        except Exception:
            safe_send_message(m.chat.id, "০-৯০ এর মধ্যে দিন:")
            return
        set_setting("flash_discount", str(v))
        user_states.pop(uid, None)
        safe_send_message(m.chat.id, f"Flash Sale Discount <b>{v}%</b> সেট হয়েছে!")
    elif step == "adm_ad_channel_val":
        set_setting("ad_channel_id", txt)
        user_states.pop(uid, None)
        safe_send_message(m.chat.id, f"Ad Channel: <code>{html.escape(txt)}</code>")
    elif step == "adm_ad_hours_val":
        try:
            h = float(txt)
            assert h >= 1
        except Exception:
            safe_send_message(m.chat.id, "সর্বনিম্ন <code>1</code> দিন:")
            return
        set_setting("ad_auto_hours", str(h))
        user_states.pop(uid, None)
        safe_send_message(m.chat.id, f"Auto Ad প্রতি {h}h পরপর চলবে।")
    elif step == "adm_ad_content":
        sdata["photo"], sdata["text"], st["step"] = "", txt, "adm_ad_button"
        safe_send_message(m.chat.id, "বাটন সেট করুন (<code>bot</code> / <code>Name | https://link</code> / <code>skip</code>):")
    elif step == "adm_ad_button":
        bt, bu = "", ""
        if txt.lower() == "bot":
            bt, bu = f"Order Now — {get_panel_name()}", f"https://t.me/{get_bot_username()}"
        elif "|" in txt:
            ps = [p.strip() for p in txt.split("|", 1)]
            if not ps[1].startswith("http"):
                safe_send_message(m.chat.id, "লিংক <code>https://</code> দিয়ে হতে হবে!")
                return
            bt, bu = ps[0][:40], ps[1]
        elif txt.lower() != "skip":
            safe_send_message(m.chat.id, "<code>bot</code>, <code>Name | https://link</code> বা <code>skip</code> দিন:")
            return
        sdata["btn_text"], sdata["btn_url"], st["step"] = bt, bu, "adm_ad_confirm"
        kb = types.InlineKeyboardMarkup(row_width=1)
        kb.add(GreenInlineButton("Post to Channel Only", callback_data="adm_ad_send_ch"), GreenInlineButton("Post to Channel + All Users", callback_data="adm_ad_send_all"), GreenInlineButton("Cancel", callback_data="cancel_action"))
        safe_send_message(m.chat.id, glass_card("CONFIRM AD", [f"Channel: <code>{html.escape(get_setting('ad_channel_id',''))}</code>", f"Button: <b>{html.escape(bt or 'None')}</b>"]), reply_markup=kb)
    elif step == "adm_api_name":
        sdata["name"], st["step"] = txt[:30], "adm_api_url"
        safe_send_message(m.chat.id, "API URL দিন (<code>https://example.com/api/v2</code>):")
    elif step == "adm_api_url":
        sdata["url"], st["step"] = txt, "adm_api_key"
        safe_send_message(m.chat.id, "API Key দিন:")
    elif step == "adm_api_key":
        sdata["key"], st["step"] = txt, "adm_api_rate"
        safe_send_message(m.chat.id, "ডলার রেট ও আপনার লাভ % দিন (যেমন: <code>120 20</code>):")
    elif step == "adm_api_rate":
        ps = txt.split()
        try:
            usd, prof = float(ps[0]), float(ps[1]) if len(ps) > 1 else 20.0
        except Exception:
            safe_send_message(m.chat.id, "ফরম্যাট: <code>120 20</code>")
            return
        db_run("INSERT INTO api_providers (name, api_url, api_key, usd_to_tk, profit_percent, is_active) VALUES (?, ?, ?, ?, ?, 1)", (sdata["name"], sdata["url"], sdata["key"], usd, prof))
        if not get_setting("smm_api_url"):
            set_setting("smm_api_url", sdata["url"])
            set_setting("smm_api_key", sdata["key"])
        user_states.pop(uid, None)
        safe_send_message(m.chat.id, f"API <b>{html.escape(sdata['name'])}</b> যুক্ত হয়েছে! সিঙ্ক হচ্ছে...")
        ok, msg = sync_services_from_api()
        safe_send_message(m.chat.id, f"{'SUCCESS' if ok else 'ERROR'}: {html.escape(msg)}", reply_markup=main_reply_keyboard(uid))
    elif step == "adm_ticket_reply_msg":
        tid = sdata["ticket_id"]
        user_states.pop(uid, None)
        t = db_one("SELECT * FROM tickets WHERE id = ?", (tid,))
        if t:
            db_run("UPDATE tickets SET admin_reply = ?, status = 'Answered' WHERE id = ?", (txt, tid))
            safe_send_message(m.chat.id, f"টিকেট #{tid} উত্তর পাঠানো হয়েছে!")
            safe_send_message(t["user_id"], glass_card(f"SUPPORT REPLY (#{tid})", [f"উত্তর: <b>{html.escape(txt)}</b>"]))
    elif step == "adm_lookup_uid":
        user_states.pop(uid, None)
        u = get_user(int(txt)) if txt.isdigit() else None
        if not u:
            safe_send_message(m.chat.id, "ইউজার পাওয়া যায়নি!")
            return
        t = u["user_id"]
        kb = types.InlineKeyboardMarkup(row_width=2)
        kb.add(GreenInlineButton("Add/Cut Balance", callback_data=f"adm_usr_bal_{t}"), GreenInlineButton("Set VIP %", callback_data=f"adm_usr_vip_{t}"))
        kb.add(GreenInlineButton("Ban / Unban", callback_data=f"adm_usr_ban_{t}", style="danger"))
        safe_send_message(m.chat.id, glass_card(f"USER #{t}", [f"নাম: <b>{html.escape(u['full_name'] or '')}</b>", f"ব্যালেন্স: <b>৳{u['balance']:.2f}</b>", f"VIP: <b>{u.get('discount_percent') or 0}%</b> | Banned: <b>{bool(u['is_banned'])}</b>"]), reply_markup=kb)
    elif step == "adm_set_vip_pct":
        try:
            pct = float(txt)
            assert 0 <= pct <= 90
        except Exception:
            safe_send_message(m.chat.id, "০-৯০ এর মধ্যে দিন:")
            return
        db_run("UPDATE users SET discount_percent = ? WHERE user_id = ?", (pct, sdata["target_uid"]))
        user_states.pop(uid, None)
        safe_send_message(m.chat.id, f"VIP <b>{pct}%</b> সেট হয়েছে!")
    elif step == "adm_custom_hex":
        ps = txt.split()
        if len(ps) < 2 or not re.match(r"^#[0-9a-fA-F]{6}$", ps[0]) or not re.match(r"^#[0-9a-fA-F]{6}$", ps[1]):
            safe_send_message(m.chat.id, "ফরম্যাট: <code>#ff9800 #e65100</code>")
            return
        style = ps[2].lower() if len(ps) > 2 and ps[2].lower() in ("success", "primary", "danger", "default") else RUNTIME_CACHE["btn_style"]
        for k, v in [("webapp_c1", ps[0]), ("webapp_c2", ps[1]), ("webapp_bg1", "#0f172a"), ("webapp_bg2", "#020617"), ("webapp_btn_txt", "#ffffff"), ("btn_style", style)]:
            set_setting(k, v)
        user_states.pop(uid, None)
        safe_send_message(m.chat.id, "কাস্টম কালার সেভ হয়েছে!", reply_markup=main_reply_keyboard(uid))
    elif step == "adm_sell_price_val":
        try:
            p = float(txt)
            assert p >= 0
        except Exception:
            safe_send_message(m.chat.id, "সঠিক সংখ্যা দিন:")
            return
        set_setting("bot_clone_price", str(p))
        user_states.pop(uid, None)
        safe_send_message(m.chat.id, f"ক্লোন মূল্য <b>৳{p:.2f}</b> সেট হয়েছে!")
    elif step == "adm_del_srv_id":
        if not txt.isdigit():
            safe_send_message(m.chat.id, "সংখ্যায় Service ID দিন:")
            return
        user_states.pop(uid, None)
        _, d = db_run("DELETE FROM services WHERE id = ?", (int(txt),))
        safe_send_message(m.chat.id, f"সার্ভিস #{txt} ডিলিট হয়েছে।" if d else "পাওয়া যায়নি।", reply_markup=main_reply_keyboard(uid))
    elif step == "adm_cfg_panel_name":
        if txt.lower() != "skip":
            set_setting("panel_name", txt[:40])
        st["step"] = "adm_cfg_refer"
        safe_send_message(m.chat.id, f"Refer Bonus লিখুন (বর্তমান: ৳{get_setting('refer_bonus','5')}):")
    elif step == "adm_cfg_refer":
        try:
            sdata["refer_bonus"] = str(max(0.0, float(txt)))
        except ValueError:
            safe_send_message(m.chat.id, "সংখ্যা লিখুন:")
            return
        st["step"] = "adm_cfg_daily"
        safe_send_message(m.chat.id, "Daily Bonus (TK) লিখুন (0 = বন্ধ):")
    elif step == "adm_cfg_daily":
        try:
            sdata["daily_bonus"] = str(max(0.0, float(txt)))
        except ValueError:
            safe_send_message(m.chat.id, "সংখ্যা লিখুন:")
            return
        st["step"] = "adm_cfg_welcome"
        safe_send_message(m.chat.id, "New User Welcome Bonus (TK) লিখুন (0 = বন্ধ):")
    elif step == "adm_cfg_welcome":
        try:
            sdata["welcome_bonus"] = str(max(0.0, float(txt)))
        except ValueError:
            safe_send_message(m.chat.id, "সংখ্যা লিখুন:")
            return
        st["step"] = "adm_cfg_spin"
        safe_send_message(m.chat.id, "Lucky Spin Max Reward (TK) লিখুন (0 = বন্ধ):")
    elif step == "adm_cfg_spin":
        try:
            sdata["lucky_spin_max"] = str(max(0.0, float(txt)))
        except ValueError:
            safe_send_message(m.chat.id, "সংখ্যা লিখুন:")
            return
        st["step"] = "adm_cfg_support"
        safe_send_message(m.chat.id, "Support Username দিন (যেমন: <code>@Admin</code>):")
    elif step == "adm_cfg_support":
        for k, v in [("refer_bonus", sdata["refer_bonus"]), ("daily_bonus", sdata["daily_bonus"]), ("welcome_bonus", sdata["welcome_bonus"]), ("lucky_spin_max", sdata["lucky_spin_max"]), ("support_username", txt)]:
            set_setting(k, v)
        user_states.pop(uid, None)
        safe_send_message(m.chat.id, "সব সেটিংস আপডেট হয়েছে!", reply_markup=main_reply_keyboard(uid))
    elif step == "adm_srv_name":
        sdata["name"], st["step"] = txt, "adm_srv_rate"
        safe_send_message(m.chat.id, "প্রতি 1K এর দাম কত TK?")
    elif step == "adm_srv_rate":
        try:
            sdata["rate"], st["step"] = float(txt), "adm_srv_minmax"
            safe_send_message(m.chat.id, "Min ও Max দিন (<code>10 10000</code>):")
        except ValueError:
            safe_send_message(m.chat.id, "সংখ্যা দিন:")
    elif step == "adm_srv_minmax":
        ps = txt.split()
        try:
            sdata["min"], sdata["max"], st["step"] = int(ps[0]), int(ps[1]), "adm_srv_api_id"
            safe_send_message(m.chat.id, "API Service ID দিন (অথবা <code>MANUAL</code>):")
        except Exception:
            safe_send_message(m.chat.id, "ফরম্যাট: <code>10 10000</code>")
    elif step == "adm_srv_api_id":
        user_states.pop(uid, None)
        db_run("INSERT INTO services (provider_id, api_service_id, category, name, rate_per_1k, min_qty, max_qty, description, speed_score, is_active) VALUES (0, ?, ?, ?, ?, ?, ?, '', ?, 1)", (txt, sdata["category"], sdata["name"], sdata["rate"], sdata["min"], sdata["max"], estimate_speed_score(sdata["name"])))
        safe_send_message(m.chat.id, f"সার্ভিস <b>{html.escape(sdata['name'])}</b> যোগ হয়েছে!", reply_markup=main_reply_keyboard(uid))
    elif step == "adm_autopay_url":
        set_setting("payment_server_url", txt)
        st["step"] = "adm_autopay_verify"
        safe_send_message(m.chat.id, "Verify API URL দিন (অথবা <code>skip</code>):")
    elif step == "adm_autopay_verify":
        set_setting("payment_verify_url", "" if txt.lower() == "skip" else txt)
        st["step"] = "adm_autopay_secret"
        safe_send_message(m.chat.id, "Webhook Secret Key দিন:")
    elif step == "adm_autopay_secret":
        set_setting("payment_secret", txt)
        user_states.pop(uid, None)
        safe_send_message(m.chat.id, "Auto Pay সেট হয়েছে!")
    elif step == "adm_manualpay_info":
        set_setting("manual_pay_info", txt)
        user_states.pop(uid, None)
        safe_send_message(m.chat.id, "Manual Pay আপডেট হয়েছে!")
    elif step == "adm_ordergroup":
        set_setting("order_group_id", txt)
        user_states.pop(uid, None)
        safe_send_message(m.chat.id, "Order Group সেট হয়েছে!")
    elif step == "adm_banner_photo":
        if txt.lower() == "off" or txt.startswith("http"):
            set_setting("order_banner_photo", "" if txt.lower() == "off" else txt)
            user_states.pop(uid, None)
            safe_send_message(m.chat.id, "Order Banner আপডেট হয়েছে!")
        else:
            safe_send_message(m.chat.id, "Photo পাঠান অথবা valid URL দিন (বন্ধ করতে <code>off</code>):")
    elif step == "adm_webapp_url":
        user_states.pop(uid, None)
        if txt.lower() == "off":
            set_setting("webapp_url", "")
            safe_send_message(m.chat.id, "WebApp বন্ধ করা হয়েছে।", reply_markup=main_reply_keyboard(uid))
        elif txt.startswith("https://"):
            set_setting("webapp_url", txt)
            safe_send_message(m.chat.id, "WebApp যুক্ত হয়েছে!", reply_markup=main_reply_keyboard(uid))
        else:
            safe_send_message(m.chat.id, "<code>https://</code> লিংক দিন!")
    elif step == "adm_forcejoin_toggle":
        if txt.lower() == "off":
            set_setting("force_join_enabled", "0")
            user_states.pop(uid, None)
            safe_send_message(m.chat.id, "Force Join বন্ধ।")
        elif txt.lower() == "on":
            st["step"] = "adm_forcejoin_chat"
            safe_send_message(m.chat.id, "Chat ID বা @username দিন:")
        else:
            safe_send_message(m.chat.id, "<code>on</code> বা <code>off</code> লিখুন:")
    elif step == "adm_forcejoin_chat":
        sdata["chat"], st["step"] = txt, "adm_forcejoin_link"
        safe_send_message(m.chat.id, "Invite Link দিন:")
    elif step == "adm_forcejoin_link":
        set_setting("force_join_enabled", "1")
        set_setting("force_join_chat", sdata["chat"])
        set_setting("force_join_link", txt)
        user_states.pop(uid, None)
        safe_send_message(m.chat.id, "Force Join চালু হয়েছে!")
    elif step == "adm_bal_uid":
        if not txt.isdigit():
            safe_send_message(m.chat.id, "সংখ্যায় User ID দিন:")
            return
        sdata["target_uid"], st["step"] = int(txt), "adm_bal_amt"
        safe_send_message(m.chat.id, "কত টাকা যোগ/বিয়োগ করবেন? (<code>100</code> বা <code>-50</code>):")
    elif step == "adm_bal_amt":
        try:
            amt, target = float(txt), sdata["target_uid"]
        except Exception:
            safe_send_message(m.chat.id, "সঠিক সংখ্যা দিন:")
            return
        user_states.pop(uid, None)
        if not get_user(target):
            safe_send_message(m.chat.id, "ইউজার ডাটাবেজে নেই!")
            return
        update_balance(target, amt)
        safe_send_message(m.chat.id, f"ইউজার <code>{target}</code> ব্যালেন্স <b>৳{amt:+.2f}</b> আপডেট হয়েছে!")
        safe_send_message(target, f"এডমিন আপনার ব্যালেন্সে <b>৳{amt:+.2f}</b> আপডেট করেছেন।")
    elif step == "adm_redeem_data":
        ps = txt.split()
        try:
            code, amt, uses = ps[0].upper(), float(ps[1]), int(ps[2]) if len(ps) > 2 else 1
        except Exception:
            safe_send_message(m.chat.id, "ফরম্যাট: <code>CODE AMOUNT MAX_USES</code>")
            return
        user_states.pop(uid, None)
        db_run("INSERT OR REPLACE INTO redeem_codes (code, amount, max_uses, used_count) VALUES (?, ?, ?, 0)", (code, amt, uses))
        safe_send_message(m.chat.id, f"Redeem Code: <code>{code}</code> (৳{amt}, {uses} uses)")
    elif step == "adm_broadcast_msg":
        user_states.pop(uid, None)
        sent = sum(1 for u in db_all("SELECT user_id FROM users WHERE is_banned = 0") if safe_send_message(u["user_id"], glass_card("ANNOUNCEMENT", [html.escape(txt)])))
        safe_send_message(m.chat.id, f"Broadcast সম্পন্ন! মোট {sent} জন পেয়েছেন।")


@bot.message_handler(func=lambda m: True, content_types=["text"])
def handle_fallback_text(m):
    u = ensure_user(m.from_user)
    if u["is_banned"]:
        return
    if is_maintenance_blocked(m.from_user.id):
        safe_send_message(m.chat.id, glass_card("MAINTENANCE MODE", ["বট বর্তমানে মেইনটেনেন্স চলছে!"]))
        return
    if not check_force_join(m.from_user.id):
        send_force_join_prompt(m.chat.id)
        return
    safe_send_message(m.chat.id, "নিচের বাটনগুলো থেকে সার্ভিস বেছে নিন অথবা /start চাপুন।", reply_markup=main_reply_keyboard(m.from_user.id))


# ==============================================================================
# RUN FLASK + BOT POLLING + WORKERS
# ==============================================================================
def run_flask():
    app.run(host="0.0.0.0", port=PORT, use_reloader=False)


if __name__ == "__main__":
    if not BOT_TOKEN or "YOUR_TELEGRAM_BOT_TOKEN" in BOT_TOKEN:
        print("[ERROR] Set BOT_TOKEN!")
        sys.exit(1)

    init_db()
    try:
        bot.set_my_commands([types.BotCommand("start", "Start Menu"), types.BotCommand("myid", "My Telegram ID"), types.BotCommand("order", "Order Status"), types.BotCommand("refill", "Refill Order"), types.BotCommand("cancel", "Cancel")])
    except Exception:
        pass

    threading.Thread(target=order_status_worker, daemon=True).start()
    threading.Thread(target=channel_ad_worker, daemon=True).start()
    if not DISABLE_FLASK:
        threading.Thread(target=run_flask, daemon=True).start()
    if not IS_CLONE:
        atexit.register(stop_all_clones)
        start_all_active_clones()
        threading.Thread(target=clone_watchdog_worker, daemon=True).start()

    try:
        bot.remove_webhook()
    except Exception:
        pass

    print(f"[*] Starting {get_panel_name()} ({'CLONE' if IS_CLONE else 'MAIN'})...")
    try:
        while True:
            try:
                bot.infinity_polling(timeout=60, long_polling_timeout=60, skip_pending=True)
            except Exception as e:
                print(f"[!] Polling error: {e}. Retrying in 5s...")
                time.sleep(5)
    finally:
        if not IS_CLONE:
            stop_all_clones()