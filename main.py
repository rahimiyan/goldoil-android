# -*- coding: utf-8 -*-
"""
داشبورد تحلیلی طلا و نفت — نسخه اندروید (Kivy)
تحلیل کامل روی خود گوشی؛ اجرای معامله به‌صورت دستی در اپ MT5.

نصب و اجرا روی کامپیوتر (تست):
    pip install kivy requests arabic-reshaper python-bidi
    python main.py

ساخت APK: فایل README.md را ببینید (buildozer یا GitHub Actions).
"""
import os
import sys
import traceback


def _get_log():
    """مسیر فایل لاگ راه‌اندازی (قابل خواندن با فایل‌منیجر اندروید)."""
    try:
        from android.storage import app_storage_path
        p = app_storage_path()
    except Exception:
        p = os.path.expanduser("~")
    return os.path.join(p, "goldoil_boot.log")


def _log(msg):
    try:
        with open(_get_log(), "a", encoding="utf-8") as f:
            f.write(msg + "\n")
    except Exception:
        pass


def _excepthook(t, v, tb):
    _log("[CRASH] " + "".join(traceback.format_exception(t, v, tb)))
    sys.__excepthook__(t, v, tb)


sys.excepthook = _excepthook
_log("[BOOT] v1.1.5 start")

import re
import threading
import time
from datetime import datetime

import mininp as np
import requests
from arabic_reshaper import reshape
from bidi.algorithm import get_display

from kivy.app import App
from kivy.clock import Clock
from kivy.core.text import LabelBase
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner, SpinnerOption
from kivy.uix.widget import Widget

Window.clearcolor = (1, 1, 1, 1)

# ---------------- فونت فارسی ----------------
# اگر پوشه assets نبود، فونت خودکار دانلود می‌شود (نیازی به فایل جانبی نیست).
import tempfile

FONT = None
_FONT_URL = ("https://raw.githubusercontent.com/rastikerdar/vazirmatn/"
             "master/fonts/ttf/Vazirmatn-{w}.ttf")
_FONT_DIRS = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets"),
              os.path.dirname(os.path.abspath(__file__)),
              os.path.join(tempfile.gettempdir(), "goldoil_fonts")]


def _find_font(weight):
    for d in _FONT_DIRS:
        p = os.path.join(d, f"Vazirmatn-{weight}.ttf")
        if os.path.exists(p) and os.path.getsize(p) > 50000:
            return p
    return None


def _download_fonts():
    d = _FONT_DIRS[-1]
    try:
        os.makedirs(d, exist_ok=True)
    except Exception:
        return
    for w in ("Regular", "Bold"):
        p = os.path.join(d, f"Vazirmatn-{w}.ttf")
        if os.path.exists(p) and os.path.getsize(p) > 50000:
            continue
        try:
            r = requests.get(_FONT_URL.format(w=w), timeout=20)
            if r.status_code == 200 and len(r.content) > 50000:
                with open(p, "wb") as f:
                    f.write(r.content)
        except Exception:
            pass


def _register_font():
    global FONT
    reg, bold = _find_font("Regular"), _find_font("Bold")
    if not reg:
        _download_fonts()
        reg, bold = _find_font("Regular"), _find_font("Bold")
    if not reg:
        return  # فونت پیش‌فرض سیستم
    try:
        LabelBase.register(name="Vazir", fn_regular=reg, fn_bold=bold or reg)
        FONT = "Vazir"
    except Exception:
        FONT = None


_register_font()

REFRESH_SEC = 120
HDR = {"User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36"}

# ---------------- تنظیمات ----------------
SYMBOLS = {
    "طلا (XAUUSD)": dict(y="GC=F", stooq="xauusd", tg="ons", cg=True, name="انس طلا"),
    # HO=F همان Heating Oil است (دلار بر گالن). هیچ fallback نفتی دیگری استفاده نمی‌شود،
    # چون TGJU فقط برنت/WTI دارد و تحلیل روی دارایی اشتباه انجام می‌شد.
    "نفت سفید (Heating Oil)": dict(y="HO=F", stooq=None,
                                    tg=None, cg=False, name="نفت سفید"),
}
GLOBAL_QUOTES = [("انس جهانی طلا", "GC=F", 2), ("نفت سفید", "HO=F", 3)]
# فقط طلا از TGJU؛ نفت عمداً اینجا نیست تا قیمت برنت/WTI جای Heating Oil ننشیند.
TG_QUOTE = {"GC=F": "ons"}

FEEDS = [
    "https://www.kitco.com/rss/KitcoNews.xml",
    "https://www.fxstreet.com/rss/news",
    "https://www.forexlive.com/feed/news",
    "https://www.investing.com/rss/news_25.rss",
    "https://oilprice.com/rss/main",
]
BULL = ["surge", "jump", "rally", "bullish", "buy", "upside", "record high", "safe haven", "war",
        "attack", "missile", "strike", "escalat", "tension", "sanction", "inflation", "rate cut",
        "dovish", "weak dollar", "supply cut"]
BEAR = ["drop", "plunge", "fall", "bearish", "sell", "downside", "ceasefire", "peace", "deal",
        "talks", "slowdown", "recession", "rate hike", "hawkish", "strong dollar", "oversupply",
        "profit taking"]


