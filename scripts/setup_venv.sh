#!/bin/bash
# Setup Python virtual environment for fraud-model-serving

set -e

echo "🔧 Setting up virtual environment..."

# Check if Python 3.11+ is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Error: python3 is not installed"
    exit 1
fi

PYTHON_VERSION=$(python3 --version | awk '{print $2}' | cut -d. -f1,2)
REQUIRED_VERSION="3.11"

if [ "$(printf '%s\n' "$REQUIRED_VERSION" "$PYTHON_VERSION" | sort -V | head -n1)" != "$REQUIRED_VERSION" ]; then
    echo "❌ Error: Python 3.11+ is required, but you have $PYTHON_VERSION"
    exit 1
fi

echo "✅ Python version: $PYTHON_VERSION"

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
    echo "✅ Virtual environment created"
else
    echo "ℹ️  Virtual environment already exists"
fi

# Activate virtual environment
echo "🔄 Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "⬆️  Upgrading pip..."
pip install --upgrade pip

# Install dependencies
echo "📥 Installing dependencies..."
pip install -r requirements.txt

echo ""
echo "✅ Setup complete!"
echo ""
echo "🚀 To activate the virtual environment, run:"
echo "   source venv/bin/activate"
echo ""
echo "📝 To deactivate, run:"
echo "   deactivate"
echo ""
echo "🎯 Next steps:"
echo "   1. Generate gRPC stubs:    python scripts/generate_proto.py"
echo "   2. Create mock model:      python scripts/create_mock_model.py"
echo "   3. Run the service:        python -m fraud_model_serving.main"
