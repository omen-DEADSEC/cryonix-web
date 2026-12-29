# Cryonix Web

AI-based glacial lake monitoring, evacuation planning and alert delivery for Northern Pakistan.

| Part | Folder | Technology | Local address |
|---|---|---|---|
| Web app | `frontend/` | React 19 + Vite (JavaScript), Oxlint, Prettier | http://localhost:5173 |
| Backend API | `backend/` | Django + Django REST Framework + GeoDjango | http://localhost:8000 |
| Model serving | `model-service/` | FastAPI | http://localhost:8001/docs |
| Database | Docker | PostgreSQL 18 + PostGIS 3.6 | localhost:5432 |
| Job queue | Docker | Redis (for Celery) | localhost:6379 |
| Deployment | `infra/` | Docker, Jenkins, AWS (later) | – |

Team rules: [docs/branching.md](docs/branching.md) and [docs/conventions.md](docs/conventions.md).

---

## 1. One-time setup on your computer (Windows)

Install the tools (PowerShell):

```powershell
winget install Git.Git
winget install OpenJS.NodeJS.LTS
winget install Python.Python.3.12
winget install Docker.DockerDesktop
winget install Microsoft.VisualStudioCode
wsl --install          # restart the PC afterwards
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Open Docker Desktop and wait for "Engine running". In Settings → General, turn on
"Start Docker Desktop when you sign in". Check: `docker run hello-world`.

Git identity:

```powershell
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
git config --global init.defaultBranch main
git config --global core.autocrlf true
```

## 2. Get the code

```powershell
git clone https://github.com/<owner>/cryonix-web.git
cd cryonix-web
git switch develop
copy .env.example .env
```

## 3. Start backend, model service, database and Redis

```powershell
docker compose up --build
```

The first build takes a few minutes. Leave this window open; logs from all services appear here.
In a second PowerShell window:

```powershell
docker compose exec backend python manage.py migrate
docker compose exec backend python manage.py createsuperuser
```

Check:
- http://localhost:8000/api/health/ → `"status": "ok"` and the PostGIS version
- http://localhost:8000/admin/ → Django admin login
- http://localhost:8001/docs → FastAPI interactive docs

## 4. Start the React app

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. Both checks on the start page should show **OK**.

## 5. Local virtual environments (for VS Code)

Django and FastAPI run in Docker, but VS Code needs the packages locally for autocomplete and ruff.
Each service has its own `.venv` (never committed):

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements\local.txt
deactivate

cd ..\model-service
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
deactivate
```

In VS Code: Ctrl+Shift+P → "Python: Select Interpreter" → pick the `.venv` of the folder you work in.
Run Django commands through Docker, not the local venv (GeoDjango needs GDAL, which is only in the container).

Turn on the commit checks once (from the repository root, with the backend venv active):

```powershell
pre-commit install
```

## Everyday commands

| Task | Command |
|---|---|
| Start everything | `docker compose up` |
| Stop everything | `docker compose down` |
| Rebuild after changing requirements | `docker compose up --build` |
| Django migrations | `docker compose exec backend python manage.py makemigrations` then `... migrate` |
| Django shell | `docker compose exec backend python manage.py shell` |
| Fetch satellite images, map and flag the lakes, read the weather (on AWS it runs by itself, see Settings) | `docker compose exec backend python manage.py fetch_satellite_images` |
| What AWS runs every hour: the row above when it is due, silent nodes, alerts that are higher than their lake | `docker compose exec backend python manage.py hourly_job` |
| Read the weather forecast for the flagged lakes now | `docker compose exec backend python manage.py check_weather` |
| Show a heat wave in winter (test data; the command above brings the real forecast back) | `docker compose exec backend python manage.py check_weather --test-heat-wave` |
| Send a sample alert to the registered phones, marked as a test | `docker compose exec backend python manage.py send_test_push A-0012` |
| Backend tests | `docker compose exec backend pytest` |
| Model service tests | `docker compose exec model-service pytest` |
| Python lint / format | `ruff check .` / `ruff format .` |
| React lint / format | `npm run lint` / `npm run format` (in `frontend/`) |
| React tests | `npm test` (in `frontend/`) |
| **Before every push that changes `frontend/`** | `npm run check` (in `frontend/`): the same lint, SonarQube rules, format, tests and build as in Jenkins |
| **Before every push that changes `backend/`** | `ruff check .`, `ruff format --check .` and `docker compose exec backend pytest` |
| Logs of one service | `docker compose logs -f backend` |
| Wipe the local database | `docker compose down -v` (deletes all local data) |

