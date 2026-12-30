# Hetzner VPS Deployment Guide

## Context

turtle-backtest runs locally today. This guide covers moving it to a Hetzner VPS so the database and scheduled jobs persist without a local machine.

**Services required:**

- PostgreSQL 17 (primary data store, ~1–2GB of OHLCV data)
- Python 3.14 runtime with `uv`
- Outbound HTTPS to `eodhd.com` for data downloads
- Scheduled data downloads (Mon-Sat incremental history, Sunday full refresh)

---

## Decision Points

### 1. Server Size

| Option | Specs | Cost ~EUR/mo | Notes |
| -------- | ------- | ------------- | ------- |
| CX22 | 2 vCPU, 4GB RAM, 40GB SSD | ~4.35 | Minimum viable — tight under load |
| **CX32** | **4 vCPU, 8GB RAM, 80GB SSD** | **~8.35** | **Recommended** |
| CAX21 (ARM) | 2 vCPU, 4GB RAM, 40GB SSD | ~4.35 | Cheaper ARM; psycopg binary wheels may need rebuilding |

**Recommended: CX32** — research studies load millions of daily bars; 4GB RAM is tight.

### 2. PostgreSQL Deployment

| Option | Pros | Cons |
| -------- | ------ | ------ |
| **Native PostgreSQL 17** | Best perf, no Docker overhead, systemd-native | Manual install steps |
| Docker Compose (same as local) | Identical to dev, easy config | Docker overhead |
| Hetzner Managed Databases | Automated backups, HA | ~€20+/mo, overkill for solo use |

**Recommended: Native PostgreSQL 17.** Alternative: keep Docker Compose if you prefer parity with local — zero behaviour difference.

### 3. Scheduled Tasks

| Option | Pros | Cons |
| -------- | ------ | ------ |
| **systemd timers** | Native, journald logging, retry logic | Slightly more setup than cron |
| cron | Simple, universal | No built-in failure notifications |
| GitHub Actions scheduled | Runs on GitHub infra | Needs self-hosted runner or SSH deploy action |

**Recommended: systemd timers** — pairs with `journalctl` for log review.

### 4. Secrets Management

| Option | Pros | Cons |
|--------|------|------|
| `.env` file (chmod 600) | Simple, existing pattern | Plaintext on disk |
| **systemd EnvironmentFile** | Per-service, not in project directory | Slightly more config |

**Recommended: systemd EnvironmentFile** at `/etc/turtle-backtest/secrets.env` (chmod 600, owned by app user).

### 5. Data Migration (local → VPS)

| Option | Pros | Cons |
| -------- | ------ | ------ |
| pg_dump → pg_restore | Fast, exact copy | Requires local DB to be running |
| **Re-download from EODHD** | Clean slate | Uses API quota, slow for large datasets |
| rsync data directory | Raw copy | Risky if PostgreSQL minor versions differ |

**Recommended**: Re-download from EODHD

### 6. Backups

| Option | Pros | Cons |
|--------|------|------|
| **pg_dump → Hetzner Storage Box** | DB-level, separate from the VPS, 1TB for ~€3.20/mo | Needs `rclone` setup |
| pg_dump → Hetzner Object Storage | Same, S3-compatible | ~€6.49/mo base price however little is stored |
| Hetzner Server Snapshots | Whole-server, one click | ~€0.01/GB/mo |

**Recommended: Daily pg_dump → Hetzner Storage Box** (BX11, excl. VAT). Weekly Hetzner Server Snapshots as a safety net.

### 7. Code Deployment

| Option | Pros | Cons |
|--------|------|------|
| **git pull** | Simple, version-controlled | Manual pull after each push |
| GitHub Actions CD (SSH deploy) | Automated | More setup |

**Recommended: git pull** for now. Add GitHub Actions CD later if needed.

---

## Estimated Costs (EUR/mo)

| Item | Cost |
| ------ | ------ |
| CX32 VPS | ~8.35 |
| Hetzner Storage Box BX11 (1TB) | ~3.20 |
| Server Snapshots (weekly) | ~0.50 |
| **Total** | **~12/mo** |

---

## Implementation

### Phase 1: VPS Provisioning

