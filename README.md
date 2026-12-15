# eLab Gálvez — Payroll Processing & Payslip Engine

Web application and REST API for parsing legacy Argentine payroll files (`CA`/`DE`), validating cross-file business rules, and generating compliant PDF payslips (Ley 20.744 / Decreto 407/26) with salary composition breakdowns.

Built with **Python 3.12+**, **FastAPI**, and **ReportLab**, structured under **Domain-Driven Design (DDD)** and **Hexagonal Architecture (Ports & Adapters)**.

---

## Architecture

The codebase is organized into three concentric layers following the **Dependency Rule**: dependencies always point inward (`Infrastructure → Application → Domain`). The core business domain has zero knowledge of FastAPI, legacy TXT formats, or PDF rendering libraries.

```mermaid
flowchart TB
    subgraph Infra ["Infrastructure Layer (Adapters & Frameworks)"]
        direction LR
        Web["Driving Adapter: Web / HTTP<br/>FastAPI Routers, Jinja2, DI"]
        Parser["Driven Adapter: TXT Parser<br/>LegacyTxtParser & Regex Rules"]
        PDF["Driven Adapter: PDF Generator<br/>ReportLab & Matplotlib"]
    end

    subgraph App ["Application Layer (Use Cases)"]
        direction LR
        UC1["ParsearReciboUseCase"]
        UC2["GenerarReciboPdfUseCase"]
    end

    subgraph Domain ["Domain Layer (Pure Business Core)"]
        direction LR
        Models["Entities & Value Objects<br/>ReciboSueldo, Empleado, Periodo"]
        Ports["Ports (typing.Protocol)<br/>PayrollParserPort, PdfGeneratorPort"]
        Exceptions["Domain Exceptions<br/>ElabGalvezError"]
    end

    Web --> UC1
    Web --> UC2
    UC1 --> Ports
    UC2 --> Ports
    UC1 --> Models
    UC2 --> Models
    Parser -. implements .-> Ports
    PDF -. implements .-> Ports
```

### Layer Responsibilities

* **Domain (`src/elab_galvez/domain/`):** Pure Python & Pydantic models (`ReciboSueldo`, `Empleador`, `Empleado`, `ComposicionSalarial`), domain-specific exceptions (`ArchivoInvalidoError`, `InconsistenciaReciboError`, `ParseoReciboError`), and abstract contracts (`PayrollParserPort`, `PdfGeneratorPort`) defined with `typing.Protocol`. Organized by bounded context (`payroll/`), ready to isolate future contexts (e.g., `auth/`).
* **Application (`src/elab_galvez/application/`):** Stateless use cases (`ParsearReciboUseCase`, `GenerarReciboPdfUseCase`) that orchestrate workflows by receiving ports through constructor dependency injection.
* **Infrastructure (`src/elab_galvez/infrastructure/`):**
  * **Driving Adapters (`web/`):** FastAPI routers (`web_router` for SSR/UI and `api_router` for `/api/v1`), Jinja2 templates, and dependency factories (`dependencies.py`).
  * **Driven Adapters (`adapters/`):** Concrete implementations of domain ports (`LegacyTxtParser` for `CA`/`DE` text parsing and `ReportLabPdfGenerator` for PDF compilation).
* **Composition Root (`src/elab_galvez/main.py`):** Boots FastAPI, registers centralized domain-to-HTTP exception handlers (`400` / `422`), mounts routers, and disables public OpenAPI docs when `ENVIRONMENT=production`.

### Project Structure

