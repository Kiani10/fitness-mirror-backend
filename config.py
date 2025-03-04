import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "mysql+mysqlconnector://root:fitness123@localhost/healthdb")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

