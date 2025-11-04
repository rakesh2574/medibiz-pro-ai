#!/bin/bash

# MediBiz Pro - Application Launcher
# Medical & Pharmaceutical Instruments Business Management System

echo "=========================================="
echo "   MediBiz Pro"
echo "   Business Management System"
echo "=========================================="
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.8 or higher."
    exit 1
fi

echo "✅ Python 3 found"

# Check if streamlit is installed
if ! python3 -c "import streamlit" &> /dev/null; then
    echo "📦 Streamlit not found. Installing dependencies..."
    pip install -r requirements.txt --break-system-packages -q
    echo "✅ Dependencies installed"
else
    echo "✅ Streamlit found"
fi

# Check if data directory exists
if [ ! -d "synthetic_data" ]; then
    echo "⚠️  Warning: synthetic_data directory not found"
    echo "   Make sure your data files are in the correct location"
fi

echo ""
echo "🚀 Starting MediBiz Pro application..."
echo ""
echo "   The application will open in your browser automatically"
echo "   URL: http://localhost:8501"
echo ""
echo "   Press Ctrl+C to stop the application"
echo ""
echo "=========================================="
echo ""

# Run streamlit
streamlit run app.py