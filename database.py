import os
import logging
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()

logger = logging.getLogger(__name__)

MONGODB_URI = os.getenv("MONGODB_URI")

if not MONGODB_URI:
    raise EnvironmentError("MONGODB_URI is not set in .env")

client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)

db = client["english_with_castiel"]

users_collection = db["users"]

logger.info("MongoDB connected to english_with_castiel")