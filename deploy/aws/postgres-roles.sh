#!/usr/bin/env bash
# Sourced by the PostgreSQL image when initializing an empty volume.
# Keep the credential out of process arguments and SQL logging output.
psql --set ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<'SQL'
\getenv runtime_password APP_DB_PASSWORD
SET log_min_error_statement = 'panic';
CREATE ROLE changeguard_app LOGIN PASSWORD :'runtime_password';
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT CONNECT ON DATABASE changeguard TO changeguard_app;
GRANT USAGE ON SCHEMA public TO changeguard_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO changeguard_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO changeguard_app;
SQL
