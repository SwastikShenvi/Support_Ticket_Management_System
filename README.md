# Online Support Ticket Management System

An Online Support Ticket Management System developed using FastAPI, SQLite, and SQLAlchemy. The application enables registered users to create, manage, and track support tickets while providing administrators with centralized ticket management, user information, and dashboard statistics. It implements session-based authentication, role-based authorization, logging, caching, and automated testing.Registered users manage their own tickets; administrators review users and tickets, monitor status counts, and update ticket priority or status. The project uses session-based authentication and a SQLite database, without a separate frontend.

## Technology and scope

| Component | Implementation |
|---|---|
| API | FastAPI, Uvicorn, Swagger UI |
| Database | SQLite with SQLAlchemy ORM |
| Validation | Pydantic v2 and `EmailStr` |
| Authentication | Starlette `SessionMiddleware`, signed session cookie |
| Passwords | Passlib with bcrypt hashing |
| Logging | Python `logging`, `logs/application.log` |
| Cache | Per-user in-memory dictionary, approximately 60-second TTL |
| Tests | Pytest, FastAPI `TestClient`, `unittest.mock.MagicMock` |


## Application capabilities

**Registered user**
- Register and log in; access a personal dashboard.
- Create tickets, list personal tickets, and retrieve individual ticket details.
- Replace editable ticket fields with PUT, update selected fields with PATCH, and delete owned tickets.
- Log out to clear the session.

**Administrator**
- Log in through the same authentication endpoint using a seeded administrator account.
- View system-wide ticket statistics, registered users, and all tickets with owner details.
- Update ticket status or priority and delete tickets when necessary.

**Validation and resilience**
- Email format and uniqueness, required text fields, minimum password length, and controlled category, priority, and status values.
- Safe HTTP error responses, access restrictions, timestamped event logs, and user-specific ticket-list caching with invalidation after changes.

## Project layout

```text
SupportTicketManagement/
├── main.py                    # FastAPI routes and exception handlers
├── database.py                # SQLite engine and database sessions
├── models.py                  # Users and SupportTickets tables
├── schemas.py                 # Pydantic request and response models
├── auth.py                    # Authentication and authorization
├── crud.py                    # Database CRUD operations
├── cache.py                   # In-memory ticket caching
├── logging_config.py          # Application logging configuration
├── seed_admin.py              # Administrator account creation
├── tests/
│   ├── conftest.py            # Test fixtures and isolated database
│   ├── test_tickets.py        # API and validation tests
│   ├── test_mocking.py        # MagicMock tests
│   └── test_exceptions.py     # E01–E06 exception tests
├── logs/
│   └── application.log        # Runtime application logs
├── Pytest_Results/            # Local automated test results
├── Submission/
│   ├── SourceCode/            # Final application source code
│   ├── Swagger_Screenshots/
│   │   ├── Positive/
│   │   │   ├── P01.PNG
│   │   │   ├── P02.PNG
│   │   │   └── ... P17.PNG
│   │   ├── Negative/
│   │   │   ├── N01.PNG
│   │   │   ├── N02.PNG
│   │   │   └── ... N18.PNG
│   │   └── Exceptions/
│   │       ├── E1.PNG
│   │       ├── E2.PNG
│   │       └── ... E6.PNG
│   ├── Pytest_Results/
│   │   ├── .gitkeep
│   │   └── pytest_output.txt  # Pytest execution results
│   ├── Logs/
│   │   ├── .gitkeep
│   │   └── application.log    # Submitted application logs
│   └── README.md              # Submission documentation
├── requirements.txt           # Python dependencies
├── pytest.ini                 # Pytest configuration
├── .gitignore                 # Git exclusions
└── README.md                  # Project documentation
```

The virtual environment (`venv/`), local `.env`, compiled files, and SQLite database are local runtime artifacts, not submission source files.

## Data model

`Users` has `id`, `name`, unique `email`, hashed `password`, `role`, `is_active`, and `created_at`. `SupportTickets` has `id`, `title`, `description`, `category`, `priority`, `status`, `created_at`, `updated_at`, and `user_id`.

A user can own many support tickets. `SupportTickets.user_id` is a foreign key to `Users.id`, represented by the SQLAlchemy `User.tickets` and `SupportTicket.owner` relationships. New tickets start with status `Open`; registration assigns role `user`. Ticket modification refreshes `updated_at`.

Allowed values:
- **Category:** `Technical`, `Billing`, `General`
- **Priority:** `Low`, `Medium`, `High`
- **Status:** `Open`, `In Progress`, `Resolved`, `Closed`

