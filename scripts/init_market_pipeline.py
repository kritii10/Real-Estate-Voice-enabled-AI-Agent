from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.services.market_pipeline import init_market_schema


def main():
    init_market_schema()
    print("Postgres market schema initialized successfully.")


if __name__ == "__main__":
    main()
