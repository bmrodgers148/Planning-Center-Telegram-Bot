# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A Telegram bot deployed as an AWS Lambda function that integrates with Planning Center Online (PCO) to manage volunteer scheduling. It detects unfilled service positions and sends notifications to a Telegram group with inline buttons for quick sign-ups.

## Development Setup

```bash
# Install dependencies (Python 3.11)
pipenv install

# Create env.json with credentials (not committed to git)
# Required keys: PCO_APP_ID, PCO_APP_SECRET, TELEGRAM_BOT_TOKEN

# Run locally
pipenv run python run_local.py
```

## Environment Variables

- `PCO_APP_ID` / `PCO_APP_SECRET` — Planning Center API credentials
- `TELEGRAM_BOT_TOKEN` — Telegram bot token

## Architecture

**Entry point:** `src/lambda_function.py` — AWS Lambda handler with two execution paths:
1. **Scheduled invocation** (CloudWatch trigger): Fetches unfilled positions from PCO and sends a Telegram message with inline buttons
2. **Webhook callback** (Telegram POST): Processes button clicks when users claim positions, schedules them in PCO, and updates the message with strikethrough

**Module responsibilities:**
- `src/pco_telegram_bot.py` — Orchestration: assembles position data and coordinates between PCO and Telegram
- `src/pco_utils.py` — PCO API wrapper using `pypco` library
- `src/telegram_utils.py` — Telegram API wrapper using `python-telegram-bot` (async)

**Key dependencies:** `pypco` (v1.2.0) for PCO API, `python-telegram-bot` (v20.2) for Telegram API.

## Key Patterns

- Telegram operations are async; the sync Lambda handler wraps them with `asyncio.run()`
- Callback data is semicolon-delimited: `service_type_id;plan_id;team_id;position_name` (Telegram has callback_data size limits)
- Uses Telegram MarkdownV2 parse mode — hyphens must be escaped as `\-`
- Scheduled vs webhook invocations distinguished by presence of `requestContext` and `body` in the event
- `event.json` holds service configuration; `update.json` holds a sample webhook payload; both used by `run_local.py`

## Deployment

AWS Lambda with Python 3.11 runtime. Handler: `src.lambda_function.lambda_handler`. Triggered by CloudWatch Events (scheduled) and Telegram webhook (Lambda Function URL).
