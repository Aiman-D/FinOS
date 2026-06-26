# FinOS Mock Data

Phase 1, Step 3 adds a deterministic Indian retail investor dataset for one test user.

## Generate

```bash
python3 scripts/seed_mock_data.py
```

Generated CSV files are written to `data/mock/` and match the Redshift tables created in `migrations/redshift/0001_initial_warehouse.sql`.

The seed data is intentionally file-based at this phase. Loading into Redshift is wired after deployment credentials and migration execution are available.
