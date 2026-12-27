from enum import Enum

class LLMErrorType(Enum):
    KEY_EXPIRED = "key_expired"
    MODEL_UNAVAILABLE = "model_unavailable"
    GROQ_UNAVAILABLE = "groq_unavailable"
    INVALID_REQUEST = "invalid_request"