1. Create a **CX32** server in Hetzner Cloud — **Ubuntu 24.04 LTS**
2. Add your SSH public key during creation
3. Assign a Hetzner Firewall:
   - Allow TCP 22 (SSH) from your IP only
   - Block all else inbound
4. (Optional) Install Tailscale:

   ```bash
   curl -fsSL https://tailscale.com/install.sh | sh
   tailscale up
   ```

### Phase 2: Server Setup

```bash
# As root — create app user
adduser turtle
usermod -aG sudo turtle

# Switch to turtle user for the rest
su - turtle

# Install uv and Python 3.14
curl -LsSf https://astral.sh/uv/install.sh | sh
uv python install 3.14

# Install PostgreSQL 17
sudo apt install -y curl ca-certificates
sudo install -d /usr/share/postgresql-common/pgdg
sudo curl -o /usr/share/postgresql-common/pgdg/apt.postgresql.org.asc --fail https://www.postgresql.org/media/keys/ACCC4CF8.asc
sudo sh -c 'echo "deb [signed-by=/usr/share/postgresql-common/pgdg/apt.postgresql.org.asc] https://apt.postgresql.org/pub/repos/apt $(lsb_release -cs)-pgdg main" > /etc/apt/sources.list.d/pgdg.list'
sudo apt update
sudo apt install -y postgresql-17
sudo systemctl enable --now postgresql

# Clone the repo
git clone https://github.com/jaaknt/turtle-backtest.git ~/turtle-backtest
cd ~/turtle-backtest


# Run the init script manually (docker-compose is not involved on VPS)
export POSTGRES_USER=postgres
export POSTGRES_DB=postgres
export POSTGRES_PASSWORD=<postgres_password>
export DB_ALEMBIC_PASSWORD=<alembic_password>
export DB_APP_PASSWORD=<app_password>
# `claude` is the SELECT-only role, and its one remaining consumer is the read-only sources of the
# DBHub MCP server (.claude/dbhub.toml; its read/write sources connect as app_user). The
# application and scripts/update-local-db.sh both connect as app_user, so this password is needed
# at provisioning time only and is deliberately absent from secrets.env below.
export DB_CLAUDE_PASSWORD=<claude_password>
# `turtle_web` is the read-only role the turtle-web dashboard connects as (turtle-web's docs/specs/web.md, Step 0).
# Like DB_CLAUDE_PASSWORD it is needed here at provisioning time; the dashboard reads it from its
# own ~/.config/turtle-web/secrets.env, not from turtle-backtest's.
export DB_WEB_PASSWORD=<web_password>
sudo -E -u postgres bash ./db/init.sh

# Set user postgres password <optonal>
sudo -u postgres psql
\password postgres
<postgres_password>
```

#### Add the `turtle_web` role to an existing database

`init.sh` only runs when the database is first created. A database provisioned before
`turtle_web` existed (the VPS, or a local Docker volume) needs the role added once, by hand. It
mirrors the `turtle_web` block in `db/init.sh`. Run it as `postgres`, not through the MCP server.
`\getenv` reads the password from the environment, so it never appears in shell history or `ps`.

```bash
read -rs DB_WEB_PASSWORD && export DB_WEB_PASSWORD
# The prompt echoes nothing, so a stray Enter gives an empty password: Postgres would accept it
# and create a role that can never log in. The `test -n` guard skips psql in that case.
test -n "$DB_WEB_PASSWORD" || echo "DB_WEB_PASSWORD is empty, run the read line again" >&2

# VPS (native PostgreSQL):
test -n "$DB_WEB_PASSWORD" && sudo --preserve-env=DB_WEB_PASSWORD -u postgres psql -v ON_ERROR_STOP=1 -d trading <<'EOSQL'
\getenv web_password DB_WEB_PASSWORD
CREATE USER turtle_web WITH PASSWORD :'web_password';
GRANT CONNECT ON DATABASE trading TO turtle_web;
GRANT USAGE ON SCHEMA turtle TO turtle_web;
GRANT SELECT ON ALL TABLES IN SCHEMA turtle TO turtle_web;
ALTER DEFAULT PRIVILEGES FOR ROLE alembic IN SCHEMA turtle GRANT SELECT ON TABLES TO turtle_web;
ALTER ROLE turtle_web SET default_transaction_read_only = on;
ALTER ROLE turtle_web SET statement_timeout = '10s';
ALTER ROLE turtle_web SET idle_in_transaction_session_timeout = '30s';
ALTER ROLE turtle_web SET jit = off;
EOSQL

# Local Docker: same heredoc, with the psql line replaced by
#   test -n "$DB_WEB_PASSWORD" && docker exec -i -e DB_WEB_PASSWORD turtledb psql -v ON_ERROR_STOP=1 -U postgres -d trading <<'EOSQL'
```