# ---------------- ابزار متن فارسی ----------------
def fa(txt):
    """شکل‌دهی و راست‌به‌چپ‌سازی متن فارسی برای Kivy."""
    try:
        return get_display(reshape(str(txt)))
    except Exception:
        return str(txt)


def num(x, dec=0):
    if x is None:
        return "—"
    return f"{x:,.{dec}f}"


def _to_float(s):
    s = str(s).translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789"))
    s = re.sub(r"[^\d.]", "", s)
    try:
        return float(s)
    except Exception:
        return None


# ---------------- داده ----------------
def _yahoo_json(symbol, interval, rng):
    """درخواست از یاهو با میزبان‌های جایگزین (محدودیت 429 روی query1 شایع است)."""
    for host in ("query1", "query2"):
        try:
            r = requests.get(f"https://{host}.finance.yahoo.com/v8/finance/chart/{symbol}",
                             params={"interval": interval, "range": rng},
                             headers=HDR, timeout=12)
            if r.status_code == 200:
                return r.json()["chart"]["result"][0]
        except Exception:
            continue
    return None


TG_API = "https://api.tgju.org/v1/market/indicator/summary-table-data/{idx}?length={n}"


def tgju_candles(idx, n=120):
    """کندل روزانه از جدول خلاصه TGJU — پایدار از IP ایران، بدون کلید.
    idx می‌تواند یک شناسه یا فهرستی از شناسه‌های جانشین باشد."""
    if not idx:
        return None
    cands = idx if isinstance(idx, (list, tuple)) else [idx]
    for one in cands:
        try:
            r = requests.get(TG_API.format(idx=one, n=n), headers=HDR, timeout=15)
            if r.status_code != 200:
                continue
            try:
                data = (r.json() or {}).get("data") or []
            except Exception:
                continue
            rows = []
            for row in reversed(data):          # API نزولی می‌دهد
                try:
                    o, lo, hi, c = (_to_float(row[0]), _to_float(row[1]),
                                    _to_float(row[2]), _to_float(row[3]))
                except Exception:
                    continue
                if None in (o, lo, hi, c) or min(o, lo, hi, c) <= 0:
                    continue
                rows.append((o, hi, lo, c))
            if len(rows) < 30:
                continue
            a = np.array(rows, dtype=float)
            return dict(open=a[:, 0], high=a[:, 1], low=a[:, 2], close=a[:, 3])
        except Exception:
            continue
    return None


def cg_candles(days=30):
    """کندل طلا از CoinGecko (PAXG به‌عنوان پروکسی انس). ممکن است 429 بدهد."""
    for coin in ("pax-gold", "tether-gold"):
        try:
            r = requests.get(f"https://api.coingecko.com/api/v3/coins/{coin}/ohlc",
                             params={"vs_currency": "usd", "days": days},
                             headers=HDR, timeout=15)
            if r.status_code != 200:
                continue
            data = r.json() or []
            rows = [(float(x[1]), float(x[2]), float(x[3]), float(x[4]))
                    for x in data if len(x) >= 5]
            if len(rows) < 30:
                continue
            a = np.array(rows, dtype=float)
            return dict(open=a[:, 0], high=a[:, 1], low=a[:, 2], close=a[:, 3])
        except Exception:
            continue
    return None


def stooq_candles(symbol):
    """فالبک روزانه از Stooq (بدون کلید، CSV ساده)."""
    try:
        r = requests.get(f"https://stooq.com/q/d/l/?s={symbol}&i=d", headers=HDR, timeout=12)
        lines = [ln for ln in r.text.strip().splitlines() if ln and not ln.lower().startswith("date")]
        rows = []
        for ln in lines[-120:]:
            p = ln.split(",")
            if len(p) < 5:
                continue
            try:
                rows.append((float(p[1]), float(p[2]), float(p[3]), float(p[4])))
            except Exception:
                continue
        if len(rows) < 60:
            return None
        a = np.array(rows, dtype=float)
        return dict(open=a[:, 0], high=a[:, 1], low=a[:, 2], close=a[:, 3])
    except Exception:
        return None


def yahoo_candles(symbol, interval="1h", rng="1mo", stooq=None, tg=None, cg=False):
    """زنجیره‌ی داده: یاهو (۱ ساعته → ۴ ساعته → روزانه) ← TGJU ← CoinGecko ← Stooq."""
    for iv, rg in ((interval, rng), ("1h", "3mo"), ("1d", "6mo")):
        j = _yahoo_json(symbol, iv, rg)
        if not j:
            continue
        try:
            q = j["indicators"]["quote"][0]
            rows = [(o, h, l, c) for o, h, l, c in zip(q["open"], q["high"], q["low"], q["close"])
                    if None not in (o, h, l, c)]
            if len(rows) >= 60:
                a = np.array(rows, dtype=float)
                return dict(open=a[:, 0], high=a[:, 1], low=a[:, 2], close=a[:, 3])
        except Exception:
            pass
    df = tgju_candles(tg)
    if df is not None:
        return df
    if cg:
        df = cg_candles(30)
        if df is not None:
            return df
    return stooq_candles(stooq) if stooq else None


