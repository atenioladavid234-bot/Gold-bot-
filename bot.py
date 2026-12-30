import requests, time
from datetime import datetime
import pytz

TELEGRAM_TOKEN = "9292541601:AAGRF-tSPl5DJVYw2lKdQPRZ7J6AYRH8580"
CHAT_ID = "8855011223"

def send(msg):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    try:
        requests.post(url, json={"chat_id": CHAT_ID, "text": msg, "parse_mode": "Markdown"})
    except Exception as e:
        print(e)

def get_price():
    url = "https://query1.finance.yahoo.com/v8/finance/chart/GC=F?range=5d&interval=1h"
    headers = {"User-Agent": "Mozilla/5.0"}
    r = requests.get(url, headers=headers, timeout=20).json()
    res = r['chart']['result'][0]
    closes = res['indicators']['quote'][0]['close']
    closes = [c for c in closes if c is not None]
    return closes

def check():
    lagos = pytz.timezone("Africa/Lagos")
    now = datetime.now(lagos)
    if now.hour < 8 or now.hour >= 21:
        return
    try:
        closes = get_price()
        price = closes[-1]
        def ema(data, n):
            k = 2/(n+1)
            e = data[0]
            for p in data[1:]:
                e = p*k + e*(1-k)
            return e
        ema50 = ema(closes[-60:], 50)
        ema200 = ema(closes[-200:], 200)
        gains=[]; losses=[]
        for i in range(1, 15):
            d = closes[-15+i] - closes[-15+i-1]
            gains.append(max(d,0)); losses.append(max(-d,0))
        avg_g = sum(gains)/14; avg_l = sum(losses)/14
        rsi = 100 - (100/(1+ (avg_g/avg_l if avg_l!=0 else 100)))
        sup = min(closes[-20:]); res = max(closes[-20:])
        if price > ema50 > ema200 and 50 < rsi < 70 and price >= res - 2:
            send(f"🚨 *GOLD BUY*\n\nPrice: {price:.2f}\nEntry: {price:.2f}\nSL: {price-20:.2f}\nTP1: {price+30:.2f}\nTP2: {price+40:.2f}\nRSI: {rsi:.1f} | Time: {now.strftime('%H:%M')} Lagos")
        elif price < ema50 < ema200 and 30 < rsi < 50 and price <= sup + 2:
            send(f"🚨 *GOLD SELL*\n\nPrice: {price:.2f}\nEntry: {price:.2f}\nSL: {price+20:.2f}\nTP1: {price-30:.2f}\nTP2: {price-40:.2f}\nRSI: {rsi:.1f} | Time: {now.strftime('%H:%M')} Lagos")
        else:
            send(f"⏳ WAIT - No perfect setup\nPrice: {price:.2f} | RSI: {rsi:.1f}\nTime: {now.strftime('%H:%M')} Lagos")
    except Exception as e:
        print("Error:", e)

send("✅ MY GOLD BOT STARTED on Render")
while True:
    check()
    time.sleep(600)
