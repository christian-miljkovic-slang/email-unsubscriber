FROM python:3.11-slim

RUN apt-get update && apt-get install -y \
    xvfb \
    x11vnc \
    fluxbox \
    wget \
    wmctrl \
    gnupg \
    ca-certificates \
    chromium \
    chromium-driver \
    fonts-liberation \
    libasound2 \
    libatk-bridge2.0-0 \
    libatk1.0-0 \
    libatspi2.0-0 \
    libcups2 \
    libdbus-1-3 \
    libdrm2 \
    libgbm1 \
    libgtk-3-0 \
    libnspr4 \
    libnss3 \
    libwayland-client0 \
    libxcomposite1 \
    libxdamage1 \
    libxfixes3 \
    libxkbcommon0 \
    libxrandr2 \
    xdg-utils \
    scrot \
    python3-tk \
    python3-dev \
    curl \
    && curl -fsSL https://deb.nodesource.com/setup_18.x | bash - \
    && apt-get install -y nodejs \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -s /bin/bash agentuser && \
    mkdir -p /home/agentuser/.vnc && \
    chown -R agentuser:agentuser /home/agentuser

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p /app/gmail-mcp-server && \
    chown -R agentuser:agentuser /app

USER agentuser

ENV DISPLAY=:99
ENV PYTHONUNBUFFERED=1

RUN mkdir -p /home/agentuser/.config /home/agentuser/Downloads /home/agentuser/Desktop /home/agentuser/data

EXPOSE 5900

COPY scripts/docker-entrypoint.sh /home/agentuser/docker-entrypoint.sh

CMD ["/home/agentuser/docker-entrypoint.sh"]
