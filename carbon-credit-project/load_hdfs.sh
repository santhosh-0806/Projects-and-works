#!/bin/bash

set -e

CSV_FILE="data/raw/carbon_transactions.csv"

echo "Exporting PostgreSQL data..."

psql carboniq \
    -c "\COPY (
        SELECT
            transaction_id,
            tx_hash,
            project_name,
            blockchain,
            buyer,
            credits,
            price_usd,
            co2e_tons,
            status,
            credit_class,
            vintage_year,
            created_at
        FROM transactions
        ORDER BY created_at
    ) TO '$CSV_FILE' WITH CSV HEADER"

echo "Uploading CSV to HDFS..."

hdfs dfs -mkdir -p /carboniq/raw

hdfs dfs -put -f \
    "$CSV_FILE" \
    /carboniq/raw/

echo ""
echo "HDFS data:"
hdfs dfs -ls /carboniq/raw
