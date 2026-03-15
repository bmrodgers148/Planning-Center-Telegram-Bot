# Planning Center Telegram Bot

A bot that integrates [Planning Center Online](https://www.planningcenteronline.com/) with [Telegram](https://telegram.org/) to help manage volunteer scheduling. It automatically detects unfilled service positions and sends notifications to a Telegram group with inline buttons, allowing team members to claim open positions with a single tap.

## How It Works

The bot operates in two modes:

1. **Scheduled notifications** — On a schedule (via AWS CloudWatch or a local cron job), the bot queries Planning Center for the next upcoming service plan, identifies unfilled positions, and sends a formatted message to your Telegram group with an inline button for each open position.

2. **Callback handling** — When a team member taps a button to claim a position, the bot looks up their name in the Planning Center team roster, schedules them for that position, strikes through the claimed position in the message, and removes the button.

## Prerequisites

- Python 3.11+
- [Pipenv](https://pipenv.pypa.io/)
- A Planning Center Online account with API access
- A Telegram bot

---

## Setting Up Planning Center API Credentials

1. Go to the [Planning Center Developer portal](https://api.planningcenteronline.com/oauth/applications).
2. Click **New Personal Access Token**.
3. Give it a description (e.g., "Telegram Bot") and click **Submit**.
4. Copy the **Application ID** and **Secret** — you will need these as `PCO_APP_ID` and `PCO_APP_SECRET`.

> **Note:** You need to be an administrator in Planning Center to create API credentials.

## Creating a Telegram Bot

1. Open Telegram and search for [@BotFather](https://t.me/BotFather).
2. Send `/newbot` and follow the prompts to choose a name and username for your bot.
3. BotFather will respond with a **bot token** — copy this as your `TELEGRAM_BOT_TOKEN`.
4. Add your new bot to the Telegram group where you want notifications sent.
5. To get the **group chat ID**:
   - Add the bot to your group.
   - Send a message in the group.
   - Visit `https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates` in a browser.
   - Look for `"chat":{"id":-XXXXXXXXXX}` in the response — this negative number is your `telegram_chat_id`.

> **Tip:** Group chat IDs are negative numbers (e.g., `-123456789`). Make sure to include the minus sign.

---

## Configuration

### Credentials

Create an `env.json` file in the project root (this file is git-ignored):

```json
{
  "PCO_APP_ID": "your_planning_center_app_id",
  "PCO_APP_SECRET": "your_planning_center_secret",
  "TELEGRAM_BOT_TOKEN": "your_telegram_bot_token"
}
```

### Service Configuration

Edit `event.json` to configure which service and team to monitor:

```json
{
  "service_type_name": "Your Service Type Name",
  "service_type_id": "your_service_type_id",
  "team_id": "your_team_id",
  "telegram_chat_id": "your_telegram_chat_id",
  "message_template": "Hey team, we still have a few open positions for *{}*\\. \nPlease reply to this message if you are available to serve any of these positions: \n{}"
}
```

| Field | Description |
|---|---|
| `service_type_name` | The name of the service type in Planning Center (e.g., "Sunday Morning"). |
| `service_type_id` | The numeric ID of the service type. If provided, the bot skips the name lookup. You can find this in the URL when viewing the service type in Planning Center (e.g., `https://services.planningcenteronline.com/service_types/123456`). |
| `team_id` | The numeric ID of the team to filter positions by. Find this in the URL when viewing a team in Planning Center. |
| `telegram_chat_id` | The Telegram group chat ID (negative number for groups). |
| `message_template` | The notification message template. `{0}` is replaced with the service name and date, `{1}` with the list of needed positions. Uses Telegram MarkdownV2 formatting — escape special characters like hyphens with `\\`. |
| `positions` | (Optional) A JSON object of `{"position_name": quantity_needed}` to manually specify how many of each position are needed instead of using Planning Center's built-in needed positions. |

### Finding Planning Center IDs

- **Service Type ID**: Go to Planning Center Services, select your service type. The ID is in the URL: `https://services.planningcenteronline.com/service_types/<SERVICE_TYPE_ID>/plans`
- **Team ID**: Go to your service type, click on a plan, then click on a team. The ID is in the URL: `https://services.planningcenteronline.com/service_types/<SERVICE_TYPE_ID>/teams/<TEAM_ID>`

---

## Development

### Install Dependencies

```bash
pipenv install
```

### Run Locally

The `run_local.py` script loads credentials from `env.json`, reads the event payload from `update.json`, and invokes the Lambda handler:

```bash
pipenv run python run_local.py
```

To test a **scheduled notification** (fetching positions and sending a message), place your service configuration directly in `update.json`:

```json
{
  "service_type_name": "Your Service Type Name",
  "service_type_id": "your_service_type_id",
  "team_id": "your_team_id",
  "telegram_chat_id": "your_telegram_chat_id",
  "message_template": "Hey team, we still have a few open positions for *{}*\\. \nPlease reply to this message if you are available to serve any of these positions: \n{}"
}
```

To test a **callback** (simulating a user tapping a button), use the webhook payload format already in `update.json`. This requires a `requestContext` and `body` field matching the structure Telegram sends.

---

## Deployment

### Option 1: AWS Lambda (Recommended)

This is the intended deployment target. The bot runs as a Lambda function triggered by CloudWatch scheduled events and Telegram webhooks.

#### 1. Package the dependencies

```bash
# Install dependencies into a directory for packaging
pipenv requirements > requirements.txt
pip install -r requirements.txt -t package/

# Copy source code into the package
cp -r src/ package/src/

# Create the deployment zip
cd package && zip -r ../deployment.zip . && cd ..
```

#### 2. Create the Lambda function

- Go to the [AWS Lambda console](https://console.aws.amazon.com/lambda/).
- Click **Create function** → **Author from scratch**.
- Set:
  - **Function name**: e.g., `PlanningCenterTelegramBot`
  - **Runtime**: Python 3.11
  - **Handler**: `src.lambda_function.lambda_handler`
- Upload the `deployment.zip` as the function code.

#### 3. Set environment variables

In the Lambda function configuration, go to **Configuration** → **Environment variables** and add:

| Key | Value |
|---|---|
| `PCO_APP_ID` | Your Planning Center Application ID |
| `PCO_APP_SECRET` | Your Planning Center Secret |
| `TELEGRAM_BOT_TOKEN` | Your Telegram Bot Token |

#### 4. Create a scheduled trigger

- Go to [Amazon EventBridge](https://console.aws.amazon.com/events/) (formerly CloudWatch Events).
- Create a new rule with a **Schedule expression** (e.g., `cron(0 14 ? * MON *)` for every Monday at 2 PM UTC).
- Set the **Target** to your Lambda function.
- Under **Configure input**, select **Constant (JSON text)** and paste your service configuration:

```json
{
  "service_type_name": "Your Service Type Name",
  "service_type_id": "your_service_type_id",
  "team_id": "your_team_id",
  "telegram_chat_id": "your_telegram_chat_id",
  "message_template": "Hey team, we still have a few open positions for *{}*\\. \nPlease reply to this message if you are available to serve any of these positions: \n{}"
}
```

> **Tip:** You can create multiple EventBridge rules pointing to the same Lambda with different JSON inputs to monitor multiple service types or teams.

#### 5. Set up the Telegram webhook

Enable a **Lambda Function URL** so Telegram can send callback updates when users tap buttons:

1. In your Lambda function, go to **Configuration** → **Function URL**.
2. Click **Create function URL**.
3. Set **Auth type** to `NONE` (Telegram does not support AWS IAM auth).
4. Copy the generated Function URL (e.g., `https://abcdef1234.lambda-url.us-east-1.on.aws`).
5. Register it with Telegram by visiting this URL in your browser (replace the placeholders):

```
https://api.telegram.org/bot<YOUR_BOT_TOKEN>/setWebhook?url=<YOUR_LAMBDA_FUNCTION_URL>
```

You should see `{"ok":true,"result":true,"description":"Webhook was set"}`.

---

### Option 2: Run Locally with a Cron Job

If you prefer not to use AWS, you can run the bot directly on any machine with Python 3.11+.

#### 1. Set up environment variables

Instead of using `env.json`, you can export the variables directly in your shell profile (`~/.bashrc`, `~/.zshrc`, etc.):

```bash
export PCO_APP_ID="your_planning_center_app_id"
export PCO_APP_SECRET="your_planning_center_secret"
export TELEGRAM_BOT_TOKEN="your_telegram_bot_token"
```

Or continue using `env.json` with the `run_local.py` script.

#### 2. Create a runner script

Create a script (e.g., `cron_run.sh`) that sends the scheduled notification:

```bash
#!/bin/bash
cd /path/to/Planning_Center_Telegram_Bot

# Load environment variables if not already set
export PCO_APP_ID="your_planning_center_app_id"
export PCO_APP_SECRET="your_planning_center_secret"
export TELEGRAM_BOT_TOKEN="your_telegram_bot_token"

pipenv run python run_local.py
```

Make sure `update.json` contains your service configuration (not a webhook payload) so the bot sends a notification.

Make the script executable:

```bash
chmod +x cron_run.sh
```

#### 3. Add a cron job

Open your crontab:

```bash
crontab -e
```

Add a line to run on your desired schedule. For example, every Monday at 9:00 AM:

```
0 9 * * 1 /path/to/Planning_Center_Telegram_Bot/cron_run.sh >> /path/to/Planning_Center_Telegram_Bot/cron.log 2>&1
```

> **Note:** With the local cron approach, button callbacks will not work unless you also run a separate webhook server to receive Telegram updates. For full button support, use the AWS Lambda deployment.

---

## Project Structure

```
├── src/
│   ├── __init__.py              # Package marker
│   ├── lambda_function.py       # Entry point / Lambda handler
│   ├── pco_telegram_bot.py      # Bot orchestration logic
│   ├── pco_utils.py             # Planning Center API wrapper (pypco)
│   └── telegram_utils.py        # Telegram API wrapper (python-telegram-bot)
├── event.json                   # Service configuration template
├── update.json                  # Sample event payload for local testing
├── run_local.py                 # Local test runner (loads env.json)
├── env.json                     # Local credentials (git-ignored)
├── Pipfile                      # Python dependencies
└── Pipfile.lock                 # Locked dependency versions
```

## License

This project is licensed under the GNU General Public License v3.0 — see the [LICENSE](LICENSE) file for details.
