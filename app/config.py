import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'certificates.db'}")
OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", str(BASE_DIR / "generated")))
MAX_RECIPIENTS = int(os.getenv("MAX_RECIPIENTS", "1000"))
