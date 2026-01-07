# Quick Start — Run The App

## Windows one-command runner (auto-restart)
Use the bundled scripts after installing dependencies once (`pip install -r requirements.txt`).

```cmd
cd c:\Users\OS\Downloads\projectPEPO
run_server.cmd
```

- Detects `.venv\Scripts\python.exe` automatically; falls back to `py -3`, `py`, or `python`.
- Keeps the Flask server running on `http://localhost:8080` and auto-restarts after crashes. Press `Ctrl+C` or close the window to stop.

PowerShell version (same behavior, configurable port):

```powershell
cd c:\Users\OS\Downloads\projectPEPO
./run_server.ps1 -Port 8080
```

Health check: `http://localhost:8080/api/health`

---

## Flask manual setup (recommended for first install)
```powershell
Set-Location "c:\Users\User\OneDrive\Documents\project"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python .\app.py
```
Open `http://localhost:5000/login_red.html`. Health: `http://localhost:5000/api/health`.

Or auto-open:
```powershell
python .\start_server.py
```

## Node + SQLite (optional)
```powershell
Set-Location "c:\Users\User\OneDrive\Documents\project"
npm install
node .\server_sqlite.js
```
Open `http://localhost:3001/login_red.html`.

## Tips
- Do not open `file:///.../login_red.html`; use `http://localhost:PORT/...`.
- Run one backend at a time and match ports.
