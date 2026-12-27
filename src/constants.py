from enum import Enum
from pydantic import BaseModel


class LLMErrorType(Enum):
    KEY_EXPIRED = "key_expired"
    RATE_LIMITED = "rate_limited"
    MODEL_UNAVAILABLE = "model_unavailable"
    GROQ_UNAVAILABLE = "groq_unavailable"
    INVALID_REQUEST = "invalid_request"


class ResumeData(BaseModel):
    name: str | None = None
    email: str | None = None
    total_years_of_experience: float | None = None
    skills: list[str] = []