Verify as `turtle_web`. This applies equally to a fresh `init.sh` install. Each INSERT runs
inside a transaction that is rolled back, so even a misconfigured role cannot write a row. The
comments give the expected output:

```bash
PGPASSWORD="$DB_WEB_PASSWORD" psql -h localhost -U turtle_web -d trading <<'EOSQL'
-- 1. reads work: a row count
SELECT count(*) FROM turtle.signal;
-- 2. the guard rails are set: on | 10s | 30s | off
SELECT current_setting('default_transaction_read_only'), current_setting('statement_timeout'),
       current_setting('idle_in_transaction_session_timeout'), current_setting('jit');
-- 3. the session default rejects a write: ERROR: cannot execute INSERT in a read-only transaction
BEGIN; INSERT INTO turtle.signal DEFAULT VALUES; ROLLBACK;
-- 4. GRANT SELECT is the real barrier, even with the default overridden:
--    ERROR: permission denied for table signal
BEGIN READ WRITE; INSERT INTO turtle.signal DEFAULT VALUES; ROLLBACK;
EOSQL
```

For local Docker, replace the psql line with
`docker exec -i -e PGPASSWORD="$DB_WEB_PASSWORD" turtledb psql -h localhost -U turtle_web -d trading <<'EOSQL'`.

If check 3 or 4 reports anything other than the expected error, stop: the role is misconfigured.
A NOT NULL violation in particular means the statement got past both barriers.

#### Allow access to database from external the Tailscale IP  

```bash
# Find your Tailscale IP
tailscale ip -4 

# Edit postgresql.conf:
sudo vi /etc/postgresql/17/main/postgresql.conf
listen_addresses = 'localhost,100.x.x.x'   # your tailscale IP

# Edit pg_hba.conf:
sudo vi /etc/postgresql/17/main/pg_hba.conf
host    all    all    100.64.0.0/10    scram-sha-256

# restart database
sudo systemctl restart postgresql

```

### Phase 3: Application Deployment

```bash
# Create secrets file (user-owned, no sudo required)
# ACTIVE_PROFILE is not a secret, but it rides along here because this is the EnvironmentFile
# every unit already loads — which keeps deploy/*.service free of machine-specific settings.
mkdir -p ~/.config/turtle-backtest
tee ~/.config/turtle-backtest/secrets.env <<EOF
DB_APP_PASSWORD=<app_password>
DB_ALEMBIC_PASSWORD=<alembic_password>
EODHD_API_KEY=<api_key>
SEC_USER_AGENT="<name> <email>"
ACTIVE_PROFILE=hetzner
EOF
chmod 600 ~/.config/turtle-backtest/secrets.env

# Load into current shell and install dependencies
set -a && source ~/.config/turtle-backtest/secrets.env && set +a
uv sync
uv run alembic upgrade head

# Allow user services to run without an active login session
loginctl enable-linger turtle
```

No changes to `config/settings.toml` required — the app already reads `DB_APP_PASSWORD` and `EODHD_API_KEY` from environment variables. The VPS runs under `ACTIVE_PROFILE=hetzner`, set in `~/.config/turtle-backtest/secrets.env` (Phase 3) and picked up through the `EnvironmentFile` every unit loads; it keeps the base localhost database, because Postgres runs on this box, and switches job-run logging on. `alembic upgrade head` includes the `turtle.job_runs` table, so every scheduled job records itself from the first run.

For an ad-hoc CLI run on the VPS outside systemd, export the profile yourself — `ACTIVE_PROFILE=hetzner uv run ...` — or the run works but records nothing.

Review recent runs, and the jobs that never finished:

