#!/bin/bash

set -e

PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"

HDFS_INPUT="/carboniq/raw/carbon_transactions.csv"
HDFS_OUTPUT="/carboniq/mapreduce/blockchain_credits"

STREAMING_JAR=$(find "$HADOOP_HOME/share/hadoop/tools/lib" \
    -name "hadoop-streaming-*.jar" \
    | head -1)

if [ -z "$STREAMING_JAR" ]; then
    echo "Hadoop Streaming JAR not found."
    exit 1
fi

echo "Removing previous output..."

hdfs dfs -rm -r -f "$HDFS_OUTPUT" >/dev/null 2>&1 || true

echo "Running Hadoop MapReduce..."

hadoop jar "$STREAMING_JAR" \
    -input "$HDFS_INPUT" \
    -output "$HDFS_OUTPUT" \
    -mapper "$PROJECT_ROOT/hadoop/mapper.py" \
    -reducer "$PROJECT_ROOT/hadoop/reducer.py" \
    -file "$PROJECT_ROOT/hadoop/mapper.py" \
    -file "$PROJECT_ROOT/hadoop/reducer.py"

echo ""
echo "===== MAPREDUCE RESULT ====="

hdfs dfs -cat "$HDFS_OUTPUT/part-00000"