STOOQ_MAP = {"GC=F": "xauusd"}


def stooq_quote(symbol):
    """آخرین قیمت بسته‌شدن از Stooq — فالبک وقتی یاهو 429 می‌دهد."""
    sym = STOOQ_MAP.get(symbol)
    if not sym:
        return None
    try:
        r = requests.get(f"https://stooq.com/q/l/?s={sym}&f=sd2t2ohlcv&h&e=csv",
                         headers=HDR, timeout=10)
        ln = r.text.strip().splitlines()
        if len(ln) < 2:
            return None
        p = ln[1].split(",")
        v = float(p[6])
        return v if v > 0 else None
    except Exception:
        return None


def tg_quote(idx):
    """آخرین قیمت یک شاخص TGJU از ajax.json (بدون نیاز به کلید)."""
    if not idx:
        return None
    cands = idx if isinstance(idx, (list, tuple)) else [idx]
    for one in cands:
        p = _tg_quote_one(one)
        if p:
            return p
    return None


def _tg_quote_one(idx):
    for u in TGJU_HOSTS:
        try:
            r = requests.get(u, headers=HDR, timeout=8)
            if r.status_code != 200:
                continue
            cur = (r.json() or {}).get("current") or {}
            node = cur.get(idx)
            if isinstance(node, dict):
                p = _to_float(node.get("p"))
            else:
                p = _to_float(node)
            if p and p > 0:
                return p
        except Exception:
            continue
    return None


def yahoo_quote(symbol):
    j = _yahoo_json(symbol, "1m", "1d")
    if j:
        try:
            p = j.get("meta", {}).get("regularMarketPrice")
            if p is None:
                vals = [v for v in j["indicators"]["quote"][0].get("close", []) if v is not None]
                p = vals[-1] if vals else None
            if p is not None:
                return float(p)
        except Exception:
            pass
    p = tg_quote(TG_QUOTE.get(symbol))
    if p:
        return p
    return stooq_quote(symbol)


TGJU_HOSTS = ("https://call2.tgju.org/ajax.json", "https://call.tgju.org/ajax.json",
              "https://call1.tgju.org/ajax.json", "https://call3.tgju.org/ajax.json",
              "https://call4.tgju.org/ajax.json")


def tgju_prices():
    out = {}
    cur = {}
    for u in TGJU_HOSTS:
        try:
            r = requests.get(u, headers=HDR, timeout=8)
            if r.status_code == 200:
                cur = r.json().get("current", {}) or {}
                if cur:
                    break
        except Exception:
            continue
    try:
        for k in ("price_dollar_rl", "geram18", "geram24"):
            n = cur.get(k)
            if isinstance(n, dict):
                p = _to_float(n.get("p"))
                if p:
                    out[k] = dict(toman=p / 10, chg=_to_float(n.get("d")))
            elif n is not None:
                p = _to_float(n)
                if p and p > 1000:
                    out[k] = dict(toman=p / 10, chg=None)
    except Exception:
        pass
    return out


def news_sentiment():
    """امتیاز خبری وزنی با تازگی + شمارش تم‌ها. بدون feedparser (فقط regex)."""
    per_src, themes, items = {}, {}, []
    for url in FEEDS:
        try:
            xml = requests.get(url, headers=HDR, timeout=10).text
            blocks = re.findall(r"<item[^>]*>(.*?)</item>", xml, re.S)[:8]
            if not blocks:
                continue
            dom = url.split("/")[2].replace("www.", "")
            s_sum, w_sum = 0.0, 0.0
            for b in blocks:
                m = re.search(r"<title[^>]*>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</title>", b, re.S)
                if not m:
                    continue
                title = re.sub(r"<[^>]+>", "", m.group(1)).strip()
                t = title.lower()
                raw = sum(w in t for w in BULL) - sum(w in t for w in BEAR)
                s = max(min(raw, 2), -2)
                w = 0.6
                s_sum += s * w
                w_sum += w
                for th, kws in {"تنش نظامی": ["war", "attack", "missile", "strike", "tension"],
                                "تحریم و تعرفه": ["sanction", "tariff", "embargo"],
                                "بهره و تورم آمریکا": ["fed", "inflation", "cpi", "yield", "dollar"],
                                "عرضه و اوپک": ["opec", "supply", "inventory", "barrel"]}.items():
                    if any(k in t for k in kws):
                        themes[th] = themes.get(th, 0) + 1
                items.append(dict(title=title, src=dom,
                                  impact="صعودی" if s > 0 else ("نزولی" if s < 0 else "خنثی")))
            if w_sum:
                per_src[dom] = s_sum / w_sum
        except Exception:
            continue
    senti = float(np.mean(list(per_src.values()))) if per_src else 0.0
    coverage = min(len(per_src) / len(FEEDS), 1.0)
    top = sorted(themes.items(), key=lambda x: -x[1])[:3]
    return items[:15], senti, top, coverage


# ---------------- اندیکاتورها (بدون کتابخانه ta) ----------------
def ema(x, n):
    k = 2 / (n + 1)
    out = np.empty_like(x)
    out[0] = x[0]
    for i in range(1, len(x)):
        out[i] = x[i] * k + out[i - 1] * (1 - k)
    return out


