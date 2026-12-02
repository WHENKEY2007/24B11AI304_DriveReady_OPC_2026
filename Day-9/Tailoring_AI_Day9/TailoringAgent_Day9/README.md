# Tailoring AI Bot — Day 9

## Included
- Telegram bot: `/start`, `/menu`, `/myid`
- Day 8 team: Sales, Marketing, Operations and Supervisor
- Owner approval buttons before saving an order
- Google Sheets order storage with CSV fallback
- `team.log` activity log

## Setup
Python 3.10+.

Windows:
```powershell
py -m venv .venv
.venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```
macOS/Linux:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Fill `.env` with your Groq key, Telegram token, owner chat ID, Google Sheet title and credentials filename. Put your service-account JSON in this folder as `credentials.json` and share the Google Sheet with its `client_email` as Editor. Enable Google Sheets API.

Run `python main.py`. Start the Telegram bot, send `/myid`, put that ID into `OWNER_CHAT_ID`, restart, then test `/menu`.

## Configure `/menu`
Edit `SERVICES` in `src/tools.py`. Replace `None` with your real prices. Unconfigured prices appear as "Price to be confirmed". Do not invent prices.

## Sheet headings
The `orders` worksheet is created with: `customer_name, phone, garment, service, quantity, delivery_date, measurements, instructions, estimated_total, status, created_at`.

## Day 9 break-it experiment
1. Approve a test order while the Sheet is shared correctly.
2. Temporarily remove the service account's Editor access.
3. Approve another test order. Google Sheets should fail and the app should save it to `data/orders.csv`.
4. Inspect `team.log` for the Sheets error and CSV fallback.
5. Share the Sheet with the service account again.

## GitHub safety
`.gitignore` excludes `.env`, `credentials.json`, `team.log`, order CSV and virtual environments. Before pushing run:
```bash
git status
git check-ignore .env credentials.json team.log
```
Never upload secrets or customer data. This is a workshop prototype; use dummy data for testing.
