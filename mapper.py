#!/usr/bin/env python3

import sys
import csv


reader = csv.DictReader(
    sys.stdin
)

for row in reader:

    blockchain = (
        row.get("blockchain")
        or "Unknown"
    )

    credits = (
        row.get("credits")
        or row.get("credits_amount")
        or "0"
    )

    try:
        credits = float(credits)
    except:
        credits = 0

    print(
        f"{blockchain}\t{credits}"
    )
