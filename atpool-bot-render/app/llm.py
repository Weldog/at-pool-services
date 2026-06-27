"""
Provider-agnostic chat client. Pick the cheapest backend with one env var.
All of these speak the OpenAI chat-completions format (Gemini via its OpenAI-compat endpoint),
so we use one code path.

Set in .env:
  LLM_PROVIDER = deepseek | gemini | openai | ollama
  LLM_API_KEY  = your key   (not needed for ollama)
  LLM_MODEL    = optional override
"""
import os
from openai import OpenAI

# base_url + sensible default model per provider
PROVIDERS = {
    "deepseek": ("https://api.deepseek.com",                                   "deepseek-chat"),
    "gemini":   ("https://generativelanguage.googleapis.com/v1beta/openai/",   "gemini-2.5-flash-lite"),
    "openai":   ("https://api.openai.com/v1",                                   "gpt-4.1-nano"),
    "ollama":   ("http://localhost:11434/v1",                                   "llama3.1"),
}


def get_client():
    provider = os.getenv("LLM_PROVIDER", "deepseek").lower()
    if provider not in PROVIDERS:
        raise ValueError(f"Unknown LLM_PROVIDER '{provider}'. Choose: {list(PROVIDERS)}")
    base_url, default_model = PROVIDERS[provider]
    api_key = os.getenv("LLM_API_KEY", "ollama")  # ollama ignores the key
    model = os.getenv("LLM_MODEL", default_model)
    client = OpenAI(base_url=base_url, api_key=api_key)
    return client, model


def chat(messages, temperature=0.6):
    client, model = get_client()
    resp = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=temperature,
    )
    return resp.choices[0].message.content
