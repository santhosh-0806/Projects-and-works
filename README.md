# CarbonIQ Tableau Dashboard

Connect Tableau Desktop to PostgreSQL.

Database:
carboniq

Host:
localhost

Port:
5432

Recommended tables:

transactions
projects
carbon_analytics

Recommended Tableau dashboards:

1. Carbon Market Overview
2. Blockchain Performance
3. Project Performance
4. Carbon Credit Trend
5. CO2 Impact
6. Transaction Status
7. Near-Real-Time Analytics

Recommended dimensions:

blockchain
project_name
buyer
status
credit_class
vintage_year
created_at

Recommended measures:

SUM(credits)
SUM(price_usd)
SUM(co2e_tons)
COUNT(transaction_id)
AVG(price_usd)
