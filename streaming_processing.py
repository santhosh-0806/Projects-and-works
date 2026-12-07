from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col,
    from_json,
    window,
    count,
    sum as spark_sum,
    avg
)
from pyspark.sql.types import (
    StructType,
    StructField,
    StringType,
    DoubleType
)

import os
import psycopg2


spark = (
    SparkSession.builder
    .appName("CarbonIQ-Kafka-Streaming")
    .config(
        "spark.sql.shuffle.partitions",
        "4"
    )
    .getOrCreate()
)


spark.sparkContext.setLogLevel(
    "WARN"
)


BROKER = os.getenv(
    "KAFKA_BOOTSTRAP_SERVERS",
    "localhost:9092"
)

TOPIC = os.getenv(
    "KAFKA_TOPIC",
    "carbon-transactions"
)


schema = StructType([

    StructField(
        "transaction_id",
        StringType(),
        True
    ),

    StructField(
        "tx_hash",
        StringType(),
        True
    ),

    StructField(
        "project_name",
        StringType(),
        True
    ),

    StructField(
        "blockchain",
        StringType(),
        True
    ),

    StructField(
        "buyer",
        StringType(),
        True
    ),

    StructField(
        "credits",
        DoubleType(),
        True
    ),

    StructField(
        "price_usd",
        DoubleType(),
        True
    ),

    StructField(
        "co2e_tons",
        DoubleType(),
        True
    ),

    StructField(
        "status",
        StringType(),
        True
    ),

    StructField(
        "created_at",
        StringType(),
        True
    )
])


raw = (
    spark.readStream
    .format("kafka")
    .option(
        "kafka.bootstrap.servers",
        BROKER
    )
    .option(
        "subscribe",
        TOPIC
    )
    .option(
        "startingOffsets",
        "latest"
    )
    .load()
)


parsed = (
    raw
    .selectExpr(
        "CAST(value AS STRING) AS json"
    )
    .select(
        from_json(
            col("json"),
            schema
        ).alias("data")
    )
    .select("data.*")
)


def write_batch(batch_df, batch_id):

    rows = batch_df.collect()

    if not rows:
        return

    conn = psycopg2.connect(
        host=os.getenv(
            "DB_HOST",
            "localhost"
        ),
        port=os.getenv(
            "DB_PORT",
            "5432"
        ),
        database=os.getenv(
            "DB_NAME",
            "carboniq"
        ),
        user=os.getenv(
            "DB_USER",
            "postgres"
        ),
        password=os.getenv(
            "DB_PASSWORD",
            ""
        )
    )

    try:

        with conn.cursor() as cur:

            for row in rows:

                cur.execute(
                    """
                    INSERT INTO transactions
                    (
                        transaction_id,
                        tx_hash,
                        project_name,
                        blockchain,
                        buyer,
                        credits,
                        price_usd,
                        co2e_tons,
                        status,
                        created_at,
                        source
                    )
                    VALUES
                    (
                        %s,%s,%s,%s,%s,
                        %s,%s,%s,%s,%s,%s
                    )
                    ON CONFLICT
                    (transaction_id)
                    DO NOTHING
                    """,
                    (
                        row.transaction_id,
                        row.tx_hash,
                        row.project_name,
                        row.blockchain,
                        row.buyer,
                        row.credits or 0,
                        row.price_usd or 0,
                        row.co2e_tons or 0,
                        row.status or "Completed",
                        row.created_at,
                        "Bridge.eco / Kafka / Spark"
                    )
                )

        conn.commit()

    finally:

        conn.close()


query = (
    parsed
    .writeStream
    .foreachBatch(write_batch)
    .outputMode("append")
    .option(
        "checkpointLocation",
        "data/checkpoints/kafka-postgres"
    )
    .trigger(
        processingTime="15 seconds"
    )
    .start()
)


print(
    "CarbonIQ Spark Streaming started."
)

print(
    f"Kafka: {BROKER}"
)

print(
    f"Topic: {TOPIC}"
)


query.awaitTermination()
