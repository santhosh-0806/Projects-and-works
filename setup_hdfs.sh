#!/bin/bash

set -e

echo "Creating CarbonIQ HDFS directories..."

hdfs dfs -mkdir -p /carboniq/raw
hdfs dfs -mkdir -p /carboniq/mapreduce
hdfs dfs -mkdir -p /carboniq/spark
hdfs dfs -mkdir -p /carboniq/checkpoints

echo ""
echo "HDFS:"
hdfs dfs -ls /carboniq
