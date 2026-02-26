# Use lightweight Python 3.11 image
FROM python:3.11-slim

# Set the working directory
WORKDIR /app

# Copy dependency definitions and install them
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the entire project source into the container
COPY . /app

# Expose the API port
EXPOSE 8000

# Spin up FastAPI explicitly on 0.0.0.0 to bind with AWS App Runner's internal networking
CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8000"]
