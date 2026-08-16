# Twenty CRM adapter notes

Twenty is an external, already-running CRM. This repository does not start Twenty and does not define it as a Compose service.

- Server: `http://localhost:3000`
- Image pin: `twentycrm/twenty:v2.31.1`
- Do not use the floating tag `latest`. Always pin the exact version above.

`CRM_BASE_URL` defaults to `http://localhost:3000`. Story 1.1 does not call CRM; the pointer is environment-only.
