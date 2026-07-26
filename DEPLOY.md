# Deploying with Railway and Vercel

The backend is a Railway service built from the root `Dockerfile`. The frontend is a
Vercel project rooted at `web/`. The frontend proxies same-origin `/api/*` requests
to the Railway backend using `BACKEND_URL`, so users only need the Vercel URL.

```
browser ──► Vercel (Next.js) ──► Railway (FastAPI)
                                      ├─ Chroma index baked into image
                                      ├─ BGE ONNX weights baked into image
                                      └─ Gemini API
```

The backend image builds its own Chroma index from the tracked `data/raw/` corpus.
The generated index is not committed and no separate Chroma database or volume is
required. The final image contains only the completed index, model weights, and
runtime application files.

## 1. Railway backend

1. Create a Railway project and choose **Deploy from GitHub repo**.
2. Select this repository and keep its root directory at the repository root, where
   `Dockerfile` and `railway.json` live.
3. Railway uses the Dockerfile and waits up to five minutes for `/health` to return
   success before routing traffic to a deployment.
4. Add these Railway service variables:

   | Variable | Value |
   |---|---|
   | `GEMINI_API_KEY` | Your Gemini API key, stored only in Railway |
   | `LLM_PROVIDER` | `gemini` |
   | `LLM_MODEL` | `gemini-flash-lite-latest` |
   | `RETRIEVAL_TOP_K` | `8` |
   | `RATE_LIMIT_REQUESTS` | `20` |

   `APP_ENV=production` is already set by the image. Do not add a `.env` file to
   Railway or GitHub.
5. Allocate at least 2 GB RAM for the backend. Chroma, the ONNX embedding model,
   and BM25 are all resident in the process.
6. In Railway networking, generate a public domain for the backend and copy its
   HTTPS URL. This is the value Vercel needs for `BACKEND_URL`.

The first build downloads the embedding model and creates 3,576 Chroma chunks.
Later builds reuse Docker layers when dependency and corpus layers are unchanged.

## 2. Vercel frontend

1. Import the same GitHub repository into Vercel.
2. Set **Root Directory** to `web`.
3. Set `BACKEND_URL` for both Production and Preview environments to the Railway
   backend HTTPS URL, without a trailing slash.
4. Deploy. Vercel detects the Next.js application and runs the locked build.

Visit the Vercel production URL, not the Railway API URL. Vercel routes `/api/*`
to Railway, including the streaming chat endpoint.

## 3. Continuous deployment

Both platforms deploy when changes reach the connected GitHub branch, normally
`master`:

- Railway rebuilds the backend image and its baked index.
- Vercel builds and deploys `web/`.

The backend must finish before changing `BACKEND_URL` to a newly generated Railway
domain. If the domain remains unchanged, later deployments need no Vercel variable
change.

## 4. Verify a deployment

- Railway logs should show `[prefetch] ok` and `[index] verified 3576 chunks` while
  building, then a successful `/health` check.
- Open the Railway `/health` endpoint. It should report `"ready": true` and 3,576
  chunks after startup.
- Open the Vercel URL and ask a question. The answer and source cards should render.

## 5. Configuration reference

| Backend variable | Default in image | Notes |
|---|---|---|
| `APP_ENV` | `production` | Keeps injected platform variables ahead of any local dotenv file. |
| `GEMINI_API_KEY` | — | Required Railway secret; never commit it. |
| `LLM_PROVIDER` | `gemini` | Keep aligned with the Gemini key. |
| `LLM_MODEL` | `gemini-flash-lite-latest` | Generation model. |
| `RETRIEVAL_TOP_K` | `5` | Railway deployment uses `8` for a broader answer context. |
| `RATE_LIMIT_REQUESTS` | `20` | Per-process, per-IP limit per minute; `0` disables it. |
| `RATE_LIMIT_WINDOW_SECONDS` | `60` | Rate-limit window in seconds. |
| `CORS_ORIGINS` | local frontend origins | Unneeded for normal Vercel proxy traffic. |

The Vercel frontend requires `BACKEND_URL` only. It is evaluated by Next.js when
building the rewrite configuration, so add it before the first deployment and to
both Production and Preview environments.

## 6. Before making it public

- Resolve the current high-severity frontend dependency advisories before exposing
the Vercel URL broadly. Do not use `npm audit fix --force`, which proposes an
incompatible Next.js downgrade.
- Decide whether your corpus license permits public redistribution of each included
commentary, especially the Prabhupada material.
- Keep the Railway backend domain available only for Vercel if possible; direct API
access consumes Gemini quota even with the included per-process rate limiter.
