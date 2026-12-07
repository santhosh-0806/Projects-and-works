import os
import json
import time

from kafka import KafkaProducer
from dotenv import load_dotenv

load_dotenv()

BROKER = os.getenv(
    "KAFKA_BOOTSTRAP_SERVERS",
    "localhost:9092"
)

TOPIC = os.getenv(
    "KAFKA_TOPIC",
    "carbon-transactions"
)

FILE = "data/raw/bridge_transactions.jsonl"


def create_producer():

    return KafkaProducer(
        bootstrap_servers=BROKER,
        value_serializer=lambda value:
            json.dumps(value).encode("utf-8"),
        key_serializer=lambda key:
            key.encode("utf-8")
            if key else None
    )


def main():

    producer = create_producer()

    sent = set()

    print(
        f"Kafka producer connected: {BROKER}"
    )

    while True:

        try:

            with open(
                FILE,
                "r",
                encoding="utf-8"
            ) as file:

                for line in file:

                    if not line.strip():
                        continue

                    record = json.loads(line)

                    tx_id = record.get(
                        "transaction_id"
                    )

                    if not tx_id:
                        continue

                    if tx_id in sent:
                        continue

                    producer.send(
                        TOPIC,
                        key=str(tx_id),
                        value=record
                    )

                    producer.flush()

                    sent.add(tx_id)

                    print(
                        f"[KAFKA] {tx_id}"
                    )

        except FileNotFoundError:

            print(
                "Waiting for collector data..."
            )

        except Exception as error:

            print(
                f"[KAFKA ERROR] {error}"
            )

        time.sleep(5)


if __name__ == "__main__":
    main()
