FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY pyproject.toml ./
COPY prisma_api ./prisma_api
RUN pip install --no-cache-dir .

RUN useradd --system --no-create-home prisma
USER prisma

EXPOSE 8000
CMD ["uvicorn", "prisma_api.main:app", "--host", "0.0.0.0", "--port", "8000"]