def rsi(x, n=14):
    d = np.diff(x)
    up = np.where(d > 0, d, 0.0)
    dn = np.where(d < 0, -d, 0.0)
    au, ad = up[:n].mean(), dn[:n].mean()
    for i in range(n, len(d)):
        au = (au * (n - 1) + up[i]) / n
        ad = (ad * (n - 1) + dn[i]) / n
    return 100.0 if ad == 0 else 100 - 100 / (1 + au / ad)


def atr(h, l, c, n=14):
    tr = np.maximum(h[1:] - l[1:], np.maximum(abs(h[1:] - c[:-1]), abs(l[1:] - c[:-1])))
    return float(tr[-n:].mean())


def macd_hist(x):
    return float((ema(x, 12) - ema(x, 26))[-1] - ema(ema(x, 12) - ema(x, 26), 9)[-1])


# ---------------- تحلیل ----------------
def analyze(df, senti, coverage):
    c, h, l = df["close"], df["high"], df["low"]
    r = rsi(c)
    mh = macd_hist(c)
    e50 = float(ema(c, 50)[-1])
    a = atr(h, l, c)
    price = float(c[-1])

    # ---- ۵۰ کندل اخیر: ساختار، مومنتوم و نوسان ----
    n50 = min(50, len(c))
    c50, h50, l50 = c[-n50:], h[-n50:], l[-n50:]
    hi50, lo50 = float(max(h50)), float(min(l50))
    mid50 = (hi50 + lo50) / 2.0
    pos50 = (price - lo50) / max(hi50 - lo50, 1e-9)          # 0=کف بازه، 1=سقف بازه
    chg50 = (price - float(c50[0])) / max(float(c50[0]), 1e-9) * 100
    rng50 = (hi50 - lo50) / max(price, 1e-9) * 100
    slope = (float(c50[-1]) - float(c50[0])) / max(n50, 1)
    vol_ratio = a / max(price, 1e-9) * 100

    tech, why = 0.0, []
    if r < 30:
        tech += 1.0; why.append(f"RSI {r:.0f} در ناحیه اشباع فروش")
    elif r > 70:
        tech -= 1.0; why.append(f"RSI {r:.0f} در ناحیه اشباع خرید")
    else:
        why.append(f"RSI {r:.0f} در محدوده خنثی")
    if mh > 0:
        tech += 0.8; why.append("هیستوگرام MACD مثبت است")
    else:
        tech -= 0.8; why.append("هیستوگرام MACD منفی است")
    if price > e50:
        tech += 0.7; why.append("قیمت بالای EMA50 است")
    else:
        tech -= 0.7; why.append("قیمت زیر EMA50 است")
    # ساختار ۵۰ کندل: نزدیک کف = فرصت خرید، نزدیک سقف = ریسک فروش
    if pos50 <= 0.25:
        tech += 0.9; why.append(f"قیمت در ۲۵٪ پایین بازه ۵۰ کندل ({pos50*100:.0f}٪)")
    elif pos50 >= 0.75:
        tech -= 0.9; why.append(f"قیمت در ۲۵٪ بالای بازه ۵۰ کندل ({pos50*100:.0f}٪)")
    else:
        why.append(f"قیمت میان بازه ۵۰ کندل ({pos50*100:.0f}٪)")
    if chg50 > 1.5:
        tech += 0.5; why.append(f"روند ۵۰ کندل صعودی ({chg50:+.1f}٪)")
    elif chg50 < -1.5:
        tech -= 0.5; why.append(f"روند ۵۰ کندل نزولی ({chg50:+.1f}٪)")
    if vol_ratio > 2.5:
        why.append(f"نوسان بالا (ATR {vol_ratio:.1f}٪ قیمت)")
    tech = max(min(tech, 3), -3)

    news = max(min(senti, 2), -2)
    up = 50 + tech * 8 + news * 7 - (1 - coverage) * 6
    up = int(max(5, min(95, up)))
    risk = int(min(95, max(5, 55 - abs(up - 50) * 0.9 + (50 - abs(up - 50)) * 0.6
                    + (vol_ratio - 1.5) * 4)))

    if up >= 57:
        call, color = "بخر", "#1a7f37"
    elif up <= 43:
        call, color = "بفروش", "#b42318"
    else:
        call, color = "صبر کن", "#8a6d00"
    if call != "صبر کن" and abs(tech) < 0.75:
        call, color = "صبر کن", "#8a6d00"
        why.append("سیگنال فقط خبری بود و تأیید تکنیکال نداشت")

    return dict(call=call, color=color, up=up, risk=risk, tech=tech, senti=news,
                coverage=coverage, price=price, atr=a, rsi=r, why=why,
                hi50=hi50, lo50=lo50, mid50=mid50, pos50=pos50, chg50=chg50,
                rng50=rng50, vol_ratio=vol_ratio, n50=n50,
                conf=min(int(abs(up - 50) * 2 * (0.6 + 0.4 * coverage)), 95))


