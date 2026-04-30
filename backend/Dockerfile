FROM python:3.11-slim

WORKDIR /app

# Install system dependencies (including git for SAM2 and GL libs for OpenCV)
RUN apt-get update && apt-get install -y \
    gcc \
    git \
    libmagic1 \
    libmagic-dev \
    libgl1 \
    libglib2.0-0 \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install SAM2 from source
RUN pip install git+https://github.com/facebookresearch/segment-anything-2.git

# Copy application code into 'backend' directory to preserve import paths
COPY . ./backend/

# Set Python path to find the 'backend' package
ENV PYTHONPATH=/app

# Create storage directory
RUN mkdir -p /app/storage/datasets /app/storage/models /app/storage/exports

EXPOSE 8000

# Run from the root so 'backend.app' is valid
CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
