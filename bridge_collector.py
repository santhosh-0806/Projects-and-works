import os
import json
import time
import csv
import requests

from dotenv import load_dotenv

load_dotenv()

API_URL = os.getenv(
    "BRIDGE_API",
    "https://api.bridge.eco/transactions"
)

INTERVAL = int(
    os.getenv("POLL_INTERVAL", "15")
)

JSONL_FILE = "data/raw/bridge_transactions.jsonl"
CSV_FILE = "data/raw/bridge_transactions.csv"

seen = set()


def timestamp(value):

    if value is None:
        return None

    try:

        number = float(value)

        if number > 100000000000:
            number /= 1000

        return number

    except:

        return value


def normalize(record):

    transaction_id = (
        record.get("id")
        or record.get("transaction_id")
        or record.get("transactionId")
        or record.get("external_id")
    )

    if not transaction_id:
        return None

    return {
        "transaction_id": str(transaction_id),
        "tx_hash": record.get("tx_hash")
                   or record.get("txHash"),

        "project_name":
            record.get("project_name")
            or record.get("projectName")
            or record.get("project"),

        "blockchain":
            record.get("blockchain")
            or record.get("network")
            or "Unknown",

        "buyer":
            record.get("buyer")
            or record.get("beneficiary"),

        "credits":
            record.get("credits_amount")
            or record.get("credits")
            or record.get("quantity")
            or 0,

        "price_usd":
            record.get("usd_value")
            or record.get("price_usd")
            or record.get("value")
            or 0,

        "co2e_tons":
            record.get("co2e_tons")
            or record.get("co2")
            or 0,

        "status":
            record.get("status")
            or "Completed",

        "credit_class":
            record.get("credit_class"),

        "vintage_year":
            record.get("vintage_year"),

        "created_at":
            timestamp(
                record.get("created_at")
                or record.get("createdAt")
            ),

        "completed_at":
            timestamp(
                record.get("completed_at")
                or record.get("completedAt")
            ),

        "source": "Bridge.eco"
    }


def fetch():

    response = requests.get(
        API_URL,
        timeout=30
    )

    response.raise_for_status()

    payload = response.json()

    if isinstance(payload, list):
        return payload

    if isinstance(payload, dict):

        for key in [
            "transactions",
            "data",
            "results"
        ]:

            if isinstance(payload.get(key), list):
                return payload[key]

    return []


def append_json(record):

    with open(
        JSONL_FILE,
        "a",
        encoding="utf-8"
    ) as file:

        file.write(
            json.dumps(record)
            + "\n"
        )


def main():

    os.makedirs(
        "data/raw",
        exist_ok=True
    )

    print("CarbonIQ Bridge collector started.")
    print(f"API: {API_URL}")
    print(f"Polling every {INTERVAL} seconds.")

    while True:

        try:

            records = fetch()

            new_count = 0

            for raw in records:

                record = normalize(raw)

                if not record:
                    continue

                tx_id = record["transaction_id"]

                if tx_id in seen:
                    continue

                seen.add(tx_id)

                append_json(record)

                new_count += 1

                print(
                    f"[NEW] {tx_id} | "
                    f"{record['blockchain']} | "
                    f"{record['credits']} credits"
                )

            print(
                f"Fetched={len(records)} "
                f"New={new_count}"
            )

        except Exception as error:

            print(
                f"[COLLECTOR ERROR] {error}"
            )

        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
