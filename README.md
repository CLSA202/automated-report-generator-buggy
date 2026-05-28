# Automated Report Generator

A Flask REST API that runs configurable queries and produces formatted reports with email delivery.

## Requirements

- Python 3.9+
- pip

## Installation

```bash
pip install -r requirements.txt
```

## Running

```bash
# BUG: README says to use gunicorn but the spec requires `python app.py`
gunicorn app:app --bind 0.0.0.0:8000
```

## Environment Variables

| Variable | Default       | Description         |
|----------|---------------|---------------------|
| `ENV`    | `development` | Runtime environment |

## API Endpoints

### `GET /` — Health check
### `GET /reports` — List reports
### `POST /reports` — Create report
### `POST /reports/run` — Trigger report job
### `GET /reports/jobs/{id}` — Poll job status
### `GET /reports/schedule` — Scheduling config
