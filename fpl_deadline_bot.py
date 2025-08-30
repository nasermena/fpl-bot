# fpl_deadline_bot.py
# يرسل تنبيهًا قبل ساعة من ديدلاين أقرب جولة FPL إلى جروب تيليجرام

import requests, time
from datetime import datetime, timezone
from zoneinfo import ZoneInfo  # يتوفر بدءًا من Python 3.9
import schedule

# ======= عدّل هذول السطرين =======
TOKEN   = "8239197796:AAHVq9_iqQCsyM-CJ9Gg5SO8z860B6u3XCU"
CHAT_ID = -4610809790  # ضع chat_id تبع الجروب هنا (رقم، غالبًا سالب)
# =================================

FPL_BOOTSTRAP_URL = "https://fantasy.premierleague.com/api/bootstrap-static/"
AMMAN_TZ = ZoneInfo("Asia/Amman")

# متغيرات لمنع تكرار نفس التنبيه للجولة نفسها
last_alerted_24h = None
last_alerted_1h = None

def send_telegram_message(text: str):
    """يرسل رسالة نصية إلى جروب تيليجرام"""
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    payload = {"chat_id": CHAT_ID, "text": text}
    r = requests.post(url, json=payload, timeout=15)
    r.raise_for_status()

def get_next_deadline_utc():
    """يجلب أقرب ديدلاين للجولة القادمة (اسم الجولة ووقتها UTC)"""
    r = requests.get(FPL_BOOTSTRAP_URL, timeout=15, headers={"User-Agent": "fpl-deadline-bot"})
    r.raise_for_status()
    data = r.json()
    now_utc = datetime.now(timezone.utc)

    events = data.get("events", [])
    upcoming = [(ev.get("name") or f"GW {ev.get('id')}",
                 datetime.fromisoformat(ev["deadline_time"].replace("Z", "+00:00")))
                for ev in events if ev.get("deadline_time")]

    upcoming = [x for x in upcoming if x[1] > now_utc]
    return min(upcoming, key=lambda x: x[1]) if upcoming else (None, None)

def check_and_alert():
    """يفحص الوقت المتبقي ويرسل تنبيهات قبل 24 ساعة وقبل ساعة"""
    global last_alerted_24h, last_alerted_1h
    gw_name, deadline_utc = get_next_deadline_utc()
    if not deadline_utc:
        return

    now_utc = datetime.now(timezone.utc)
    minutes_left = (deadline_utc - now_utc).total_seconds() / 60.0
    deadline_local = deadline_utc.astimezone(AMMAN_TZ).strftime("%Y-%m-%d %H:%M")

    # تنبيه قبل 24 ساعة
    if 1439 <= minutes_left <= 1441 and last_alerted_24h != deadline_utc:
        msg = (
            f"⏳ باقي 24 ساعة على ديدلاين {gw_name}\n"
            f"🗓️ الديدلاين: {deadline_local} بتوقيت عمّان"
        )
        send_telegram_message(msg)
        last_alerted_24h = deadline_utc

    # تنبيه قبل ساعة
    if 59 <= minutes_left <= 61 and last_alerted_1h != deadline_utc:
        msg = (
            f"⚠️ باقي ساعة على ديدلاين {gw_name}\n"
            f"🗓️ الديدلاين: {deadline_local} بتوقيت عمّان"
        )
        send_telegram_message(msg)
        last_alerted_1h = deadline_utc

# جدولة الفحص كل دقيقة
schedule.every(1).minutes.do(check_and_alert)

# أول فحص فور التشغيل
check_and_alert()

while True:
    schedule.run_pending()
    time.sleep(1)