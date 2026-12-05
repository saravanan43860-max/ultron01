# Production deployment preparation

## Hosting model and limitations

The checked-in deployment target is Docker Compose: PostgreSQL (`pgvector/pgvector:pg16`), the FastAPI backend,
and the Next.js frontend. No cloud provider, domain, TLS terminator, secret manager, or production storage service
is configured by this repository. This guide describes a single-host Compose deployment behind a separately managed
HTTPS reverse proxy; it does not deploy or publish the application.

Production-mode settings are validated when the backend loads its settings. Startup requires:

- `APP_ENV=production`
- `API_ADMIN_KEY` with at least 32 non-whitespace characters
- `CORS_ORIGINS` explicitly set to one or more HTTPS web origins (JSON array; no wildcard or localhost origins)
- `DATABASE_URL` using `postgresql+asyncpg`, with a host and database

The Compose database URL is assembled from `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `POSTGRES_DB`. Use a
URL-safe generated password (hexadecimal is suitable) because the Compose file interpolates it into the URL.
The database is not published to a host port. The backend and frontend ports are published for a host reverse
proxy; terminate TLS at that proxy and restrict direct access with the host firewall.

`WEBSITE_WORKSPACE_ROOT` controls generated-file storage. In Compose, `/app/storage` is a named persistent volume
mounted at the backend's `./storage` path. Back up both the PostgreSQL volume and this storage volume. `STORAGE_DIR`
is present in the environment template but is not currently used by backend code.

## Required and optional environment variables

Required in production:

| Variable | Purpose |
|---|---|
| `APP_ENV` | Enables production validation and project-token authorization |
| `API_ADMIN_KEY` | Administrator bearer credential; keep in a secret manager |
| `CORS_ORIGINS` | Explicit HTTPS frontend origin(s), JSON array |
| `POSTGRES_USER` | PostgreSQL role used by Compose |
| `POSTGRES_PASSWORD` | PostgreSQL password used by Compose |
| `POSTGRES_DB` | PostgreSQL database used by Compose |
| `DATABASE_URL` | Async PostgreSQL URL; Compose derives it from the three PostgreSQL variables |

Configure `LLM_PROVIDER`, `LLM_API_KEY`, and `LLM_MODEL` for chat (Ollama does not require `LLM_API_KEY`). Configure
`IMAGE_PROVIDER`, `IMAGE_API_KEY`, and `IMAGE_MODEL` only if image generation is needed. `BACKEND_URL` is a
server-side frontend setting; Compose supplies the internal backend URL. Do not put provider or administrator
credentials in frontend build arguments or browser-visible variables.

## Build and start

1. Select a single-host Docker Compose environment and configure a TLS reverse proxy, DNS, firewall, backups, and
   persistent-volume monitoring.
2. Obtain `API_ADMIN_KEY` and PostgreSQL credentials from the deployment secret manager. Do not commit a populated
   `.env`; `.env*` files are excluded except `.env.example`.
3. Create the runtime `.env` from `.env.example`, set the required values above, set `APP_ENV=production`, and
   replace the development CORS origin with the deployed HTTPS frontend origin(s).
4. Build the images and start only the database. The frontend backend rewrite URL is
   baked into the Next.js standalone build; Compose sets the build argument to the
   backend's internal service address:

   ```sh
   docker compose build
   docker compose up -d db
   ```

5. **Pre-deployment migration gate:** verify the latest backup and its restore test before applying any migration.
   In particular, do not apply `f3c8b19d6a24` (project browser sessions) until the backup is complete, integrity
   checked, encrypted/off-host copy confirmed, and restoration into an isolated disposable database has been verified.
   Record the backup timestamp, checksum, source revision, and restore-test result in the operational change record.

6. Apply migrations as a one-off, controlled operation before starting the backend:

   ```sh
   docker compose run --rm backend alembic upgrade head
   ```

   Confirm the deployed database revision:

   ```sh
   docker compose run --rm backend alembic current --verbose
   ```

   Do not run this against production until backups and a migration/rollback procedure are in place. The current
   expected head for this source is `f3c8b19d6a24`, which adds the server-side project browser session table.

7. Start the application:

   ```sh
   docker compose up -d backend frontend
   docker compose ps
   ```

   Backend startup no longer runs migrations automatically. Backend readiness reports HTTP 503 when the database
   check fails; Compose waits for backend health before starting the frontend.

## Dependency locks and reproducible builds

`backend/requirements.txt` remains the human-maintained set of supported minimum constraints. `backend/requirements.lock`
pins the complete Python 3.12 dependency resolution and includes package hashes; the backend image installs it with
pip hash enforcement. `frontend/package.json` retains its semver ranges, while `frontend/package-lock.json` pins the
resolved npm tree; the frontend image uses `npm ci`. Both Dockerfiles and the Compose PostgreSQL service pin
multi-platform base images by version and registry digest. Lock updates are intentional dependency updates and should
be reviewed before merge.

To update the Python resolution using uv without changing the base constraints:

```sh
cd backend
uv pip compile requirements.txt --universal --python-version 3.12 --generate-hashes --output-file requirements.lock
```

To update the frontend resolution:

```sh
cd frontend
npm install --package-lock-only --ignore-scripts
npm run check:lock
npm ci
npm run typecheck
npm run build
```

To check Python pins and hashes, run `python -m pytest -q tests/test_dependency_lock.py` and
`python -m pip install --dry-run --require-hashes -r requirements.lock` with Python 3.12. Rebuild from a clean
checkout with `docker compose build --no-cache`. Review lockfile diffs and the versions pinned before updating the
images; do not replace digest references with mutable tags.

## Smoke checks

After the reverse proxy is configured:

1. Request `GET /api/health`; require HTTP 200 and `"database": true`. The response does not include secret values.
2. Request `GET /api/projects` without authorization; production must return HTTP 401.
3. Use the administrator bearer credential to create a project; securely retain the one-time `access_token`.
4. Use that project's token for a project-scoped endpoint; verify an unrelated project's token is rejected.
5. Load the frontend through HTTPS and verify the deployed origin matches the configured CORS policy.

No deployment was performed as part of this stage.

## Database backup, restore, and monitoring

### Backup scope and prerequisites

The Compose PostgreSQL data is in the named `pgdata` volume. Generated workspace files are in the separate
`ultron-storage` volume; a database dump alone does not back up these files. Back up both data sets under one
documented recovery point. Before capturing them, stop application writes (the example below stops the backend),
then resume the backend after the database and storage snapshots are complete. This causes a short application
write interruption. PostgreSQL remains running while `pg_dump` takes a transactionally consistent logical dump.

Use an access-controlled host directory on encrypted storage with restricted permissions. The following examples
are for Bash on the Compose host; run them from the repository root with the intended Compose environment configured.
They do not put database passwords on command lines or print them. Keep backup artifacts outside the source tree;
`/backups/` and common dump extensions are excluded from Git.

```bash
set -euo pipefail
umask 077
backup_dir="${HOME}/ultron-backups"
mkdir -p "$backup_dir"
chmod 700 "$backup_dir"
stamp="$(date -u +%Y%m%dT%H%M%SZ)"
db_backup="${backup_dir}/ultron-${stamp}.dump"
storage_backup="${backup_dir}/ultron-storage-${stamp}.tar.gz"
test ! -e "$db_backup" && test ! -e "$storage_backup"

