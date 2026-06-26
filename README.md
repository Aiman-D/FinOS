# FinOS

FinOS is an autonomous multi-agent financial operating system for Indian retail investors.

## Current Scope

Phase 1, Steps 1-2 scaffold the AWS foundation and database schemas:

- VPC and security groups
- Redshift Serverless namespace and workgroup
- RDS PostgreSQL for future pgvector memory
- S3 audit bucket
- SNS topic for web push fanout
- Secrets Manager secrets for warehouse, memory database, Twilio, and JWT signing
- Lambda agent runner foundation
- EventBridge bus and nightly foundation rule
- IAM roles and least-privilege grants between these resources
- Redshift warehouse migration scripts
- RDS PostgreSQL pgvector memory migration scripts
- Deterministic mock Indian financial data seeder for one test user
- Typed NSE quote client and Redshift holdings price updater

## Commands

```bash
npm install
npm run build
npm run synth
python3 scripts/seed_mock_data.py
PYTHONPATH=src python3 scripts/update_nse_prices.py --user-id 11111111-1111-4111-8111-111111111111 --symbols HDFCBANK RELIANCE --dry-run
```
