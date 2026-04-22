# 🎯 2027 Tech Intern Job Checker

Automatically checks **BlackRock** and **Goldman Sachs** every day for 2027 Technology Internship / Engineering Summer Analyst positions open in the United States.

Results appear as a rich table in the GitHub Actions run summary, and you get an **email alert** whenever a matching role is found.

---

## What it monitors

| Company | Source |
|---------|--------|
| BlackRock | [Students & Graduates page](https://careers.blackrock.com/category/students-and-graduates-jobs/45831/9022304/1) |
| Goldman Sachs | [Campus search — 2027](https://higher.gs.com/campus?search=2027&sort=RELEVANCE) |

**Matching criteria:** title or description contains a tech keyword (`technology`, `engineering`, `software`, `analyst`, `developer`, `data`, `quant`, `systems`, `infrastructure`, `cybersecurity`) **and** a US location keyword (`New York`, `San Francisco`, `AMERS`, `Americas`, etc.) **and** the year `2027`.

---

## Setup (one-time, ~5 minutes)

### 1. Create the repository

```bash
# Clone or create a new repo, then push these files
git init internship-checker
cd internship-checker
# copy all files here
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/YOUR_USERNAME/internship-checker.git
git push -u origin main
```

### 2. Add repository secrets (for email alerts)

Go to your repo → **Settings** → **Secrets and variables** → **Actions** → **New repository secret**

| Secret name | Value |
|-------------|-------|
| `MAIL_USERNAME` | Your Gmail address (e.g. `you@gmail.com`) |
| `MAIL_PASSWORD` | A Gmail [App Password](https://myaccount.google.com/apppasswords) *(not your regular password)* |
| `MAIL_TO` | Where to send alerts (can be same as username) |

> **Gmail App Password:** Go to Google Account → Security → 2-Step Verification → App passwords → create one called "Intern Checker".

### 3. Enable GitHub Actions

Go to your repo → **Actions** tab → click **"I understand my workflows, go ahead and enable them"** if prompted.

### 4. Test it manually

Actions tab → **"Daily 2027 Tech Intern Checker"** → **"Run workflow"** → **"Run workflow"** (green button).

Check the run summary for results.

---

## Schedule

Runs every day at **9:00 AM ET** (13:00 UTC). You can change the cron in `.github/workflows/check_jobs.yml`:

```yaml
- cron: "0 13 * * *"   # 9 AM ET  — change to your preferred time
```

[Cron syntax helper →](https://crontab.guru)

---

## Email alerts

The email step only fires when `jobs_found == true`. If nothing matches, no email is sent (you can check the Actions summary at any time).

If you don't want emails, simply delete the **"Send email alert"** step from the workflow file.

---

## Output files

Each run uploads a `jobs_found.json` artifact (kept for 30 days):

```json
{
  "checked_at": "2025-09-15T13:00:01+00:00",
  "jobs": [
    {
      "company": "BlackRock",
      "title": "2027 Summer Internship Program - AMERS",
      "location": "New York, NY",
      "url": "https://careers.blackrock.com/job/new-york/..."
    }
  ]
}
```

---

## Run locally

```bash
pip install -r requirements.txt
python check_jobs.py
```
