import os
from pathlib import Path

from dotenv import load_dotenv


load_dotenv()


class Config:
    BASE_DIR = Path(__file__).resolve().parent.parent
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key")
    STORAGE_ROOT = str(BASE_DIR / os.getenv("STORAGE_ROOT", "storage/jobs"))
    JOB_TTL_MINUTES = int(os.getenv("JOB_TTL_MINUTES", "60"))
    MAX_PLAYLIST_ITEMS = int(os.getenv("MAX_PLAYLIST_ITEMS", "50"))
    MAX_CONCURRENT_JOBS = int(os.getenv("MAX_CONCURRENT_JOBS", "2"))
    CLEANUP_INTERVAL_SECONDS = int(os.getenv("CLEANUP_INTERVAL_SECONDS", "600"))
    MP3_QUALITY = os.getenv("MP3_QUALITY", "192")

