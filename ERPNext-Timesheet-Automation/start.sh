
#!/bin/bash
set -e

echo "Cleaning up stale display processes and locks..."

# Stop any leftover display processes.
pkill -x Xvfb 2>/dev/null || true
pkill -x x11vnc 2>/dev/null || true

# Remove stale X display socket and lock.
rm -f /tmp/.X99-lock
rm -f /tmp/.X11-unix/X99

echo "Starting virtual display..."

Xvfb :99 -screen 0 1440x900x24 &
XVFB_PID=$!

export DISPLAY=:99

sleep 2

# Ensure Xvfb actually started.
if ! kill -0 "$XVFB_PID" 2>/dev/null; then
    echo "ERROR: Xvfb failed to start."
    exit 1
fi

echo "Starting VNC server..."

x11vnc -display :99 -forever -shared -nopw \
    -listen 0.0.0.0 -rfbport 5900 &

echo "Starting noVNC web interface..."

websockify --web=/usr/share/novnc 6080 localhost:5900 &

sleep 2

echo "Starting ERPNext automation..."

python app/main.py
