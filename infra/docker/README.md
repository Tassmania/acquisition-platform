# Local platform Compose

Start the stack from this directory only:

```bash
docker compose up -d --wait
```

Optional: copy `.env.example` to `.env` to override defaults. Defaults are enough for a first start.

## Services

This file defines exactly three services:

| Service | Role | Host check |
| --- | --- | --- |
| `control-api` | Health-stub API | `http://localhost:8080/health` |
| `worker` | Health-stub worker | `http://localhost:8081/health` |
| `postgres` | Platform database | `localhost:5434` (`5434:5432`) |

Do not add Compose services without an explicit operator decision.

## Isolation

- Compose only from this directory (`infra/docker/`).
- Defined services are only `control-api`, `worker`, and `postgres`.
- Do not start Twenty, Twenty's database, Twenty's Redis, or a platform Redis from this repository.
- Twenty CRM is an already-running external dependency. This stack does not start or stop it.
- `CRM_BASE_URL` defaults to `http://localhost:3000`.
- Manage only containers defined in this directory.

## Twenty image pin

Adapter notes pin the external CRM image to `twentycrm/twenty:v2.31.1`. Do not use a floating `latest` tag.
