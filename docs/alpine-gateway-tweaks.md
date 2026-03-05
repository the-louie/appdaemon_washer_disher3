# Alpine gateway – routing and stability tweaks

Copyright 2026 the_louie

Reference checklist for gateway deployment. Apply per vendor docs or runbooks; persist actual config in repo (e.g. under `conf/`) or in external ops store.

- **Routing:** Ensure traffic from power/sensor sources is correctly routed toward the Cloudflare mTLS endpoint; no unintended destinations.
- **Container stability:** Use recommended resource limits and restart policy so the gateway process does not exit under load; avoid connection drops that would break the live stream.
- **Logging:** Enable minimal logging for connectivity and errors; no sensitive data in logs.

Actual gateway configuration files (if stored in repo) should live in a dedicated directory (e.g. `conf/gateway/`) and be kept in sync with deployment.
