# FlowHCM CLI, MCP Server & Python SDK

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen.svg)](#installation)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A zero-dependency, terminal-first, and agent-ready CLI, built-in **MCP server**, and **Python SDK** for **any FlowHCM HRMS portal**.

Replace tedious clicks in the FlowHCM web portal with sub-second terminal workflows: daily cockpit (`today`), unified manager/user inbox (`inbox`), notifications (`notify`), attendance calendars & missing-day auto-fill, web clock-in/out & WFH, leave balances & sandwich checks, expense claims with receipt attachments, HelpDesk tickets, full cross-module approvals, PDF payslips & tax certificates, performance KPIs, training, workplace polls & desk booking, employee assets/documents, report exports, and a built-in stdio MCP server (`flowhcm mcp`).

---

## Why FlowHCM CLI?

- **Terminal-First Daily Cockpit**: Run `flowhcm today` (or `flowhcm today --oneline` for `tmux`/status bars) to see attendance status, missing days, leave balances, unread alerts, and pending approvals in one call.
- **Zero External Dependencies**: Built 100% on Python 3.8+ standard library (`urllib`, `json`, `argparse`, `dataclasses`, `calendar`, `gzip`, `base64`). No `pip install` bloat or virtual environment required.
- **Built-In MCP Server (`flowhcm mcp`)**: Expose FlowHCM directly to AI assistants (Antigravity, Claude Desktop, Cursor) over stdio JSON-RPC with safe `dry_run=true` defaults on every write tool.
- **Multi-Profile & Scriptable**: Supports `--profile` / `--env-file` switching, pure `--json` stdout + structured JSON error envelopes, `--dry-run` previews, and `-y` non-interactive confirmation.
- **Works with Any FlowHCM Server**: Configurable via `.env`, named profiles (`~/.config/flowhcm/profiles/`), `flowhcm init`, or CLI flags (`--base-url`, `--origin`, `--client-id`).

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

*(In all examples below, use `flowhcm` if installed globally, or `./flowhcm.py` from the repo.)*

---

## Quickstart (30 Seconds)

### Step 1: Run the Interactive Setup Wizard

```bash
./flowhcm.py init
```

Choose one of three setup methods:
1. **Open FlowHCM in Chrome & auto-capture** *(Recommended — enter your domain like `futurenostics.flowhcm.com`, sign in once including SSO/OTP, and credentials are extracted automatically before Chrome closes)*
2. **Paste a cURL command from DevTools** *(Auto-detects your API server, portal URL, client ID, token, and employee profile)*
3. **Manual Email/Password Login** *(Prompts for API Base URL, Portal URL, Client ID, Email, and Password)*

#### Browser Auto-Capture & One-Command Token Refresh:
```bash
# First-time setup (prompts for domain or pass --domain)
./flowhcm.py auth browser --domain futurenostics.flowhcm.com

# Refresh expired token later (reuses saved domain & Chrome profile, closes automatically)
./flowhcm.py auth refresh
```

#### How to copy a cURL command from your browser:
1. Log into your company's FlowHCM web portal in Chrome/Edge/Firefox.
2. Open **DevTools** (`F12` or `Cmd+Option+I` / `Ctrl+Shift+I`) → **Network** tab.
3. Click any API request to `.../api/...` (e.g. `GetAttendanceDataForDashboard` or `GetDashBoardData`).
4. Right-click the request → **Copy** → **Copy as cURL**.
5. Run `./flowhcm.py auth set-curl` and paste it (press `Ctrl+D` or `Enter` twice to submit).

### Step 2: Open Your Daily Cockpit

```bash
./flowhcm.py auth status
./flowhcm.py today
```

---

## Configuration & Multi-Profile Support

Credentials are stored locally with restrictive `0600` permissions (never committed). Search order:
1. Explicit `--env-file /path/to/.env` or `--profile <name>`
2. Active named profile (`~/.config/flowhcm/active_profile`)
3. `./.env` (current working directory)
4. `<repo>/.env`
5. `~/.config/flowhcm/.env`

### Named Workspaces / Profiles

```bash
# Save a named profile
flowhcm --profile work auth set-curl

# List or switch active profile
flowhcm auth profiles
flowhcm auth use-profile work
flowhcm auth use-profile default
```

### Environment Variables

Inspect [`.env.example`](.env.example) for all options (`FLOWHCM_BASE_URL`, `FLOWHCM_ORIGIN`, `FLOWHCM_CLIENT_ID`, `FLOWHCM_TOKEN`, `FLOWHCM_CURRENT_USER`, `FLOWHCM_EMPLOYEE_ID`, `FLOWHCM_EMPLOYEE_NAME`, `FLOWHCM_TIMEZONE`, `FLOWHCM_SHIFT_IN`, `FLOWHCM_SHIFT_OUT`, `FLOWHCM_SHIFT_OVERNIGHT`).

### Global CLI Overrides (Usable Before or After Subcommands)

```bash
flowhcm --env-file ~/.config/flowhcm/work.env dashboard
flowhcm --json attendance status --month 11 --year 2026
flowhcm attendance status --month 11 --year 2026 --json
```

---

## Command Reference

### 1. Interactive Terminal UI & Daily Cockpit (`ui`, `today`, `inbox`, `notify`)

```bash
flowhcm ui                       # Launch interactive human terminal UI (menus, cards, tables)
flowhcm today                    # Visual cockpit with KPI stat cards & leave progress bars
flowhcm today --oneline          # Compact status for tmux / shell prompt
flowhcm today --json             # Pure JSON for scripts and AI agents
flowhcm inbox                    # Pending approvals + unread alerts
flowhcm notify list              # Unread notifications
flowhcm notify list --all        # Full notification history
flowhcm notify read --all --dry-run
flowhcm notify read 101 102
```

### 2. Setup & Authentication (`init`, `auth`)

```bash
flowhcm init
flowhcm auth browser --domain company.flowhcm.com  # Auto-capture login from Chrome
flowhcm auth refresh                               # Refresh expired token via Chrome
flowhcm auth set-curl
flowhcm auth login --email user@company.com
flowhcm auth verify-otp 123456
flowhcm auth status
flowhcm auth set-token "NEW_TOKEN=="
```

### 3. Attendance (`attendance`)

```bash
flowhcm attendance status --month 11 --year 2026
flowhcm attendance missing --month 11 --year 2026
flowhcm attendance auto-fill --month 11 --year 2026 --dry-run
flowhcm attendance auto-fill --month 11 --year 2026 -y
flowhcm attendance submit --year 2026 --month 11 --days 1,2,5-9 --dry-run
flowhcm attendance punch --type in --remarks "Starting shift"
flowhcm attendance remote --date 2026-11-26 --remarks "Working from home"
flowhcm attendance list --page-size 20
flowhcm attendance diff <request_id>
flowhcm attendance route <request_id>
flowhcm attendance cancel <request_id> --reason "Wrong time"
```

### 4. Leave Management (`leave`)

```bash
flowhcm leave balance
flowhcm leave check --type annual --from 2026-12-18 --to 2026-12-21  # Sandwich & day-count preview
flowhcm leave durations --type sick
flowhcm leave submit --type sick --from 2026-11-10 --attach note.pdf --dry-run
flowhcm leave list
flowhcm leave route <request_id>
flowhcm leave cancel <request_id>
```

### 5. Expense Claims (`expense`) & HelpDesk (`ticket`)

```bash
flowhcm expense list
flowhcm expense categories
flowhcm expense detail <request_id>
flowhcm expense submit --category-id 8 --type-id 2 --amount 3500 --description "Client lunch" --attach receipt.pdf --dry-run
flowhcm expense route <request_id>
flowhcm expense cancel <request_id>

flowhcm ticket list
flowhcm ticket categories
flowhcm ticket submit --title "Monitor issue" --description "Flickering" --priority-id 2 --dry-run
flowhcm ticket chat <ticket_id> --message "Resolved, thanks!"
flowhcm ticket status <ticket_id> <status_id>
```

### 6. Managerial Approvals (`approvals`)

```bash
flowhcm approvals list
flowhcm approvals list --source grid
flowhcm approvals approve <request_id> --type attendance --comments "Approved" --dry-run
flowhcm approvals reject <request_id> --type expense --comments "Attach receipt"
flowhcm approvals approve-all --type attendance --dry-run
```

Supports `--type`: `leave`, `attendance`, `expense`, `training`, `employee`, `payroll`, `performance`, `recruitment`.

### 7. Overtime, Payroll & Tax Certificates (`overtime`, `payroll`)

```bash
flowhcm overtime hours --date 2026-11-01
flowhcm overtime submit --date 2026-11-01 --title "TMN launch day" --dry-run
flowhcm overtime list

flowhcm payroll list
flowhcm payroll download --month November --year 2026 --out ./payslips/
flowhcm payroll tax-cert --fiscal-year 2025-2026 --out ./tax_2025.pdf
flowhcm payroll link --month November --year 2026
flowhcm payroll advance-list
flowhcm payroll loan-list
flowhcm payroll loan-balance
flowhcm payroll breakdown --month 11 --year 2026
flowhcm payroll yearly
flowhcm payroll history
flowhcm payroll trends
```

### 8. Dashboards & Admin (`dashboard`, `admin`)

```bash
flowhcm dashboard catalog
flowhcm dashboard company-attendance --date 2026-11-28 --json
flowhcm dashboard helpdesk --breakdown station
flowhcm dashboard recruitment
flowhcm dashboard payroll-stats

flowhcm admin employees --name "Areesh"
flowhcm admin departments
flowhcm admin holidays --year 2026
flowhcm admin gazetted-holidays --year 2026
flowhcm admin logs --type login
flowhcm admin day-close
```

### 8. Performance, Training, Workplace, Profile & Reports

```bash
# Performance & KPIs
flowhcm performance list
flowhcm performance kpis
flowhcm performance pending

# Training & L&D
flowhcm training list
flowhcm training upcoming
flowhcm training categories
flowhcm training submit --template-id 4 --description "Security Workshop" --date 2026-12-10 --dry-run

# Workplace (Polls, Desk Booking, Org Chart)
flowhcm workplace polls
flowhcm workplace poll-show <poll_id>
flowhcm workplace vote <option_id> --dry-run
flowhcm workplace desk-list
flowhcm workplace orgchart

# Employee Self-Service Profile
flowhcm profile me
flowhcm profile assets
flowhcm profile dependents
flowhcm profile docs
flowhcm profile schedule --month 11 --year 2026

# Unified Reports (JSON / PDF / XLSX)
flowhcm report catalog
flowhcm report run attendance-absent --from 2026-11-01 --to 2026-11-30
flowhcm report download attendance-absent --format xlsx --out ./absent.xlsx

# Company & Team
flowhcm team list
flowhcm team managers
flowhcm company news
flowhcm company policies
flowhcm company celebrations
```

### 9. Built-In MCP Server & Shell Completions (`mcp`, `completion`)

```bash
# Run zero-dependency stdio MCP server for AI assistants
flowhcm mcp

# Enable shell tab-completion
source <(flowhcm completion zsh)   # or bash / fish
```

---

## Python SDK Usage

```python
from flowhcm import FlowHCMClient, ShiftConfig, resolve_auth_config
from flowhcm.cockpit import get_today_snapshot
from flowhcm.leave import get_leave_balances
from flowhcm.payroll import download_payslip_pdf

auth = resolve_auth_config()
client = FlowHCMClient(auth)

snapshot = get_today_snapshot(client)
print("Missing days:", snapshot["missing_days"])

for b in get_leave_balances(client):
    print(f"{b.leave_type_name}: {b.balance} remaining")
```

---

## Running Tests & Contributing

Run the full offline unit test suite (no network or credentials required):

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```

Contributions, bug reports, and pull requests are welcome! Ensure all unit tests pass and never commit `.env` files or personal tokens.

---

## Disclaimer & License

This project is an independent open-source CLI/SDK/MCP client built for interacting with FlowHCM portals using your own authorized employee credentials.

Released under the [MIT License](LICENSE).