def levels(v):
    """سطوح ورود/حدضرر/حدسود با ترکیب ATR و ساختار ۵۰ کندل اخیر."""
    p = v["price"]
    a = v["atr"] if v["atr"] > 0 else p * 0.004
    hi, lo = v.get("hi50", p + a * 3), v.get("lo50", p - a * 3)
    span = max(hi - lo, a * 2)

    if v["call"] == "بخر":
        sl = max(lo - a * 0.35, p - a * 1.8)          # زیر کف ۵۰ کندل، ولی نه بی‌نهایت دور
        entry = p
        tp1 = max(p + a * 1.6, hi)                    # دست‌کم سقف بازه ۵۰ کندل
        tp2 = tp1 + span * 0.6
    elif v["call"] == "بفروش":
        sl = min(hi + a * 0.35, p + a * 1.8)
        entry = p
        tp1 = min(p - a * 1.6, lo)
        tp2 = tp1 - span * 0.6
    else:
        entry = p
        sl = max(lo - a * 0.35, p - a * 1.5)
        tp1 = min(hi, p + a * 1.5)
        tp2 = max(hi, p + a * 2.4)

    return dict(entry=entry, sl=sl, tp1=tp1, tp2=tp2, hi50=hi, lo50=lo)


# ---------------- ویجت‌ها ----------------
class Card(BoxLayout):
    """کارت سفید با گوشه گرد و حاشیه خاکستری روشن."""

    def __init__(self, title="", value="", note="", accent="#111827", **kw):
        super().__init__(orientation="vertical", padding=(dp(12), dp(10)),
                         spacing=dp(2), size_hint_y=None, height=dp(84), **kw)
        with self.canvas.before:
            Color(1, 1, 1, 1)
            self._bg = RoundedRectangle(radius=[dp(14)])
            Color(0.898, 0.906, 0.922, 1)
            self._ln = Line(rounded_rectangle=(0, 0, 0, 0, dp(14)), width=1)
        self.bind(pos=self._sync, size=self._sync)
        self.add_widget(Label(text=fa(title), font_name=FONT, font_size=sp(12), color=(0.42, 0.45, 0.50, 1),
                              halign="right", valign="middle", size_hint_y=0.42))
        self.val = Label(text=fa(value), font_name=FONT, font_size=sp(19), bold=True, color=(0.07, 0.09, 0.13, 1),
                         halign="right", valign="middle", size_hint_y=0.58)
        self.add_widget(self.val)
        if note:
            self.add_widget(Label(text=fa(note), font_name=FONT, font_size=sp(10), color=(0.55, 0.58, 0.62, 1),
                                  halign="right", size_hint_y=None, height=dp(14)))
        for lb in self.children:
            lb.bind(size=lambda w, *_: setattr(w, "text_size", (w.width, None)))

    def _sync(self, *a):
        self._bg.pos, self._bg.size = self.pos, self.size
        self._ln.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(14))

    def set(self, value, color=(0.07, 0.09, 0.13, 1)):
        self.val.text = fa(value)
        self.val.color = color


class Verdict(BoxLayout):
    def __init__(self, **kw):
        super().__init__(orientation="vertical", size_hint_y=None, height=dp(112),
                         padding=(dp(14), dp(12)), **kw)
        with self.canvas.before:
            self._c = Color(0.55, 0.55, 0.55, 1)
            self._bg = RoundedRectangle(radius=[dp(16)])
        self.bind(pos=self._sync, size=self._sync)
        self.big = Label(text="", font_name=FONT, font_size=sp(34), bold=True, color=(1, 1, 1, 1))
        self.sub = Label(text="", font_name=FONT, font_size=sp(12), color=(1, 1, 1, 0.95))
        self.add_widget(self.big)
        self.add_widget(self.sub)

    def _sync(self, *a):
        self._bg.pos, self._bg.size = self.pos, self.size

    def set(self, call, color, sub):
        self._c.rgba = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)] + [1]
        self.big.text = fa(call)
        self.sub.text = fa(sub)


class Section(Label):
    def __init__(self, text, **kw):
        super().__init__(text=fa(text), font_name=FONT, font_size=sp(15), bold=True, color=(0.07, 0.09, 0.13, 1),
                         halign="right", valign="middle", size_hint_y=None, height=dp(38), **kw)
        self.bind(size=lambda w, *_: setattr(w, "text_size", (w.width, None)))


class Body(Label):
    def __init__(self, text="", size=12, **kw):
        super().__init__(text=fa(text), font_name=FONT, font_size=sp(size), color=(0.15, 0.17, 0.21, 1),
                         halign="right", valign="top", size_hint_y=None, markup=True, **kw)
        self.bind(width=lambda w, *_: setattr(w, "text_size", (w.width, None)),
                  texture_size=lambda w, *_: setattr(w, "height", w.texture_size[1] + dp(6)))



