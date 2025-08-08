# Yahoo Mail Cleaner

A CLI tool to clean up your Yahoo Mail account by managing unread emails and performing bulk operations.

## Features

- 🧹 Clean up unread emails
- 🗑️ Bulk delete emails by criteria
- 📊 View email statistics
- 🔍 Search and filter emails
- ⚡ Fast and efficient operations

## Installation

1. Clone or download this repository
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Setup

1. Create a `.env` file in the project directory:
   ```
   YAHOO_EMAIL=your_email@yahoo.com
   YAHOO_PASSWORD=your_app_password
   ```

2. **Important**: You need to use an "App Password" instead of your regular Yahoo password:
   - Go to Yahoo Account Security settings
   - Generate an App Password for "Mail"
   - Use this App Password in your `.env` file

## Usage

### View help
```bash
python yahoo_cleaner.py --help
```

### View email statistics
```bash
python yahoo_cleaner.py stats
```

### Mark all unread emails as read
```bash
python yahoo_cleaner.py mark-read
```

### Delete emails older than X days
```bash
python yahoo_cleaner.py delete --older-than 30
```

### Delete emails from specific sender
```bash
python yahoo_cleaner.py delete --from sender@example.com
```

### Delete emails with specific subject
```bash
python yahoo_cleaner.py delete --subject "promotional"
```

### Interactive cleanup mode
```bash
python yahoo_cleaner.py cleanup
```

## Safety Features

- Dry-run mode by default for delete operations
- Confirmation prompts for destructive actions
- Backup recommendations before bulk operations

## Security

- Uses IMAP over SSL for secure connections
- Credentials stored in environment variables
- No credentials stored in code

## Troubleshooting

- Make sure you're using an App Password, not your regular password
- Enable "Less secure app access" if needed (though App Passwords are preferred)
- Check your Yahoo Mail IMAP settings are enabled
