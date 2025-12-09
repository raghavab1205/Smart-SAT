from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import sys
import os

# Try to import CORSMiddleware; if the environment/static analyzer doesn't have fastapi.middleware.cors,
# fall back to None and skip adding the middleware at runtime.
try:
    from fastapi.middleware.cors import CORSMiddleware
except Exception:
    CORSMiddleware = None

sys.path.insert(0, os.path.dirname(__file__))

# Initialize function references
ask_with_graph_llm = None
ask_smartSAT_multi = None

try:
    from integrated import ask_with_graph_llm
    from core import ask_smartSAT_multi
except Exception as e:
    print(f"Warning: Could not import modules: {e}")

# Initialize FastAPI app
app = FastAPI()

# Add CORS middleware if available
if CORSMiddleware is not None:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


class QueryRequest(BaseModel):
    query: str
    use_advanced: bool = False


class QueryResponse(BaseModel):
    response: str
    error: str | None = None


@app.get("/")
def read_root():
    return {"message": "SmartSat API is running", "status": "ok"}


@app.post("/api/query", response_model=QueryResponse)
def query_smartsat(request: QueryRequest):
    try:
        if request.use_advanced and ask_with_graph_llm:
            response = ask_with_graph_llm(request.query)
        elif ask_smartSAT_multi:
            response = ask_smartSAT_multi(request.query)
        else:
            response = "SmartSat backend modules are not available. Please ensure all dependencies are installed."

        return QueryResponse(response=response, error=None)
    except Exception as e:
        return QueryResponse(response="", error=str(e))


@app.get("/health")
def health_check():
    return {"status": "healthy", "modules_loaded": ask_smartSAT_multi is not None}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