class Gauge(Widget):
    """گیج نیم‌دایره‌ای ساده با عقربه (بدون کتابخانه گرافیکی)."""

    def __init__(self, title="", unit="", **kw):
        super().__init__(size_hint_y=None, height=dp(150), **kw)
        self.value = 0.0
        self.title = title
        self.unit = unit
        self._angle = 180.0
        with self.canvas:
            self._c_bg = Color(0.90, 0.91, 0.93, 1)
            self._arc_bg = Line(width=dp(9), cap="round")
            self._c_val = Color(0.145, 0.388, 0.922, 1)
            self._arc_val = Line(width=dp(9), cap="round")
            self._c_nd = Color(0.07, 0.09, 0.13, 1)
            self._needle = Line(width=dp(2.2))
            self._c_dot = Color(0.07, 0.09, 0.13, 1)
            self._dot = Line(width=dp(1))
        self.lbl = Label(text=fa(title), font_name=FONT, font_size=sp(11),
                         color=(0.42, 0.45, 0.50, 1), halign="center", valign="middle")
        self.val = Label(text="—", font_name=FONT, font_size=sp(20), bold=True,
                         color=(0.07, 0.09, 0.13, 1), halign="center", valign="middle")
        self.add_widget(self.lbl)
        self.add_widget(self.val)
        self.bind(pos=self._redraw, size=self._redraw)

    def _pts(self, a0, a1, r, cx, cy, steps=48):
        import math
        pts = []
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            pts += [cx + r * math.cos(a), cy + r * math.sin(a)]
        return pts

    def _redraw(self, *a):
        import math
        w, h = self.size
        cx, cy = self.center_x, self.y + dp(30)
        r = min(w / 2 - dp(14), h - dp(56))
        if r <= 0:
            return
        self._arc_bg.points = self._pts(180, 0, r, cx, cy)
        ang = 180 - 180 * max(0.0, min(100.0, self.value)) / 100.0
        self._arc_val.points = self._pts(180, ang, r, cx, cy)
        a = math.radians(ang)
        self._needle.points = [cx, cy, cx + (r - dp(6)) * math.cos(a), cy + (r - dp(6)) * math.sin(a)]
        self._dot.circle = (cx, cy, dp(3.5))
        self.lbl.size = (w, dp(18))
        self.lbl.pos = (self.x, cy - dp(34))
        self.lbl.text_size = (w, None)
        self.val.size = (w, dp(26))
        self.val.pos = (self.x, cy - dp(14))
        self.val.text_size = (w, None)

    def set(self, value, text=None, color=None):
        self.value = float(value or 0)
        self.val.text = fa(text if text is not None else f"{self.value:.0f}")
        if color:
            self._c_val.rgba = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)] + [1]
        self._redraw()


class BlueOption(SpinnerOption):
    """گزینه‌های لیست کشویی هم‌رنگ تم آبی."""

    def __init__(self, **kw):
        kw.setdefault("background_normal", "")
        kw.setdefault("background_down", "")
        kw.setdefault("background_color", (0.145, 0.388, 0.922, 1))
        kw.setdefault("color", (1, 1, 1, 1))
        kw.setdefault("font_name", FONT)
        kw.setdefault("font_size", sp(13))
        super().__init__(**kw)


