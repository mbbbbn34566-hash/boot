"""
الماستر بوت — غرفة العمليات
============================
لا يفتح إنستجرام. وظيفته فقط: يستقبل أمرك من تليجرام، ويوكّله
للعامل الصحيح عبر طابور خاص بذلك العامل. كل عامل له طابور باسمه
(ig:tasks:<account>)، فلا يلتقط عامل مهمة ليست له.

يستمع أيضاً لقناة النتائج فيبلّغك بما أنجزه العمّال.

متغيرات البيئة المطلوبة:
  REDIS_URL, TELEGRAM_TOKEN, TELEGRAM_ADMIN_ID, ACCOUNTS_LIST
ACCOUNTS_LIST = أسماء العمّال مفصولة بفواصل، مثل: ghayhab,hajj
"""
import os
import json
import asyncio
import redis
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "")
ADMIN_ID = int(os.getenv("TELEGRAM_ADMIN_ID", "0"))
# الماستر يعرف أسماء العمّال فقط — لا يعرف توكناتهم (عزل أمني)
ACCOUNTS = [a.strip() for a in os.getenv("ACCOUNTS_LIST", "ghayhab,hajj").split(",")]

r = redis.from_url(REDIS_URL)
RESULTS = "ig:results"


def q(account):  # طابور خاص بكل عامل
    return f"ig:tasks:{account}"


def ok(u): return u.effective_user.id == ADMIN_ID


def dispatch(account, task):
    if account not in ACCOUNTS:
        return False
    r.rpush(q(account), json.dumps(task))
    return True


async def start(u: Update, c: ContextTypes.DEFAULT_TYPE):
    if not ok(u): return
    await u.message.reply_text(
        "الماستر جاهز ✅ يوكّل المهام للعمّال.\n\n"
        f"العمّال: {'، '.join(ACCOUNTS)}\n\n"
        "/publish <worker> <url> | <caption>\n"
        "/report <worker>\n"
        "/reply <worker> <comment_id> | <message>\n"
        "/broadcast <url> | <caption>   ← ينشر على كل العمّال")


async def publish(u: Update, c: ContextTypes.DEFAULT_TYPE):
    if not ok(u): return
    p = u.message.text.split(" ", 2)
    if len(p) < 3:
        await u.message.reply_text("الصيغة: /publish <worker> <url> | <caption>"); return
    body = p[2].split("|", 1)
    task = {"type": "publish", "image_url": body[0].strip(),
            "caption": body[1].strip() if len(body) > 1 else ""}
    ok_ = dispatch(p[1], task)
    await u.message.reply_text(f"📤 وُكّلت للعامل {p[1]}" if ok_ else "عامل غير معروف")


async def report(u: Update, c: ContextTypes.DEFAULT_TYPE):
    if not ok(u): return
    p = u.message.text.split()
    if len(p) < 2:
        await u.message.reply_text("الصيغة: /report <worker>"); return
    ok_ = dispatch(p[1], {"type": "report"})
    await u.message.reply_text("📊 طُلب التقرير..." if ok_ else "عامل غير معروف")


async def reply_cmd(u: Update, c: ContextTypes.DEFAULT_TYPE):
    if not ok(u): return
    p = u.message.text.split(" ", 2)
    if len(p) < 3 or "|" not in p[2]:
        await u.message.reply_text("الصيغة: /reply <worker> <comment_id> | <message>"); return
    cid, m = p[2].split("|", 1)
    ok_ = dispatch(p[1], {"type": "reply", "comment_id": cid.strip(), "message": m.strip()})
    await u.message.reply_text("📨 وُكّل الرد..." if ok_ else "عامل غير معروف")


async def broadcast(u: Update, c: ContextTypes.DEFAULT_TYPE):
    if not ok(u): return
    p = u.message.text.split(" ", 1)
    if len(p) < 2:
        await u.message.reply_text("الصيغة: /broadcast <url> | <caption>"); return
    body = p[1].split("|", 1)
    task = {"type": "publish", "image_url": body[0].strip(),
            "caption": body[1].strip() if len(body) > 1 else ""}
    for a in ACCOUNTS:
        dispatch(a, dict(task))
    await u.message.reply_text(f"📡 وُكّلت لكل العمّال ({len(ACCOUNTS)})")


async def listener(app):
    ps = r.pubsub(); ps.subscribe(RESULTS)
    while True:
        msg = ps.get_message(ignore_subscribe_messages=True, timeout=1)
        if msg:
            await app.bot.send_message(ADMIN_ID, json.loads(msg["data"])["text"])
        await asyncio.sleep(0.4)


def main():
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    for name, fn in [("start", start), ("publish", publish), ("report", report),
                     ("reply", reply_cmd), ("broadcast", broadcast)]:
        app.add_handler(CommandHandler(name, fn))
    async def post_init(a): a.create_task(listener(a))
    app.post_init = post_init
    print("Master يعمل...")
    app.run_polling()


if __name__ == "__main__":
    main()