## Email on AWS

Account requests, invitations, password resets and notifications are sent by email. Until a mail
server is set, AWS only writes them to the log of the backend pod. Set it once on the k3s master;
the values never go into Git:

```bash
sudo kubectl -n cryonix-production create secret generic cryonix-email \
  --from-literal=EMAIL_URL='smtp+tls://<user>:<password>@<mail server>:587' \
  --from-literal=DEFAULT_FROM_EMAIL='Cryonix <<address the mail server allows>>'
sudo kubectl -n cryonix-production rollout restart deployment/backend
```

A special character in the user or password must be URL-encoded (`@` is `%40`). To change the
values, delete the secret (`sudo kubectl -n cryonix-production delete secret cryonix-email`) and
create it again.

## Real lakes of the trained model

The five sample lakes stay for testing; they carry the label "Sample data". The command below adds
185 real lakes of Ghizer and Chitral that the trained model mapped from images of September 2020
(`backend/apps/lakes/model_lakes.py`). A second run changes nothing, `--remove` takes them out:

```bash
sudo kubectl -n cryonix-production exec deploy/backend -- python manage.py import_model_lakes
```

## Push alerts on AWS

The community app gets push alerts through Firebase. Until the key is set, push is switched off:
phones can register, but nothing is sent. To switch it on:

1. In the [Firebase console](https://console.firebase.google.com) create the project and add the
   Android app. Under *Project settings → Service accounts* create a new private key (JSON file).
2. Copy the file to the k3s master, make the secret, and delete the file. It never goes into Git:

```bash
sudo kubectl -n cryonix-production create secret generic cryonix-firebase \
  --from-file=FIREBASE_CREDENTIALS=firebase-key.json
shred -u firebase-key.json
sudo kubectl -n cryonix-production rollout restart deployment/backend
sudo kubectl -n cryonix-production exec deploy/backend -- python manage.py send_test_push A-0012
```

The API of the app is described in [docs/community-api.md](docs/community-api.md).

## HTTPS on AWS

The website works with plain HTTP until the project has its own domain. A password can be read on
the way until then, so use test accounts only. With the domain:

1. DNS: an A record of the domain to the Elastic IP of the load balancer (`54.206.182.90`).
2. `infra/terraform`: open port 443 in the security group of the load balancer, and add a listener
   on 443 (TCP) with its own target group and node port, like the one on port 80.
3. `infra/k8s/platform`: install cert-manager with a Let's Encrypt issuer, and give the Gateway an
   HTTPS listener with that certificate. The HTTP listener only redirects.
4. `infra/k8s/overlays/production/kustomization.yaml`: `DJANGO_PUBLIC_HOST=<domain>` and
   `DJANGO_HTTPS=True`. Django then redirects to HTTPS and marks its cookies as secure.

Do step 4 last: with `DJANGO_HTTPS=True` and no certificate the website cannot be opened.

## Troubleshooting

- **`failed to connect to the docker API`** – Docker Desktop is not running. Start it and wait for "Engine running".
- **Port already in use (5432, 8000…)** – another PostgreSQL or server is running on Windows. Stop it, or change the left port number in `docker-compose.yml`.
- **Health check shows database error** – wait until the `db` container is healthy, then run `migrate`.
- ***Changes in `requirements` not picked up*** – `docker compose up --build`.
