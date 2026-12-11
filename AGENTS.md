# Repository Guidelines

## Project Structure

Kararsızım is a Turkish-language polling app built with Django. [The product guide](docs/KARARSIZIM.md) defines behavior, development phases, and acceptance criteria.

- `config/` contains Django settings, root URLs, and the WSGI entry point.
- `accounts/` contains the custom user model, membership views and forms, migrations, and tests. `polls/` owns the public feed and poll routes.
- `templates/` contains shared and app-specific Django templates. `static/css/site.css` contains the shared stylesheet.
- `pyproject.toml` declares dependencies, `uv.lock` pins them, and `manage.py` runs Django commands.

## Development Commands

Run these commands from the repository root with Python 3.12 and `uv`. Copy `.env.example` to `.env` when setting up a new checkout. An empty `DATABASE_URL` uses local SQLite.

- `uv sync` installs the locked dependencies.
- `uv run python manage.py migrate` applies migrations to the configured database.
- `uv run python manage.py runserver` starts the local server at `127.0.0.1:8000`.
- `uv run python manage.py check` checks Django configuration.
- `uv run python manage.py makemigrations --check --dry-run` detects model changes that need migrations.

## Coding Style

Use four spaces in Python and two in templates, CSS, JavaScript, and Markdown; `.editorconfig` applies these rules. Use `snake_case` for functions and `PascalCase` for classes. Keep domain logic in its owning Django app. Use named, app-namespaced routes such as `polls:home` in templates and redirects. Keep visible copy in Turkish and preserve the distinct username case pairs `İ/i` and `I/ı`.

## Testing

Use Django `TestCase` and name behavior-focused methods `test_<behavior>`. Follow `accounts/tests.py` for request flows and database constraint checks. Run `DATABASE_URL= uv run python manage.py test` for the isolated SQLite suite. Cover changed behavior and relevant failure cases, particularly permissions, redirects, and uniqueness. Include migrations with model changes.

## Commits and Pull Requests

Use short, imperative subjects such as `Add poll creation form`. In pull requests, describe the user-visible change, record the checks run, and call out migration or environment changes. Link the issue when one exists and include screenshots for visible UI changes.

## Configuration and Privacy

Keep credentials in environment variables and commit example values only. Keep Django tables outside the Supabase Data API and keep account email addresses out of public HTML and responses.
