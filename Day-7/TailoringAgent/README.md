# Tailoring AI Agent — Day 7

A beginner-friendly LangGraph workflow for a tailoring shop.

## What it demonstrates
- Customer Assistant collects tailoring requirements.
- Order Manager validates a structured Pydantic hand-off.
- Four LangGraph nodes: `customer_assistant`, `prepare_order`, `owner_approval`, `save_order`.
- Human approval uses LangGraph `interrupt()` and resumes with `Command(resume=...)`.
- Safe mode saves only after approval.
- An intentional unsafe mode demonstrates why saving before approval is a problem.

## Setup

Python 3.10+ is required.

### Windows PowerShell
```powershell
py -m venv .agent
.agent\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

### macOS / Linux
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

## Run
```bash
python main.py
```
Enter the order details. At the approval prompt, type `yes` or `no`.
- YES: one row is saved to `data/orders.csv`.
- NO: no row is saved in safe mode.

Count saved data rows (excluding the header):
```bash
python count_orders.py
```

## Day 7 break-it-on-purpose experiment
1. Open `.env`.
2. Change `UNSAFE_SAVE_BEFORE_APPROVAL=false` to `UNSAFE_SAVE_BEFORE_APPROVAL=true`.
3. Run `python main.py`, enter a test order, and reject it with `no`.
4. Run `python count_orders.py`. The rejected order was already saved.
5. Explain: the side effect happened before the human approval interrupt. Rejecting afterward does not automatically undo the write.
6. Set the value back to `false`. This restores the safe ordering.

Unsafe mode is for the workshop experiment only. Keep it false for normal use.

## GitHub
The `.gitignore` excludes `.env`, virtual environments, Python caches, and local order data. Before pushing, inspect the GitHub repository and verify `.env` is absent.

```bash
git init
git add .
git status
git commit -m "Build Day 7 tailoring approval workflow"
git branch -M main
git remote add origin YOUR_GITHUB_REPOSITORY_URL
git push -u origin main
```
Replace the URL with your own repository URL. Do not commit API keys or passwords.

## Project structure
```text
Tailoring_AI_Day7/
├── .env.example
├── .gitignore
├── README.md
├── requirements.txt
├── main.py
├── count_orders.py
├── src/
│   ├── __init__.py
│   ├── models.py
│   ├── storage.py
│   └── workflow.py
└── data/
    └── .gitkeep
```

This is a workshop demo, not production software. Add appropriate privacy, security, backup, and database controls before handling real customer data.
