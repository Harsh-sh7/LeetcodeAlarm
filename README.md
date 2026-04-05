# 🟢 LeetCode Streak Reminder

> Never miss a day. Get a **phone call or WhatsApp message** if you haven't solved a LeetCode problem by the end of the day — automatically, every day, via GitHub Actions.

---

## How It Works

Three scheduled GitHub Actions jobs run at **9:00 PM**, **11:00 PM**, and **11:30 PM GMT** each day.

Each job:
1. **Checks your LeetCode profile** for any accepted submission today (via the public GraphQL API — no login needed).
2. **Skips silently** if you've already solved a problem.
3. **Calls or messages you** via Twilio if you haven't.

Once a solve is detected, the result is cached so subsequent jobs that day are instant no-ops.

```
9:00 PM  → check → not solved → 📞 call / 💬 WhatsApp
11:00 PM → check → not solved → 📞 call / 💬 WhatsApp
11:30 PM → check → not solved → 📞 call / 💬 WhatsApp
           (or)  → solved ✅  → skip (cached)
```

---

## Prerequisites

| Requirement | Notes |
|---|---|
| GitHub account | Free — for Actions |
| Twilio account | Free trial gives ~$15 credit (~1500 minutes of calls) |
| Public LeetCode profile | Your recent accepted submissions must be publicly visible |

---

## Setup

### 1. Fork this repository

Click **Fork** at the top right of this page.

### 2. Create a Twilio account

1. Sign up at [twilio.com/try-twilio](https://www.twilio.com/try-twilio).
2. From the [Twilio Console](https://console.twilio.com/), note your:
   - **Account SID**
   - **Auth Token**
3. Get a Twilio phone number (free with trial).

**For WhatsApp** (optional): Enable the WhatsApp Sandbox in the Twilio Console under *Messaging → Try it out → Send a WhatsApp message* and follow the one-time opt-in step on your phone.

### 3. Add GitHub Secrets

Go to your forked repo → **Settings** → **Secrets and variables** → **Actions** → **New repository secret**.

Add the following secrets:

| Secret | Required | Description |
|---|---|---|
| `
` | ✅ | Your LeetCode username |
| `TWILIO_ACCOUNT_SID` | ✅ | From Twilio Console |
| `TWILIO_AUTH_TOKEN` | ✅ | From Twilio Console |
| `TWILIO_FROM_NUMBER` | ✅ | Your Twilio number in E.164 format, e.g. `+12015551234` |
| `TO_PHONE_NUMBER` | ✅ | Your personal number in E.164 format, e.g. `+919876543210` |
| `NOTIFICATION_CHANNEL` | ✅ | `call`, `whatsapp`, or `both` |
| `LEETCODE_TIMEZONE` | optional | IANA timezone, e.g. `Asia/Kolkata`. Defaults to `UTC` |
| `REMINDER_MESSAGE` | optional | Custom TTS / WhatsApp message. Uses default if blank |
| `ERROR_ALERT_MESSAGE` | optional | Message sent when script errors. Uses default if blank |
| `REMINDER_TIMES` | optional | UTC times to notify, e.g. `21:00,23:00,23:30`. Defaults to 9 PM, 11 PM, 11:30 PM UTC |
| `NOTIFY_ON_ERROR` | optional | `true` / `false`. Defaults to `true` |

> **Tip:** E.164 format means a `+` followed by country code and number, no spaces or dashes. E.g. `+14155552671`.

### 4. Enable GitHub Actions

Go to the **Actions** tab in your forked repo and click **"I understand my workflows, go ahead and enable them"** if prompted.

### 5. Test it manually

Go to **Actions** → **LeetCode Streak Reminder** → **Run workflow** → **Run workflow**.

Check the logs — it should either report a solve found (and skip) or fire a notification.

---

## Customising the Schedule

The reminder times are defined in `.github/workflows/reminder.yml`. Edit the `cron` expressions to your preferred times (all times are UTC):

```yaml
schedule:
  - cron: "0 21 * * *"   # 9:00 PM UTC
  - cron: "0 23 * * *"   # 11:00 PM UTC
  - cron: "30 23 * * *"  # 11:30 PM UTC
```

Use [crontab.guru](https://crontab.guru) to build custom cron expressions.

> **Note:** GitHub Actions has ~1 minute of scheduling latency, so jobs may fire slightly after the scheduled time.

---

## Customising the Message

Set the `REMINDER_MESSAGE` secret to any text you like. For voice calls, the text is read aloud twice using Amazon Polly's Joanna voice. Keep it under ~200 characters for best results.

**Default message:**
> *"Hey! You haven't solved a LeetCode problem today. Don't break your streak! Open LeetCode now and keep that green dot alive."*

---

## Local Development

```bash
# Clone your fork
git clone https://github.com/your-username/leetcode-streak-reminder
cd leetcode-streak-reminder

# Install dependencies
pip install -r requirements.txt

# Copy and fill in the env file
cp .env.example .env
# Edit .env with your credentials

# Load env vars and run
export $(grep -v '^#' .env | xargs)
python main.py
```

**Exit codes:**

| Code | Meaning |
|---|---|
| `0` | Problem solved today — no reminder sent |
| `1` | No solve found — reminder sent successfully |
| `2` | Error occurred |

---

## Project Structure

```
leetcode-streak-reminder/
├── main.py              # Orchestrator — entry point
├── config.py            # Env var loading & validation
├── leetcode.py          # LeetCode GraphQL scraper
├── notifier.py          # Twilio voice call & WhatsApp sender
├── requirements.txt
├── .env.example         # Copy to .env for local dev
└── .github/
    └── workflows/
        └── reminder.yml # Scheduled GitHub Actions workflow
```

---

## FAQ

**Q: Will this work if my LeetCode profile is private?**
The recent accepted submissions endpoint is public and does not require authentication. However, if LeetCode ever changes this behaviour, the script will fail gracefully and (optionally) notify you of the error.

**Q: Does this count Easy/Medium/Hard equally?**
Yes — any accepted submission counts towards keeping your streak alive, regardless of difficulty.

**Q: What if I solve a problem after the 9 PM reminder but before 11 PM?**
The 11 PM job will detect your solve and skip the notification. The result is also cached so the 11:30 PM job skips instantly without even calling the LeetCode API.

**Q: Is my Twilio Auth Token safe in GitHub Secrets?**
Yes — GitHub Secrets are encrypted and never exposed in logs. They are only injected into the runner's environment at runtime.

**Q: How much will this cost?**
Twilio's free trial gives ~$15 credit. Outbound calls cost ~$0.014/min and WhatsApp messages cost ~$0.005 each. At 3 reminders/day worst case, expect less than $0.10/day — and usually far less because solved days produce no calls.

---

## License

MIT — see [LICENSE](LICENSE).