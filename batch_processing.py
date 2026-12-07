from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    count,
    sum as spark_sum,
    avg,
    coalesce,
    lit
)
from pyspark.sql.types import (
    DoubleType
)

import os


spark = (
    SparkSession.builder
    .appName("CarbonIQ-Historical-Batch")
    .getOrCreate()
)


HDFS = os.getenv(
    "HDFS_NAMENODE",
    "hdfs://localhost:9000"
)

INPUT = (
    HDFS +
    "/carboniq/raw/carbon_transactions.csv"
)

OUTPUT = (
    HDFS +
    "/carboniq/spark/blockchain_summary"
)


print("Reading historical data from:")
print(INPUT)


df = (
    spark.read
    .option("header", True)
    .option("inferSchema", True)
    .csv(INPUT)
)


df = df.withColumn(
    "credits",
    df["credits"].cast(DoubleType())
)


df = df.withColumn(
    "price_usd",
    df["price_usd"].cast(DoubleType())
)


summary = (
    df.groupBy("blockchain")
    .agg(
        count("*").alias("transaction_count"),
        spark_sum("credits").alias("total_credits"),
        spark_sum("price_usd").alias("total_value"),
        avg("price_usd").alias("average_value")
    )
    .orderBy(
        "total_credits",
        ascending=False
    )
)


print("===== SPARK BATCH RESULT =====")

summary.show(
    truncate=False
)


summary.write \
    .mode("overwrite") \
    .option("header", True) \
    .csv(OUTPUT)


print(
    f"Spark output written to {OUTPUT}"
)


spark.stop()