## Installation and configuration

### Ubuntu (the development environment used for this project)

Run commands from the project root:

```bash
cd ~/SupportTicketManagement
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
```

### Windows PowerShell (alternative)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:SESSION_SECRET_KEY = "<your-random-private-session-key>"
$env:ADMIN_EMAIL = "admin@example.com"
$env:ADMIN_PASSWORD = "<your-private-admin-password>"
uvicorn main:app --reload
```

These commands are an alternative for Windows, not the environment used to capture the Ubuntu assignment evidence.

### Environment variables

| Variable | Purpose | Behavior |
|---|---|---|
| `DATABASE_URL` | SQLAlchemy connection URL | Defaults to `sqlite:///./support_tickets.db` |
| `SESSION_SECRET_KEY` | Signs session cookies | **Required**; at least 32 characters; no insecure default |
| `ADMIN_EMAIL` | Administrator email for `seed_admin.py` | Required when running the seeding script |
| `ADMIN_PASSWORD` | Administrator password for `seed_admin.py` | Required when seeding; minimum 8 characters |


The application uses environment variables for session security and administrator credentials. Application events are recorded in logs/application.log.

Create a local `.env` containing your own values (do not commit it):

```dotenv
SESSION_SECRET_KEY=replace_with_a_long_random_secret
ADMIN_EMAIL=admin@example.com
ADMIN_PASSWORD=replace_with_a_strong_private_password
```

The application reads environment variables; it does **not** automatically load `.env`. In the terminal where you will run the application, load them using:

```bash
set -a
source .env
set +a
```

Generate a strong session key with `python -c 'import secrets; print(secrets.token_urlsafe(48))'` and replace the placeholder before starting. Keep all secrets and credentials private.

### Start the API

```bash
uvicorn main:app --reload
```
Open Swagger UI at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) to explore and test all API endpoints.
The SQLite file is created locally when the application initializes.

### Create the administrator

With the virtual environment active and `ADMIN_EMAIL` and `ADMIN_PASSWORD` loaded in the shell, run once:

```bash
python seed_admin.py
```

The seeding script creates an administrator separately from public registration. If that email already exists, the script does not promote the existing account. Public registration cannot grant the admin role.

### Register and log in as a normal user

In Swagger UI, execute `POST /register` with:

```json
{
  "name": "Asha Rao",
  "email": "asha@example.com",
  "password": "Support@123"
}
```

Use a unique email if this account already exists. Then execute `POST /login` with the same email and password. The session cookie is used for subsequent protected requests in the same browser. `POST /logout` clears it. If authenticated requests unexpectedly return 401, check the browser's cookie handling and ensure requests use the same origin.

## API reference

| Method | Endpoint | Purpose | Access |
|---|---|---|---|
| POST | `/register` | Register normal user | Public |
| POST | `/login` | Establish session | Public |
| POST | `/logout` | Clear session | Session logout |
| GET | `/dashboard` | Personal ticket summary | Normal user |
| POST | `/tickets` | Create ticket | Normal user |
| GET | `/tickets` | List accessible tickets | Authenticated |
| GET | `/tickets/{ticket_id}` | Retrieve ticket | Owner or admin |
| PUT | `/tickets/{ticket_id}` | Replace editable fields | Owner or admin |
| PATCH | `/tickets/{ticket_id}` | Update selected fields | Owner or admin |
| DELETE | `/tickets/{ticket_id}` | Delete ticket | Owner or admin |
| GET | `/admin/dashboard` | System-wide statistics | Admin |
| GET | `/admin/users` | List registered users | Admin |
| GET | `/admin/tickets` | List tickets with owners | Admin |
| PATCH | `/admin/tickets/{ticket_id}` | Change status/priority | Admin |

### Authorization and error policy

- **401:** no valid authenticated session (`Authentication required`).
- **403:** authenticated but not permitted (`You do not have permission to access this resource`). **Cross-user ticket access consistently returns 403** for GET, PUT, PATCH, and DELETE.
- **404:** ticket ID does not exist (`Ticket not found`).
- **409:** duplicate registration email (`Email already registered`).
- **422:** invalid or incomplete request data, including attempted admin-role assignment during public registration.
- **500:** unexpected failures return `{"detail": "An unexpected error occurred"}` without internal stack traces.

Ticket ownership is taken from the session, never from client-provided `user_id`. The session contains only user ID and role. The signed cookie is not encrypted. The local HTTP setup is intended for assignment testing; production deployment would require HTTPS and secure cookies.

