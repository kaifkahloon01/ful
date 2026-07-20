# Telegram Bot Setup Guide

This guide will help you set up and run the Netflix Account Sorter Telegram bot.

## Prerequisites

1. Python 3.8 or higher
2. A Telegram account
3. Telegram Bot Token from BotFather

## Step 1: Get Telegram Bot Token

1. Open Telegram and search for **@BotFather**
2. Send the command `/newbot`
3. Follow the instructions to create your bot:
   - Choose a name for your bot (e.g., "Netflix Account Sorter")
   - Choose a username (must end in `bot`, e.g., "netflix_sorter_bot")
4. BotFather will provide you with a **bot token** (looks like: `123456789:ABCdefGHIjklMNOpqrsTUVwxyz`)
5. **Save this token securely** - you'll need it for configuration

## Step 2: Install Dependencies

Install the required Python package:

```bash
pip install -r requirements.txt
```

## Step 3: Configure the Bot

There are two ways to configure your bot token:

### Option 1: Environment Variable (Recommended)

Set the `TELEGRAM_BOT_TOKEN` environment variable:

**Windows (Command Prompt):**
```cmd
set TELEGRAM_BOT_TOKEN=your_bot_token_here
```

**Windows (PowerShell):**
```powershell
$env:TELEGRAM_BOT_TOKEN="your_bot_token_here"
```

**Linux/Mac:**
```bash
export TELEGRAM_BOT_TOKEN=your_bot_token_here
```

### Option 2: Configuration File

1. Copy the example config file:
```bash
cp bot_config.json.example bot_config.json
```

2. Edit `bot_config.json` and replace `YOUR_TELEGRAM_BOT_TOKEN_HERE` with your actual bot token:
```json
{
  "bot_token": "123456789:ABCdefGHIjklMNOpqrsTUVwxyz"
}
```

## Step 4: Run the Bot

Start the Telegram bot:

```bash
python telegram_bot.py
```

You should see: `🤖 Netflix Account Sorter Bot is running...`

## Step 5: Use the Bot

1. Open Telegram and search for your bot username
2. Start a conversation with `/start`
3. Follow the on-screen instructions

## Available Commands

- `/start` - Show welcome message and help
- `/help` - Display detailed help guide
- `/add` - Add accounts (paste text or upload file)
- `/sort` - Sort accounts by type, country, or plan
- `/stats` - Show account statistics
- `/export` - Export accounts in various formats
- `/clear` - Clear all accounts

## Features

### Adding Accounts
- **Paste text directly**: Send account data in JSON or TXT format
- **Upload files**: Send JSON, TXT, or ZIP files
- **Multiple formats supported**: JSON, TXT (email:cookies, email|cookies, email,cookies), ZIP

### Sorting Options
- By Account Type (Premium/Standard/Basic)
- By Country (US/UK/India/etc.)
- By Plan
- Combined (Type + Country)

### Export Formats
- **JSON**: Complete data with statistics and sorting
- **TXT**: Simple text with choice of separator (colon, pipe, comma)
- **ZIP**: All formats in one archive

## Troubleshooting

### Bot doesn't respond
- Check that the bot token is correct
- Ensure the bot is running (`python telegram_bot.py`)
- Verify you're using the correct bot username

### File upload fails
- Check file format (JSON, TXT, or ZIP only)
- Ensure file size is within Telegram limits (50MB)
- Verify file encoding is UTF-8

### Import/Export errors
- Check that account data format is correct
- Ensure cookies are valid strings
- Verify file permissions

### Environment variable not working
- Try using the configuration file method instead
- Make sure you set the variable in the same terminal session
- Restart your terminal after setting the variable

## Security Notes

- **Never share your bot token** publicly
- **Don't commit bot_config.json** to version control
- **Use environment variables** in production
- **Limit bot access** if needed (Telegram provides privacy settings)

## Running in Background

### Windows (using start command):
```cmd
start /B python telegram_bot.py
```

### Linux/Mac (using nohup):
```bash
nohup python telegram_bot.py > bot.log 2>&1 &
```

### Using screen (Linux/Mac):
```bash
screen -S netflix_bot
python telegram_bot.py
# Press Ctrl+A, then D to detach
```

## Stopping the Bot

Press `Ctrl+C` in the terminal where the bot is running.

If running in background, find and kill the process:

**Windows:**
```cmd
taskkill /F /IM python.exe
```

**Linux/Mac:**
```bash
pkill -f telegram_bot.py
```

## Advanced Configuration

### Custom Bot Commands
You can modify the bot commands in `telegram_bot.py` to add custom functionality.

### User Management
The bot maintains separate account lists for each user automatically. Each user's data is isolated.

### Rate Limiting
Consider adding rate limiting if the bot will be used by many users to prevent abuse.

## Support

If you encounter issues:
1. Check the terminal output for error messages
2. Verify your bot token is correct
3. Ensure all dependencies are installed
4. Check Telegram API status
