# MOUNA: loopholes, fixes and final build prompt

## Part A. Loopholes and fixes

| # | Loophole a judge can attack | Fix |
|---|---|---|
| 1 | “AI detects rape or kidnapping” | Sensors see motion and context, not crimes. Output “potential emergency pattern” with reasons. |
| 2 | False alarms reach police | AI-only trigger: 10 s silent vibration with cancel. Deliberate trigger: no delay. |
| 3 | Attacker forces the user to cancel | Duress PIN: screen shows “cancelled”, alert continues. |
| 4 | Attacker forces deletion | Deletion is delayed 72 h; duress PIN only hides items. User is told this at onboarding. |
| 5 | Card or phone is destroyed | Upload evidence in 5 s chunks as captured; a lost heartbeat during an incident escalates. |
| 6 | “Jingle bells” is a common song | Require an uncommon phrase said twice; test false activations. |
| 7 | SHA-256 alone proves little | Hash at capture, sign with a hardware-backed key, chain the log, add a trusted timestamp. |
| 8 | Write-once storage conflicts with delete | One encryption key per incident; deleting destroys the key. Retention lock only if the user chooses legal hold. |
| 9 | SX1278 does not cover India’s 865–867 MHz | Use SX1262 or SX1276 hardware for that band; verify current DoT limits. |
| 10 | LoRa cannot carry audio or video | LoRa sends signed alert packets only; media waits for internet. |
| 11 | Spoofed or replayed radio alerts | Per-device keys, message counter, timestamp, authentication tag. |
| 12 | mmWave on a swinging ID card is unreliable and power-hungry | Put mmWave on the streetlight node; card version is experimental. Angle needs multiple receive antennas. |
| 13 | No automatic access to 112, Kaaval Uthavi or bSafe | Adapters with a labelled simulator; direct 112 call and SMS as fallback. |
| 14 | “Rescued” marked by software | Only a verified responder sets REACHED; user or responder confirms RESOLVED. |
| 15 | Contacts could be used to stalk the user | Location is shared only during an active incident or a journey the user started. |

## Part B. Data capture with friends

- Photos cannot train the sensor model. Record the card’s sensor log and a video together.
- Adults only, written consent, a stop word, a spotter, mats.
- No real hits or hard pulls. Pull on a bag strap or lanyard with a breakaway clip; use a dummy or punching bag for impacts and falls.
- Do not stage sexual assault. “Forced restraint” is covered by light, consented holding and synthetic data.
- Record matching negatives with the same people, place and clothing: hugs, sports, dancing, dropped card.
- Split train and test by person. Keep recordings encrypted and never commit them to GitHub.

## Part C. Final build prompt (paste into your coding agent)

```text
PROJECT: MOUNA, women’s safety detection and response system. Hackathon prototype,
deployable. Never claim real police dispatch. Label every simulated part on screen.

ARCHITECTURE
ID card (ESP32-S3 + MPU6050 + GPS + LoRa + SOS button) --BLE--> Android app
Streetlight node (ESP32 + LoRa + mmWave) --LoRa--> gateway --MQTT--> backend
Backend: detection -> incident orchestrator -> routing adapters -> evidence vault
-> web dashboard.

STACK
Firmware: C++ (PlatformIO), RadioLib, TinyGPS++, SX1262 at 865-867 MHz,
  SIM7600 (4G) optional. mmWave: 24 GHz module for demo, TI IWR6843 for angle data.
  Use one MCU family (ESP32); STM32 only if already built.
Mobile: Flutter + Kotlin foreground service, flutter_blue_plus, Android Keystore,
  FCM, on-device keyword spotting (Porcupine or TensorFlow Lite).
Backend: Python 3.12, FastAPI, SQLAlchemy, Alembic, Redis, Mosquitto MQTT, WebSockets.
Data: PostgreSQL + PostGIS; S3 (MinIO locally).
ML: pandas, NumPy, scikit-learn, joblib; librosa/TensorFlow only for audio.
Web: Next.js, TypeScript, Tailwind, Leaflet + OpenStreetMap, Recharts.
DevOps: Docker Compose, GitHub Actions, pytest, Playwright, HTTPS via Caddy,
  one AWS Mumbai VM for the demo.

FEATURE 1: ROUTING
Adapter interface: send_alert, check_delivery, receive_callback, sync_status.
Adapters: Simulator112, SimulatorKaavalUthavi, SimulatorBSafe, TrustedContactSMS, FCM.
Status: DETECTED, CREATED, DISPATCHED, DELIVERED, ACKNOWLEDGED, RESPONDING, REACHED,
RESOLVED, CLOSED, plus CANCELLED and FAILED. Server rejects illegal transitions.
Idempotency keys, retries with backoff, escalate if unacknowledged after 30 s.
Dashboard log shows who confirmed REACHED/RESOLVED, when, and whether simulated.

FEATURE 2: SILENT MODE
Triggers: card button pattern (primary), secret phrase said twice, saved gesture,
“I think I am being followed” mode (starts location trail and check-in timer).
No sound or visible alarm. Android microphone runs only in a user-started foreground
service with its notification. Cancel PIN and duress PIN.
Deliberate triggers bypass the ML model.

FEATURE 3: EVIDENCE VAULT
Consent per type (audio, photo, video). Record in 5 s chunks.
For each chunk on device: SHA-256, signature (Keystore ECDSA), sequence number,
previous hash, capture time; encrypt with AES-256-GCM using a per-incident data key
wrapped by KMS; upload over TLS 1.3; queue offline.
Server re-verifies hash and signature, adds RFC 3161 timestamp, appends to a
hash-chained audit table (no UPDATE/DELETE grant), anchors daily chain head to
object-locked storage.
MFA, role-based access, every view and export logged, short-lived signed URLs,
second approval for responder export.
Delete: explicit request, 72 h delay, then destroy the incident key and files;
keep a minimal audit entry without media. Optional user-chosen legal hold.
Export: original files, manifest.json, signatures, custody log, verify.py, and a
draft data sheet to support a Bharatiya Sakshya Adhiniyam s.63 certificate.
State that signing by the responsible person and an expert is still needed.

FEATURE 4: MAP
Incident pin, accuracy circle, trail, “last known” label with age when stale,
streetlight nodes and health, police stations and hospitals from OpenStreetMap.
Without GPS, show the location of the node that heard the card, marked approximate.

ADDITIONS
Journey check-in timer, device heartbeat, offline store-and-forward,
communication-path panel, English/Tamil/Hindi.

ML
Use mouna_sensor_dataset.csv (synthetic) and train_sensor_model.py. Never use
scenario, subject or lat/lon as features. Risk = model probability + rules; one weak
signal (GPS loss, disconnect, audio) cannot dispatch alone. Report recall, precision,
F1, false alarms per hour and per-scenario errors. Replace synthetic data with real
recordings before claiming accuracy. Keep photo/video classification out of dispatch.

SECURITY
No hardcoded secrets, rate limits, input validation, MQTT over TLS with per-device
credentials, signed LoRa packets with replay protection, consent records, data
minimisation, retention limits.

BUILD ORDER (each step must run before the next)
1 incidents + state machine + tests  2 dashboard + map  3 card/simulator + model
4 silent triggers  5 evidence vault + tamper test  6 adapters  7 streetlight relay

ACCEPTANCE DEMO
Press card button -> incident on map in under 5 s -> simulator delivers and
acknowledges -> responder marks REACHED then RESOLVED -> evidence verifies ->
change one byte in a copy -> verification fails -> turn off internet -> alert
travels by LoRa -> reconnect -> no duplicate incident.
```
