#!/bin/bash
# Simple script to run the real estate prediction application

echo "🏠 Starting Real Estate Price Prediction Application"
echo "=================================================="

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found. Please run setup.py first."
    exit 1
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

echo "🧪 Checking Google Earth Engine credentials..."
if [ -z "$GOOGLE_APPLICATION_CREDENTIALS" ] && [ -z "$EE_SERVICE_ACCOUNT" ]; then
    echo "⚠️  EE credentials not detected. If /building-heights returns an error, set:"
    echo "   export GOOGLE_APPLICATION_CREDENTIALS=/absolute/path/to/service_account.json"
    echo "   export EE_SERVICE_ACCOUNT=service-account@project.iam.gserviceaccount.com"
fi

echo "🚀 Starting backend API..."
python3 backend/main.py &
BACKEND_PID=$!

echo "⏳ Waiting for backend to start..."
sleep 3

echo "🌐 Starting frontend..."
streamlit run frontend/app.py --server.headless true &
FRONTEND_PID=$!

echo ""
echo "✅ Application started successfully!"
echo "📊 Backend API: http://localhost:8001"
echo "🖥️  Frontend: http://localhost:8501"
echo ""
echo "Press Ctrl+C to stop both services"

# Wait for user to stop
trap "echo '🛑 Stopping services...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT
wait
