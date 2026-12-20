import os
from typing import Protocol, TypeVar

os.environ.setdefault("LANGSMITH_TRACING", "false")  # never send resume text to a tracing service
os.environ.setdefault("LANGCHAIN_TRACING_V2", "false")

from langchain_core.language_models.chat_models import BaseChatModel  # noqa: E402
from langchain_core.prompts import ChatPromptTemplate  # noqa: E402
from pydantic import BaseModel  # noqa: E402

from app.core.config import get_settings  # noqa: E402

T = TypeVar("T", bound=BaseModel)

# Untrusted text is only ever a template *variable*, so braces in it are never interpreted.
PROMPT = ChatPromptTemplate.from_messages([("system", "{system}"), ("human", "{doc}")])


class LLMError(Exception):
    """Message must never contain prompt or resume content."""


class LLMProvider(Protocol):
    def extract(self, schema: type[T], system_prompt: str, untrusted_input: str) -> T: ...


class _LangChainProvider:
    def __init__(self, model: BaseChatModel) -> None:
        self._model = model

    def extract(self, schema: type[T], system_prompt: str, untrusted_input: str) -> T:
        try:
            chain = PROMPT | self._model.with_structured_output(schema)
            result = chain.invoke({"system": system_prompt, "doc": untrusted_input})
            if isinstance(result, dict):
                result = schema.model_validate(result)
            if not isinstance(result, schema):
                raise TypeError("unexpected output type")
            return result
        except Exception as e:
            # Only the exception class name is kept: messages can echo input text.
            raise LLMError(type(e).__name__) from None


def get_provider() -> LLMProvider:
    s = get_settings()
    if s.llm_provider == "gemini":
        if not s.gemini_api_key:
            raise LLMError("missing GEMINI_API_KEY")
        from langchain_google_genai import ChatGoogleGenerativeAI

        return _LangChainProvider(
            ChatGoogleGenerativeAI(
                model=s.gemini_model, google_api_key=s.gemini_api_key,
                temperature=0, timeout=s.llm_timeout_seconds, max_retries=1,
            )
        )
    if s.llm_provider == "groq":
        if not s.groq_api_key:
            raise LLMError("missing GROQ_API_KEY")
        from langchain_groq import ChatGroq

        return _LangChainProvider(
            ChatGroq(
                model=s.groq_model, api_key=s.groq_api_key,
                temperature=0, timeout=s.llm_timeout_seconds, max_retries=1,
            )
        )
    raise LLMError("unknown LLM_PROVIDER")
