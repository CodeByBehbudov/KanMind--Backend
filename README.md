# KanMind Backend

## Project Overview

KanMind is a REST API for managing Kanban boards,
tasks, team members and comments.

## Technologies

- Python 3.15.2 (tested version)
- Django
- Django REST Framework
- SQLite
- Token Authentication
- Coverage.py

## Features

- User registration and authentication
- Board management
- Task management
- Assignee and reviewer assignment
- Comment management
- Access control and permissions

## Installation

1. Clone the backend repository:
   `git clone https://github.com/CodeByBehbudov/KanMind--Backend.git`
   `cd KanMind--Backend`
2. Create a virtual environment:

   python -m venv .venv

3. Install the dependencies:

   .\.venv\Scripts\python.exe -m pip install -r requirements.txt

4. Generate a local secret key:

   .\.venv\Scripts\python.exe -c "from django.core.management.utils import get_random_secret_key; open('.env', 'x').write('DJANGO_SECRET_KEY=' + get_random_secret_key() + '\n')"

5. Apply database migrations:

   .\.venv\Scripts\python.exe manage.py migrate

6. Start the development server:

   .\.venv\Scripts\python.exe manage.py runserver

## API

Base URL: http://127.0.0.1:8000/api/

## Frontend

The provided KanMind frontend is maintained separately
and communicates with the backend through the REST API.

## Testing

Run the automated tests:

    .\.venv\Scripts\python.exe manage.py test

Run coverage:

    .\.venv\Scripts\python.exe -m coverage run --source=auth_app,kanban_app,core manage.py test

    .\.venv\Scripts\python.exe -m coverage report -m --omit="*/tests.py,*/test_*.py,*/migrations/*" --fail-under=95 --precision=2

The project currently has 66 passing automated tests
and meets the minimum coverage requirement of 95%.

## Security

Local databases, virtual environments and environment
files must not be committed to the repository.

This project is configured for local development.

## Local Guest Account Setup

After applying migrations, open the Django shell:

    .\.venv\Scripts\python.exe manage.py shell

Create the guest account on a fresh local database:

    from django.contrib.auth import get_user_model
    from getpass import getpass
    User = get_user_model()
    User.objects.create_user(email=input("Guest email: "), fullname="Guest User", password=getpass("Guest password: "))

Use the guest credentials defined in the provided
frontend configuration (shared/js/config.js).

This demo account is intended for local development only.
Do not use these credentials in production.
