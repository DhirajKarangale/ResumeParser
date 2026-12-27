import os
import time
from dotenv import load_dotenv
from groq import Groq
from constants import LLMErrorType
from llm_parser import parse_error, parse_responce

models = {
    "openai/gpt-oss-120b": "low",
    "llama-3.3-70b-versatile": None,
    "openai/gpt-oss-20b": "low",
    "llama-3.1-8b-instant": None,
}
api_keys = []
cur_api_key = 0


def init():
    global api_keys, cur_api_key

    load_dotenv()

    raw_api_keys = os.getenv("Groq_API_KEYS", "")
    api_keys = []
    for k in raw_api_keys.split(","):
        k = k.strip()
        if k and not k.startswith("#"):
            api_keys.append(k)
    cur_api_key = 0


def call_groq(api_key, model, prompt):
    try:
        client = Groq(api_key=api_key)
        res = client.chat.completions.create(
            model=model,
            temperature=0,
            reasoning_effort=models[model],
            messages=[{"role": "user", "content": prompt}],
        )
        content = res.choices[0].message.content.strip()
        if not content:
            return {"success": False, "data": "Empty response from model"}
        return {"success": True, "data": content}
    except Exception as e:
        return {"success": False, "data": str(e)}


def call_llm(prompt):
    global cur_api_key

    if len(api_keys) == 0:
        return {"success": False, "data": "No API keys available"}
    if len(models) == 0:
        return {"success": False, "data": "No models available"}

    model_names = list(models.keys())
    start_key = cur_api_key
    curr_model = 0
    groq_tries = 0
    backof = 2

    while True:
        res = call_groq(api_keys[cur_api_key], model_names[curr_model], prompt)

        if res["success"]:
            return {
                "success": True,
                "data": parse_responce(res["data"]),
            }

        err_type = parse_error(res["data"])

        if err_type == LLMErrorType.KEY_EXPIRED:
            cur_api_key = (cur_api_key + 1) % len(api_keys)
            if cur_api_key == start_key:
                return {"success": False, "data": "ALL llm keys expired"}

        elif err_type == LLMErrorType.MODEL_UNAVAILABLE:
            curr_model += 1
            if curr_model >= len(model_names):
                return {"success": False, "data": "all models are unavailable"}

        elif err_type == LLMErrorType.GROQ_UNAVAILABLE:
            groq_tries += 1
            if groq_tries >= 5:
                return {"success": False, "data": "Groq is unavailable"}
            time.sleep(backof)
            backof = backof * 2

        else:
            return {"success": False, "data": res["data"]}
