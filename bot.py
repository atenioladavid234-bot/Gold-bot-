import requests
import time
import os
from datetime import datetime
import pytz

TOKEN = os.environ.get("TELEGRAM_TOKEN")
CHAT = os.environ.get("CHAT_ID")
LAST = 0

def send(msg):
    url = "https://api.telegram.org/bot" + TOKEN + "/sendMessage"
    try:
        requests.post(url, json={"chat_id": CHAT, "text": msg, "parse_mode": "Markdown"}, timeout=10)
    except Exception as e:
        print("Send Error:", e)

def get_closes():
    url = "https://query1.finance.yahoo.com/v8/finance/chart/GC=F?range=1mo&interval=1h"
    headers = {"User-Agent": "Mozilla/5.0"}
    r = requests.get(url, headers=headers, timeout=20).json()
    res = r["chart"]["result"][0]
    closes = res["indicators"]["quote"][0]["close"]
    closes = [c for c in closes if c is not None]
    return closes

def get_sr(closes):
    price = closes[-1]
    last50 = closes[-50:]
    swing_high = max(last50)
    swing_low = min(last50)
    last48 = closes[-48:]
    day_high = max(last48)
    day_low = min(last48)
    res_round = (int(price // 10) + 1) * 10
    sup_round = int(price // 10) * 10
    res_list = [swing_high, day_high, float(res_round)]
    sup_list = [swing_low, day_low, float(sup_round)]
    res_above = [x for x in res_list if x > price]
    sup_below = [x for x in sup_list if x < price]
    if len(res_above) > 0:
        res = min(res_above)
    else:
        res = max(res_list)
    if len(sup_below) > 0:
        sup = max(sup_below)
    else:
        sup = min(sup_list)
    return sup, res, day_low, day_high

def ema_calc(data, n):
    k = 2 / (n + 1)
    e = data[0]
    for p in data[1:]:
        e = p * k + e * (1 - k)
    return e

def get_signal():
    lagos = pytz.timezone("Africa/Lagos")
    now = datetime.now(lagos)
    t = now.strftime("%H:%M")
    closes = get_closes()
    price = closes[-1]
    ema50 = ema_calc(closes[-60:], 50)
    ema200 = ema_calc(closes[-200:], 200)
    gains = []
    losses = []
    for i in range(1, 15):
        d = closes[-15 + i] - closes[-15 + i - 1]
        if d > 0:
            gains.append(d)
        else:
            gains.append(0)
        if d < 0:
            losses.append(-d)
        else:
            losses.append(0)
    avg_g = sum(gains) / 14
    avg_l = sum(losses) / 14
    if avg_l == 0:
        rsi = 100
    else:
        rsi = 100 - (100 / (1 + (avg_g / avg_l)))
    sup, res, day_low, day_high = get_sr(closes)
    buy_entry = res + 1
    buy_sl = buy_entry - 20
    buy_tp1 = buy_entry + 30
    buy_tp2 = buy_entry + 40
    sell_entry = sup - 1
    sell_sl = sell_entry + 20
    sell_tp1 = sell_entry - 30
    sell_tp2 = sell_entry - 40
    if price > ema50 and ema50 > ema200 and rsi > 50 and rsi < 70 and price >= res - 2:
        return "🚨 *GOLD BUY*\n\nPrice: " + str(round(price, 2)) + "\nEntry: " + str(round(price, 2)) + "\nSL: " + str(round(price - 20, 2)) + "\nTP1: " + str(round(price + 30, 2)) + "\nTP2: " + str(round(price + 40, 2)) + "\nSupport: " + str(round(sup, 2)) + " | Resistance: " + str(round(res, 2)) + "\nRSI: " + str(round(rsi, 1)) + " | Time: " + t + " Lagos"
    if price < ema50 and ema50 < ema200 and rsi > 30 and rsi < 50 and price <= sup + 2:
        return "🚨 *GOLD SELL*\n\nPrice: " + str(round(price, 2)) + "\nEntry: " + str(round(price, 2)) + "\nSL: " + str(round(price + 20, 2)) + "\nTP1: " + str(round(price - 30, 2)) + "\nTP2: " + str(round(price - 40, 2)) + "\nSupport: " + str(round(sup, 2)) + " | Resistance: " + str(round(res, 2)) + "\nRSI: " + str(round(rsi, 1)) + " | Time: " + t + " Lagos"
    return "⏳ *WAIT - No perfect setup*\n\nPrice: " + str(round(price, 2)) + "\nSupport: " + str(round(sup, 2)) + " | Resistance: " + str(round(res, 2)) + "\nEMA50: " + str(round(ema50, 2)) + " | EMA200: " + str(round(ema200, 2)) + "\nRSI: " + str(round(rsi, 1)) + "\nDay High: " + str(round(day_high, 2)) + " | Day Low: " + str(round(day_low, 2)) + "\nTime: " + t + " Lagos\n\n📋 *IF BUY BREAKS:*\nEntry: " + str(round(buy_entry, 2)) + "\nSL: " + str(round(buy_sl, 2)) + "\nTP1: " + str(round(buy_tp1, 2)) + "\nTP2: " + str(round(buy_tp2, 2)) + "\n\n📋 *IF SELL BREAKS:*\nEntry: " + str(round(sell_entry, 2)) + "\nSL: " + str(round(sell_sl, 2)) + "\nTP1: " + str(round(sell_tp1, 2)) + "\nTP2: " + str(round(sell_tp2, 2))

def check():
    lagos = pytz.timezone("Africa/Lagos")
    now = datetime.now(lagos)
    if now.hour < 8 or now.hour >= 21:
        print("Sleep time")
        return
    try:
        send(get_signal())
    except Exception as e:
        print("Error:", e)
        send("⚠️ *BOT ERROR*\n" + str(e))

def handle():
    global LAST
    try:
        url = "https://api.telegram.org/bot" + TOKEN + "/getUpdates?offset=" + str(LAST + 1) + "&timeout=5"
        r = requests.get(url, timeout=10).json()
        if r.get("ok") != True:
            return
        for upd in r.get("result", []):
            LAST = upd["update_id"]
            msg = upd.get("message", {})
            text = msg.get("text", "").lower().strip()
            if text == "":
                continue
            lagos = pytz.timezone("Africa/Lagos")
            now = datetime.now(lagos).strftime("%H:%M")
            if text in ["hi", "hello", "hey", "yo", "hi bot"]:
                send("👋 Hi! I am alive and watching Gold for you.\nTime: " + now + " Lagos\nSend *signal* for live signal, *price* for price, *help* for all commands.")
            elif text in ["/start", "start", "are you alive", "are you there"]:
                send("✅ *YES I AM ALIVE!*\nI am checking Gold every 10 mins.\nTime: " + now + " Lagos\nSend *signal* or *price* or *help*")
            elif text in ["signal", "give me signal", "trade", "any signal", "signal pls", "signal please"]:
                send("🔍 Checking Gold right now for you...")
                try:
                    send(get_signal())
                except Exception as e:
                    send("⚠️ Cant get signal now: " + str(e))
            elif text in ["price", "gold", "price now", "live price"]:
                try:
                    closes = get_closes()
                    price = closes[-1]
                    sup, res, day_low, day_high = get_sr(closes)
                    buy_entry = res + 1
                    buy_sl = buy_entry - 20
                    buy_tp1 = buy_entry + 30
                    buy_tp2 = buy_entry + 40
                    sell_entry = sup - 1
                    sell_sl = sell_entry + 20
                    sell_tp1 = sell_entry - 30
                    sell_tp2 = sell_entry - 40
                    send("💰 *LIVE GOLD PRICE*\n\nPrice: " + str(round(price, 2)) + "\nSupport: " + str(round(sup, 2)) + "\nResistance: " + str(round(res, 2)) + "\nDay High: " + str(round(day_high, 2)) + " | Day Low: " + str(round(day_low, 2)) + "\nTime: " + now + " Lagos\n\n📋 *IF BUY BREAKS:*\nEntry: " + str(round(buy_entry, 2)) + "\nSL: " + str(round(buy_sl, 2)) + "\nTP1: " + str(round(buy_tp1, 2)) + "\nTP2: " + str(round(buy_tp2, 2)) + "\n\n📋 *IF SELL BREAKS:*\nEntry: " + str(round(sell_entry, 2)) + "\nSL: " + str(round(sell_sl, 2)) + "\nTP1: " + str(round(sell_tp1, 2)) + "\nTP2: " + str(round(sell_tp2, 2)))
                except Exception as e:
                    send("⚠️ Cant get price now: " + str(e))
            elif text in ["status", "how are you", "are you working"]:
                send("🟢 *STATUS: WORKING*\nI am running, checking every 10 mins.\nTime: " + now + " Lagos")
            elif text in ["help", "/help", "commands", "what can you do"]:
                send("🤖 *WHAT I CAN DO*\n\nSay:\n- *hi* - Say hello\n- *signal* - Get live BUY / SELL / WAIT now + Entry + SL + TP1 + TP2\n- *price* - Live Gold price + Entry + SL + TP1 + TP2\n- *status* - Check if I am alive\n- *help* - Show this list\n\nI also auto-send every 10 mins:\n- ⏳ WAIT + Entry + SL + TP1 + TP2\n- 🚨 BUY / SELL + Entry + SL + TP1 + TP2")
            elif text in ["thanks", "thank you", "tnx"]:
                send("😊 You are welcome! Good luck trading.\nTime: " + now + " Lagos")
            elif text in ["bye", "goodnight", "good night"]:
                send("👋 Goodnight! I will keep watching Gold for you while you sleep.\nTime: " + now + " Lagos")
            else:
                send("🤖 I heard you: *" + text + "*\nSend *signal* for live signal, or *help* to see what I can do.\nTime: " + now + " Lagos")
    except Exception as e:
        print("Handle Error:", e)

send("✅ *MY GOLD BOT STARTED*\nSay *hi*, *signal*, *price*, *status*, *help*\n+ I send WAIT / BUY / SELL every 10 mins")

if "GITHUB_ACTIONS" in os.environ:
    handle()
    check()
    for i in range(5):
        time.sleep(10)
        handle()
else:
    counter = 0
    while True:
        handle()
        counter = counter + 1
        if counter >= 60:
            check()
            counter = 0
        time.sleep(10)
