import json
import re
from constants import LLMErrorType


def parse_error(error):
    err = error.lower()

    if "organization_restricted" in err or "organization has been restricted" in err:
        return LLMErrorType.KEY_EXPIRED

    key_words = [
        "invalid_api_key",
        "invalid api key",
        "unauthorized",
        "authentication",
        "expired",
        "revoked",
    ]
    if re.search(r"\b(401|403)\b", err):
        return LLMErrorType.KEY_EXPIRED
    for w in key_words:
        if w in err:
            return LLMErrorType.KEY_EXPIRED

    rate_words = [
        "rate_limit",
        "rate limit",
        "quota",
    ]
    if re.search(r"\b429\b", err):
        return LLMErrorType.RATE_LIMITED
    for w in rate_words:
        if w in err:
            return LLMErrorType.RATE_LIMITED

    model_words = [
        "request too large",
        "model_not_found",
        "model not found",
        "decommissioned",
        "does not exist",
        "not supported",
        "deprecated",
    ]
    if re.search(r"\b(404|413)\b", err):
        return LLMErrorType.MODEL_UNAVAILABLE
    for w in model_words:
        if w in err:
            return LLMErrorType.MODEL_UNAVAILABLE

    bad_words = ["invalid_request", "invalid request", "context_length", "context length"]
    if re.search(r"\b400\b", err):
        return LLMErrorType.INVALID_REQUEST
    for w in bad_words:
        if w in err:
            return LLMErrorType.INVALID_REQUEST

    server_words = [
        "empty response",
        "model response truncated",
        "service_unavailable",
        "service unavailable",
        "internal_server_error",
        "internal server error",
        "bad_gateway",
        "bad gateway",
        "gateway_timeout",
        "gateway timeout",
        "overloaded",
        "connection",
        "timed out",
        "timeout",
        "temporarily unavailable",
    ]
    if re.search(r"\b(500|502|503|504)\b", err):
        return LLMErrorType.GROQ_UNAVAILABLE
    for w in server_words:
        if w in err:
            return LLMErrorType.GROQ_UNAVAILABLE

    return LLMErrorType.INVALID_REQUEST


def parse_responce(response):
    if not response:
        return ""

    text = re.sub(r"<(think|thinking|thought|reasoning)>.*?</\1>", "", response, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r"<(think|thinking|thought|reasoning)>.*$", "", text, flags=re.DOTALL | re.IGNORECASE)

    if "```" in text:
        match = re.search(r"```(?:json)?\s*(.*?)\s*```", text, flags=re.DOTALL | re.IGNORECASE)
        if match:
            text = match.group(1)

    text = text.strip()
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        candidate = text[start : end + 1]
        try:
            json.loads(candidate)
            return candidate
        except json.JSONDecodeError:
            pass

    return text
