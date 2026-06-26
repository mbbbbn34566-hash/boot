"""
عميل واجهة إنستجرام الرسمية — مشترك بين كل العمّال.
لا متصفح، لا محاكاة. استدعاءات HTTPS موثّقة فقط.
"""
import os
import time
import requests

API_VERSION = "v22.0"
BASE = f"https://graph.facebook.com/{API_VERSION}"


class IGError(Exception):
    pass


def _call(method, path, payload, token):
    payload = dict(payload or {})
    payload["access_token"] = token
    r = requests.request(
        method, f"{BASE}/{path}",
        params=payload if method == "GET" else None,
        data=payload if method == "POST" else None,
        timeout=30,
    )
    if r.status_code == 429:
        raise IGError("تجاوزت الحد (200/ساعة).")
    data = r.json()
    if "error" in data:
        raise IGError(data["error"].get("message", "خطأ من Meta"))
    return data


def publish(ig_id, token, image_url, caption=""):
    c = _call("POST", f"{ig_id}/media",
              {"image_url": image_url, "caption": caption}, token)
    time.sleep(5)
    _call("POST", f"{ig_id}/media_publish", {"creation_id": c["id"]}, token)
    return "تم النشر"


def report(ig_id, token):
    prof = _call("GET", ig_id,
                 {"fields": "username,followers_count,media_count"}, token)
    ins = _call("GET", f"{ig_id}/insights",
                {"metric": "reach,profile_views", "period": "day"}, token)
    out = {"username": prof.get("username"),
           "followers": prof.get("followers_count"),
           "media": prof.get("media_count"), "insights": {}}
    for m in ins.get("data", []):
        vals = m.get("values", [])
        out["insights"][m["name"]] = vals[-1]["value"] if vals else None
    return out


def reply(comment_id, token, message):
    _call("POST", f"{comment_id}/replies", {"message": message}, token)
    return "تم الرد"
