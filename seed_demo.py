import os
import sys
import random
from datetime import datetime, timedelta

sys.path.insert(0, os.path.abspath("app"))

from database import get_connection
from werkzeug.security import generate_password_hash


PROJECTS = [
    (
        "BRIDGE-P001",
        "GreenForest Restoration",
        "GreenEarth Foundation",
        "Tamil Nadu, India",
        "Afforestation",
        "Polygon",
        2024,
        85000,
        12.40
    ),
    (
        "BRIDGE-P002",
        "Solar Horizon",
        "SunPower Carbon",
        "Rajasthan, India",
        "Solar",
        "Ethereum",
        2023,
        120000,
        15.80
    ),
    (
        "BRIDGE-P003",
        "BlueOcean Restoration",
        "Ocean Earth",
        "Kerala, India",
        "Blue Carbon",
        "Celo",
        2022,
        58000,
        18.20
    ),
    (
        "BRIDGE-P004",
        "Wind Valley",
        "CleanGrid Energy",
        "Gujarat, India",
        "Wind",
        "Algorand",
        2024,
        93000,
        13.70
    ),
    (
        "BRIDGE-P005",
        "Mangrove Shield",
        "Coastal Green",
        "Andhra Pradesh, India",
        "Mangrove",
        "Polygon",
        2023,
        45000,
        21.30
    )
]


BUYERS = [
    "EcoCorp",
    "GreenTech Industries",
    "ClimateWorks",
    "TerraNova",
    "CarbonZero",
    "Future Energy Ltd"
]


def seed():

    conn = get_connection()

    with conn.cursor() as cur:

        # Fix admin password
        cur.execute(
            """
            UPDATE users
            SET password_hash=%s
            WHERE email=%s
            """,
            (
                generate_password_hash("admin123"),
                "admin@carboniq.com"
            )
        )

        for project in PROJECTS:

            cur.execute(
                """
                INSERT INTO projects
                (
                    external_id,
                    name,
                    developer,
                    location,
                    project_type,
                    blockchain,
                    vintage_year,
                    credits_available,
                    price_per_credit
                )
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT DO NOTHING
                """,
                project
            )

        cur.execute("SELECT id,name FROM projects")

        projects = cur.fetchall()

        blockchains = [
            "Ethereum",
            "Polygon",
            "Celo",
            "Algorand"
        ]

        for i in range(1, 151):

            project_id, project_name = random.choice(projects)

            credits = round(
                random.uniform(100, 8000),
                2
            )

            price = round(
                credits * random.uniform(8, 25),
                2
            )

            created = datetime.now() - timedelta(
                days=random.randint(0, 60),
                hours=random.randint(0, 23)
            )

            cur.execute(
                """
                INSERT INTO transactions
                (
                    transaction_id,
                    tx_hash,
                    project_id,
                    project_name,
                    blockchain,
                    buyer,
                    credits,
                    price_usd,
                    co2e_tons,
                    status,
                    credit_class,
                    vintage_year,
                    created_at,
                    completed_at
                )
                VALUES
                (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (transaction_id)
                DO NOTHING
                """,
                (
                    f"DEMO-{i:06d}",
                    f"0xDEMO{i:064d}",
                    project_id,
                    project_name,
                    random.choice(blockchains),
                    random.choice(BUYERS),
                    credits,
                    price,
                    credits,
                    random.choices(
                        [
                            "Completed",
                            "Pending",
                            "Cancelled"
                        ],
                        weights=[88,8,4]
                    )[0],
                    "Verified",
                    random.randint(2021,2025),
                    created,
                    created
                )
            )

    conn.commit()
    conn.close()

    print("Demo data inserted.")
    print("Admin: admin@carboniq.com")
    print("Password: admin123")


if __name__ == "__main__":
    seed()
