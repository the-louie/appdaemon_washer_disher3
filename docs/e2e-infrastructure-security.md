# E2E: Infrastructure and security verification

Copyright 2026 the_louie

## 1.1 Research: Configuration and deployment locations

- **Cloudflare and ingestion endpoint:** Configured outside this repo (e.g. Cloudflare dashboard or external deploy). The component that receives power statistics from sensors is the endpoint behind Cloudflare mTLS (e.g. API or gateway that forwards to the inference service). Document the exact endpoint and config location in your ops runbook.
- **mTLS flow:** Client certificates are validated by the server (Cloudflare or your edge). No fallback to non-mTLS: the live stream must require and validate client certs; if validation is disabled or optional, treat as "not fully active." Document which CAs are trusted and how operators verify "mTLS fully active" (e.g. test with valid/invalid client cert).
- **Alpine gateway:** Essential tweaks (routing, container stability) are described in [docs/alpine-gateway-tweaks.md](alpine-gateway-tweaks.md). If config is not in this repo, document the external source and that "deployed and active" means the gateway process is running with that config and traffic reaches the ingestion endpoint.
- **Inference process and model path:** The live inference process runs where AppDaemon (or your chosen runtime) runs (e.g. same host as HA or a dedicated container). The `models/` directory lives at project root: `models/dishwasher_rf_model.joblib`. Path is configurable via [utilities/inference/config.py](../utilities/inference/config.py) (`MODEL_PATH`). Only the Phase 2 training pipeline writes the model file; the inference process only reads/loads it.

## 1.2 Model storage and permissions

- **models/ directory:** Training (Phase 2) writes `models/dishwasher_rf_model.joblib`. Inference loads from that path only; no other code in the inference path writes to `models/` or to the model file.
- **File-system permissions:** The inference process must have **read-only** access to `models/` (e.g. ownership and permissions so the inference user can read `dishwasher_rf_model.joblib` but cannot write or delete it). Recommended: `models/` directory and `.joblib` file owned by a build/deploy user, inference process runs as a different user with read and execute on the directory and read on the file. Document the required state in your deployment checklist (e.g. in `__doc/` or ops runbook).

## 1.3 Code-review outcomes

- No inference code (utilities/inference/, apps/dishwasher_program_monitor/) writes to `models/` or to the model file; only `joblib.load` (read) is used.
- [docs/phase3-live-inference-security.md](phase3-live-inference-security.md) and this doc state mTLS and gateway verification steps so an operator can confirm "mTLS fully active" and "gateway tweaks deployed and active" without ambiguity.
