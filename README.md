# cpe-factory

[![coverage report](https://git.frontiir.net/controller/provisioning/cpe-factory/badges/develop/coverage.svg)](https://git.frontiir.net/controller/provisioning/cpe-factory/-/commits/develop) [![pipeline status](https://git.frontiir.net/controller/provisioning/cpe-factory/badges/develop/pipeline.svg)](https://git.frontiir.net/controller/provisioning/cpe-factory/-/commits/develop)

This version of release is intended for serving terminal API endpoints.

`cpe_factory` is built with [fastapi](https://fastapi.tiangolo.com/).

## Prerequisites

- Python (version >=3.8.1,<4.0)
- Python package manager (pip)
- Python virtual environment to install package dependencies
- Poetry (version 1.2.0)
- MongoDB (version 5.0.14)

## Getting started

Clone with SSH

```python
git clone git@git.frontiir.net:oss-dev/cpe-factory.git
```

Locate into the project directory and create virtualenv

```python
cd cpe-factory
python3 -m venv .venv
source .venv/bin/activate
```

### Set up python environment

```python
. ./scripts/setup
```

### Run Fastapi server

```python
uvicorn cpe_factory.main:app --port ${port_number} --reload --host 0.0.0.0
```

### Get access to Endpoints via OpenAPI

```python
localhost:{$port_number}/docs
```

## Frontend Repo and UI Sample
- [Terminal Manager Frontend (Repo)](https://github.com/aunghponemyat/terminal-manager-frontend)
- [UI preview](https://shorturl.at/EV6jq)

## Contributing

Find out how you can contribute to the project in [CONTRIBUTING.md](CONTRIBUTING.md)

___

This project is created from [fastapi-cookiecutter](https://git.frontiir.net/oss-dev/fastapi-cookiecutter) template with [cookiecutter](https://github.com/cookiecutter/cookiecutter).


### Repair Tips

In case of troublesome package conflicts, upgrade pip version by running the following command 

```python
source .venv/bin/activate
python -m pip install -U pip
python -m pip install .


```
