from llama_index.llms.ollama import Ollama
import config


def documentary_llm():
    return Ollama(model=config.LLM_MODEL, base_url=config.OLLAMA_URL,
                  temperature=0, request_timeout=180.0)
