from langchain_ollama.llms import OllamaLLM

# Initialize the Ollama LLM using model string (e.g., "gemma2:latest")
llm = OllamaLLM(model="gemma2:latest")

def generate_with_llm(prompt: str, max_tokens: int = 256):
    # Invoke the model to generate a response for the prompt
    # OllamaLLM provides an 'invoke' method for generation
    response = llm.invoke(prompt)
    return response