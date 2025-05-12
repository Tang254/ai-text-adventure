#!/bin/bash
## ./start.sh to start both frontend and backend servers

# Navigate to the project directory
cd src/ai_text_adventure

# Function to clean up background processes
cleanup() {
    echo "Stopping backend server..."
    kill $BACKEND_PID 2>/dev/null
    exit
}

# Trap signals (e.g., Ctrl+C) and call cleanup
trap cleanup SIGINT SIGTERM

# Start the backend server in the background
python -m backend &
BACKEND_PID=$!  # Save the PID of the backend process

# Start the frontend script
python -m streamlit run frontend/__main__.py

# Wait for the frontend to finish
wait $BACKEND_PID