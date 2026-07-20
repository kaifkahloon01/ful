# Netflix Account Sorter

A Python application to sort Netflix accounts by type, plan, and country. The application can parse account details from cookies or JSON format and provides both a GUI and Telegram bot for easy management.

## Features

- **Multiple Input Formats**: Supports JSON, TXT, and ZIP formats
- **Smart Parsing**: Automatically detects account type, country, plan, and quality from cookies
- **Flexible Sorting**: Sort accounts by:
  - Account Type (Premium, Standard, Basic)
  - Country (US, UK, India, Canada, Australia, Japan, Brazil, Germany, France)
  - Plan
  - Combined Type + Country
- **Bulk Import**: Load multiple accounts from ZIP files containing JSON/TXT files
- **Statistics**: View detailed statistics about your account collection
- **Export**: Export sorted results to JSON, TXT, or ZIP formats
- **User-Friendly GUI**: Easy-to-use interface built with tkinter
- **Telegram Bot**: Full-featured Telegram bot for mobile access

## Installation

### GUI Version (No dependencies)
The GUI version uses only Python standard libraries.

```bash
# Simply run the script
python netflix_sorter.py
```

### Telegram Bot Version
The Telegram bot requires additional dependencies.

```bash
# Install dependencies
pip install -r requirements.txt

# Configure bot token (see TELEGRAM_SETUP.md for details)
# Option 1: Environment variable
export TELEGRAM_BOT_TOKEN=your_bot_token_here

# Option 2: Configuration file
cp bot_config.json.example bot_config.json
# Edit bot_config.json with your token

# Run the bot
python telegram_bot.py
```

## Usage

### Input Formats

#### 1. JSON Format
```json
[
  {
    "email": "user1@example.com",
    "cookies": "Netflix cookie string here...",
    "account_type": "Premium",
    "country": "US",
    "plan": "Premium Plan",
    "screens": 4,
    "quality": "4K Ultra HD"
  },
  {
    "email": "user2@example.com",
    "cookies": "Another cookie string..."
  }
]
```

#### 2. TXT Format (Multiple Separators Supported)
The TXT parser supports multiple separator formats:

**Colon separator (email:cookies)**
```
user1@example.com:NetflixCookieStringHere
user2@example.com:AnotherCookieString
```

**Pipe separator (email|cookies)**
```
user1@example.com|NetflixCookieStringHere
user2@example.com|AnotherCookieString
```

**Comma separator (email,cookies)**
```
user1@example.com,NetflixCookieStringHere
user2@example.com,AnotherCookieString
```

**Mixed formats in same file**
```
user1@example.com:CookieString1
user2@example.com|CookieString2
user3@example.com,CookieString3
```

**JSON lines in TXT**
```
{"email": "user1@example.com", "cookies": "cookie1", "account_type": "Premium"}
user2@example.com:cookie2
```

**Cookies only**
```
NetflixCookieStringHere
AnotherCookieString
```

#### 3. ZIP Format (Bulk Import)
ZIP files can contain multiple JSON and TXT files. The application will:
- Extract all `.json` and `.txt` files from the ZIP
- Parse each file according to its format
- Combine all accounts into the sorter

Example ZIP structure:
```
accounts.zip
├── premium_accounts.json
├── standard_accounts.txt
└── mixed_accounts.txt
```

### Using the GUI

1. **Launch the Application**
   ```bash
   python netflix_sorter.py
   ```

2. **Add Accounts**
   - Enter account details in the input text area
   - Click "Parse & Add" to process the input
   - Or use "Load from File" to import from a JSON/TXT file
   - Or use "Load from ZIP" to bulk import from ZIP archives

3. **Sort Accounts**
   - Select your preferred sorting method (Type, Country, Plan, or Combined)
   - Click "Sort Accounts" to see the results

4. **View Statistics**
   - Click "Show Statistics" to see a breakdown of your accounts

5. **Export Results**
   - Click "Export Results" to choose export format:
     - **JSON Format**: Complete export with statistics and all sorted data
     - **TXT Format**: Export with your choice of separator (colon, pipe, or comma)
     - **ZIP Archive**: Comprehensive export containing:
       - JSON file with all data
       - TXT files with different separators
       - Sorted files by account type
       - Statistics file

## Account Detection

The application automatically detects:

- **Account Type**: Premium, Standard, Basic (based on keywords in cookies)
- **Country**: US, UK, India, Canada, Australia, Japan, Brazil, Germany, France
- **Plan**: Premium Plan, Standard Plan, Basic Plan
- **Quality**: 4K Ultra HD, 1080p HD, 720p HD, 480p SD
- **Screens**: Number of simultaneous screens (1-4)

## Sample Data

Create a `sample_accounts.json` file to test the application:

```json
[
  {
    "email": "premium_user@example.com",
    "cookies": "premium_4k_ultra_hd_cookies_usa",
    "account_type": "Premium",
    "country": "US",
    "plan": "Premium Plan",
    "screens": 4,
    "quality": "4K Ultra HD"
  },
  {
    "email": "standard_user@example.com",
    "cookies": "standard_hd_cookies_uk",
    "account_type": "Standard",
    "country": "UK",
    "plan": "Standard Plan",
    "screens": 2,
    "quality": "1080p HD"
  },
  {
    "email": "basic_user@example.com",
    "cookies": "basic_sd_cookies_india",
    "account_type": "Basic",
    "country": "India",
    "plan": "Basic Plan",
    "screens": 1,
    "quality": "480p SD"
  }
]
```

## File Structure

```
Netflix Account Sorter bot/
├── netflix_sorter.py         # Main GUI application
├── telegram_bot.py           # Telegram bot version
├── requirements.txt          # Python dependencies for Telegram bot
├── bot_config.json.example   # Example bot configuration
├── TELEGRAM_SETUP.md         # Detailed Telegram bot setup guide
├── README.md                 # This file
├── sample_accounts.json      # Sample JSON data
├── sample_accounts.txt       # Sample TXT data (colon separator)
├── sample_mixed.txt          # Sample mixed format TXT data
├── sample_accounts.zip       # Sample ZIP with multiple files
└── create_zip.py             # Helper script to create ZIP
```

## How It Works

1. **Parser**: The `NetflixAccountParser` class extracts information from cookie strings or JSON data
2. **Sorter**: The `NetflixAccountSorter` class manages the account collection and provides sorting methods
3. **GUI**: The `NetflixSorterGUI` class provides a user-friendly interface
4. **Telegram Bot**: The `NetflixTelegramBot` class provides mobile access via Telegram

## Telegram Bot Usage

### Setup
See [TELEGRAM_SETUP.md](TELEGRAM_SETUP.md) for detailed setup instructions.

### Commands
- `/start` - Show welcome message and help
- `/help` - Display detailed help guide
- `/add` - Add accounts (paste text or upload file)
- `/sort` - Sort accounts by type, country, or plan
- `/stats` - Show account statistics
- `/export` - Export accounts in various formats
- `/clear` - Clear all accounts

### Features
- **Multi-user support**: Each user has isolated account data
- **File uploads**: Upload JSON, TXT, or ZIP files directly
- **Inline keyboards**: Easy sorting and format selection
- **File downloads**: Export results as downloadable files
- **Real-time processing**: Instant parsing and sorting

## Troubleshooting

- **Parsing Issues**: Make sure your input format matches one of the supported formats
- **Country Detection**: If country isn't detected, check that country codes are present in the cookies
- **Type Detection**: Ensure keywords like "premium", "standard", or "basic" are present in the data

## License

This project is for educational purposes only.
