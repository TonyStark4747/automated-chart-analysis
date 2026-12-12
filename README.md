# AI TradingView Chart Analysis Automation

Windows desktop automation that captures a TradingView chart, sends the image and a configurable analysis prompt to browser-based AI assistants, and repeats the workflow on a schedule.

## Demo

<video src="demo.mp4" controls width="100%">
  Your browser does not support embedded video. [Watch the demo video](demo.mp4).
</video>

The demo shows the automated chart-capture and AI-analysis workflow in action.

> **Important:** This project provides automated chart analysis only. It does not guarantee profitable trades, does not execute broker orders, and is not financial advice. AI-generated market analysis can be wrong, incomplete, delayed, or misleading. Use demo accounts and make independent decisions.

## Features

- Opens a configured TradingView chart in Chrome
- Captures the visible chart with a keyboard shortcut
- Loads an analysis prompt from `prompt.txt`
- Pastes the chart and prompt into Gemini
- Sends a follow-up chart and prompt to Perplexity
- Uses Selenium for browser control
- Uses PyAutoGUI for desktop and clipboard interaction
- Retries selected browser actions after failures
- Logs progress, timing, and errors
- Runs repeatedly on a 15-minute or 30-minute schedule in `trading2.py`
- Includes an earlier workflow implementation in `trading.py`
- Supports graceful stop with `s` and emergency exit with `Ctrl+C`

## Workflow

```text
TradingView chart
       │
       ▼
Desktop screenshot
       │
       ▼
Prompt from prompt.txt
       │
       ├──► Gemini analysis
       │
       └──► Perplexity analysis
```

## Files

| File | Purpose |
| --- | --- |
| `trading2.py` | Current scheduled automation workflow |
| `trading.py` | Earlier automation implementation |
| `prompt.txt` | Chart-analysis instructions sent to AI services |
| `manual.txt` | Original Windows setup notes |
| `automation_log.txt` | Local runtime log; do not publish raw logs |

## Requirements

- Windows 10/11
- Python 3.9+
- Google Chrome
- A working display session
- Access to TradingView, Gemini, and Perplexity
- Selenium-compatible Chrome WebDriver
- Python packages:

```bash
pip install selenium pyautogui pyperclip requests schedule python-dotenv pillow
```

## Run locally

```bash
python trading2.py
```

Choose a schedule when prompted:

- `15` — run every 15 minutes
- `30` — run every 30 minutes

Controls:

- Press `s` to stop gracefully
- Press `Ctrl+C` for an emergency exit

## Browser and privacy considerations

- The automation interacts with browser sessions and the system clipboard.
- Chart screenshots are pasted into third-party AI services.
- Do not capture private account information, watchlists, balances, positions, messages, or personal data.
- Use a dedicated browser profile with no unnecessary extensions or logged-in services.
- Review the screenshot before sending it to an external service.
- Do not commit browser profiles, screenshots, cookies, logs, or copied responses.
- Replace personal machine paths and private chart URLs with placeholders before publishing.

## Configuration before publishing

Move these values out of source files or replace them with public placeholders:

- TradingView chart URL and symbol
- Chrome profile paths
- Windows usernames and local directories
- AI-service URLs or conversation links
- Any private prompt, strategy, account-size, or risk information

Example public configuration values:

```text
TRADINGVIEW_URL=https://www.tradingview.com/chart/?symbol=OANDA%3AXAUUSD
CHROME_PROFILE_DIR=./runtime/chrome-profile
PROMPT_FILE=prompt.txt
```

## Safety limitations

- A screenshot is not a complete market-data feed.
- The prompt’s win-rate or return targets are not validated performance claims.
- AI output may hallucinate prices, indicators, support/resistance, or confidence levels.
- Browser UI changes can break selectors and cause incomplete cycles.
- Clipboard and keyboard automation can paste data into the wrong window.
- Scheduled automation can continue running if the user assumes the browser closed.
- No order execution, position sizing enforcement, backtesting engine, or broker risk controls are included.

## Recommended improvements

- Add a dry-run and review gate before every external submission.
- Save screenshots locally only when explicitly requested, and redact sensitive regions.
- Use stable configuration files with environment variables.
- Add a screenshot preview and confirmation step.
- Replace screen-level keyboard automation with documented browser APIs where permitted.
- Add health checks, timeout handling, and a hard maximum runtime.
- Store logs with sensitive text masked.
- Add deterministic market-data analysis and backtesting instead of relying only on AI interpretation.
- Track analysis outputs separately from trading decisions.
- Add tests for scheduling, retries, browser failures, and stop behavior.

## Legal and financial disclaimer

Use this project only with accounts and systems you are authorized to access. Trading leveraged instruments involves substantial risk of loss. This project is an automation experiment and does not provide investment advice, signals, guaranteed accuracy, or guaranteed returns.

## License

Add a license before publishing and review the terms of service for every website and AI service used by the automation.
