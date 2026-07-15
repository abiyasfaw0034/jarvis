from ollama import Client

from .config import Settings, settings

SYSTEM_PROMPT = """You are Jarvis, a concise local AI assistant.
Give practical answers, ask short follow-up questions only when required, and avoid pretending to
control tools that have not been implemented yet."""


def ask_local_llm(prompt: str, config: Settings = settings) -> str:
    client = Client(host=config.ollama_host)
    response = client.chat(
        model=config.model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    )
    message = response["message"]["content"]
    return message.strip()
