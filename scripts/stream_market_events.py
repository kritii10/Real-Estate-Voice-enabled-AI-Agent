from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.core.config import MARKET_EVENT_BATCH_SIZE
from app.services.market_pipeline import (
    init_market_schema,
    iter_price_event_messages,
    postgres_available,
    publish_price_events,
)
from app.services.price_intelligence import build_price_history


def parse_args():
    parser = argparse.ArgumentParser(
        description="Kafka-style listing price event streamer for the real-estate market pipeline."
    )
    parser.add_argument("--days", type=int, default=60, help="How many days of history to generate.")
    parser.add_argument(
        "--batch-size",
        type=int,
        default=MARKET_EVENT_BATCH_SIZE,
        help="How many events to insert into Postgres per batch.",
    )
    parser.add_argument(
        "--sleep-seconds",
        type=float,
        default=0.0,
        help="Pause between printed event messages to mimic a live stream.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print Kafka-style event envelopes without writing to Postgres.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=12,
        help="How many event messages to print to stdout.",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    history = build_price_history(days=args.days)

    print("Streaming sample market events:")
    for index, event in enumerate(iter_price_event_messages(history)):
        if index >= args.limit:
            break
        envelope = {
            "topic": "real_estate.price_updates",
            "key": event["property_id"],
            "timestamp": event["captured_at"].isoformat(),
            "value": json.loads(event["payload"]),
        }
        print(json.dumps(envelope))
        if args.sleep_seconds:
            time.sleep(args.sleep_seconds)

    if args.dry_run:
        print("Dry run complete. No Postgres writes were attempted.")
        return

    if not postgres_available():
        raise SystemExit("MARKET_DATABASE_URL is not configured. Set it in .env before streaming.")

    init_market_schema()
    written = publish_price_events(history, batch_size=args.batch_size)
    print(f"Wrote {written} market price events into Postgres.")


if __name__ == "__main__":
    main()
