# Start from the official Python image. "slim" is a small Debian-based variant.
FROM python:3.12-slim

# Do not write .pyc files, and print logs immediately instead of buffering them.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# All following commands run inside /app in the image.
WORKDIR /app

# Copy the application artifact (the wheel built by "python -m build").
COPY dist/*.whl /tmp/

# Install the wheel. pip also installs its dependencies (Flask, Gunicorn).
# The wheel is deleted afterwards because it is no longer needed.
RUN pip install --no-cache-dir /tmp/*.whl && rm -f /tmp/*.whl

# Create an ordinary user so the app does not run as root.
RUN useradd --create-home --uid 10001 appuser
USER appuser

# Document that the application listens on port 8000.
EXPOSE 8000

# Start the app with Gunicorn, a production web server.
# "fintech_app.app:app" means: module fintech_app/app.py, variable "app".
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "fintech_app.app:app"]
