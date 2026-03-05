# Phase 3: Live inference and security

Copyright 2026 the_louie

Live inference for dishwasher program detection is **only enabled after** the security prerequisites below are in place. Do not open the live data stream to the inference service until mTLS and gateway are operational.

## Trust boundaries and topology

- **Live data flow:** Power sensor (e.g. Home Assistant) → Alpine gateway → Cloudflare (mTLS) → inference service (e.g. AppDaemon or backend).
- **Trust boundaries:** Only authorized clients (sensors/gateways with valid client certificates) can send data through the Cloudflare endpoint. The inference service trusts data that has passed mTLS validation.
- **Deployment order:** (1) Alpine gateway tweaks and stability, (2) mTLS on Cloudflare endpoint with client cert validation, (3) then enable live stream to inference.

## Alpine gateway

- **Role:** Routes and forwards power/sensor data from the local network toward the Cloudflare endpoint; can aggregate or buffer as needed.
- **Essential tweaks (routing and stability):** Apply vendor or runbook recommendations for container routing and process stability so the gateway does not drop connections or misroute traffic. Persist gateway config in the appropriate place (this repo under `docs/` or `conf/` for reference, or in external ops store).
- **Config location:** Document in ops runbook whether gateway config lives in this repo or externally; align with production deployment checklist.

## Cloudflare mTLS endpoint

- **Role:** Terminates TLS and validates client certificates so only authorized sensors/services can send data.
- **Certificate lifecycle:** Client certificates for sensors/gateways must be issued, distributed, and renewed per your PKI; server (Cloudflare) validates client certs on connection.
- **Client/server roles:** Sensors or gateway act as mTLS clients; Cloudflare (or your edge) is the server that requires and validates client certs.
- **Deploy:** Enable client certificate validation on the endpoint so that only authorized clients can reach the live stream ingestion. Document any env vars or secrets (e.g. cert paths) in ops runbook; do not hardcode in application code.

## Process enforcement

- **mTLS first, then open live stream:** Operations must confirm mTLS is fully implemented and tested on the Cloudflare endpoint before the inference script or AppDaemon app is deployed to production. The live inference code assumes data arrives over a secured channel.