```sql
-- last 20 runs
SELECT name, status, start_at, duration, exit_code, version, error
FROM turtle.job_runs ORDER BY start_at DESC LIMIT 20;

-- orphans: a row still 'running' long after start_at either died (OOM/SIGKILL/power loss) or
-- could not reach the database for its closing update. The row alone cannot tell them apart —
-- a failed close logs "its row stays 'running' and is NOT evidence of a kill" at ERROR.
SELECT id, name, start_at, version, parameters->'cli' AS cli_args
FROM turtle.job_runs
WHERE status = 'running' AND start_at < now() - interval '1 day';
```

Orphans are left in place rather than reaped: the row is the evidence that a job died, and there is no cleanup job.

The weekly download unit runs `download-eodhd-data` three times with different `--data` values, so filter on the argument to tell them apart: `parameters->'cli'->>'data'`.

A job that fails during `Settings.from_toml()` — a missing env var, an unparsable TOML — records no row at all, because the engine that would write it does not exist yet. A missing row means a bootstrap failure; journald is still the only record for that class.

### Phase 4: Data Migration

```bash
# On your LOCAL machine:
pg_dump -h localhost -U postgres trading | gzip > trading_backup.sql.gz
scp trading_backup.sql.gz turtle@<vps-ip>:~/

# On the VPS:
gunzip -c ~/trading_backup.sql.gz | psql -h 127.0.0.1 -U postgres trading
```

Alternatively, skip migration and re-download fresh data from EODHD:

```bash
uv run download-eodhd-data --data exchange
uv run download-eodhd-data --data us_ticker
uv run download-eodhd-data --data company

# set active group that is needed for stocks history download
PGPASSWORD=$DB_APP_PASSWORD psql -h localhost -p 5432 -U app_user -d trading -f db/sql/active_symbol_goup_setup.sql

uv run download-eodhd-data --data history --start-date 2000-01-01
```

### Phase 5: Systemd Services

Unit files live in `deploy/`. Symlink them so updates from `git pull` take effect automatically.

```bash
mkdir -p ~/.config/systemd/user

# Daily EODHD history download (Mon-Sat)
ln -s ~/turtle-backtest/deploy/eodhd-download-daily.service ~/.config/systemd/user/eodhd-download-daily.service
ln -s ~/turtle-backtest/deploy/eodhd-download-daily.timer   ~/.config/systemd/user/eodhd-download-daily.timer

# Weekly EODHD full download: tickers + company + history (Sun)
ln -s ~/turtle-backtest/deploy/eodhd-download-weekly.service ~/.config/systemd/user/eodhd-download-weekly.service
ln -s ~/turtle-backtest/deploy/eodhd-download-weekly.timer   ~/.config/systemd/user/eodhd-download-weekly.timer

# Monthly company snapshot (fires at 01:00 on the 1st; idempotent if re-run)
ln -s ~/turtle-backtest/deploy/snapshot_company.service ~/.config/systemd/user/snapshot_company.service
ln -s ~/turtle-backtest/deploy/snapshot_company.timer   ~/.config/systemd/user/snapshot_company.timer

systemctl --user daemon-reload
systemctl --user enable --now eodhd-download-daily.timer
systemctl --user enable --now eodhd-download-weekly.timer
systemctl --user enable --now snapshot_company.timer
```

Full deploy steps including prerequisites and removal are in the comments at the top of each timer file.

### Phase 6: Backups

**Backup service** (`deploy/turtle-backup.service` + `deploy/turtle-backup.timer`):

Order a Storage Box (BX11 is enough) in the Hetzner Console and enable **SSH support** in its settings. Then connect it on the VPS, as the app user, replacing `uXXXXX` with the box's username:

```bash
sudo apt install -y rclone
BOX=uXXXXX

# A key without a passphrase, because the timer runs unattended. Asks for the box's password once
ssh-keygen -t ed25519 -N '' -f ~/.ssh/storagebox
ssh-keyscan -p 23 $BOX.your-storagebox.de >> ~/.ssh/known_hosts
ssh -p 23 $BOX@$BOX.your-storagebox.de install-ssh-key < ~/.ssh/storagebox.pub

rclone config create hetzner-backup sftp host=$BOX.your-storagebox.de user=$BOX port=23 \
  key_file=~/.ssh/storagebox known_hosts_file=~/.ssh/known_hosts
rclone mkdir hetzner-backup:turtle
rclone lsd hetzner-backup:               # lists turtle
```

