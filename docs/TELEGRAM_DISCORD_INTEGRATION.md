# Telegram & Discord Integration - Implementation Guide

## Overview
Real-time notifications via Telegram and Discord for trading alerts, approvals, and system events.

## Telegram Bot Integration

### 1. Create Bot
1. Message @BotFather on Telegram
2. Use `/newbot` command
3. Get your bot token
4. Add to `.env`: `TELEGRAM_BOT_TOKEN=your_token_here`

### 2. Implementation
```python
# services/telegram_service.py
import requests
from constants import TELEGRAM_BOT_TOKEN

class TelegramService:
    def __init__(self):
        self.bot_token = TELEGRAM_BOT_TOKEN
        self.api_url = f"https://api.telegram.org/bot{self.bot_token}"
    
    def send_message(self, chat_id: str, message: str):
        """Send message to Telegram user"""
        url = f"{self.api_url}/sendMessage"
        data = {
            "chat_id": chat_id,
            "text": message,
            "parse_mode": "HTML"
        }
        return requests.post(url, json=data)
    
    def send_trade_alert(self, chat_id: str, symbol: str, action: str, price: float):
        """Send trading alert"""
        message = f"""
🚨 <b>Trading Alert</b>

Symbol: {symbol}
Action: {action}
Price: ${price}
Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        """
        return self.send_message(chat_id, message)
    
    def send_approval_notification(self, chat_id: str, user_email: str):
        """Notify admin of pending approval"""
        message = f"""
👤 <b>New User Registration</b>

Email: {user_email}
Status: Pending Approval

Please review in admin panel.
        """
        return self.send_message(chat_id, message)

telegram_service = TelegramService()
```

### 3. Get User Chat ID
```python
@router.get("/telegram/link")
async def get_telegram_link():
    """Generate link for user to start bot"""
    return {
        "link": f"https://t.me/{BOT_USERNAME}?start={user_id}"
    }
```

## Discord Integration

### 1. Create Discord Bot
1. Go to https://discord.com/developers/applications
2. Create New Application
3. Go to Bot section
4. Get bot token
5. Add to `.env`: `DISCORD_BOT_TOKEN=your_token_here`

### 2. Implementation
```python
# services/discord_service.py
import discord
from discord.ext import commands

class DiscordService:
    def __init__(self, token: str):
        self.bot = commands.Bot(command_prefix='!')
        self.token = token
    
    async def send_notification(self, user_id: str, message: str):
        """Send DM to Discord user"""
        user = await self.bot.fetch_user(int(user_id))
        await user.send(message)
    
    async def send_trade_alert(self, user_id: str, symbol: str, action: str):
        """Send trading alert via Discord"""
        embed = discord.Embed(
            title="🚨 Trading Alert",
            description=f"{action} signal for {symbol}",
            color=discord.Color.green() if action == "BUY" else discord.Color.red()
        )
        user = await self.bot.fetch_user(int(user_id))
        await user.send(embed=embed)
    
    def run(self):
        """Start Discord bot"""
        self.bot.run(self.token)

discord_service = DiscordService(DISCORD_BOT_TOKEN)
```

## Notification Types

### User Notifications
- ✅ Account approved
- ❌ Account rejected
- 🚨 Trade executed
- 💰 Profit/Loss alerts
- ⚠️ Risk warnings

### Admin Notifications
- 👤 New user registration
- 📊 System alerts
- 🔴 Critical errors
- 💵 Payment received

## Database Integration
Already implemented in `UserProfileTable`:
- `telegram_notifications`: Boolean
- `telegram_chat_id`: String
- `discord_notifications`: Boolean
- `discord_user_id`: String

## Usage Example
```python
# In auth.py after user approval
if user.get("profile", {}).get("telegram_chat_id"):
    telegram_service.send_message(
        chat_id=user["profile"]["telegram_chat_id"],
        message="✅ Your account has been approved!"
    )
```

## Status: ⚠️ READY FOR IMPLEMENTATION
Database fields exist. Only need to:
1. Create bot accounts
2. Implement service classes
3. Add notification triggers
