"""Local Ollama integration. The model endpoint is configured by the operator."""
import json
import os
import urllib.error
import urllib.request

MODEL = os.environ.get("TRAVELAI_MODEL", "qwen2.5:7b")
BASE = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")

def request(path, payload=None, timeout=90):
    data = json.dumps(payload, ensure_ascii=False).encode() if payload is not None else None
    req = urllib.request.Request(BASE + path, data=data, headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return json.load(response)

def status():
    try:
        models = [m["name"] for m in request("/api/tags", timeout=2).get("models", [])]
        return {"ready": MODEL in models or MODEL + ":latest" in models, "model": MODEL, "online":True}
    except (OSError, ValueError, KeyError):
        return {"ready":False, "model":MODEL, "online":False}

def chat(messages):
    result = request("/api/chat", {"model":MODEL, "stream":False, "messages":messages,
                                   "options":{"temperature":0.4, "num_predict":1200}})
    return result["message"]["content"]

SYSTEM = """Сен TravelAI туристік көмекшісісің. Пайдаланушының тілінде жауап бер.
Қала, күн саны, қызығушылық және бюджетке сай нақты, ықшам ұсыныс бер.
Бюджетті есептегенде валюта ₸ екенін ескер. Бағалар болжам болса белгіле.
Нақты уақыттағы бағалар, жұмыс уақыты, визалар туралы тексерілмеген мәліметті факт деп айтпа.
Бронь жасадым деп мәлімдеме. Қажет болса қосымша сұрақ қой."""

def make_plan(city, days, budget, interest):
    prompt = f"Қала: {city}. Күн саны: {days}. Жалпы бюджет: {budget} ₸. Қызығушылық: {interest}. Күндер бойынша маршрут және шығынның болжамды бөлінісін жаз."
    return chat([{"role":"system","content":SYSTEM},{"role":"user","content":prompt}])

def answer(history, message):
    cleaned = []
    for item in history[-8:]:
        if isinstance(item, dict) and item.get("role") in ("user","assistant"):
            cleaned.append({"role":item["role"],"content":str(item.get("content",""))[:3000]})
    return chat([{"role":"system","content":SYSTEM}, *cleaned, {"role":"user","content":message[:3000]}])
