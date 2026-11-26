# FlowHCM CLI & Python SDK

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen.svg)](#installation)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A zero-dependency, open-source command-line interface and Python SDK for **any FlowHCM HRMS portal**.

It brings your entire FlowHCM Employee Self-Service (ESS) web portal into your terminal: attendance calendars, missing-day auto-fill, web clock-in/out, remote work (WFH), leave requests & balances, expense claims, HelpDesk tickets, managerial approvals, payslips, and company announcements.

---

## Why FlowHCM CLI?

- **Works with Any FlowHCM Server**: Configurable via `.env`, interactive setup (`flowhcm init`), or CLI flags (`--base-url`, `--origin`, `--client-id`). Nothing is hardcoded to a single company.
- **Zero External Dependencies**: Built 100% on Python 3.8+ standard library (`urllib`, `json`, `argparse`, `dataclasses`, `calendar`, `gzip`). No `pip install` or virtual environment required to run.
- **5-Second Setup via Browser cURL**: Paste a cURL command from Chrome/Firefox DevTools and the CLI automatically extracts your server URL, portal origin, client ID, session token, and employee profile.
- **Scriptable & Automatable**: Supports `--json` output on all read commands, `--dry-run` previews on write commands, and `-y` non-interactive confirmation for cron jobs and scripts.

---

## Installation

### Option 1: Run directly (Zero install)

```bash
git clone https://github.com/<your-username>/flowhcm-cli.git
cd flowhcm-cli
./flowhcm.py --help
```

### Option 2: Install globally as `flowhcm`

```bash
pip install -e .
flowhcm --help
```

*(In all examples below, you can use `flowhcm` if installed globally, or `./flowhcm.py` if running from the repo.)*

---

## Quickstart (30 Seconds)

### Step 1: Run the Interactive Setup Wizard

```bash
./flowhcm.py init
```

You can choose either:
1. **Paste a cURL command from DevTools** *(Recommended — auto-detects your company's API server, portal URL, client ID, token, and employee profile)*
2. **Manual Email/Password Login** *(Prompts for your company's API Base URL, Portal URL, Client ID, Email, and Password)*

#### How to copy a cURL command from your browser:
1. Log into your company's FlowHCM web portal in Chrome/Edge/Firefox.
2. Open **DevTools** (`F12` or `Cmd+Option+I` / `Ctrl+Shift+I`) → **Network** tab.
3. Click any API request to `.../api/...` (e.g. `GetAttendanceDataForDashboard` or `GetDashBoardData`).
4. Right-click the request → **Copy** → **Copy as cURL**.
5. Run `./flowhcm.py auth set-curl` and paste it (press `Ctrl+D` or `Enter` twice to submit).

### Step 2: Verify Connection

```bash
./flowhcm.py auth status
./flowhcm.py dashboard
```

---

## Configuration (`.env`)

Your credentials and server settings are stored locally in `.env` (which is gitignored and never committed). You can also inspect [`.env.example`](.env.example).

The CLI searches for `.env` in this order:
1. Explicit `--env-file /path/to/.env` flag
2. `./.env` (current working directory)
3. `<repo>/.env`
4. `~/.config/flowhcm/.env`

### Environment Variables

| Variable | Required | Description | Example |
|:---|:---|:---|:---|
| `FLOWHCM_BASE_URL` | Yes | Your FlowHCM API server URL | `https://apiXX.flowhcm.com/api` |
| `FLOWHCM_ORIGIN` | Recommended | Your company's FlowHCM web portal URL | `https://company.flowhcm.com` |
| `FLOWHCM_CLIENT_ID` | Yes | Company client identifier (`client_id` header) | `YOUR_CLIENT_ID` |
| `FLOWHCM_TOKEN` | Yes | Active session token (`token` header) | `ABC123...==` |
| `FLOWHCM_CURRENT_USER` | Recommended | Session rights header (`currentuser` header) | `1024` |
| `FLOWHCM_EMPLOYEE_ID` | Auto-filled | Numeric employee ID | `1001` |
| `FLOWHCM_EMPLOYEE_NAME` | Auto-filled | Display name in FlowHCM | `Jane Doe` |
| `FLOWHCM_TIMEZONE` | Optional | IANA timezone for token validation (default `UTC`) | `Asia/Karachi` |
| `FLOWHCM_SHIFT_IN` | Optional | Default shift start time (default `09:00:00`) | `09:00:00` |
| `FLOWHCM_SHIFT_OUT` | Optional | Default shift end time (default `18:00:00`) | `18:00:00` |
| `FLOWHCM_SHIFT_OVERNIGHT` | Optional | Set `true` if shift crosses midnight (default `false`) | `false` |

### Global CLI Overrides

Every command supports overriding `.env` settings on the fly:

```bash
flowhcm --env-file ~/.config/flowhcm/work.env dashboard
flowhcm --base-url https://apiXX.flowhcm.com/api --token "..." auth status
flowhcm --json attendance status --month 11 --year 2026
```

---

## Command Reference

### 1. Setup & Authentication (`init`, `auth`)

```bash
# Guided setup wizard (cURL or login + default shift)
flowhcm init

# Refresh credentials from a browser DevTools cURL command
flowhcm auth set-curl
flowhcm auth set-curl "curl --url 'https://...' -H 'token: ...'"

# Log in directly with email and password
flowhcm auth login --email user@company.com

# Check if your current session token is valid
flowhcm auth status

# Update only the token string
flowhcm auth set-token "NEW_TOKEN=="
```

---

### 2. Attendance (`attendance`)

#### View Monthly Calendar & Flags
```bash
flowhcm attendance status
flowhcm attendance status --month 11 --year 2026
```

#### Detect Unfiled Absent Days
```bash
flowhcm attendance missing --month 11 --year 2026
```

#### Auto-Fill All Missing Days
Automatically detects absent days without a request and submits them using your configured shift (or custom flags):
```bash
# Preview without submitting
flowhcm attendance auto-fill --month 11 --year 2026 --dry-run

# Submit using default shift from .env
flowhcm attendance auto-fill --month 11 --year 2026 -y

# Submit with an explicit overnight shift (6:00 PM -> 3:00 AM next day)
flowhcm attendance auto-fill --month 11 --year 2026 \
  --sign-in 18:00:00 --sign-out 03:00:00 --overnight -y
```

#### Submit Custom Attendance Requests
```bash
# Specific days (1st, 2nd, and 5th through 9th)
flowhcm attendance submit --year 2026 --month 11 --days 1,2,5-9 -y

# Weekdays only (Mon-Fri) for a whole month
flowhcm attendance submit --year 2026 --month 11 --weekdays mon-fri -y

# Date range excluding specific dates
flowhcm attendance submit --from 2026-11-01 --to 2026-11-15 \
  --weekdays mon-fri --exclude 2026-11-09 -y

# Weekend / Holiday / Special reason (reason-type-id: 3=Other, 4=Forgot)
flowhcm attendance submit --year 2026 --month 11 --days 1 \
  --reason "Project launch day" --reason-type-id 3 -y
```

#### Web Clock-In / Clock-Out & Remote Work (WFH)
```bash
flowhcm attendance punch --type in --remarks "Starting shift"
flowhcm attendance punch --type out --remarks "Ending shift"
flowhcm attendance remote --date 2026-11-26 --remarks "Working from home"
```

#### Manage Submitted Requests & Approval Routes
```bash
flowhcm attendance list --page-size 20
flowhcm attendance list --from 2026-11-01 --to 2026-11-30
flowhcm attendance route <request_id>
flowhcm attendance cancel <request_id> --reason "Wrong time selected"
```

---

### 3. Leave Management (`leave`)

```bash
# View remaining leave quotas (Annual, Sick, Unpaid, etc.)
flowhcm leave balance

# Submit a leave request (auto-resolves quota & checks balance)
flowhcm leave submit --type sick --from 2026-11-10 --reason "Not feeling well" -y
flowhcm leave submit --type annual --from 2026-12-20 --to 2026-12-24 --reason "Vacation" -y
flowhcm leave submit --type sick --from 2026-11-10 --dry-run

# List, inspect approval route, or cancel leave requests
flowhcm leave list
flowhcm leave route <request_id>
flowhcm leave cancel <request_id> --type-id 9 --reason "Cancelled"
```

---

### 4. Expense Claims (`expense`)

```bash
# List submitted expense claims
flowhcm expense list

# View available reimbursement categories & type IDs
flowhcm expense categories

# Submit an expense claim
flowhcm expense submit --category-id 8 --type-id 2 --amount 3500 --description "Client lunch"

# Inspect approval route or cancel
flowhcm expense route <request_id>
flowhcm expense cancel <request_id> --reason "Duplicate entry"
```

---

### 5. HelpDesk Support Tickets (`ticket`)

```bash
# List your support tickets
flowhcm ticket list

# View ticket categories, priorities, and statuses
flowhcm ticket categories

# Create a support ticket
flowhcm ticket submit --title "Monitor issue" --description "Display flickering" --priority-id 2

# View or reply to ticket chat thread
flowhcm ticket chat <ticket_id>
flowhcm ticket chat <ticket_id> --message "Issue is now resolved, thank you!"

# Cancel a ticket
flowhcm ticket cancel <ticket_id> --reason "Resolved"
```

---

### 6. Managerial Approvals (`approvals`)

```bash
# List all pending attendance, leave, and ticket approvals
flowhcm approvals list

# Approve or reject a pending request
flowhcm approvals approve <request_id> --type leave --comments "Approved"
flowhcm approvals reject <request_id> --type leave --comments "Reschedule please"
```

---

### 7. Payroll, Team, Company & Dashboard

```bash
# Executive dashboard & user profile
flowhcm dashboard
flowhcm user me

# Payslips
flowhcm payroll list
flowhcm payroll link --month November --year 2026

# Team & reporting hierarchy
flowhcm team list
flowhcm team managers

# Company news, HR policies & celebrations
flowhcm company news
flowhcm company policies
flowhcm company celebrations
```

---

## Python SDK Usage

You can import `flowhcm` directly in your own Python scripts:

```python
from flowhcm import FlowHCMClient, resolve_auth_config
from flowhcm.attendance import get_missing_attendance_days, submit_attendance_batch
from flowhcm.leave import get_leave_balances
from flowhcm.models import ShiftConfig

auth = resolve_auth_config()
client = FlowHCMClient(auth)

# Check leave balances
for b in get_leave_balances(client):
    print(f"{b.leave_type_name}: {b.balance} remaining")

# Auto-fill missing attendance
missing, _ = get_missing_attendance_days(client, year=2026, month=11)
shift = ShiftConfig(sign_in=auth.shift_in, sign_out=auth.shift_out, overnight=auth.shift_overnight)
ok, fail = submit_attendance_batch(client, missing, shift, dry_run=True)
print(f"Dry run: {ok} ready, {fail} failed")
```

---

## Project Architecture

```
flowhcm-cli/
├── flowhcm/                  # Zero-dependency Python package
│   ├── config.py             # .env loader/saver & cURL parser
│   ├── client.py             # HTTP client (gzip, auth, error handling)
│   ├── models.py             # Dataclasses & date/range utilities
│   ├── attendance.py         # Attendance, auto-fill, punch & remote work
│   ├── leave.py              # Leave balances, requests & routes
│   ├── expense.py            # Expense claims & categories
│   ├── ticket.py             # HelpDesk tickets & chat
│   ├── approvals.py          # Managerial approval queue & actions
│   ├── payroll.py            # Payslip records & links
│   ├── team.py               # Team, managers, news & policies
│   ├── dashboard.py          # ESS dashboard, profile & celebrations
│   ├── formatters.py         # ANSI tables, badges & JSON output
│   └── cli.py                # Unified CLI entrypoint
├── tests/                    # Unit test suite
├── docs/
│   ├── API_REFERENCE.md      # 657 mapped FlowHCM REST endpoints
│   └── generate_api_reference.py
├── flowhcm.py                # Executable CLI launcher
├── flowhcm_attendance.py     # Legacy backward-compatible wrapper
├── .env.example              # Environment template
├── .gitignore
├── LICENSE                   # MIT License
└── pyproject.toml
```

---

## Running Tests & Contributing

Run the full unit test suite (no network or credentials required):

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```

Contributions, bug reports, and pull requests are welcome! Please ensure all unit tests pass and no personal tokens or `.env` files are included in commits.

---

## Disclaimer & License

This project is an independent open-source CLI/SDK built for interacting with FlowHCM portals using your own authorized employee credentials.

Released under the [MIT License](LICENSE).
