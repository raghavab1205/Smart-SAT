import os
import pandas as pd

CSV_DIR = os.path.join(os.path.dirname(__file__), "..", "server", "data", "mdapi", "csv_output")
IMAGE_DIR = os.path.join(os.path.dirname(__file__), "..", "server", "data", "mdapi", "images")

# Try to import heavy dependencies; fall back to a simple retrieval strategy if unavailable.
try:
    from langchain_community.embeddings import HuggingFaceEmbeddings
    from langchain_community.vectorstores import FAISS
    from langchain_ollama import OllamaLLM
    from langchain.chains import RetrievalQA

    _embeddings = None
    _vector_store = None
    _qa_chain = None

    def _build_vector_store():
        global _embeddings, _vector_store, _qa_chain
        if _vector_store is not None:
            return
        documents = []
        for fname in os.listdir(CSV_DIR):
            if not fname.endswith('.csv'):
                continue
            path = os.path.join(CSV_DIR, fname)
            try:
                df = pd.read_csv(path)
                for _, row in df.iterrows():
                    text = ", ".join(f"{col}: {val}" for col, val in row.items())
                    documents.append(text)
            except Exception:
                continue
        embeddings = HuggingFaceEmbeddings()
        _vector_store = FAISS.from_texts(documents, embeddings)
        llm = OllamaLLM(model=os.environ.get("OLLAMA_MODEL", "gemma2:latest"))
        _qa_chain = RetrievalQA.from_chain_type(llm=llm, retriever=_vector_store.as_retriever())

    def query_with_rag(question: str) -> str:
        try:
            _build_vector_store()
            return _qa_chain.run(question)
        except Exception as e:
            return f"[RAG error] {e}"

except Exception:
    # Lightweight fallback: read CSVs and images and do naive substring scoring.
    def _load_csv_documents(csv_dir=CSV_DIR):
        documents = []
        if not os.path.isdir(csv_dir):
            return documents
        for fname in os.listdir(csv_dir):
            if not fname.endswith('.csv'):
                continue
            path = os.path.join(csv_dir, fname)
            try:
                df = pd.read_csv(path)
                for _, row in df.iterrows():
                    text = ", ".join(f"{col}: {val}" for col, val in row.items())
                    documents.append(text)
            except Exception:
                continue
        return documents

    def _load_image_documents(image_dir=IMAGE_DIR):
        docs = []
        if not os.path.isdir(image_dir):
            return docs
        for fname in os.listdir(image_dir):
            if fname.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.tiff')):
                docs.append(f"Image filename: {fname}")
        return docs

    def query_with_rag(question: str) -> str:
        docs = _load_csv_documents() + _load_image_documents()
        if not docs:
            return "[RAG unavailable] No documents indexed"
        question_lower = question.lower()
        scored = sorted(docs, key=lambda d: -sum(1 for w in question_lower.split() if w and w in d.lower()))
        top = scored[:5]
        return "\n".join(top)