### Typical ticket requests

Create a ticket after logging in with `POST /tickets`:

```json
{
  "title": "Unable to access email",
  "description": "The email application displays an access error.",
  "category": "Technical",
  "priority": "Medium"
}
```

To update the whole ticket, use `PUT /tickets/{ticket_id}` with all editable fields. To update just the priority, use `PATCH /tickets/{ticket_id}` with `{"priority": "High"}`. Administrators use `PATCH /admin/tickets/{ticket_id}` with `{"status": "In Progress"}` or `{"priority": "High"}`.

## Automated testing

Tests use isolated SQLite test data, dependency overrides, and `TestClient`; they do not intentionally damage the real application database.

```bash
python -m pytest -v
python -m pytest tests/test_mocking.py -v
python -m pytest tests/test_exceptions.py -v -s
```

`test_mocking.py` checks mocked GET success, GET not found, POST success, and exception handling. `test_exceptions.py` checks the six controlled failure scenarios E01–E06, including safe HTTP 500 responses and actual ERROR logs. The most recently shared exception-test execution reported **6 passed in 7.93 seconds**. A previous run of the main suite reported **42 passed in 50.89 seconds**; rerun the complete suite after adding the exception tests and save its actual output rather than treating the combined total as verified.

![Pytest Results](Submission/Pytest_Results/pytest_res.png)


### Test coverage

- API registration, valid and invalid login, ticket creation, retrieval, PUT, PATCH, deletion, ownership, admin access, logout, validation, dashboards, and cache behavior.
- `MagicMock` tests isolate selected CRUD or database dependencies and assert actual calls and API outcomes.
- E01: simulated database failure during ticket creation.
- E02: simulated database failure during retrieval.
- E03: unexpected exception during ticket update.
- E04: unexpected exception during ticket deletion.
- E05: mocked dependency exception.
- E06: database session/dependency failure.

For each exception test, verify HTTP 500, safe response body, actual ERROR logging, and absence of internal exception details. The test runner's real output, rather than a prepared success statement, is the evidence.

## Swagger execution evidence and filenames

The submission uses **scenario-ID-only filenames**, matching the screenshot naming convention used for this project:

- `Submission/Swagger_Screenshots/Positive/P01.PNG` through `P17.PNG`
- `Submission/Swagger_Screenshots/Negative/N01.PNG` through `N18.PNG`
- `Submission/Swagger_Screenshots/Exceptions/E1.PNG` through `E6.PNG`



Each Swagger screenshot should show the HTTP method and endpoint, submitted JSON where applicable, actual server response status, and response body. The documented **Example Value** in Swagger is not execution evidence. Controlled exception evidence may instead show the Pytest invocation, assertions, actual terminal logs, and test result.

### Evidence checklist

| Scenario set | Expected evidence | Location |
|---|---|---|
| P01–P17 | 17 real positive Swagger executions | `Submission/Swagger_Screenshots/Positive/` |
| N01–N18 | 18 real negative Swagger executions | `Submission/Swagger_Screenshots/Negative/` |
| E01–E06 | Six controlled exception executions | `Submission/Swagger_Screenshots/Exceptions/` and `Submission/Pytest_Results/` |
| Automated tests | Pytest summary and screenshot | `Submission/Pytest_Results/` |
| Application events | Genuine timestamped log | `Submission/Logs/application.log` |
| Traceability | Scenario ID, executed, screenshot, log verified | Submission verification sheet |


## Logging and caching

The application writes timestamped INFO, WARNING, and ERROR events to `logs/application.log`. This includes registration, authentication, CRUD actions, authorization failures, invalid inputs, missing resources, admin changes, and controlled failures. Passwords, hashes, session secrets, and credentials must not be written to logs. For final submission, copy the actual application log into `Submission/Logs/application.log` after checking that it covers the required scenarios.

`GET /tickets` uses a process-local dictionary keyed per user with an approximately 60-second TTL. Creating, updating, patching, or deleting a ticket invalidates the relevant owner's cached list. This cache is intentionally simple and is not shared between processes.


## Git commit History

 
 ![Git Commit History] (Submission/Pytest_Results/commit_history.png)



## Conclusion

The Online Support Ticket Management System implements
RESTful ticket management with session-based authentication,
role-based authorization, data validation, logging, caching,
and automated testing.

The application supports normal-user and administrator
workflows. Positive, negative, and controlled exception
scenarios are documented through Swagger screenshots,
Pytest results, and application logs.
