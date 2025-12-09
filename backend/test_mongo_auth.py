import asyncio
import os
from mongo import get_database, upsert_satellite_data, query_satellite_data
from auth import register_user, login_user, UserCreate, UserLogin

# Mock env vars for testing if not present
if not os.getenv("MONGODB_URI"):
    print("Please set MONGODB_URI environment variable to run this test.")
    # We can't really test without a DB connection.
    # But we can check if the code imports and runs basic logic.

async def test_auth():
    print("Testing Auth...")
    try:
        # Mock user
        user_create = UserCreate(email="test@example.com", password="password123")
        
        # We can't easily test DB writes without a real DB connection string.
        # So we will just print what would happen.
        print("Auth module loaded successfully.")
        print("Register User function exists:", register_user)
        print("Login User function exists:", login_user)
    except Exception as e:
        print(f"Auth test failed: {e}")

def test_mongo():
    print("Testing Mongo...")
    try:
        print("Mongo module loaded successfully.")
        print("Upsert function exists:", upsert_satellite_data)
        print("Query function exists:", query_satellite_data)
    except Exception as e:
        print(f"Mongo test failed: {e}")

if __name__ == "__main__":
    test_mongo()
    asyncio.run(test_auth())
