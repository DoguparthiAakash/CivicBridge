# CivicBridge
Community issue reporting and assistance discovery. Prototype, not an official government or emergency service.

## Local setup (Python 3.12 recommended)
```
python -m venv .venv
```
Windows PowerShell: `.venv\Scripts\Activate.ps1` (or use `.venv\Scripts\python.exe` directly). Linux/macOS: `source .venv/bin/activate`.
```
pip install -r requirements.txt
python app.py
```
Open http://localhost:8000. SQLite is created automatically. Test: `python -m unittest discover -s tests`.

## Azure deployment
1. Create an Azure resource group and a general-purpose v2 Storage Account (standard LRS). Copy its connection string from Access keys; keep it secret.
2. Create a Linux Azure App Service with Python 3.12 runtime. Select a suitable pricing tier; check charges first.
3. In App Service environment variables add `AZURE_STORAGE_CONNECTION_STRING`, `ADMIN_KEY` (a long random secret), and `SCM_DO_BUILD_DURING_DEPLOYMENT=true`. Restart after changes. The app creates the CivicReports table automatically. Do not commit secrets.
4. Set startup command to `gunicorn --bind=0.0.0.0:8000 app:app` in App Service configuration.
5. From the project directory use Azure CLI after `az login`: `az webapp up --name YOUR_UNIQUE_APP_NAME --resource-group YOUR_GROUP --runtime 'PYTHON:3.12'` (target the existing app). Alternatively use the VS Code Azure App Service extension to deploy this directory. Check deployment logs and browse the HTTPS app URL. `/health` should show storage azure.
6. Optional GitHub Actions deployment: set repository variable AZURE_WEBAPP_NAME and secret AZURE_WEBAPP_PUBLISH_PROFILE from the App Service publish profile (requires publishing authentication enabled). Manually run workflow. Prefer federated identity for production.
7. Delete the resource group when finished if it contains only project resources, to avoid ongoing charges.

## Admin status update
Set ADMIN_KEY locally or in Azure. Use curl (curl.exe on Windows):
```
curl -X PATCH http://localhost:8000/api/reports/REPORT_ID -H 'Content-Type: application/json' -H 'X-Admin-Key: YOUR_SECRET' -d '{"status":"Resolved"}'
```
Use GET /api/reports to find IDs. Status values: Open, In progress, Resolved. No admin UI is included.

## Architecture
Browser -> Flask REST API -> SQLite locally or Azure Table Storage in cloud. Dashboard computes aggregate counts from reports. Public location links use OpenStreetMap. No paid map API required.

## Limitations and production roadmap
Anonymous public reporting and volunteer interest counters are a demo, not identity-verified matching. No emergency dispatch, government integration, private messaging, or automatic resolution. Before public launch add authentication (Microsoft Entra External ID or equivalent), moderation, abuse/rate limits, verified volunteer workflows, pagination, retention/deletion controls, monitoring and managed identity. Avoid collecting sensitive data; use approximate public locations. Azure deployment is not verified by the author. Costs depend on region and tier.
