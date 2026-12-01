# Tailoring AI Team — Day 8

A Day 8 multi-agent workshop implementation adapted from the bakery example to a tailoring shop.

## Team
- Sales & Support: answers customer questions and collects order details.
- Marketing: drafts social posts when the owner asks.
- Operations: saves an order and creates a receipt only after owner approval.
- Supervisor: routes requests, applying Python code rules before asking the LLM.

## Setup
Python 3.10+ recommended.

Windows PowerShell:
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

Add your Groq key to `.env`:
```text
GROQ_API_KEY=your_real_key_here
```
Never upload `.env` to GitHub.

## Configure your shop
Edit `src/tools.py`. Replace the placeholder service prices, opening hours and FAQs with your actual business information. Prices are intentionally blank so the agent does not invent them.

## Run
```bash
python main.py
```
Try:
- `Do you stitch blouses?`
- `What services do you offer?`
- `Owner: write an Instagram caption introducing our tailoring services.`
- `quit`

For an order, the assistant needs customer name, phone, garment, service, quantity and requested delivery date. Once complete, the graph pauses and asks the owner to approve. YES saves to `data/orders.csv`; NO declines without saving.

## Day 8 break-it-on-purpose task
1. Run safely once and inspect `team.log`.
2. In `src/team.py`, temporarily comment out the section labelled `CODE RULES FIRST`.
3. In `main.py`, change `recursion_limit` from 15 to 6.
4. Run an order request. Observe routing/log output; the supervisor may route incorrectly or repeat work, and LangGraph may raise `GraphRecursionError`. Exact behavior depends on the model response.
5. Restore the code rules and recursion limit to 15.

The recursion limit is a safety stop, not a substitute for correct routing rules.

## Five sign-off tests
1. Customer service question routes to Sales.
2. Price question calls `get_price`; missing price is not guessed.
3. Complete order pauses for owner approval; YES saves one row.
4. Owner social-post request routes to Marketing.
5. Owner rejects an order; no row is saved in safe mode.

Check `team.log` for supervisor and worker activity. `.env` and `team.log` are excluded from Git by `.gitignore`.

## GitHub
```bash
git init
git add .
git status
git commit -m "Build Day 8 tailoring multi-agent team"
git branch -M main
git remote add origin YOUR_GITHUB_REPOSITORY_URL
git push -u origin main
```
Replace the URL with your own repository. Confirm `.env` and `team.log` are not staged.

This is a workshop prototype, not production software. Add privacy, authentication, durable storage, backups and human review before real customer use.
