import os
from dotenv import load_dotenv
load_dotenv()

class Config:
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "dev-secret-key")
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///leave.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    WORKDAY_HOURS = float(os.getenv("WORKDAY_HOURS", "8"))
