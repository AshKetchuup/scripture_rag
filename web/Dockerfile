# Frontend image for the Gita RAG (Next.js 15, standalone output).
# Proxies same-origin /api/* to the FastAPI service via BACKEND_URL — see next.config.ts.
#
#   docker build -t scripture-rag-web ./web
#   docker run --rm -p 3000:3000 -e BACKEND_URL=http://host.docker.internal:8080 scripture-rag-web
#
# BACKEND_URL is read when Next.js builds the rewrite configuration, so Render passes
# it into the builder stage as a Docker build argument.

# ---------------------------------------------------------------------------
# Stage 1 — install dependencies (cached on the lockfile alone)
# ---------------------------------------------------------------------------
FROM node:22-alpine AS deps
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci

# ---------------------------------------------------------------------------
# Stage 2 — build
# ---------------------------------------------------------------------------
FROM node:22-alpine AS builder
WORKDIR /app
ARG BACKEND_URL
ENV BACKEND_URL=${BACKEND_URL}
COPY --from=deps /app/node_modules ./node_modules
COPY . .
ENV NEXT_TELEMETRY_DISABLED=1
# The repo has no public/ today; create it so the runtime COPY below is unconditional
# and adding static assets later needs no Dockerfile change.
RUN mkdir -p public && npm run build

# ---------------------------------------------------------------------------
# Stage 3 — runtime
# ---------------------------------------------------------------------------
FROM node:22-alpine AS runtime
WORKDIR /app

ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    PORT=3000

# standalone bundles the server and its deps; static/ and public/ are served beside it.
COPY --from=builder /app/.next/standalone ./
COPY --from=builder /app/.next/static ./.next/static
# public/ is optional — created empty in the builder so this COPY cannot fail the build.
COPY --from=builder /app/public ./public

RUN addgroup -g 10001 -S nodejs && adduser -u 10001 -S nextjs -G nodejs
USER nextjs

EXPOSE 3000
CMD ["node", "server.js"]
