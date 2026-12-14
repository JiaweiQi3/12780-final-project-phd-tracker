# PhD Application Tracker

A Django web application for keeping track of a PhD application cycle: the schools, each
program's deadline and required materials, and the professors I have emailed and when.

I am applying to PhD programs this year and there is a lot to keep track of. This site keeps
it in one place and shows what needs attention next.

The data in this repository is sample data for the demo. The schools and departments are real:
they are the top 20 of the U.S. News Best Engineering Schools ranking (2026 edition), with one
department at each school that works on power grid optimization. Everything else is made up:
the professors, the deadlines, the fees, and every status, date and note. No real application
or contact information is in this repository.

## What it does

- Add and edit **programs** and **professors** through forms.
- Track my progress on each program: status and which of the four materials are done.
- Follow a simple **outreach rule** for emailing professors: an email must be approved before
  it can be marked as sent, and a 14-day reply window starts when it is sent.
- Show a **dashboard** with what is due soon, four Chart.js charts, and a Leaflet map of the schools
  (the map itself is OpenFreeMap's free vector map, drawn with MapLibre).
- **Search** schools, departments, professors and research areas from the box in the top menu.
- **Export** the programs and professors to an Excel (.xlsx) file or to CSV files.
- Manage every record in the **Django admin**.

## How to run it

### Option 1: run the published container

The GitHub Action in this repository builds the container and publishes it under **Packages**
on the repository page.

```bash
docker run -p 8000:8000 ghcr.io/jiaweiqi3/12780-final-project-phd-tracker:latest
```

Then open <http://localhost:8000/>.

### Option 2: build the container yourself

```bash
docker build -t phd-tracker .
docker run -p 8000:8000 phd-tracker
```

Then open <http://localhost:8000/>.

### Option 3: run without Docker

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py load_sample_data
python manage.py runserver
```

Then open <http://127.0.0.1:8000/>.

### Sample data and the admin login

The container already contains the sample data. It is created by this command, which also
makes a demo admin account:

```bash
python manage.py load_sample_data
```

Admin login for <http://localhost:8000/admin/>:

- Username: `demo`
- Password: `demo12345`

## Where to find each requirement

| Requirement | Where it is |
| --- | --- |
| Django web application | Project settings in `config/`, the app in `tracker/` |
| At least two models | Five models in `tracker/models.py`: `School`, `Program`, `Application`, `Contact`, `ResearchArea` |
| Form or data submission view | Add a program: `/programs/add/`. Add a professor: `/contacts/add/`. Edit pages: `/programs/<id>/edit/`, `/applications/<id>/edit/`, `/contacts/<id>/edit/`. Code in `tracker/forms.py` and `tracker/views.py` |
| Useful dashboard (Chart.js, Leaflet) | The home page `/`. Template: `tracker/templates/tracker/dashboard.html` |
| Admin interface | `/admin/` (login above). Set up in `tracker/admin.py` |
| Data export to .xlsx | `/export/`, or "Export" in the top menu, then "Excel workbook (.xlsx)". Code: `export_xlsx` in `tracker/views.py`. The same menu also offers two CSV files |
| README with an ERD image | This file; the image is `docs/erd.png` |
| Docker container | `Dockerfile` |
| GitHub Action that builds the container | `.github/workflows/docker.yml`; the result is under Packages on the repository page |
| pytest tests | `tracker/tests.py` (18 tests). Run with `pytest` |

## Pages

| URL | What it shows |
| --- | --- |
| `/` | Dashboard |
| `/programs/` | List of programs, with a status filter |
| `/programs/add/` | Form to add a program |
| `/contacts/` | List of professors, with a status filter and the Approve and Send buttons |
| `/contacts/add/` | Form to add a professor |
| `/search/?q=...` | Search results for the box in the top menu: programs and professors |
| `/export/` | Downloads `phd_tracker.xlsx` (three sheets) |
| `/export/programs.csv` | Downloads the programs as a CSV file |
| `/export/professors.csv` | Downloads the professors as a CSV file |
| `/admin/` | Django admin |

## Data model

![Entity relationship diagram](docs/erd.png)

| Relationship | Type | Meaning |
| --- | --- | --- |
| `School` to `Program` | One-to-many | A school has many programs |
| `Program` to `Application` | One-to-one | Each program has one application, which holds my progress |
| `Program` to `Contact` | One-to-many | A program has many professors |
| `Contact` to `ResearchArea` | Many-to-many | A professor has several research areas, and an area has several professors |

## The outreach rule

The rule is written as methods on the `Contact` model in `tracker/models.py`:

- `approve()` records today as the approval date.
- `send()` raises an error if the email was never approved. Otherwise it records the send date
  and sets `reply_due` to 14 days later.
- `is_overdue()` is true when the email was sent and the reply window has ended.

On the professor list, the **Approve** and **Send** buttons call these methods. Each row shows
only the next step: **Approve** until the email is approved, then **Send**. The rule is still
checked in `send()` and in the view, so it cannot be skipped by posting to the Send address directly.

## Tests

The tests use `pytest-django` and are in `tracker/tests.py`. They cover the models, the outreach
rule, form validation, the pages, the search, the Excel and CSV exports, and the sample data command.

```bash
pytest
```

The GitHub Action also runs the tests inside the container before publishing it.

## Project layout

```
config/                     Django project settings and main URL list
tracker/models.py           The five models and the outreach rule
tracker/forms.py            Forms and their validation
tracker/views.py            Pages, dashboard numbers, search, and the Excel and CSV exports
tracker/urls.py             URL list for the app
tracker/admin.py            Admin setup
tracker/tests.py            pytest tests
tracker/templates/tracker/  HTML templates
tracker/static/tracker/style.css   Styles for all pages
tracker/management/commands/load_sample_data.py   Sample data command
docs/erd.png                ERD image
Dockerfile                  Container definition
.github/workflows/docker.yml   GitHub Action
```
