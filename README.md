# AI Wallet — ET Ai

A local-first expense tracker with a responsive navy, white and emerald dashboard. 
The project uses vanilla HTML/CSS/JavaScript, a Python 3.10+ FastAPI backend running on Uvicorn and SQLite. No npm installation is required. Tesseract OCR is required for local receipt image extraction.

## Windows setup

1. Extract all files in this archive directly into:
   `C:\Users\Bhara\OneDrive\Desktop\ET Ai`
2. Install Python 3.10 or later if not already installed. Ensure the python command is available.
3. Open PowerShell and run these commands (after installing the requirements, start.bat also works):

   ```powershell
   cd "C:\Users\Bhara\OneDrive\Desktop\ET Ai"
   python -m pip install -r requirements.txt
   python server.py --open
   ```

4. Open http://127.0.0.1:8765 if the browser doesn't open automatically.
5. Choose **Create account**, enter a name, email and a password of at least 12 characters. No email is sent; email is a local account identifier.
6. If upgrading, leave the existing wallet import checked on the first account to copy your previous data. The original single-wallet database record remains as a backup. Later accounts cannot import it.
7. Sign in and use Personal wallet, or switch to Sample data for a demonstration. Demo and personal data are separate for each account.
8. Set a monthly budget under Budget planner. Upload a receipt or enter an expense manually. Review and save it.

## Step 1 — FastAPI migration
This update replaces the HTTP server with explicit FastAPI routes. The frontend, .env, Tesseract installation, database schema, existing accounts and wallet data do not need to change. Stop the old server, back up the project and database, and extract the update into your existing project folder. Install the requirements and restart using the Windows setup commands above.

- Health check: http://127.0.0.1:8765/api/health
- Local interactive API documentation: http://127.0.0.1:8765/docs (Swagger UI assets require internet access).
- API paths and JSON response formats remain compatible with the current frontend.
- Local-only host and origin checks, authentication, request-token checks and cookie settings remain in effect. The public health endpoint reveals no wallet or configuration data.
- This is not a public deployment. Docker, PostgreSQL and production security are later roadmap steps.

## Applying the receipt intelligence update (previous update)

Stop the existing server (Ctrl+C). Back up your existing project folder and especially data/wallet.sqlite3. Extract this update archive in the existing ET Ai folder, **replacing the included files**. It does not contain or replace .env, data/, .env.example, or start.bat. Install the requirements if using FastAPI, then run python server.py --open again; existing accounts, sessions and wallet data remain unchanged.

Install Tesseract with English language data. On Windows, use winget install --id UB-Mannheim.TesseractOCR. The backend checks PATH and standard Windows install paths. If Settings does not show Local OCR: Installed, add TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe to your existing .env (or the actual installed path) and restart. No additional OCR pip package is needed.

On Scan receipt, upload an image, click Read receipt locally, review and correct the text, remove unnecessary sensitive data, then click Analyze reviewed text with AI and explicitly confirm. Only the approved text is sent to nrouter; the image is processed locally and not intentionally retained. Review the final values and click Save expense. The OCR text is not saved to the wallet automatically. Manual entry remains available, and you can paste receipt text if Tesseract is unavailable.

## Receipt intelligence

- Upload or drop up to ten JPEG, PNG or WebP images (8 MB each). The batch stays in memory while you review receipts one by one. Save each validated expense to advance. Use Skip current or Clear batch to discard unsaved inputs. Leaving the page or refreshing discards unsaved batches.
- Common sensitive patterns are automatically masked after OCR. For manually pasted text or edits, use **Mask sensitive text** before analysis. The backend refuses to transmit text still matching its local masking patterns. Masking is best-effort, not a guarantee: always review names, personal addresses, identifiers, card digits and other private data yourself. Required nrouter guardrails remain enabled and no blocked request is retried automatically.
- **Extract details offline** uses deterministic local parsing rules. Unknown or conflicting totals and ambiguous dates are intentionally left blank. This works even when nrouter is unavailable. Confirm every field, currency and item; the parser is not universal and supports common receipt layouts with decimal amounts. It does not invent a total or dollar amount. No receipt image or text is shared with AI during offline extraction.
- **Price history** groups saved line-item prices by normalized item name, within the wallet's currency. The latest amount at each merchant and the recorded low/high are shown across saved transactions. New expense records retain their currency. Older records had no currency field and use the current wallet label, so verify old records' units. This is not live pricing or unit-price comparison: different quantities and package sizes may make the historical amounts incomparable.
- The original data/ folder, .env, and authentication files remain untouched by the update archive. Back up your project before applying it.

## Account security and scope