docker compose stop backend
restart_backend() { docker compose start backend; }
trap restart_backend EXIT

docker compose exec -T db sh -ec \
  'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --format=custom' \
  > "$db_backup"
test -s "$db_backup"
docker compose exec -T db pg_restore --list < "$db_backup" > /dev/null

docker compose run --rm --no-deps backend \
  tar -czf - -C /app/storage . > "$storage_backup"
test -s "$storage_backup"
tar -tzf "$storage_backup" > /dev/null

sha256sum "$db_backup" "$storage_backup"
docker compose start backend
trap - EXIT
```

Treat the database and storage archives as sensitive. Encrypt copies with the approved encryption tool before
off-host transfer; restrict access and enable storage-side encryption. Keep decryption keys separate in the approved
secret manager/key escrow, not beside the archive. Verify checksums again after transfer. Alert on command failures,
missing/empty files, checksum mismatch, archive verification failure, missed schedules, stale last-success timestamp,
and failed restore drills. Keep an immutable/off-host copy where available.

Set and review retention according to recovery-point and legal requirements. An example starting policy is 7 daily,
4 weekly, and 12 monthly restore points, subject to approved policy and capacity. Monitor free bytes/inodes on the
host and usage trends for PostgreSQL, workspace, and backup storage volumes.

### Restore drill in an isolated disposable Compose project

Use only a synthetic or approved sanitized backup for a drill. Do not restore sensitive production data into a shared
development database. The distinct Compose project name below creates a separate PostgreSQL container and named
volume. Confirm the project name is unique and the target is disposable before proceeding. The commands below do
not drop a database or remove a volume.

```bash
set -euo pipefail
db_backup="/secure/path/to/synthetic-ultron.dump"
test -s "$db_backup"
docker compose -p ultron-restore-drill up -d db
docker compose -p ultron-restore-drill exec -T db sh -ec \
  'createdb -U "$POSTGRES_USER" ultron_restore_verify'
