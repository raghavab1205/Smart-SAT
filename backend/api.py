from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from integrated import ask_with_graph_llm
import uvicorn
import os
from auth import register_user, login_user, UserCreate, UserLogin, Token, get_current_user

app = FastAPI(title="SmartSat Assistant API")

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class QueryRequest(BaseModel):
    query: str
    use_advanced: bool = False

@app.get("/")
def read_root():
    return {"message": "SmartSat Assistant API is running"}

@app.post("/signup", response_model=dict)
async def signup(user: UserCreate):
    return await register_user(user)

@app.post("/login", response_model=Token)
async def login(user: UserLogin):
    return await login_user(user)

@app.post("/query")
def query_smartsat(request: QueryRequest):
    # Optional: Add Depends(get_current_user) to protect this route
    try:
        print(f"Received query: {request.query}")
        response = ask_with_graph_llm(request.query)
        print("Query processed successfully")
        return {"response": response}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
