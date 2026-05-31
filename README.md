# Agentic AI

Production-oriented multi-tenant AI agent SaaS platform with Google OAuth, tenant-isolated agents, PDF knowledge-base processing, Pinecone vector search, Gemini/OpenAI chat responses, embeddable widgets, MongoDB, Redis, Celery, Docker, and Nginx.

## Architecture

- `frontend`: React 19, Vite, TypeScript, React Router, TanStack Query, Axios, TailwindCSS, Zustand, React Hook Form, Zod.
- `backend`: FastAPI, Motor, JWT auth, Google OAuth token verification, PyMuPDF, Gemini/OpenAI, Pinecone, S3/MinIO, Celery, Redis.
- `mongodb`: tenant-scoped source of truth for users, agents, PDFs, chunks, widgets, chat sessions, and audit logs.
- `redis`: rate limiting, Celery broker/backend, cache/session foundation.
- `nginx`: reverse proxy and production entrypoint.

## Multi-Tenant Model

Every Google user is a tenant. Tenant-owned collections include `tenantId`, and all authenticated API queries filter by `tenantId == currentUser.tenantId`.

Collections:

- `users`: `_id`, `googleId`, `tenantId`, `name`, `email`, `avatar`, `role`, `refreshTokenHash`, `createdAt`, `updatedAt`
- `agents`: `_id`, `tenantId`, `name`, `description`, `widgetId`, `vectorNamespace`, `status`, `createdAt`, `updatedAt`
- `pdf_files`: `_id`, `tenantId`, `agentId`, `originalFileName`, `storagePath`, `size`, `mimeType`, `createdAt`
- `knowledge_chunks`: `_id`, `tenantId`, `agentId`, `chunkText`, `vectorId`, `metadata`, `createdAt`
- `widgets`: `_id`, `tenantId`, `agentId`, `widgetKey`, `embedCode`, `createdAt`
- `chat_sessions`: `_id`, `tenantId`, `agentId`, `visitorId`, `messages`, `createdAt`
- `audit_logs`: `_id`, `tenantId`, `actorId`, `action`, `metadata`, `createdAt`

## API

Auth:

- `POST /auth/google`
- `GET /auth/me`
- `POST /auth/logout`

Agents:

- `GET /agents`
- `POST /agents`
- `GET /agents/{id}`
- `DELETE /agents/{id}`

PDF:

- `POST /upload/pdf`

Widget:

- `GET /widget/{widgetId}`
- `GET /widget.js`

Chat:

- `POST /chat/message`

Dashboard:

- `GET /dashboard/stats`

Operations:

- `GET /health`
- `GET /metrics`

## PDF Processing Pipeline

`POST /agents` creates the agent, uploads the PDF to S3/MinIO, creates a widget, then dispatches a Celery job:

1. Extract text with PyMuPDF.
2. Clean and chunk text with 1000 character chunks and 200 overlap.
3. Embed chunks with `text-embedding-3-small`.
4. Upsert vectors to Pinecone namespace `tenant_{tenantId}_agent_{agentId}`.
5. Store chunk metadata in MongoDB.
6. Mark the agent `ready` or `failed`.

## Widget

Each agent receives:

```html
<script src="https://app.domain.com/widget.js" data-widget-id="WIDGET_ID"></script>
```

The script renders a floating chat bubble and posts visitor questions to `/chat/message`. The backend resolves the widget, finds the tenant-owned agent namespace, retrieves top chunks from Pinecone, and answers only from the knowledge base.

## Local Setup

1. Copy env files:

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

2. Fill in Google OAuth, Gemini or OpenAI, Pinecone, and S3/MinIO credentials.

3. Start the stack:

```bash
docker compose up --build
```

4. Open `http://localhost:5173`.

## Google OAuth Setup

Create an OAuth client in Google Cloud Console, add the frontend URL as an authorized JavaScript origin, and set `GOOGLE_CLIENT_ID` in `backend/.env`. The frontend currently exposes the backend credential exchange path; mount Google Identity Services in production and pass the returned ID token to `POST /auth/google`.

## Indexing Strategy

Indexes are created at backend startup:

- unique `users.googleId`
- `agents(tenantId, createdAt)`
- `agents(tenantId, _id)`
- `pdf_files(tenantId, agentId)`
- `knowledge_chunks(tenantId, agentId)`
- unique `widgets.widgetKey`
- `widgets(tenantId, agentId)`
- `chat_sessions(tenantId, agentId, createdAt)`
- `audit_logs(tenantId, createdAt)`

## Security

Implemented:

- Google OAuth ID token verification
- JWT access token and refresh token cookies
- tenant-scoped data access
- role field foundation
- upload MIME and size validation
- CORS configuration
- rate limiting
- security headers
- structured audit logs
- S3 object storage instead of local PDF persistence

Production hardening:

- Set strong `JWT_SECRET`.
- Use HTTPS and `SECURE_COOKIES=true`.
- Restrict `CORS_ORIGINS` to known app/widget origins.
- Use private S3 buckets and short-lived signed URLs.
- Add WAF rules for widget/chat endpoints.
- Rotate Gemini/OpenAI, Pinecone, Google, and AWS credentials.
- Add centralized logs and error tracking.

## Scaling

- Scale `backend` horizontally behind Nginx or a cloud load balancer.
- Scale Celery workers by queue and workload type.
- Keep Pinecone namespaces per agent for hard retrieval isolation.
- Add Redis caching for dashboard counts and widget config.
- Use MongoDB Atlas replica sets with backups and tenant-aware indexes.
- Move metrics to Prometheus/Grafana and logs to OpenTelemetry-compatible storage.