# ---------------- اپ ----------------
class Dashboard(App):
    def build(self):
        self.title = "داشبورد طلا و نفت"
        root = BoxLayout(orientation="vertical", padding=(dp(10), dp(8)), spacing=dp(8))

        head = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        self.spin = Spinner(text=fa("طلا (XAUUSD)"), values=[fa(k) for k in SYMBOLS],
                            size_hint=(0.62, 1), background_color=(0.145, 0.388, 0.922, 1),
                            background_normal="", color=(1, 1, 1, 1),
                            font_name=FONT, font_size=sp(13), option_cls=BlueOption)
        self.spin.bind(text=lambda *_: self.refresh())
        btn = Button(text=fa("به‌روزرسانی"), size_hint=(0.38, 1), font_name=FONT, font_size=sp(13),
                     background_color=(0.145, 0.388, 0.922, 1), color=(1, 1, 1, 1))
        btn.bind(on_release=lambda *_: self.refresh())
        head.add_widget(self.spin)
        head.add_widget(btn)
        root.add_widget(head)

        self.scroll = ScrollView(bar_width=dp(3))
        self.box = BoxLayout(orientation="vertical", spacing=dp(8), size_hint_y=None,
                             padding=(0, 0, 0, dp(16)))
        self.box.bind(minimum_height=self.box.setter("height"))
        self.scroll.add_widget(self.box)
        root.add_widget(self.scroll)

        self.stamp = Label(text=fa("در حال دریافت داده…"), font_name=FONT, font_size=sp(11),
                           color=(0.45, 0.48, 0.53, 1), size_hint_y=None, height=dp(20))
        root.add_widget(self.stamp)

        self.count = Label(text="", font_name=FONT, font_size=sp(12), bold=True,
                           color=(0.145, 0.388, 0.922, 1), size_hint_y=None, height=dp(24))
        root.add_widget(self.count)

        self._build_cards()
        self.next_at = time.time() + REFRESH_SEC
        Clock.schedule_once(lambda *_: self.refresh(), 0.3)
        Clock.schedule_interval(lambda *_: self.refresh(silent=True), REFRESH_SEC)
        Clock.schedule_interval(self._tick, 1)
        return root

    def _tick(self, *a):
        left = int(max(0, self.next_at - time.time()))
        self.count.text = fa(f"به‌روزرسانی خودکار تا {left // 60:02d}:{left % 60:02d}")
        if left <= 0:
            self.next_at = time.time() + REFRESH_SEC

    def _build_cards(self):
        self.cards = {}
        grid = BoxLayout(orientation="vertical", spacing=dp(8), size_hint_y=None, height=dp(176))
        row1 = BoxLayout(spacing=dp(8))
        row2 = BoxLayout(spacing=dp(8))
        for key, title in (("usd", "دلار آزاد (تومان)"), ("g18", "طلای 18 عیار (گرم)")):
            c = Card(title); self.cards[key] = c; row1.add_widget(c)
        for key, title in (("g24", "طلای 24 عیار (گرم)"), ("xau", "انس جهانی طلا (دلار)")):
            c = Card(title); self.cards[key] = c; row2.add_widget(c)
        grid.add_widget(row1)
        grid.add_widget(row2)
        self.box.add_widget(grid)

        row3 = BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(84))
        for key, title in (("ho", "نفت سفید (دلار/گالن)"), ("cl", "نفت WTI (دلار/بشکه)")):
            c = Card(title); self.cards[key] = c; row3.add_widget(c)
        self.box.add_widget(row3)

        self.verdict = Verdict()
        self.box.add_widget(self.verdict)

        grows = BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(150))
        self.g_signal = Gauge("سیگنال (شانس صعود)")
        self.g_risk = Gauge("شاخص ریسک")
        grows.add_widget(self.g_signal)
        grows.add_widget(self.g_risk)
        self.box.add_widget(grows)

        self.box.add_widget(Section("تحلیل تکنیکال و خبری"))
        self.tech_body = Body("—")
        self.box.add_widget(self.tech_body)
        self.box.add_widget(Section("سطوح معاملاتی پیشنهادی"))
        self.levels_body = Body("—")
        self.box.add_widget(self.levels_body)
        foot = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(52), spacing=dp(1))
        for line, sz, col in (("Rahimiyan-Esmaeel", 11, (0.35, 0.38, 0.43, 1)),
                              ("Rahimiyan.es@gmail.com", 11, (0.35, 0.38, 0.43, 1))):
            foot.add_widget(Label(text=line, font_name=FONT, font_size=sp(sz), color=col,
                                  halign="center", valign="middle"))
        self.box.add_widget(foot)

    # ---- بارگذاری داده ----
    def _clear(self, label):
        """پاک‌کردن کامل داده‌های قبلی هنگام تعویض دارایی."""
        for c in self.cards.values():
            c.set("—")
        self.verdict.set("در حال دریافت…", "#1E40AF",
                         "داده‌های قبلی پاک شد — در حال دانلود و محاسبه مجدد")
        self.g_signal.set(0, "—", "#9aa8c2")
        self.g_risk.set(0, "—", "#9aa8c2")
        self.tech_body.text = fa(f"در حال دریافت داده و محاسبه تحلیل تکنیکال برای {label} …")
        self.levels_body.text = fa("در حال محاسبه سطوح معاملاتی …")
        self.stamp.text = fa(f"در حال دریافت داده… ({label})")
        self.count.text = fa("در حال به‌روزرسانی…")
        try:
            self.scroll.scroll_y = 1
        except Exception:
            pass

    def refresh(self, silent=False):
        label = [k for k in SYMBOLS if fa(k) == self.spin.text]
        label = label[0] if label else list(SYMBOLS)[0]
        # هر درخواست شناسهٔ خودش را دارد؛ نتیجهٔ درخواست‌های قدیمی نادیده گرفته می‌شود
        self._gen = getattr(self, "_gen", 0) + 1
        gen = self._gen
        if not silent:
            self._clear(label)
        self.stamp.text = fa(f"در حال دریافت داده… ({label})")
        threading.Thread(target=self._load, args=(label, gen), daemon=True).start()

    def _load(self, label, gen):
        try:
            tg = tgju_prices()
            usd = tg.get("price_dollar_rl", {}).get("toman")
            g18 = tg.get("geram18", {}).get("toman")
            g24 = tg.get("geram24", {}).get("toman")
            g24_note = ""
            if not g24 and g18:
                g24 = g18 / 0.75
                g24_note = "محاسبه‌شده از عیار 18"
            quotes = {s: yahoo_quote(s) for _, s, _ in GLOBAL_QUOTES}
            # WTI فقط برای کارت مقایسه‌ای؛ هیچ‌جای تحلیل به‌جای Heating Oil استفاده نمی‌شود.
            quotes["CL=F"] = yahoo_quote("CL=F")
            df = yahoo_candles(SYMBOLS[label]["y"], stooq=SYMBOLS[label]["stooq"],
                               tg=SYMBOLS[label].get("tg"), cg=SYMBOLS[label].get("cg", False))
            items, senti, top, coverage = news_sentiment()
            v = analyze(df, senti, coverage) if df is not None else None
            if gen != getattr(self, "_gen", 0):
                return
            Clock.schedule_once(lambda *_: self._render(label, usd, g18, g24, g24_note,
                                                        quotes, v, items, top), 0)
        except Exception as e:
            if gen != getattr(self, "_gen", 0):
                return
            msg = f"خطا در دریافت داده: {type(e).__name__}"
            Clock.schedule_once(lambda *_: setattr(self.stamp, "text", fa(msg)), 0)
        finally:
            if gen == getattr(self, "_gen", 0):
                self.next_at = time.time() + REFRESH_SEC

    def _render(self, label, usd, g18, g24, g24_note, quotes, v, items, top):
        cur = [k for k in SYMBOLS if fa(k) == self.spin.text]
        if cur and cur[0] != label:
            return
        self.cards["usd"].set(num(usd))
        self.cards["g18"].set(num(g18))
        self.cards["g24"].set(num(g24))
        self.cards["xau"].set(num(quotes.get("GC=F"), 2))
        self.cards["ho"].set(num(quotes.get("HO=F"), 3))
        self.cards["cl"].set(num(quotes.get("CL=F"), 2))

        if v is None:
            self.verdict.set("داده کافی نیست", "#8a6d00",
                             "منبع داده برای این دارایی پاسخ نداد — دوباره تلاش کن")
            self.g_signal.set(0, "—", "#9aa8c2")
            self.g_risk.set(0, "—", "#9aa8c2")
            self.tech_body.text = fa(
                f"برای {label} داده‌ی کافی دریافت نشد.\n"
                "منبع این دارایی: Yahoo (HO=F).\n"
                "اتصال اینترنت یا فیلترشکن را بررسی کن و دکمهٔ به‌روزرسانی را بزن.")
            self.levels_body.text = fa("سطوح معاملاتی محاسبه نشد (داده ناکافی).")
            self.stamp.text = fa(f"به‌روزرسانی ناموفق — {label}")
            return

        L = levels(v)
        self.verdict.set(
            v["call"], v["color"],
            f"اطمینان {v['conf']}% | ریسک {v['risk']}/100 | شانس صعود {v['up']}%")

        self.tech_body.text = fa(
            f"قیمت لحظه‌ای: {num(v['price'], 2)} | تایم‌فریم: ۱ ساعته\n"
            f"RSI(14): {v['rsi']:.1f} | ATR: {num(v['atr'], 2)} ({v['vol_ratio']:.1f}٪ قیمت)\n"
            f"بازه {v['n50']} کندل اخیر: کف {num(v['lo50'], 2)} — سقف {num(v['hi50'], 2)}\n"
            f"موقعیت در بازه: {v['pos50'] * 100:.0f}٪ | تغییر دوره: {v['chg50']:+.1f}٪\n"
            f"امتیاز تکنیکال: {v['tech']:+.2f} (بازه ۳- تا ۳+)\n"
            f"امتیاز خبری وزنی: {v['senti']:+.2f} | پوشش منابع: {int(v['coverage'] * 100)}%\n"
            f"تم غالب: {top[0][0] if top else '—'}\n"
            + "\n".join("• " + w for w in v["why"]))

        if v["call"] == "صبر کن":
            self.levels_body.text = fa(
                f"وضعیت: بدون معامله — سیگنال تأییدشده‌ای وجود ندارد\n"
                f"بازه {v['n50']} کندل اخیر: کف {num(v['lo50'], 2)} — سقف {num(v['hi50'], 2)}\n"
                f"قیمت فعلی: {num(v['price'], 2)} (موقعیت {v['pos50'] * 100:.0f}٪ بازه)\n"
                f"منطقه ورود بالقوه: فقط پس از شکست سقف {num(v['hi50'], 2)} (خرید) "
                f"یا شکست کف {num(v['lo50'], 2)} (فروش)\n"
                f"تا آن زمان حد ضرر و حد سود تعیین نمی‌شود.\n"
                f"حجم پیشنهادی MT5: 0.01 لات")
            self.g_signal.set(v["up"], f"{v['up']}%", v["color"])
            self.g_risk.set(v["risk"], f"{v['risk']}")
            self.stamp.text = fa(f"آخرین به‌روزرسانی: {datetime.now().strftime('%H:%M:%S')} — "
                                 f"{label} — {g24_note or 'TGJU'}")
            return

        self.levels_body.text = fa(
            f"مبنا: ATR + ساختار {v['n50']} کندل اخیر\n"
            f"ورود: {num(L['entry'], 2)}\n"
            f"حد ضرر: {num(L['sl'], 2)}\n"
            f"حد سود اول: {num(L['tp1'], 2)}\n"
            f"حد سود دوم: {num(L['tp2'], 2)}\n"
            f"نسبت ریسک به ریوارد: 1 : {abs(L['tp1'] - L['entry']) / max(abs(L['entry'] - L['sl']), 1e-9):.1f}\n"
            f"حجم پیشنهادی MT5: 0.01 لات")

        self.g_signal.set(v["up"], f"{v['up']}%", v["color"])
        self.g_risk.set(v["risk"], f"{v['risk']}")

        self.stamp.text = fa(f"آخرین به‌روزرسانی: {datetime.now().strftime('%H:%M:%S')} — "
                             f"{label} — {g24_note or 'TGJU'}")


if __name__ == "__main__":
    Dashboard().run()
