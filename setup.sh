#!/bin/bash

# Yahoo Mail Cleaner Setup Script

echo "🔧 Setting up Yahoo Mail Cleaner..."

# Check if Python 3 is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is required but not installed."
    echo "Please install Python 3 and try again."
    exit 1
fi

echo "✓ Python 3 found"

# Check if pip is installed
if ! command -v pip3 &> /dev/null; then
    echo "❌ pip3 is required but not installed."
    echo "Please install pip3 and try again."
    exit 1
fi

echo "✓ pip3 found"

# Install dependencies
echo "📦 Installing dependencies..."
pip3 install -r requirements.txt

if [ $? -eq 0 ]; then
    echo "✓ Dependencies installed successfully"
else
    echo "❌ Failed to install dependencies"
    exit 1
fi

# Create .env file if it doesn't exist
if [ ! -f ".env" ]; then
    echo "📝 Creating .env file..."
    cp .env.example .env
    echo "✓ Created .env file from template"
    echo ""
    echo "🔑 IMPORTANT: Edit the .env file with your Yahoo Mail credentials:"
    echo "   - Use your Yahoo email address"
    echo "   - Use an App Password (not your regular password)"
    echo "   - Generate App Password from Yahoo Account Security settings"
    echo ""
else
    echo "✓ .env file already exists"
fi

# Make the main script executable
chmod +x yahoo_cleaner.py
echo "✓ Made yahoo_cleaner.py executable"

echo ""
echo "🎉 Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env file with your Yahoo Mail credentials"
echo "2. Generate an App Password from Yahoo Account Security"
echo "3. Run: python3 yahoo_cleaner.py --help"
echo ""
echo "Quick start:"
echo "  python3 yahoo_cleaner.py stats        # View email statistics"
echo "  python3 yahoo_cleaner.py cleanup      # Interactive cleanup mode"
echo ""
