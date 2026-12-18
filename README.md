<<<<<<< HEAD
# MOUNA — Windows-friendly local safety operations demo

**This is a hackathon software prototype, not an emergency service or deployable personal safety device.** All incidents, device identities, police/service routes, responder acknowledgements, and locations are simulations. It must not be relied on for personal safety.

## Upload your PDF of photos

1. Open MOUNA in your browser.
2. Choose **Photo references** on the left sidebar.
3. Click **Choose a PDF file or drop it here** and select the single PDF.
4. Confirm that the adults depicted consent to this use and the photos were staged safely.
5. Click **Upload reference PDF**. The uploaded name and page count appear under Uploaded references.
6. You can download or remove the reference PDF there.

Limit: 25 MB and 200 pages; password-protected/unreadable PDFs are rejected. The PDF is stored encrypted on this machine and is separate from incident evidence. It is **not** used for image recognition, model training or dispatch. Please do not upload private photos to public services or commit them to a repository.

## What is implemented

- FastAPI backend, SQLite persistent incidents, legal state transition enforcement, event-key deduplication, automatic simulator delivery and acknowledgement, logged simulated alternative routing if acknowledgement times out, explicit operator-confirmed REACHED / RESOLVED.
- Responsive plain HTML/CSS/JS dashboard, schematic demo map with zoom/pan, accuracy indication, relay health and incident table, audit log, routing diagram.
- Random Forest trained using the supplied CSV and script. Held-out synthetic subject split, precision, recall, F1, confusion matrix and per-scenario error rates; output is a possible emergency pattern, never a crime classification. Additional conservative corroboration rule gates AI-only alerts.
- Simulated card SOS, gesture, twice-confirmed phrase, deliberate followed alert, journey check-in timer, normal and duress PIN flow, limited invalid PIN attempts.
- Local AES-256-GCM records encrypted under per-incident keys, wrapped by a local master key; software ECDSA signatures, SHA-256 content chain and append-only SQLite audit table, simulated five-second synthetic snapshots when enabled; tamper-copy test, signed export bundle, legal hold and scheduled 72-hour deletion while server runs.
- Simulated HMAC-authenticated LoRa packet with timestamp and persistent counter/replay guard. PDF reference upload with local encryption and consent confirmation.
- Integration test and supplied ML dataset, generator and training script included.

## Deliberate prototype limitations

This is a compact local substitute for the requested multi-service architecture: FastAPI + SQLite + vanilla frontend, rather than PostgreSQL/PostGIS, Redis, MQTT, Next.js, Flutter/Android, firmware and a cloud object store. The streetlight relay, radio, GPS, maps (schematic, not OSM), messaging services and responders are simulated. There is no real card, Android service, camera/mic, live phrase recognition, BLE, FCM/SMS, official emergency integration, real 112 calling, movement trail, hospital/station routing, live device heartbeat, or field validation. The phrase and gesture controls are explicit simulated triggers. No actual contacts are notified. The demo route does not transfer media over LoRa. It is English-only.

The backend is local, single-operator and not designed for public exposure or real evidence. PINs are PBKDF2-hashed, but this is not MFA/role-based access. Master and signing keys are local software files, not a hardware-backed keystore/KMS. There is no TLS, trusted timestamp, external chain anchoring, storage lock, second approval or independent key attestation. Local data may be recoverable from disk/backups/WAL and deletion is not certified secure erasure. The duress flow only hides the incident in the visible incident list; an admin/audit interface can reveal it; not safe for real covert use. No legal or evidentiary certification is claimed. Export contains a draft data sheet only. Real deployment would require a threat-model, consent, access controls, privacy and security review, authenticated responder integration, hardware validation, regulatory review and actual time-based field recordings.

The dataset is synthetic; the held-out subject split has no real-world meaning. Per-hour false alarms require real timed observations; the supplied rows do not encode duration. Do not generalize its metrics to real-world safety.

## Development and tests

`python tests/test_acceptance.py` performs an isolated test of incident transitions, ECDSA/AES-GCM evidence verification, tampering, offline simulated routing, event deduplication, normal/duress PINs, AI cancellation and PDF consent/upload/download/removal. It uses a temporary local database and generates a blank test PDF. It does not touch your data.

`data/` contains the untouched provided dataset, generator, training script and original build brief, plus the trained joblib model, metrics and training report. To retrain with supplied script: `cd data` and run `python train_sensor_model.py`. The packaged metrics correspond to the packaged synthetic model. Regenerate metrics if modifying data/model. Never load untrusted joblib files.

All user data is written to `runtime/` beside app.py, including the SQLite DB and keys. Keep that directory private. Stopping the server does not erase it. Back up keys only if you actually need to preserve demo data. To reset the entire demo, stop the server and remove/rename the runtime folder; this permanently removes accessible demo records and keys (not certified erasure). The package includes no user photos or live runtime database.
=======
# Mouna-khacks
TEAM NAME - TECH TITANS /n
TEAM LEADER - PAVITHRA V
GITHUB ID'S OF TEAM MEMBERS
1. https://github.com/Pavithra-1234-collab
2. https://github.com/aashritha-sathyanarayana
3. https://github.com/hiba230706
4. https://github.com/jaisudha
>>>>>>> 2e28c981d178cee8469b8910f0ed1621423be52f
