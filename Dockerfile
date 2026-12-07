FROM python:3.15.2-slim

# System packages the bot needs: ffmpeg (voice/video), ImageMagick (wand),
# git (repo helpers). No Node, no third-party base image.
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg imagemagick git fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt requirements-nodeps.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir --no-deps -r requirements-nodeps.txt

COPY . .

CMD ["python3", "-m", "zira"]
