@echo off
REM Setup Python virtual environment for fraud-model-serving (Windows)

echo 🔧 Setting up virtual environment...

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Error: Python is not installed or not in PATH
    exit /b 1
)

for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo ✅ Python version: %PYTHON_VERSION%

REM Create virtual environment if it doesn't exist
if not exist "venv" (
    echo 📦 Creating virtual environment...
    python -m venv venv
    echo ✅ Virtual environment created
) else (
    echo ℹ️  Virtual environment already exists
)

REM Activate virtual environment
echo 🔄 Activating virtual environment...
call venv\Scripts\activate.bat

REM Upgrade pip
echo ⬆️  Upgrading pip...
python -m pip install --upgrade pip

REM Install dependencies
echo 📥 Installing dependencies...
pip install -r requirements.txt

echo.
echo ✅ Setup complete!
echo.
echo 🚀 To activate the virtual environment, run:
echo    venv\Scripts\activate.bat
echo.
echo 📝 To deactivate, run:
echo    deactivate
echo.
echo 🎯 Next steps:
echo    1. Generate gRPC stubs:    python scripts\generate_proto.py
echo    2. Create mock model:      python scripts\create_mock_model.py
echo    3. Run the service:        python -m fraud_model_serving.main
