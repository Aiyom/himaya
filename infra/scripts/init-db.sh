#!/bin/bash
set -e

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    DO \$\$
    BEGIN
        IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'himaya_app') THEN
            CREATE ROLE himaya_app WITH LOGIN PASSWORD '${POSTGRES_PASSWORD:-himaya_dev}';
        END IF;
    END
    \$\$;

    GRANT CONNECT ON DATABASE himaya TO himaya_app;
    GRANT USAGE ON SCHEMA public TO himaya_app;
    GRANT CREATE ON DATABASE himaya TO himaya_app;

    ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO himaya_app;
    ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO himaya_app;
EOSQL
