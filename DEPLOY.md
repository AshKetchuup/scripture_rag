# Deploying to Google Cloud Run

Two services: the FastAPI backend (`Dockerfile`) and the Next.js frontend
(`web/Dockerfile`). The frontend proxies same-origin `/api/*` to the backend via
`BACKEND_URL`, so the browser never sees the backend origin and there is no CORS
preflight in the normal path.

```
browser ──► scripture-rag-web (Next.js)  ──rewrite──►  scripture-rag-api (FastAPI)
                                                              │
                                                              ├─ Chroma index (baked into image)
                                                              ├─ bge ONNX weights (baked in)
                                                              └─ Gemini (Secret Manager)
```

---

## 0. Build the index first

The backend image **bakes a prebuilt Chroma index**; it never builds one at runtime.

```bash
python src/embeddings.py          # writes data/processed/chroma (~49 MB)
```

`data/processed/` is in `.gitignore`, so it is not in the repo — but it *is* uploaded
to Cloud Build, because `.gcloudignore` deliberately does not exclude it. (When a
`.gcloudignore` exists, gcloud uses it *instead of* `.gitignore`. That is what makes
this work.) `cloudbuild.yaml` fails fast with a clear message if the index is absent.

---

## 1. One-time project setup

```bash
export PROJECT_ID=your-project-id
export REGION=europe-west2          # match the _REGION substitution in cloudbuild.yaml

gcloud config set project "$PROJECT_ID"

gcloud services enable \
  run.googleapis.com \
  cloudbuild.googleapis.com \
  artifactregistry.googleapis.com \
  secretmanager.googleapis.com

gcloud artifacts repositories create scripture-rag \
  --repository-format=docker \
  --location="$REGION" \
  --description="Gita RAG images"
```

### Store the Gemini key

Never bake it into an image or a `.env`.

```bash
printf '%s' "$GEMINI_API_KEY" | \
  gcloud secrets create GEMINI_API_KEY --data-file=-

# rotating later:
# printf '%s' "$NEW_KEY" | gcloud secrets versions add GEMINI_API_KEY --data-file=-
```

Grant the Cloud Run runtime service account read access:

```bash
PROJECT_NUMBER=$(gcloud projects describe "$PROJECT_ID" --format='value(projectNumber)')
gcloud secrets add-iam-policy-binding GEMINI_API_KEY \
  --member="serviceAccount:${PROJECT_NUMBER}-compute@developer.gserviceaccount.com" \
  --role=roles/secretmanager.secretAccessor
```

Cloud Build also needs permission to deploy to Cloud Run and to act as that account:

```bash
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:${PROJECT_NUMBER}@cloudbuild.gserviceaccount.com" \
  --role=roles/run.admin
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:${PROJECT_NUMBER}@cloudbuild.gserviceaccount.com" \
  --role=roles/iam.serviceAccountUser
```

---

## 2. Deploy

```bash
gcloud builds submit --config cloudbuild.yaml \
  --substitutions=_TAG="$(git rev-parse --short HEAD)"
```

`_TAG` defaults to `latest`. It exists because `SHORT_SHA` is only set for
repo-triggered builds — submitting a local directory would leave it empty and tag the
images `api:`.

That builds both images, pushes them to Artifact Registry, deploys the API, deploys
the web app pointed at the API's URL, and finishes with a smoke test asserting
`/health` reports `"ready": true`.

Get the URLs:

```bash
gcloud run services describe scripture-rag-web --region "$REGION" --format='value(status.url)'
gcloud run services describe scripture-rag-api --region "$REGION" --format='value(status.url)'
```

---

## 3. Why the runtime settings are what they are

| setting | value | reason |
|---|---|---|
| `--min-instances` (api) | 1 | Cold start is ~10s — 5.9s loading ONNX weights, 1.7s building BM25. A visitor reads that as broken. |
| `--workers` (uvicorn) | 1 | The BM25 index is per-process and in memory. N workers = N× RAM and N× build time for no throughput gain. Scale with replicas. |
| `--memory` (api) | 2Gi | Chroma + ONNX runtime + the BM25 corpus held in RAM. |
| `--concurrency` (api) | 8 | Requests are dominated by waiting on Gemini, so one instance can hold several. |
| `--timeout` | 300 | `/chat/stream` is a long-lived SSE response. |
| `--max-instances` (api) | 2 | Bounds worst-case Gemini spend, since the rate limiter is per-process. |

### Cost

Roughly **$10–20/month** for one always-warm 1 vCPU / 2 GiB instance, plus Gemini
usage. Setting `--min-instances=0` makes it nearly free but reintroduces the 10s
cold start on the first request after idle.

---

## 4. Local verification before you spend anything

```bash
# backend
docker build -t scripture-rag-api .
docker run --rm -p 8080:8080 -e GEMINI_API_KEY="$GEMINI_API_KEY" scripture-rag-api
curl -s localhost:8080/health          # expect {"status":"ok","ready":true,"chunks":3576,...}

# frontend, pointed at it
docker build -t scripture-rag-web ./web
docker run --rm -p 3000:3000 -e BACKEND_URL=http://host.docker.internal:8080 scripture-rag-web
open http://localhost:3000
```

Two things to watch on the first backend build: that the model prefetch really runs
(look for `[prefetch] ok — 768 dims`), and that Linux wheels resolve for `chromadb`
and `onnxruntime` on `python:3.11-slim`. If a wheel is missing, change the base image
to `python:3.10-slim` to match local.

---

## 5. Configuration reference

Backend env vars (set via `--set-env-vars`, secrets via `--set-secrets`):

| var | default | notes |
|---|---|---|
| `APP_ENV` | `production` in the image | Makes injected env vars beat any `.env`. Do not unset. |
| `LLM_PROVIDER` | `gemini` in `cloudbuild.yaml` | Selects the provider that uses the injected Gemini key. |
| `LLM_MODEL` | `gemini-flash-lite-latest` in `cloudbuild.yaml` | Gemini model used for generation. |
| `GEMINI_API_KEY` | — | From Secret Manager. |
| `RETRIEVAL_TOP_K` | 8 | Passages per answer. 20 makes prompts long and answers unfocused. |
| `RATE_LIMIT_REQUESTS` | 20 | Per IP per window; `0` disables. |
| `RATE_LIMIT_WINDOW_SECONDS` | 60 | |
| `MODEL_CACHE_DIR` | `/opt/models` in the image | Where the baked ONNX weights live. |
| `CORS_ORIGINS` | localhost:3000 | Only needed if a browser calls the API directly rather than through the proxy. |
| `EMBEDDING_BATCH_SIZE` | 256 (local provider) | Index-build only. 256 peaks at ~8 GB RSS; use 32 (~2.3 GB, no slower) on a small runner. |

Frontend: `BACKEND_URL` only, read at server start.

---

## 6. CI

`.github/workflows/ci.yml` runs on every push: it builds (and caches) the index,
runs the retrieval eval, and **fails the build if recall@5 or MRR drops below the
floor** in `scripts/eval_gate.py`. Current numbers are recall@5 0.385 / MRR 0.368
against floors of 0.34 / 0.32.

Raise the floors as retrieval improves — a gate that never moves stops being a gate.

The workflow does not deploy. Wire `gcloud builds submit` into a deploy job behind
Workload Identity Federation once you are happy running it by hand.
