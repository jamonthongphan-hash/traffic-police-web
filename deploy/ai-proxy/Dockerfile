FROM python:3.12-slim

WORKDIR /app

# Install dependencies first (cached layer)
COPY deploy/ai-proxy/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy law data and quiz questions
COPY scripts/laws/ /app/laws/
COPY scripts/quiz_questions.json /app/quiz_questions.json

# Copy app
COPY deploy/ai-proxy/main.py .

EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
