# AI Wallet — Step 2: local Docker development

This configuration packages the existing FastAPI backend, frontend and
Tesseract OCR into a Linux container. It does not change the application
code, database schema or API provider guardrails. It is not a public
deployment.

## Windows prerequisites

Install and start Docker Desktop with its Linux/WSL 2 backend:
https://docs.docker.com/desktop/setup/install/windows-install/

Open PowerShell in the existing project. Verify Docker Engine is running:

```powershell
cd "C:\Users\Bhara\OneDrive\Desktop\ET Ai"
docker version
docker compose version
```

## Build and run

1. Stop the existing Python server (Ctrl+C). Do not run both servers at once.
2. Back up the existing data/ folder privately, including wallet.sqlite3.
   Do not store or commit the backup to Git.
3. Keep the existing .env file, and ensure data/ exists. The Docker
   configuration reads the local .env at runtime, not during image build.
   Never paste secrets into terminal output or commit them.
4. Run:

```powershell
New-Item -ItemType Directory -Force data | Out-Null
docker compose up --build -d
docker compose ps
docker compose logs --tail 50 wallet
```

Open http://127.0.0.1:8765. The API health endpoint is
http://127.0.0.1:8765/api/health. Docs are at http://127.0.0.1:8765/docs.

Sign in with your existing account, confirm that existing expenses and
budgets appear, and scan a test receipt. Docker uses its own Linux Tesseract
installation; the Windows TESSERACT_CMD is overridden in Compose. The
original nrouter model, endpoint and key are used from .env. OCR is local
to the container; only approved, masked text is sent to nrouter for AI
analysis. Verify AI results against the receipt.

## Storage and privacy

The bind mount maps the existing Windows data/ directory to /app/data.
Stopping or rebuilding the container does not erase that directory.
Keep your database backed up; the OneDrive project may be synced to
Microsoft's cloud, including files ignored by Git. Avoid concurrent
access by the native Python server and the container. If file sharing
or SQLite locking fails, stop the container; do not delete the original
database. We can move it safely to a Docker-managed volume or another
local folder later.

The container runs as a non-root user. Only port 8765 on host loopback
is published, and FastAPI retains its local Host/Origin checks. Do not
change the mapping to a public host or use this configuration on a
public server yet. Production HTTPS, database, access controls, secrets
and hardening remain later steps. Environment variables are visible
to users with Docker administration access. Do not share docker inspect
or full docker compose config output; those may expose credentials.

## Useful commands

```powershell
docker compose ps
docker compose logs --tail 50 wallet
docker compose exec wallet tesseract --version
docker compose down
```

After a source change:

```powershell
docker compose up --build -d
```

## Publish the Docker configuration

After verifying the setup, stage only these four new files:

```powershell
git add Dockerfile compose.yaml .dockerignore DOCKER.md
git status
git commit -m "Containerize AI Wallet with Docker and Tesseract"
git push origin main
```

The .dockerignore allowlist prevents the API key, SQLite database, backups
and Git history entering the build context. Keep your existing .gitignore
rules and verify that .env and data/ are not staged.
