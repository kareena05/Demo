
FROM mcr.microsoft.com/playwright/python:v1.56.0-noble

WORKDIR /automation

RUN apt-get update && apt-get install -y --no-install-recommends \
    xvfb \
    x11vnc \
    novnc \
    websockify \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
COPY start.sh .

RUN pip install --no-cache-dir -r requirements.txt

RUN chmod +x /automation/start.sh

CMD ["bash", "/automation/start.sh"]
