# Deploying on Railway (two services, one project)

Both the backend and frontend deploy as separate Railway services inside a single
Railway project, built from this same GitHub repository. Only the frontend needs a
public domain; the backend can stay private and is reached over Railway's internal
network.

```
browser ──► Railway "web" service (Next.js) ──► Railway "api" service (FastAPI)
                                                       ├─ Chroma index baked into image
                                                       ├─ BGE ONNX weights baked into image
                                                       └─ Gemini API
```

The backend image builds its own Chroma index from the tracked `data/raw/` corpus
during the Docker build. The generated index is not committed and no separate
Chroma database or volume is required. The final image contains only the completed
index, model weights, and runtime application files.

`railway.json` at the repo root only sets `build.builder` to `DOCKERFILE`. It has no
`deploy` section on purpose: Railway applies a root-level config file to every
service built from this repo, so a shared `healthcheckPath` here would silently
apply to both services — which is exactly what breaks the frontend, since it has no
`/health` route. Configure healthchecks per service in the Railway dashboard
instead, as described below.

## 1. Backend service ("api")

1. Create a Railway project and choose **Deploy from GitHub repo**.
2. Select this repository. Keep this service's **Root Directory** at the repository
   root, where `Dockerfile` and `railway.json` live.
3. In this service's **Settings → Deploy**, set **Healthcheck Path** to `/health`.
4. Add these service variables:

   | Variable | Value |
   |---|---|
   | `GEMINI_API_KEY` | Your Gemini API key, stored only in Railway |
   | `LLM_PROVIDER` | `gemini` |
   | `LLM_MODEL` | `gemini-flash-lite-latest` |
   | `RETRIEVAL_TOP_K` | `8` |
   | `RATE_LIMIT_REQUESTS` | `20` |

   `APP_ENV=production` is already set by the image. Do not add a `.env` file to
   Railway or GitHub.
5. Allocate at least 2 GB RAM. Chroma, the ONNX embedding model, and BM25 are all
   resident in the process.
6. In **Settings → Networking**, generate a public domain if you want to reach the
   API directly for testing. The frontend can also reach it privately without one
   (see step 3 below).

The first build downloads the embedding model and builds 3,576 Chroma chunks from
`data/raw/`. Later builds reuse Docker layers when dependency and corpus layers are
unchanged.

## 2. Frontend service ("web")

1. In the same Railway project, click **+ New** → **GitHub Repo** and select the
   same repository again as a second service.
2. Set this service's **Root Directory** to `web`, so Railway builds
   `web/Dockerfile` instead of the root `Dockerfile`.
3. Set `BACKEND_URL` on this service **before the first deploy** — Next.js bakes it
   into the build when generating its rewrite config:

   ```text
   BACKEND_URL=http://${{<api-service-name>.RAILWAY_PRIVATE_DOMAIN}}:8080
   ```

   Replace `<api-service-name>` with the exact name Railway gave the backend
   service (shown on its canvas box). This uses Railway's private network, so
   traffic never leaves Railway and the API needs no public domain. Using the
   API's public HTTPS domain instead also works if you prefer that.
4. In **Settings → Deploy**, either leave **Healthcheck Path** unset or set it to
   `/`. Do not set it to `/health` — the frontend has no such route, and Railway
   will mark every deployment unhealthy if it does.
5. In **Settings → Networking**, generate a public domain for this service, and
   set the port to `3000` when prompted (the frontend's `Dockerfile` sets
   `PORT=3000`).
6. Deploy.

The public domain generated for this "web" service is the URL you give to users.
The backend's URL (public or private) is internal plumbing and does not need to be
shared.

## 3. Continuous deployment

Both services redeploy when new commits land on the connected branch (normally
`master`):

- The "api" service rebuilds the backend image and its baked index.
- The "web" service rebuilds the frontend, re-baking `BACKEND_URL` into its build.

If you change the backend's private domain or service name, update `BACKEND_URL` on
the frontend service and redeploy it.

## 4. Verify a deployment

- The "api" service's build logs should show `[prefetch] ok` and
  `[index] verified 3576 chunks`, then a healthy `/health` check.
- Open the backend's `/health` endpoint (if it has a public domain). It should
  report `"ready": true` and 3,576 chunks after startup.
- Open the frontend's public domain and ask a question. The answer and source
  cards should render. Its runtime logs should show Next.js/Node output on port
  `3000`, not Uvicorn on `8080` — if you see Uvicorn, the frontend service's Root
  Directory is still pointed at the repo root instead of `web`.

## 5. Configuration reference

| Backend variable | Default in image | Notes |
|---|---|---|
| `APP_ENV` | `production` | Keeps injected platform variables ahead of any local dotenv file. |
| `GEMINI_API_KEY` | — | Required Railway secret; never commit it. |
| `LLM_PROVIDER` | `gemini` | Keep aligned with the Gemini key. |
| `LLM_MODEL` | `gemini-flash-lite-latest` | Generation model. |
| `RETRIEVAL_TOP_K` | `5` | This deployment uses `8` for a broader answer context. |
| `RATE_LIMIT_REQUESTS` | `20` | Per-process, per-IP limit per minute; `0` disables it. |
| `RATE_LIMIT_WINDOW_SECONDS` | `60` | Rate-limit window in seconds. |
| `CORS_ORIGINS` | local frontend origins | Unneeded for normal same-project proxy traffic. |

The frontend requires `BACKEND_URL` only, evaluated by Next.js at build time — set
it before the first deploy and again whenever the backend's address changes.

## 6. Before making it public

- Run `npm audit --omit=dev` before public releases. The committed dependency
  overrides pin Next.js's vulnerable nested packages to patched versions.
- Decide whether your corpus license permits public redistribution of each included
  commentary, especially the Prabhupada material.
- Keep the backend's domain private if possible; direct API access consumes Gemini
  quota even with the included per-process rate limiter.