Passwords are salted and hashed with PBKDF2-HMAC-SHA256 (600,000 iterations). Local accounts are matched by normalized email. Session cookies are HttpOnly and SameSite=Strict; session tokens are randomly generated, hashed in SQLite, and expire after 24 hours. Logout revokes the active session. Wallet and AI API endpoints require a valid session, and wallet operations require a session-bound request token. Authentication attempts are limited locally. New accounts start with their own empty personal wallet and separate demo wallet.

The server is still a single-computer localhost application. It uses local HTTP, not production HTTPS. User records, receipts and expenses are not encrypted at rest; protect the computer and database, and be aware that OneDrive may sync them. Anyone with direct filesystem access can access the database. Email verification, password recovery, social login and MFA are not implemented. All local accounts share the configured nrouter service and its usage costs. Do not expose this server on the public Internet.

Stop the server by pressing Ctrl+C in the terminal. The app is designed for personal local use, not public internet access.

## Connect nrouter (optional)

Copy `.env.example` to `.env` (in PowerShell: `Copy-Item .env.example .env`). Edit it privately in VS Code.

Set:

- `NROUTER_API_KEY`: your private API key
- `NROUTER_CHAT_ENDPOINT`: the exact HTTPS chat-completions URL from your nrouter account documentation
- `NROUTER_CHAT_MODEL`: an available text model ID (also used for receipt analysis)
- `NROUTER_RECEIPT_MODEL`: optional separate text model ID for receipt analysis
- `NROUTER_VISION_MODEL`: retained for backward compatibility as a last-resort model ID for text analysis if no chat model is configured

Restart the server. Settings displays whether credentials are configured, not whether a live request has succeeded. The adapter expects OpenAI-compatible chat completion JSON with plain text messages. It never transmits receipt images to the AI gateway. Actual compatibility depends on your configured provider, models and account; it has not been live-tested with a key. No key is exposed to browser code. Never commit .env to Git, share it, or upload it to a public repository. If OneDrive sync is active, your local folder—including .env and wallet database—may be synced to your Microsoft account. Consider excluding sensitive files from sync or moving the private configuration/data to a protected local location if necessary.

Receipt text analysis requires explicit review and approval before text is transmitted. Required provider guardrails remain enabled. An OCR result can be incorrect; verify the original image and final fields. Unknown or unreadable data should be left blank and corrected in the review form. No fake receipt results are generated. A failed or unconfigured AI request leaves manual entry available. The local assistant is a deterministic calculation helper, not a language model. The connected assistant sends a limited summary of the selected month's data to your configured service.

## Features

- Dashboard, six-month spending bar chart, category breakdown, recent transactions
- Camera/file upload (JPEG, PNG, WebP), editable itemized data and optional tax
- Receipt review before save; duplicate warning
- Manual expense add, edit, delete; category and merchant search; CSV export
- Monthly and category limits and in-app utilization alerts
- Current/previous full-month comparison, same-period comparison, simple forecast
- Purchase address and consent-based upload coordinates; OpenStreetMap links
- Local Tesseract OCR, optional nrouter text analysis and chat; local summary fallback
- Subscription tracking and savings goals; JSON export; light/dark modes
- SQLite storage in data/wallet.sqlite3, separate personal/demo data

All money is stored as integer cents. Currency setting relabels amounts, it does not convert them. Subscriptions and goals are tracked independently of expenses; add actual subscription payments as transactions. No shared-cloud database, recurring background notifications, or PDF scanning is included. Camera capture depends on the browser/device. The app binds to localhost; the Windows browser can open it, while a phone on another device cannot connect to localhost. Do not expose this local single-user server publicly without adding proper authentication, HTTPS and access controls.

## Files

- receipt_tools.py — deterministic local masking and offline parsing

- server.py — local FastAPI server, authentication, session management, SQLite persistence, optional AI adapter
- static/index.html, static/style.css, static/app.js — application interface and calculations
- static/login.html, static/login.css, static/login.js — sign-in and registration interface
- .env.example — configuration template
- start.bat — Windows launcher
- data/ — automatically created on first launch, stores SQLite database
- requirements.txt — Python backend dependencies
- tests.py — local HTTP smoke test with actual OCR on a synthetic sample and simulated AI output

Run `python tests.py` to exercise the server in a temporary copied directory and verify registration, login, logout, password hashing, account isolation, legacy migration, session expiry, request-token checks, unconfigured AI fallback and persistence. Run node calculations.test.cjs if Node.js is installed to verify calculation logic.

- fixtures/ocr-sample.png — synthetic, non-personal receipt used only in tests.
