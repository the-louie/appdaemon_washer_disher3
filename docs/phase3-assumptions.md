# Phase 3 live inference – assumptions

Copyright 2026 the_louie

- **Single dishwasher, one power source:** The monitor and model are designed for one appliance and one power/energy sensor.
- **Sensor entity and notify target:** Configured per app in AppDaemon (e.g. `power_entity`, `notify_service`); see `apps/dishwasher_program_monitor/README.md`.
- **Live stream only after security:** mTLS and gateway must be in place before enabling live data to the inference service; see `docs/phase3-live-inference-security.md`.
- **Timezone:** Pipeline uses timezone-naive timestamps; if live data is timezone-aware, conversion must be applied before buffering (document in ops if needed).
