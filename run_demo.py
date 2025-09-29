#!/usr/bin/env python3
"""
Demo script to test the real estate prediction system without full setup
"""

import sys
import os
from pathlib import Path

# Add current directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

def test_project_structure():
    """Test that all files are in place"""
    required_files = [
        "requirements.txt",
        "frontend/requirements.txt",
        "frontend/app.py",
        "backend/main.py",
        "models/price_prediction_model.py",
        "scripts/collect_additional_data.py",
        "scripts/download_open_buildings.py",
        "README.md"
    ]

    print("📁 Checking project structure...")
    all_present = True

    for file_path in required_files:
        if Path(file_path).exists():
            print(f"✅ {file_path}")
        else:
            print(f"❌ {file_path} - MISSING")
            all_present = False

    return all_present

def test_model_creation():
    """Test model creation without training"""
    try:
        print("\n🤖 Testing model creation...")
        from models.price_prediction_model import PricePredictionModel

        model = PricePredictionModel()
        print("✅ Model class instantiated successfully")

        # Test synthetic data creation
        df = model.create_synthetic_training_data()
        print(f"✅ Synthetic dataset created: {len(df)} samples")

        # Test preprocessing
        X, y = model.preprocess_data(df)
        print(f"✅ Data preprocessing completed: {X.shape[0]} samples, {X.shape[1]} features")

        print("✅ Model creation test passed")
        return True

    except Exception as e:
        print(f"❌ Model creation test failed: {e}")
        return False

def test_data_collection():
    """Test data collection functions"""
    try:
        print("\n📊 Testing data collection...")
        from scripts.collect_additional_data import DataCollector

        collector = DataCollector()

        # Test population data collection
        pop_df = collector.collect_population_density()
        print(f"✅ Population data collected: {len(pop_df)} cities")

        # Test pollution data collection
        pollution_df = collector.collect_pollution_data()
        print(f"✅ Pollution data collected: {len(pollution_df)} cities")

        print("✅ Data collection test passed")
        return True

    except Exception as e:
        print(f"❌ Data collection test failed: {e}")
        return False

def main():
    print("🏠 Real Estate Price Prediction - Demo Test")
    print("=" * 50)

    tests = [
        ("Project Structure", test_project_structure),
        ("Model Creation", test_model_creation),
        ("Data Collection", test_data_collection)
    ]

    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} test crashed: {e}")
            results.append((test_name, False))

    print("\n" + "=" * 50)
    print("📊 Test Results:")

    all_passed = True
    for test_name, passed in results:
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"{test_name}: {status}")
        if not passed:
            all_passed = False

    print("\n" + "=" * 50)
    if all_passed:
        print("🎉 All tests passed! The project is ready to run.")
        print("\n🚀 To run the full application:")
        print("1. Install dependencies: pip3 install -r requirements.txt")
        print("2. Install frontend deps: pip3 install -r frontend/requirements.txt")
        print("3. Start backend: python3 backend/main.py")
        print("4. Start frontend: streamlit run frontend/app.py")
    else:
        print("⚠️  Some tests failed. Please check the errors above.")

    return all_passed

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
