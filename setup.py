#!/usr/bin/env python3
"""
Setup script for the Real Estate Price Prediction project
"""

import subprocess
import sys
from pathlib import Path

def run_command(command, description):
    """Run a shell command and print status"""
    print(f"\n🔧 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed:")
        print(e.stderr)
        return False

def main():
    print("🏠 Setting up Real Estate Price Prediction Project")

    # Create virtual environment if it doesn't exist
    if not Path("venv").exists():
        if not run_command("python3 -m venv venv", "Creating virtual environment"):
            sys.exit(1)

    # Install main requirements
    if not run_command("source venv/bin/activate && pip install -r requirements.txt", "Installing main dependencies"):
        sys.exit(1)

    # Install frontend requirements
    if not run_command("source venv/bin/activate && pip install -r frontend/requirements.txt", "Installing frontend dependencies"):
        sys.exit(1)

    # Create necessary directories
    data_dir = Path("data")
    models_dir = Path("models")
    data_dir.mkdir(exist_ok=True)
    models_dir.mkdir(exist_ok=True)

    print("\n📊 Collecting data...")
    # Run data collection scripts
    if not run_command("python scripts/collect_additional_data.py", "Collecting population and pollution data"):
        print("⚠️  Data collection failed, but continuing with setup")

    print("\n🤖 Training model...")
    # Train the model
    if not run_command("python models/price_prediction_model.py", "Training price prediction model"):
        print("⚠️  Model training failed, but continuing with setup")

    print("\n✅ Setup completed successfully!")
    print("\n🚀 To start the application:")
    print("1. Backend API: python backend/main.py")
    print("2. Frontend: streamlit run frontend/app.py")
    print("\n📖 Make sure to run both services to use the full application")

if __name__ == "__main__":
    main()
