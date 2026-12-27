import os
import threading
import time
from dotenv import load_dotenv
from groq import Groq
from constants import LLMErrorType
from llm_parser import parse_error, parse_responce

models = {
    "openai/gpt-oss-120b": {"reasoning_effort": "medium", "max_completion_tokens": 65536},
    "llama-3.3-70b-versatile": {"reasoning_effort": None, "max_completion_tokens": 32768},
    "openai/gpt-oss-20b": {"reasoning_effort": "medium", "max_completion_tokens": 65536},
    "llama-3.1-8b-instant": {"reasoning_effort": None, "max_completion_tokens": 131072},
}
api_keys = []
clients = {}
cur_api_key = 0
key_lock = threading.Lock()


def init():
    global api_keys, clients, cur_api_key

    load_dotenv()

    raw_api_keys = os.getenv("Groq_API_KEYS", "")
    api_keys = []
    for k in raw_api_keys.split(","):
        k = k.strip()
        if k and not k.startswith("#"):
            api_keys.append(k)
    clients = {}
    cur_api_key = 0


def get_client(api_key):
    with key_lock:
        if api_key not in clients:
            clients[api_key] = Groq(api_key=api_key, timeout=60.0)
        return clients[api_key]


def call_groq(api_key, model, prompt):
    try:
        client = get_client(api_key)
        config = models[model]
        kwargs = {
            "model": model,
            "temperature": 0,
            "seed": 42,
            "response_format": {"type": "json_object"},
            "max_completion_tokens": config["max_completion_tokens"],
            "messages": [{"role": "user", "content": prompt}],
        }
        if config["reasoning_effort"] is not None:
            kwargs["reasoning_effort"] = config["reasoning_effort"]
        res = client.chat.completions.create(**kwargs)
        content = res.choices[0].message.content.strip()
        if not content:
            return {"success": False, "data": "Empty response from model"}
        return {"success": True, "data": content}
    except Exception as e:
        return {"success": False, "data": str(e)}


def rotate_key(failed_idx):
    global cur_api_key
    with key_lock:
        if cur_api_key == failed_idx:
            cur_api_key = (cur_api_key + 1) % len(api_keys)
        return cur_api_key


def call_llm(prompt):
    if len(api_keys) == 0:
        return {"success": False, "data": "No API keys available"}
    if len(models) == 0:
        return {"success": False, "data": "No models available"}

    model_names = list(models.keys())
    with key_lock:
        key_idx = cur_api_key
    expired_keys = set()
    curr_model = 0
    rate_tries = 0
    rate_backoff = 2
    groq_tries = 0
    backof = 2

    while True:
        res = call_groq(api_keys[key_idx], model_names[curr_model], prompt)

        if res["success"]:
            if curr_model > 0:
                print(f"[llm] fallback succeeded using model={model_names[curr_model]}")
            return {
                "success": True,
                "data": parse_responce(res["data"]),
            }

        err_type = parse_error(res["data"])

        if err_type == LLMErrorType.KEY_EXPIRED:
            expired_keys.add(key_idx)
            if len(expired_keys) >= len(api_keys):
                return {"success": False, "data": "ALL llm keys expired"}
            next_idx = rotate_key(key_idx)
            while next_idx in expired_keys:
                next_idx = rotate_key(next_idx)
            key_idx = next_idx
            print(f"[llm] key expired/restricted, rotating to key index {key_idx}")

        elif err_type == LLMErrorType.RATE_LIMITED:
            rate_tries += 1
            if rate_tries >= max(5, len(api_keys) * 2):
                return {"success": False, "data": "Rate limit exceeded on all keys"}
            key_idx = rotate_key(key_idx)
            print(f"[llm] rate limited, rotating to key index {key_idx} and sleeping {rate_backoff}s")
            time.sleep(rate_backoff)
            rate_backoff = min(rate_backoff * 2, 16)

        elif err_type == LLMErrorType.MODEL_UNAVAILABLE:
            curr_model += 1
            if curr_model >= len(model_names):
                return {"success": False, "data": "all models are unavailable"}
            print(f"[llm] model unavailable, falling back to {model_names[curr_model]}")

        elif err_type == LLMErrorType.GROQ_UNAVAILABLE:
            groq_tries += 1
            if groq_tries >= 5:
                return {"success": False, "data": "Groq is unavailable"}
            time.sleep(backof)
            backof = backof * 2

        else:
            return {"success": False, "data": res["data"]}
