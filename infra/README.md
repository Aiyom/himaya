# Himaya local stack

From the repository root:

```bash
cp infra/.env.example infra/.env
docker compose --env-file infra/.env -f infra/docker-compose.yml up --build -d
```

The application is available at <http://localhost:3000>, the API at
<http://localhost:8000>, and development API documentation at
<http://localhost:8000/docs>. Database migrations run automatically before the
backend starts.

Useful commands:

```bash
docker compose --env-file infra/.env -f infra/docker-compose.yml ps
docker compose --env-file infra/.env -f infra/docker-compose.yml logs -f
docker compose --env-file infra/.env -f infra/docker-compose.yml down
```

To remove local database and Redis data as well, use `down -v` intentionally.

## Platform administrator

Create or rotate the internal administrator account after migrations have run:

```bash
docker compose --env-file infra/.env -f infra/docker-compose.yml exec backend \
  python scripts/create_platform_admin.py \
  --email admin@example.com \
  --password 'replace-with-a-strong-password' \
  --name 'Platform Administrator'
```

The command is idempotent. Platform administrators can access `/admin` and view
aggregated client-company metadata. Client accounts cannot access these endpoints
and remain restricted to their own tenant.

## Continuous local agents

After adding the three agent keys and database passwords to `infra/.env`, start
the hardened background agents with the `agents` profile:

```bash
docker compose --env-file infra/.env -f infra/docker-compose.yml \
  --profile agents up --build -d
```

Each agent performs a discovery and compliance audit immediately at startup,
repeats the full cycle according to `AGENT_SCAN_SCHEDULE`, and sends heartbeat
metrics every `AGENT_MONITOR_INTERVAL` seconds. Agents are read-only and never
perform remediation without a separate approval workflow.

Remediation execution remains disabled unless the matching
`*_REMEDIATION_DB_USER` and `*_REMEDIATION_DB_PASSWORD` values are configured.
The agent still submits dry-run proposals for approval; high-risk approvals
require MFA and no raw customer data is included.
