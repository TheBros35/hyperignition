# HyperIgnition

Small Django API that controls VMs on a Hyper-V host over WinRM. Runs as a
`python:3.13-alpine`-based container, gunicorn behind it, no database.

## Setup

1. Copy `.env.example` to `.env` and fill in real values:
   ```bash
   cp .env.example .env
   ```
   At minimum set `DJANGO_SECRET_KEY`, `HYPERV_HOST`, `HYPERV_USER`,
   `HYPERV_PASSWORD`, and `API_KEY`.

2. Build and run:
   ```bash
   docker compose up --build -d
   ```

3. The app listens on `:8000`.

## Web dashboard

Open `http://<host>:8000/` in a browser for a click-to-start/stop page listing
every VM on the configured Hyper-V host, with its current state and Start /
Stop buttons (disabled when not applicable). It's protected with HTTP Basic
Auth via `DASHBOARD_USER` / `DASHBOARD_PASSWORD` — leave `DASHBOARD_USER`
blank to disable that prompt (not recommended if this is reachable beyond
`localhost`).

## Endpoints

All endpoints require an `X-API-Key` header matching `API_KEY` in `.env`
(unless `API_KEY` is left blank, which disables auth — not recommended).

| Method | Path                          | Description                     |
|--------|-------------------------------|----------------------------------|
| GET    | `/api/vms/`                   | List all VMs on the host         |
| GET    | `/api/vms/<name>/status/`     | Get a VM's current state         |
| POST   | `/api/vms/<name>/start/`      | Start a VM                       |
| POST   | `/api/vms/<name>/stop/`       | Stop a VM (body: `{"force": true}` optional) |

Example:
```bash
curl -H "X-API-Key: $API_KEY" http://localhost:8000/api/vms/
curl -X POST -H "X-API-Key: $API_KEY" http://localhost:8000/api/vms/MyVM/start/
```

## Notes

- **Auth transport**: `HYPERV_TRANSPORT` defaults to `ntlm`. Switch to
  `kerberos` if the container can obtain a domain ticket, or `credssp` if
  required — both are already in `requirements.txt` via `pywinrm[credssp]`.
- **TLS**: `HYPERV_USE_SSL=true` targets WinRM's HTTPS listener (port 5986
  by default). If your listener uses a self-signed cert you haven't
  distributed to the container's trust store, set
  `HYPERV_CERT_VALIDATION=ignore` — but prefer trusting the real cert in
  production.
- **VM name allowlist**: set `HYPERV_VM_ALLOWLIST` to a comma-separated list
  of VM names this service is permitted to touch. Leaving it blank means
  any syntactically valid name is passed to `Get-VM`, relying on the
  service account's own Hyper-V permissions as the only backstop.
- **Service account scope**: the credential in `HYPERV_USER` /
  `HYPERV_PASSWORD` should be a member of **Hyper-V Administrators** only on
  the specific host(s) it needs, not Domain Admins — it lives as a plaintext
  env var in the container.
- **Fully self-contained**: no CDN, external font, or JS library is loaded
  anywhere. The dashboard's CSS lives at `vmcontrol/static/vmcontrol/dashboard.css`
  and is baked into the image at build time (`collectstatic` runs in the
  Dockerfile) and served directly by gunicorn via WhiteNoise — no nginx, no
  internet access needed at runtime, only to build the image and pull base
  packages.
