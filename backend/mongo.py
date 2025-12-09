import os
from pymongo import MongoClient
from dotenv import load_dotenv
from bson import ObjectId

load_dotenv()

MONGODB_URI = os.getenv("MONGODB_URI")
DB_NAME = "smartsat_db"

client = None
db = None

def get_database():
    global client, db
    if db is not None:
        return db
    
    if not MONGODB_URI:
        print("Warning: MONGODB_URI not found in environment variables.")
        return None

    try:
        client = MongoClient(MONGODB_URI)
        db = client[DB_NAME]
        print(f"Connected to MongoDB: {DB_NAME}")
        return db
    except Exception as e:
        print(f"Failed to connect to MongoDB: {e}")
        return None

def get_users_collection():
    db = get_database()
    if db is not None:
        return db["users"]
    return None

def get_satellites_collection():
    db = get_database()
    if db is not None:
        return db["satellites"]
    return None

def upsert_satellite_data(data):
    """
    Inserts/updates satellite, sensor, and product data into MongoDB.
    `data` is expected to be a dict with keys:
        - sat_name: str
        - sensor_name: str
        - mean_precip: float
        - max_precip: float
        - acq_date: str
    """
    collection = get_satellites_collection()
    if collection is None:
        return False

    filter_query = {
        "sat_name": data.get("sat_name"),
        "sensor_name": data.get("sensor_name"),
        "acq_date": data.get("acq_date")
    }
    
    update_query = {
        "$set": data
    }
    
    try:
        collection.update_one(filter_query, update_query, upsert=True)
        return True
    except Exception as e:
        print(f"Error upserting satellite data: {e}")
        return False

def query_satellite_data(limit=5):
    """
    Retrieves recent satellite data for context.
    """
    collection = get_satellites_collection()
    if collection is None:
        return []

    try:
        results = collection.find().sort("acq_date", -1).limit(limit)
        return list(results)
    except Exception as e:
        print(f"Error querying satellite data: {e}")
        return []
