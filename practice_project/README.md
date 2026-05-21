# WORD_STATS_COMPARE practice project

Implementation of the practice task for `WORD_STATS_COMPARE` with a real
`PostgreSQL` database and a small SQLAlchemy data layer.

## What is implemented

- New job type `WORD_STATS_COMPARE`
- Payload validation for `left_job_id` and `right_job_id`
- Source job validation:
  - job exists
  - job type is `WORD_STATS`
  - job status is `DONE`
  - result is a dictionary
  - `top_words` exists and is a dictionary
- Comparison result with:
  - `common_words`
  - `left_only`
  - `right_only`
- Routing through `executor.py`
- PostgreSQL-backed storage for jobs
- Unit tests for success and failure scenarios

## Technologies

- Python
- PostgreSQL
- SQLAlchemy
- psycopg
- Docker Compose
- unittest

## Start PostgreSQL

```powershell
docker compose up -d
```

The default connection string is:

```text
postgresql+psycopg://practice:practice@localhost:5433/practice_jobs
```

You can override it with the `DATABASE_URL` environment variable.
An example value is stored in `.env.example`.

## Run the demo

```powershell
python -m pip install -r .\practice_project\requirements.txt
python .\practice_project\demo.py
python -m unittest discover -s .\practice_project\tests -v
```

## Project structure

```text
practice_project/
  app/
    database.py
    errors.py
    executor.py
    models.py
    repository.py
    handlers/
      word_stats.py
      word_stats_compare.py
  tests/
    test_word_stats_compare.py
  demo.py
  docker-compose.yml
  requirements.txt
```