docker compose -p ultron-restore-drill exec -T db sh -ec \
  'pg_restore -U "$POSTGRES_USER" -d ultron_restore_verify --no-owner --no-privileges' \
  < "$db_backup"
```

Verify the restored schema and recorded Alembic revision:

```bash
docker compose -p ultron-restore-drill exec -T db sh -ec \
  'psql -U "$POSTGRES_USER" -d ultron_restore_verify -v ON_ERROR_STOP=1 -c "\
  SELECT table_name FROM information_schema.tables \
  WHERE table_schema = '\''public'\'' AND table_name IN \
  ('\''projects'\'','\''conversations'\'','\''messages'\'','\''memories'\'','\''artifacts'\'','\''artifact_versions'\'','\''project_sessions'\'') \
  ORDER BY table_name;"'
docker compose -p ultron-restore-drill exec -T db sh -ec \
  'psql -U "$POSTGRES_USER" -d ultron_restore_verify -v ON_ERROR_STOP=1 -c "SELECT version_num FROM alembic_version;"'
```

Compare the restored revision with the source revision recorded at backup time. The configured development database
in this checkout is at `e1b7a4c93d20`; current source head is `f3c8b19d6a24`. In this isolated drill only, apply
source migrations and verify the disposable target reaches the current head:

```bash
docker compose -p ultron-restore-drill run --rm backend sh -ec \
  'export DATABASE_URL="postgresql+asyncpg://${POSTGRES_USER}:${POSTGRES_PASSWORD}@db:5432/ultron_restore_verify"; alembic upgrade head; alembic current --verbose'
```

For an application health check against the restored copy, start a separate backend instance configured to use this
disposable database on a non-production port; require `GET /api/health` to return HTTP 200 and `"database": true`.
Do not point the normal deployment backend at the drill database. Verify a small, approved synthetic record set and
workspace archive contents when included. Record drill date, source checksum/revision, tables checked, migration
revision before/after, health result, and elapsed restore time. Keep isolated drill resources until an operator
reviews and explicitly cleans them up under the disposable-environment policy.

### Monitoring and alerting

- **Database availability:** monitor the Compose PostgreSQL `pg_isready` health status, restarts, connection
  saturation, query latency, and storage capacity. `GET /api/health` is the application database readiness check;
  it returns HTTP 503 and `"degraded"` if the database is unavailable or the bounded check times out.
- **Application errors:** collect backend/frontend logs in the approved logging system; alert on sustained HTTP 5xx,
  provider failures, process restarts, and elevated request latency. Keep credentials and sensitive request content
  out of logs and alert payloads.
- **Backup jobs:** alert on non-zero exit, archive/checksum verification failure, absent/stale last-success marker,
  and off-host transfer failure. Perform periodic restore drills; a successful dump alone does not prove recovery.
- **Disk and persistent storage:** monitor host free bytes/inodes and capacity/usage trends for `pgdata`,
  `ultron-storage`, and the backup destination. Alert before exhaustion with time for approved capacity or retention
  actions.

The backup/restore procedure was not executed in this environment: the Docker daemon and PostgreSQL client tools are
unavailable. Do not treat these commands as a completed backup or a successful restore.
