"""
العامل (Worker) — سيرفر مستقل لحساب واحد
========================================
كل نسخة من هذا الملف = سيرفر منفصل = حساب واحد. تُنشر وحدها على
Render/Railway/VPS، ولها توكنها الخاص فقط. تستمع لطابورها الخاص
(ig:tasks:<WORKER_NAME>) فلا تلتقط مهام عامل آخر. تعطّلها لا يؤثر
على بقية العمّال — هذا هو العزل الذي تريده.

متغيرات البيئة لكل عامل (مختلفة لكل سيرفر):
  REDIS_URL     ← نفس الطابور المشترك للكل
  WORKER_NAME   ← اسم هذا العامل، مثل: ghayhab
  IG_USER_ID    ← معرّف حساب الإنستجرام لهذا العامل
  IG_TOKEN      ← توكن هذا الحساب (سرّي، خاص بهذا السيرفر فقط)
  WORKER_LABEL  ← الاسم المعروض، مثل: غَيْهَب
"""
import os
import json
import time
import redis

import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from shared import ig_client as ig

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
NAME = os.getenv("WORKER_NAME", "ghayhab")
IG_ID = os.getenv("IG_USER_ID", "")
TOKEN = os.getenv("IG_TOKEN", "")
LABEL = os.getenv("WORKER_LABEL", NAME)

r = redis.from_url(REDIS_URL)
QUEUE = f"ig:tasks:{NAME}"
RESULTS = "ig:results"


def report(text):
    r.publish(RESULTS, json.dumps({"text": text}))


def handle(task):
    t = task["type"]
    if t == "publish":
        ig.publish(IG_ID, TOKEN, task["image_url"], task.get("caption", ""))
        report(f"✅ [{LABEL}] تم النشر")
    elif t == "report":
        d = ig.report(IG_ID, TOKEN)
        report(f"📊 [{LABEL}] @{d['username']}\n"
               f"  المتابعون: {d['followers']}\n"
               f"  المنشورات: {d['media']}\n"
               f"  الوصول اليوم: {d['insights'].get('reach')}\n"
               f"  زيارات الملف: {d['insights'].get('profile_views')}")
    elif t == "reply":
        ig.reply(task["comment_id"], TOKEN, task["message"])
        report(f"✅ [{LABEL}] تم الرد على التعليق")


def main():
    print(f"Worker [{NAME}] يعمل. يستمع لـ {QUEUE}")
    while True:
        item = r.blpop(QUEUE, timeout=5)
        if not item:
            continue
        task = json.loads(item[1])
        try:
            handle(task)
        except ig.IGError as e:
            report(f"❌ [{LABEL}] {e}")
            if "الحد" in str(e):           # احترام حد المعدل
                time.sleep(60)
                r.rpush(QUEUE, json.dumps(task))
        except Exception as e:
            report(f"⚠️ [{LABEL}] خطأ: {e}")


if __name__ == "__main__":
    main()
