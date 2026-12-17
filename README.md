# SmartDine AI — Restaurant Billing & Intelligence
Individual technical assessment demo. Python 3.11 recommended.

## Run on Windows
Extract ZIP, open folder in VS Code, double-click run.bat or execute:
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```
Open http://localhost:8501. Demo email: admin@smartdine.demo; password: SmartDine@123. The database and sample menu are created automatically. No API key required for billing.

## Features and walkthrough
Sign in, open New bill, add two dishes, select table/order type and payment method, apply discount and demo tax, confirm payment and download PDF. Payment is recorded manually, not processed. Check Bill history, CSV export, Dashboard, and stock reduction. Menu & inventory supports adding, editing, restocking and disabling dishes. AI insights provides aggregate analytics and an optional Groq assistant. Forecast requires three distinct sales dates; it is an exploratory linear regression, not a validated prediction.

## Optional LLM
Create `.streamlit/secrets.toml` locally with `GROQ_API_KEY = "your-key"` or set it in cloud secrets. Never commit this file. The assistant sends aggregate revenue, top dishes and low-stock data only, not customer names. Model availability depends on Groq; errors fall back to rule-based answers. Optional DEMO_EMAIL and DEMO_PASSWORD secrets override public demo defaults.

## Deployment
1. Create a GitHub repository and upload the extracted project contents (including .streamlit/config.toml, excluding secrets and database). Or use git init, git add ., git commit -m "Initial demo", git branch -M main, git remote add origin YOUR_REPO_URL, git push -u origin main.
2. Sign in at https://share.streamlit.io with GitHub. Create app from repository, main branch, app.py entrypoint. Select Python 3.11 if available. Add optional secrets in advanced settings.
3. Deploy and open the generated public URL in an incognito window. Test login, checkout, invoice, inventory and assistant. Submit actual URL, same URL for login, demo credentials, and GitHub repository URL.
4. SQLite on Streamlit Cloud is local and may reset on reboot/redeploy; this is a demo, not durable production storage. All evaluators share demo data. Do not use real customer information.

## Architecture
Browser → Streamlit UI/session state → Python service functions → SQLite. Checkout uses BEGIN IMMEDIATE to validate stock, calculate amounts in integer paise, save immutable price/name snapshots and decrement stock atomically. SQL parameters prevent injection. PDF is generated from saved invoice records. Analytics uses read-only aggregate SQL, Pandas and Plotly; optional Groq prompt constrains responses to supplied facts. No arbitrary SQL execution by LLM. Forecast uses daily revenue and linear regression.

## Tests
`python -m unittest discover -s tests -v` tests calculation, checkout, insufficient stock rollback and empty cart. Also manually verify login, menu edit, cart changes, PDF, history and deployment. Automated tests are not a substitute for browser testing.

## Limitations
Single demo administrator, no payment gateway, no statutory GST compliance, no kitchen ticket or ingredient-level stock, no durable cloud database, no validated forecast. Tax is configurable and illustrative. Public demo credentials are intentionally shared. Production would require hashed per-user credentials, roles, durable DB, audit logging and payment integration.

## Submission template
Application URL: [actual deployed URL]
Login URL: [same URL]
Email: admin@smartdine.demo
Password: SmartDine@123
GitHub repository: [actual repository URL]
