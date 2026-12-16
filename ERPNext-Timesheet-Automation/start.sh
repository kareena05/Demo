
#!/bin/bash
set -Ee

cleanup() {
    echo ""
    echo "Cleaning up display processes..."

    pkill -x websockify 2>/dev/null || true
    pkill -x x11vnc 2>/dev/null || true
    pkill -x Xvfb 2>/dev/null || true

    sleep 1

    rm -f /tmp/.X99-lock
    rm -f /tmp/.X11-unix/X99

    echo "Cleanup completed."
}

trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

echo "Checking for stale display processes..."

# This container owns display :99. Stop any leftover processes
# from a previous run before starting a new display.
pkill -x websockify 2>/dev/null || true
pkill -x x11vnc 2>/dev/null || true
pkill -x Xvfb 2>/dev/null || true

sleep 1

rm -f /tmp/.X99-lock
rm -f /tmp/.X11-unix/X99

echo "Starting virtual display..."

Xvfb :99 -screen 0 1440x900x24 &
XVFB_PID=$!

export DISPLAY=:99

sleep 2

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

echo ""
echo "noVNC available at http://localhost:6080"
echo "Starting Timesheet Automation..."
echo ""

set +e
python -u app/run_automation.py
STATUS=$?
set -e

echo ""
echo "Automation finished with exit code: $STATUS"
echo "Display remains available until you stop the container."

while true; do
    sleep 3600
done
