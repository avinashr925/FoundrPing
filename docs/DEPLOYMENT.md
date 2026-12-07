# Production Deployment Guide (`docs/DEPLOYMENT.md`)

This document describes the live **Render** production deployment of **FoundrPing** and operational procedures for inspecting, verifying, troubleshooting, updating, and rolling back the service.

---

## 1. Live Production Endpoints

- **Production Application URL:** https://foundrping.onrender.com
- **Health Check Endpoint:** https://foundrping.onrender.com/api/health
- **GitHub Repository:** https://github.com/avinashr925/FoundrPing
- **Render Dashboard:** https://dashboard.render.com/web/srv-dcb40klg1s2s73ajarq0

---

## 2. Verified Render Configuration

| Setting | Value |
|---|---|
| **Provider** | Render |
| **Service Name** | `FoundrPing` |
| **Service ID** | `srv-dcb40klg1s2s73ajarq0` |
| **Deployment Type** | Docker Web Service |
| **Visibility** | Public |
| **Region** | Singapore |
| **Hosting Plan** | Free (512 MB RAM, ephemeral local disk) |
| **Production Branch** | `main` |
| **Dockerfile** | `./Dockerfile` |
| **Docker Build Context** | `.` |
| **Runtime Port** | `10000` (Render sets `PORT=10000`; `Dockerfile` honors `${PORT:-7860}`) |
| **Health Check Path** | `/api/health` |
| **ML Build Argument** | `INSTALL_MINILM=false` (`tfidf-fallback` mode for 512 MB memory budget) |
| **Container User** | Non-root `UID 1000` (`user`) |
| **Verified Deployed Commit** | `3a7091eddf4340ec3b83d209a18a7c370e0d92ae` |
| **Verified Deployment ID** | `dep-dcb40l5g1s2s73ajasug` |
| **Deployment Status** | LIVE (verified 7 December 2026) |

---

## 3. How GitHub Commits Trigger Render Auto-Deploy

1. Render watches the `main` branch of `https://github.com/avinashr925/FoundrPing`.
2. Any commit pushed to `main` automatically triggers a new Docker build on Render using `./Dockerfile` (context `.`) and the configured Docker build arguments (`INSTALL_MINILM=false`).
3. During the multi-stage build:
   - Stage 1 (`node:20-alpine`) runs `npm ci` and `npm run build` in `frontend/` to emit `frontend/dist`.
   - Stage 2 (`python:3.11-slim`) installs Python dependencies from `requirements.txt`, copies `backend/`, `data_pipeline/`, `email_finder/`, and `frontend/dist`, initializes `/app/data/foundrping.db` via `python -m data_pipeline.load_db`, and configures ownership for non-root `UID 1000`.
4. Render starts the container with `uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-7860}` (`PORT=10000` on Render) and polls `GET /api/health` before routing live traffic to the new deployment.

> **Important:** Because pushes to `main` automatically trigger a new production deployment, verify changes locally (`pytest`, `npm --prefix frontend test`, `npm --prefix frontend run build`, and Docker smoke tests) before pushing.

---

## 4. Operational Runbook

### Inspect Build Logs
1. Open the service in the [Render Dashboard](https://dashboard.render.com/web/srv-dcb40klg1s2s73ajarq0).
2. Select **Events** or **Deploys** and click the deployment ID (e.g., `dep-dcb40l5g1s2s73ajasug`).
3. Review the **Build** tab for `npm ci`, `vite build`, `pip install`, or `python -m data_pipeline.load_db` output.

### Inspect Runtime Logs
1. In the [Render Dashboard](https://dashboard.render.com/web/srv-dcb40klg1s2s73ajarq0), open the **Logs** tab.
2. Filter by time range or `uvicorn` HTTP status codes (`200`, `400`, `404`, `500`) and startup lifespan messages.

### Verify the Health Endpoint
Run a live health check (note that Render Free instances sleep after inactivity and cold starts can take ~30–60 seconds):

```bash
curl -i https://foundrping.onrender.com/api/health
```

Expected response (`HTTP 200`):
```json
{
  "status": "ok",
  "startups_total": 82,
  "startups_verified": 82,
  "founders_total": 135,
  "founders_verified": 135,
  "smtp_test_send_enabled": false,
  "real_founder_send_enabled": false,
  "ollama_enabled": false,
  "storage_note": "..."
}
```

### Troubleshoot Failed Builds or Unhealthy Containers
- **Out-of-memory (OOM) during build or startup:** Ensure `INSTALL_MINILM=false` is set in Render's Docker build arguments. Bundling CPU PyTorch + `all-MiniLM-L6-v2` (`~2.42 GB` image) exceeds the 512 MB RAM ceiling of Render Free instances.
- **Health check timeout:** Confirm the `CMD` uses `${PORT:-7860}` (do not hardcode port `8000` or `7860` without honoring `PORT`) and that `/api/health` returns `200` within Render's startup grace period.
- **SQLite `readonly database` error:** Verify `Dockerfile` keeps `chown -R 1000:1000 /app /home/user` and `chmod -R a+rwX /app/data` prior to `USER 1000:1000`.
- **Frontend asset 404s:** Verify `frontend/dist` was built in Stage 1 (`npm run build`) and copied into `/app/frontend/dist`.

### Update Environment Variables
1. In the Render Dashboard, go to **Environment**.
2. Add or edit optional variables (`CORS_ORIGINS`, `SMTP_*` preview variables, etc.). Never commit secrets, passwords, or API keys to Git.
3. Save changes; Render prompts or triggers a redeploy to apply updated environment variables.

### Redeploy or Roll Back Safely
- **Manual Redeploy:** Click **Manual Deploy** → **Deploy latest commit** (or **Clear build cache & deploy** if troubleshooting dependency caching).
- **Safe Rollback:** In the **Deploys** tab, locate the last known healthy deployment (for example, `dep-dcb40l5g1s2s73ajasug` on commit `3a7091eddf4340ec3b83d209a18a7c370e0d92ae`) and click **Rollback to this deploy**. Never use `git push --force` or `git reset --hard` on `main`.

---

## 5. Free-Tier Operational Caveats

- **Sleep & Cold Starts:** Render Free Web Services spin down after 15 minutes of inactivity. The first request after sleep wakes the container and typically takes ~30–60 seconds (observed ~42 seconds on initial probe).
- **Ephemeral SQLite Storage:** Local container storage on Render Free is ephemeral and resets on restarts, sleep/wake cycles, or redeployments. On every boot, FastAPI automatically re-seeds the 82 verified startups and 135 verified founders from `data_pipeline/seed_*.csv`. Student profiles and outreach tracking rows created in a session are ephemeral—students should use **Export CSV** in Step 4 to keep records, and any multi-user persistent production deployment should attach a managed PostgreSQL database via `DATABASE_URL`.
- **Session Isolation vs. Auth:** Browser sessions are isolated via a 128-bit Web Crypto `X-Session-Id` header (bearer-style isolation token, not full user authentication). Public multi-user deployments storing sensitive user data should add full authentication, reverse-proxy/application rate limiting, and durable storage.
