# Quick Start Checklist

## Pre-Launch
- [ ] Verify `config.py` has correct API_ID and API_HASH
- [ ] Install dependencies: `pip install telethon sqlalchemy python-dotenv MetaTrader5`
- [ ] Have MT5 demo account ready

## First Launch
- [ ] Run `python main.py` from `tradeexec` folder
- [ ] Enter phone number (+country code)
- [ ] Enter verification code (type manually, don't forward)
- [ ] Note your Owner ID from logs
- [ ] Stop bot (Ctrl+C)
- [ ] Add `OWNER_ID = YOUR_ID` to `config.py`

## Setup
- [ ] Start MT5 Terminal with demo account
- [ ] Restart userbot: `python main.py`
- [ ] Open Telegram Saved Messages
- [ ] Send `/start`
- [ ] Send `/connect_mt5` and follow wizard
- [ ] Send `/set_risk` and set percentage (e.g., 1)
- [ ] Verify with `/status`

## Add Signals
- [ ] Forward a message from your signal channel to yourself
- [ ] OR use `/add_channel` and enter channel ID
- [ ] Verify with `/channels`

## Test
- [ ] Post test signal in monitored channel
- [ ] Check terminal logs for "Signal detected"
- [ ] Check Telegram DM for trade confirmation
- [ ] Verify trade in MT5 terminal

## Monitor
- [ ] Use `/history` to see recent trades
- [ ] Use `/stats` for performance
- [ ] Use `/pause` if needed
