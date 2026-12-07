#!/bin/bash

set -e

echo "Creating CarbonIQ database..."

createdb carboniq 2>/dev/null || true

psql carboniq < database/schema.sql

echo ""
echo "Database ready."
