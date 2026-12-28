# W-Ai
Workers AI

W-Ai is an original, voice-first worker assistance prototype for EY Techathon 7.0.
The repository currently provides an explicitly labelled Flutter demo and a FastAPI MVP with SQLite persistence.

## Run the API locally

```powershell
cd services/api
python -m pip install -r requirements.txt
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/docs` and use one of these development bearer tokens:

- Worker: `demo-worker-token`
- Supervisor: `demo-supervisor-token`
- Admin: `demo-admin-token`

These tokens are development-only demonstrations, not production authentication.

## Run tests

```powershell
cd services/api
python -m pytest -q
```

## Flutter worker prototype

```powershell
cd apps/worker
flutter pub get
flutter analyze --no-fatal-infos
flutter test
flutter run
```

Flutter, provider, OCR, speech, telemetry, hardware, production authentication and deployment integrations require separately authorized configuration.
