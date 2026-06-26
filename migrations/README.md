# FinOS Database Migrations

Phase 1, Step 2 defines the warehouse and memory schemas.

## Layout

- `redshift/0001_initial_warehouse.sql` creates the FinOS warehouse schema and tables.
- `rds/0001_initial_memory.sql` creates the pgvector-backed memory schema.

## Apply Order

1. Apply the Redshift migration to the `finos` Redshift database.
2. Apply the RDS migration to the `finos_memory` PostgreSQL database.

These migrations intentionally contain schema only. Mock data seeding starts in Phase 1, Step 3.
