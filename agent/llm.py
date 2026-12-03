"""LLM factory (tasks 0.4 / 2.3). One place to switch Ollama <-> API."""
import os
from dotenv import load_dotenv

load_dotenv()


def get_llm():
    provider = os.getenv("LLM_PROVIDER", "ollama").lower()
    model = os.getenv("LLM_MODEL", "llama3.1:8b")
    temp = float(os.getenv("LLM_TEMPERATURE", "0"))
    if provider == "ollama":
        from langchain_ollama import ChatOllama
        return ChatOllama(model=model, temperature=temp,
                          base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"))
    if provider == "openai_compatible":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(model=model, temperature=temp,
                          base_url=os.getenv("OPENAI_BASE_URL"),
                          api_key=os.getenv("OPENAI_API_KEY"))
    raise ValueError(f"Unknown LLM_PROVIDER: {provider}")