```text
src/elab_galvez/
├── domain/
│   ├── exceptions.py                  # Domain exception hierarchy
│   └── payroll/
│       ├── models.py                  # Core entities & value objects (Pydantic)
│       └── ports.py                   # Protocol interfaces (Parser, PDF Generator)
├── application/
│   └── payroll/
│       └── use_cases.py               # ParsearReciboUseCase, GenerarReciboPdfUseCase
├── infrastructure/
│   ├── web/
│   │   ├── dependencies.py            # FastAPI Depends() wiring
│   │   ├── routes.py                  # Web UI and /api/v1 routers
│   │   └── templates/                 # Jinja2 views
│   └── adapters/
│       ├── txt_parser/
│       │   ├── adapter.py             # LegacyTxtParser (implements PayrollParserPort)
│       │   ├── legacy_parser.py       # Header/Detail parsing logic
│       │   └── regex_rules.py         # Filename & monetary extraction patterns
│       └── pdf_generator/
│           ├── adapter.py             # ReportLabPdfGenerator (implements PdfGeneratorPort)
│           ├── pdf_builder.py         # Document assembly
│           ├── pdf_sections.py        # Payslip visual blocks & charts
│           └── pdf_utils.py           # Currency & layout helpers
├── assets/                            # Logos & signatures
├── demo_data/                         # Sample CA/DE fixtures
└── main.py                            # App entrypoint & global exception handlers
```

---

## Core Features

* **Cross-File Validation:** Extracts employer and employee IDs from legacy filenames (`CAxxxYYY.TXT` / `DExxxYYY.TXT`), enforces `CA`/`DE` prefixes, and rejects mismatched pairs before parsing.
* **Legacy Payroll Parsing:** Handles remunerative items, deductions, negative adjustments, dynamic percentages, literal/non-monthly periods (e.g., annual leave, bonuses), and full employer contribution breakdowns.
* **Compliant PDF Generation:** Renders structured payslips using ReportLab and Matplotlib with configurable employer logos and digital signatures.
* **Dual Interface:** Interactive Web UI plus programmatic REST endpoints returning validated JSON models or streamed PDF binaries.

---

## Tech Stack

* **Backend:** Python 3.12+, FastAPI, Uvicorn, Pydantic v2
* **Document & Chart Rendering:** ReportLab, Matplotlib
* **Templating:** Jinja2
* **Tooling & Packaging:** `uv`, Pytest
* **Deployment:** Docker, Railway, Cloudflare DNS/SSL

---

## Running Locally

### With `uv`

```bash
# Install dependencies
uv sync

# Run test suite
uv run pytest

# Start development server
uv run uvicorn elab_galvez.main:app --reload
```

The application will be available at `http://localhost:8000` (interactive API docs at `/docs` when `ENVIRONMENT=development`).

### With Docker Compose

```bash
docker compose up --build
```

### Environment Variables

| Variable | Default | Description |
| :--- | :--- | :--- |
| `ENVIRONMENT` | `development` | Set to `production` to disable `/docs`, `/redoc`, and `/openapi.json`. |
| `PORT` | `8000` | HTTP port exposed by Uvicorn (injected automatically by Railway). |

---

## Main Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Web UI for uploading and generating payslips. |
| `POST` | `/api/verificar` | Validates `CA`/`DE` TXT files and returns a summary JSON for UI preview. |
| `POST` | `/api/generar` | Parses TXT files, attaches optional logo/signatures, and returns the PDF. |
| `POST` | `/api/v1/recibos/parsear` | Parses `CA`/`DE` files and returns the full `ReciboSueldo` domain model. |
| `POST` | `/api/v1/recibos/generar-pdf` | Generates and streams a PDF from a validated `ReciboSueldo` JSON payload. |
| `GET` | `/api/v1/assets/logos` | Lists available employer logos. |
| `GET` | `/api/v1/assets/firmas` | Lists available signatures. |

---

## Roadmap

- [x] Core legacy `CA`/`DE` parser and ReportLab PDF engine
- [x] Docker containerization and Railway + Cloudflare deployment
- [x] Refactoring to DDD + Hexagonal Architecture (Ports & Adapters)
- [ ] PostgreSQL persistence layer (`SqlAlchemyUserRepository` & payslip history)
- [ ] Closed-access authentication (admin-provisioned accounts, `HttpOnly` cookie sessions, password reset, Google OAuth allowlist)
- [ ] Public landing page (`/`) isolating the protected workspace (`/app`)
- [ ] Persistent object storage (S3-compatible) for logos, signatures, and archived PDFs