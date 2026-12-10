FROM python:3.12-slim

WORKDIR /code

# Install dependencies first so Docker can cache this layer
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the whole project (agent/, api/, tools.py, generate_data.py, ...)
COPY . .

# Create the synthetic database inside the image
RUN mkdir -p data traces && python generate_data.py

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]