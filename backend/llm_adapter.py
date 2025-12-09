import os

try:
    from langchain_ollama.llms import OllamaLLM
    llm = OllamaLLM(model=os.environ.get("OLLAMA_MODEL", "gemma2:latest"))

    def generate_with_llm(prompt: str, max_tokens: int = 256):
        try:
            return llm.invoke(prompt)
        except Exception as e:
            return f"[LLM invocation error] {e}"

except Exception:
    def generate_with_llm(prompt: str, max_tokens: int = 256):
        snippet = prompt[:512].replace("\n", " ")
        return f"[LLM unavailable] Echoing prompt snippet: {snippet}"
