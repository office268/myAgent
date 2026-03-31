"""LLM factory — returns a LangChain chat model for the given provider."""

from __future__ import annotations

import os


_PROVIDER_ENV_KEYS = {
    "anthropic": "ANTHROPIC_API_KEY",
    "openai": "OPENAI_API_KEY",
    "google": "GOOGLE_API_KEY",
}

_PROVIDER_DEFAULTS = {
    "anthropic": "claude-sonnet-4-6",
    "openai": "gpt-4o",
    "google": "gemini-1.5-flash",
}

PROVIDER_MODELS: dict[str, list[str]] = {
    "anthropic": ["claude-sonnet-4-6", "claude-opus-4-6", "claude-haiku-4-5-20251001"],
    "openai": ["gpt-4o", "gpt-4o-mini"],
    "google": ["gemini-1.5-flash", "gemini-1.5-pro", "gemini-2.0-flash"],
}


def get_env_key(provider: str) -> str:
    """Return the API key from environment variables for the given provider."""
    env_var = _PROVIDER_ENV_KEYS.get(provider, "")
    return os.environ.get(env_var, "")


def get_llm(
    provider: str,
    model: str,
    api_key: str = "",
    temperature: float = 0.0,
    max_tokens: int = 3000,
):
    """
    Factory — returns a LangChain chat model for the given provider.

    api_key: if empty, falls back to the relevant environment variable.
    Raises ValueError if no key is available.
    """
    effective_key = api_key or get_env_key(provider)
    if not effective_key:
        env_var = _PROVIDER_ENV_KEYS.get(provider, f"{provider.upper()}_API_KEY")
        raise ValueError(
            f"API key for {provider} is required — "
            f"set {env_var} in Railway Variables or enter it in the UI"
        )

    if provider == "anthropic":
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(
            model=model,
            api_key=effective_key,
            temperature=temperature,
            max_tokens=max_tokens,
        )
    elif provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=model,
            api_key=effective_key,
            temperature=temperature,
            max_tokens=max_tokens,
        )
    elif provider == "google":
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(
            model=model,
            google_api_key=effective_key,
            temperature=temperature,
            max_tokens=max_tokens,
        )
    else:
        raise ValueError(f"Unknown LLM provider: {provider!r}. Supported: anthropic, openai, google")
