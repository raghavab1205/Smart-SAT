import os
import pandas as pd
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_ollama import OllamaLLM
from langchain.chains import RetrievalQA

CSV_DIR = "server/data/mdapi/csv_output"
IMAGE_DIR = "server/data/mdapi/images"

def load_csv_documents(csv_dir=CSV_DIR):
    documents = []
    for fname in os.listdir(csv_dir):
        if not fname.endswith(".csv"):
            continue
        path = os.path.join(csv_dir, fname)
        df = pd.read_csv(path)
        for _, row in df.iterrows():
            text = ", ".join(f"{col}: {val}" for col, val in row.items())
            documents.append(text)
    return documents

def load_image_documents(image_dir=IMAGE_DIR):
    docs = []
    for fname in os.listdir(image_dir):
        if fname.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.tiff')):
            caption = f"Image filename: {fname}"
            docs.append(caption)
    return docs

def build_vector_store():
    documents = load_csv_documents() + load_image_documents()
    embeddings = HuggingFaceEmbeddings()
    vector_store = FAISS.from_texts(documents, embeddings)
    return vector_store

vector_store = build_vector_store()
llm = OllamaLLM(model="gemma2:latest")
qa_chain = RetrievalQA.from_chain_type(llm=llm, retriever=vector_store.as_retriever())

def query_with_rag(question: str) -> str:
    return qa_chain.run(question)
