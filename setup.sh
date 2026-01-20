#!/bin/bash

# Sentinel Setup Script

echo "🚀 Setting up Sentinel: The Autonomous Testing Engine"
echo ""

# Check Python version
python_version=$(python3 --version 2>&1)
echo "✓ Python: $python_version"

# Create virtual environment
echo "📦 Creating virtual environment..."
python3 -m venv venv

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "📥 Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Install Playwright browsers
echo "🌐 Installing Playwright browsers..."
playwright install

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "📝 Creating .env file from template..."
    cp .env.example .env
    echo "⚠️  Please edit .env and add your API keys!"
else
    echo "✓ .env file already exists"
fi

# Create data directories
echo "📁 Creating data directories..."
mkdir -p data/vectordb
mkdir -p data/telemetry
mkdir -p data/videos

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env and add your LLM API key (OpenAI or Anthropic)"
echo "2. Activate the virtual environment: source venv/bin/activate"
echo "3. Run Sentinel: python -m sentinel --app-url https://example.com --goal 'Test login'"
echo ""
