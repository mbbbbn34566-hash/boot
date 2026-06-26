# عنقود إنستجرام — ماستر بوت + عمّال مستقلّون (قانوني، Graph API)

ماستر بوت يستقبل أوامرك ويوكّلها للعمّال. كل عامل **سيرفر مستقل**
بحساب واحد وتوكن خاص وطابور خاص. لا متصفح، لا محاكاة، لا التفاف.

```
        تليجرام (أنت)
            │
        ┌───▼────┐        ig:tasks:ghayhab   ┌──────────────┐
        │ MASTER │ ───────────────────────►  │ Worker ghayhab│ سيرفر 1
        │  bot   │        ig:tasks:hajj      ├──────────────┤
        └───▲────┘ ───────────────────────►  │ Worker hajj   │ سيرفر 2
            │            ig:results           └──────────────┘
            └──────────◄──────────────────────────┘  (النتائج)
                          Redis (مشترك)
```

## لماذا "سيرفر لكل عامل"
- عزل: تعطّل عامل لا يؤثر على غيره
- أمان: توكن كل حساب موجود على سيرفره فقط؛ الماستر لا يعرفه
- توسّع: تضيف حساباً = تنشر عاملاً جديداً، دون لمس الباقي

## المكوّنات
- master/bot.py        الماستر (تليجرام + التوجيه)
- worker/worker.py     العامل (انسخه لكل حساب بمتغيرات مختلفة)
- shared/ig_client.py  عميل Graph API الرسمي

## الأوامر
- /publish <worker> <url> | <caption>
- /report <worker>
- /reply <worker> <comment_id> | <message>
- /broadcast <url> | <caption>   ← لكل العمّال دفعة واحدة

## تشغيل محلي (تجريبي)
cp .env.example .env  ثم املأه
docker compose up --build

## نشر الإنتاج (كل عامل سيرفر منفصل)
1. Redis مُدار واحد (Redis Cloud / Upstash) — رابطه للجميع.
2. الماستر: خدمة على Render/Railway، متغيراته: REDIS_URL, TELEGRAM_TOKEN,
   TELEGRAM_ADMIN_ID, ACCOUNTS_LIST
3. كل عامل: خدمة منفصلة، متغيراته: REDIS_URL, WORKER_NAME, IG_USER_ID,
   IG_TOKEN, WORKER_LABEL

## شروط Meta
كل حساب: Business/Creator + مرتبط بصفحة فيسبوك. تطبيق مسجّل في
developers.facebook.com مع مراجعة صلاحيات النشر. التوكن يُحدّث كل ~50 يوماً.
