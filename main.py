import discord
import requests
import asyncio
import os
from flask import Flask
from threading import Thread

# 1. إعداد تطبيق Flask (لـ Keep Alive)
app = Flask('')

@app.route('/')
def home():
    """دالة بسيطة للرد على طلبات 'Keep Alive'"""
    # هذا الرد يُرسل إلى UptimeRobot ليمنع Replit من إيقاف البوت.
    return "Bot is Alive!"

def run_web_server():
    """تشغيل خادم Flask في الخلفية."""
    # يجب أن يعمل على المنفذ 8080 أو أي منفذ يحدده Replit
    app.run(host='0.0.0.0', port=8080)

# =======================================================
# جلب المتغيرات السرية (Secrets) من Replit
# =======================================================

# 1. التوكن الخاص بالبوت (للاتصال بالديسكورد)
BOT_TOKEN = os.environ.get("BOT_TOKEN")

# 2. مُعرّف البوت (للكشف عن المنشن) - تأكد من أنك تخزنه كنص في Secrets
BOT_ID = os.environ.get("BOT_ID")

# 3. رابط n8n Webhook
N8N_WEBHOOK_URL = os.environ.get("N8N_WEBHOOK_URL")

# التأكد من وجود البيانات الحساسة
if not all([BOT_TOKEN, BOT_ID, N8N_WEBHOOK_URL]):
    print("خطأ: يرجى التأكد من أن جميع المتغيرات (BOT_TOKEN, BOT_ID, N8N_WEBHOOK_URL) مُضافة في تبويب Secrets.")
    exit()

# إعداد النوايا (Intents)
intents = discord.Intents.default()
intents.message_content = True

client = discord.Client(intents=intents)

# =======================================================
# دوال استلام الرسائل
# =======================================================

@client.event
async def on_ready():
    """يتم استدعاء هذه الدالة عند اتصال البوت بنجاح."""
    print(f'البوت {client.user} متصل و جاهز للعمل.')

@client.event
async def on_message(message):
    """يتم استدعاء هذه الدالة عند استلام أي رسالة."""
    # منع البوت من الرد على نفسه أو على أي بوت آخر
    if str(message.author.id) == BOT_ID or message.author.bot:
        return

    # التحقق من وجود منشن البوت في الرسالة
    if str(BOT_ID) in message.content:

        # إزالة المنشن من محتوى الرسالة للحصول على الأمر النظيف
        content_without_mention = message.content.replace(
            f'<@{BOT_ID}>', '').replace(f'<@!{BOT_ID}>', '').strip()

        # إعداد حمولة البيانات لـ n8n
        payload = {
            "channelId": str(message.channel.id),
            "userName": message.author.display_name,
            "messageContent": content_without_mention
        }

        # إرسال طلب POST إلى n8n Webhook
        try:
            # نرسل إلى n8n ليقوم بالرد
            response = requests.post(N8N_WEBHOOK_URL, json=payload, timeout=10)
            response.raise_for_status()
            print(
                f"تم الإرسال إلى n8n بنجاح. حالة الرد: {response.status_code}")
        except requests.exceptions.RequestException as e:
            print(f"فشل إرسال البيانات إلى n8n: {e}")

# =======================================================
# نقطة التشغيل الرئيسية
# =======================================================

if __name__ == "__main__":
    # 1. تشغيل خادم الويب (Flask) في Thread منفصل أولاً
    web_server = Thread(target=run_web_server)
    web_server.start()

    # 2. تشغيل البوت (الاتصال بالديسكورد) في نفس الوقت
    client.run(BOT_TOKEN)
