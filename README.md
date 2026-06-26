# FinOS

FinOS is an autonomous multi-agent financial operating system for Indian retail investors.

## Deployment & Beta Onboarding (Phase 5)
FinOS has been fully implemented with its 5 core agents, the Redshift/RDS data pipeline, the React Frontend, the Push Layer (WhatsApp/SES), and the Evals CI/CD gate.

### Beta Onboarding Checklist
1. **Infrastructure**: Deploy the CDK stack in AWS.
2. **Environment Variables**: Populate `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `SES_REGION`, and your database URLs in AWS Secrets Manager.
3. **Frontend**: The React app should be hosted on AWS Amplify or Vercel. Connect it to the FastAPI backend URL.
4. **Initial Data Load**: Run the seeder scripts to populate `accounts`, `holdings`, `goals`, etc. for the beta users.
5. **Observability**: Monitor the LangSmith traces and the `agent_runs` table in Redshift to continuously improve the agents' factual accuracy!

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
