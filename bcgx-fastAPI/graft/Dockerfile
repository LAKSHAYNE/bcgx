# Runs the whole BCGX service layer behind Graftcode Gateway.
#
# Build (from bcgx-fastAPI/):
#   docker build -f graft/Dockerfile -t bcgx-graft .
# Run (needs DATABASE_URL and JWT_SECRET_KEY; use host.docker.internal for a DB on your machine):
#   docker run -d -p 80:80 --env-file .env --name bcgx_graft bcgx-graft
# Graftcode Vision (browse methods, try them, copy install commands): http://localhost/GV
FROM python:3.13-bookworm
WORKDIR /usr/app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/
COPY graft/bcgx_services.py graft/pyproject.toml ./bcgx-services/

ENV PYTHONPATH=/usr/app
RUN curl -fsSL grft.dev/get/gg | sh && dpkg -i gg.deb && rm gg.deb

EXPOSE 80
# For a registry URL that survives restarts, add: "--projectKey", "<key from portal.graftcode.com>"
# (or pass -e GC_PROJECT_KEY=... to docker run).
CMD ["gg", "--modules", "./bcgx-services/"]