`secrets.env` must hold `DB_ALEMBIC_PASSWORD` (Phase 3). Then enable the timer; removal steps are at the top of `deploy/turtle-backup.timer`.

```bash
mkdir -p ~/.config/systemd/user
ln -s ~/turtle-backtest/deploy/turtle-backup.service ~/.config/systemd/user/turtle-backup.service
ln -s ~/turtle-backtest/deploy/turtle-backup.timer   ~/.config/systemd/user/turtle-backup.timer
systemctl --user daemon-reload
systemctl --user enable --now turtle-backup.timer

# Don't wait for 06:00: make the first backup now and check that it arrived
systemctl --user start turtle-backup.service
journalctl --user -u turtle-backup.service -n 20
rclone lsl hetzner-backup:turtle
```

The timer runs `deploy/turtle-backup.sh` every day at 06:00, after the 05:00 download. Copies are about 0.4GB each:

| Copy | Kept | Use |
| ------ | ------ | ------ |
| `daily/trading_YYYYMMDD.dump` | 14 days | Undo a bad download, script or migration noticed soon |
| `monthly/trading_YYYYMM.dump` | 12 months | Go back past an error noticed late; the month's first successful backup |

A backup doesn't detect bad data. The nightly check in Phase 7 does, and it also reports a missing or old backup.

#### Restore

Restore into a separate database, never straight over `trading`, then copy back only what is damaged. Do this once after setup too: a backup that has never been restored is unproven.

```bash
rclone copy hetzner-backup:turtle/daily/trading_20261225.dump /var/tmp/
sudo -u postgres createdb trading_restore
sudo -u postgres pg_restore --exit-on-error -d trading_restore < /var/tmp/trading_20261225.dump

# Compare with production, for example one ticker's row count and date range
for db in trading trading_restore; do
  sudo -u postgres psql -d $db -c "SELECT count(*), min(date), max(date) FROM turtle.daily_bars WHERE symbol = 'AZN.US'"
done

# Put one ticker's history back
sudo -u postgres psql -d trading_restore -c "\copy (SELECT * FROM turtle.daily_bars WHERE symbol = 'AZN.US') TO '/var/tmp/azn.copy'"
sudo -u postgres psql -d trading -v ON_ERROR_STOP=1 --single-transaction \
  -c "DELETE FROM turtle.daily_bars WHERE symbol = 'AZN.US'" \
  -c "\copy turtle.daily_bars FROM '/var/tmp/azn.copy'"

# Clean up
sudo -u postgres dropdb trading_restore
sudo rm /var/tmp/trading_20261225.dump /var/tmp/azn.copy
```

After losing the server, repeat Phase 2 first: `pg_restore` needs the database roles that `db/init.sh` creates. Then restore into the empty `trading` database; `--clean` replaces the `turtle` schema that `init.sh` has already created:

```bash
sudo -u postgres pg_restore --clean --if-exists --exit-on-error -d trading < /var/tmp/trading_20261225.dump
```

### Phase 7: Nightly data check

`check-data` runs at 06:30 and reports suspicious prices, a failed download and an old backup. What it checks is described in [scripts.md](scripts.md#check-data).

```bash
ln -s ~/turtle-backtest/deploy/check-data.service ~/.config/systemd/user/check-data.service
ln -s ~/turtle-backtest/deploy/check-data.timer   ~/.config/systemd/user/check-data.timer
systemctl --user daemon-reload
systemctl --user enable --now check-data.timer

# Run it once now and read the findings
systemctl --user start check-data.service
journalctl --user -u check-data.service -n 20 --no-pager
```

It sends no messages. `systemctl --user --failed` lists it after a night with a problem, and `turtle.job_runs` keeps the findings.

---

## Verification

```bash
# 1. Confirm signals generate correctly
uv run signal-runner --start-date 2024-01-01 --end-date 2024-01-02

# 2. Confirm portfolio backtest runs end-to-end
uv run portfolio-runner --start-date 2024-01-01 --end-date 2024-01-31

# 3. Check timers are registered
systemctl --user list-timers eodhd-download-daily.timer eodhd-download-weekly.timer snapshot_company.timer

# 4. Review logs after first timer runs
journalctl --user -u eodhd-download-daily.service
journalctl --user -u eodhd-download-weekly.service
journalctl --user -u snapshot_company.service
```
