# Task 17: Production Hosting Comparison and Environment Architecture

## Hosting Provider Evaluation Matrix

| Provider | Sleeping Behavior | Database Limits | Storage | Price / Month | Suitability Decision & Evidence |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Render** | Spins down after 15 mins of inactivity on Free tier. 50s cold start. | 1 GB PostgreSQL database (Free tier: 30 days expiry or $7/mo standard). | 1 GB Free / 10 GB+ Paid | $0 (Free Tier) / $7 (Web) + $7 (PG) | **Recommended for Web Service**: Native Docker support, automatic TLS/HTTPS, git webhook deployments, simple environment secrets management. |
| **Railway** | Always-on while trial credit lasts. No aggressive sleep. | PostgreSQL plugin, no hard row limits, constrained by memory. | 1 GB default volume | $5/month usage credit, then pay-as-you-go | Excellent developer experience, but requires payment method after initial trial credit. |
| **Fly.io** | Auto-stop and auto-start on incoming HTTP connection (<2s wake up). | Fly Postgres (app-managed PG cluster) or external DB. | 3 GB persistent volume storage free | $0 on free allowance / pay-per-resource | Very fast globally distributed edge runtime, slightly more CLI-driven setup. |
| **Neon (PostgreSQL)** | Scale to zero compute after 5 mins of inactivity; wakes in <500ms on query. | 0.5 GiB storage, branching capability, SSL enforcement. | 0.5 GiB free storage | $0 Free Tier | **Recommended for Database**: Dedicated hosted serverless Postgres, instant cold start wake up, compatible with standard SQLAlchemy driver. |
| **Koyeb** | Sleep after inactivity on free eco tier. | External database required or managed add-on. | Ephemeral root storage | $0 Free Tier / $5 Starter | Fast global deployment, native Docker compose / git support. |

---

## Production Deployment Decision

1. **Application Web Service**: Render / Fly.io container deployment connected to GitHub repository release tag `v1.0.0-rc1`.
2. **Managed Database**: Hosted PostgreSQL (Neon / Render Postgres) providing high availability, TLS encryption (`sslmode=require`), and automatic backups.
3. **Secrets Hygiene**: All credentials (`DATABASE_URL`, `SECRET_KEY`, `APP_ENV=production`) injected exclusively via host environment variables. Zero credentials committed to git.
