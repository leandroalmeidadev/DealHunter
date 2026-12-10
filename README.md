# DealHunter

**Automated deal discovery and WhatsApp publishing system built with Python.**

DealHunter is a Python-based automation project designed to collect product offers from the Shopee Affiliate API, identify attractive discounts, generate promotional messages using AI, and publish product images and offers to WhatsApp groups.

The project combines API integration, data processing, database management, AI-powered content generation, and task scheduling into an automated workflow.


![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Supported-2496ED?logo=docker&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-ORM-D71F00?logo=sqlalchemy&logoColor=white)
![Groq](https://img.shields.io/badge/AI-Groq-F55036)
![WhatsApp](https://img.shields.io/badge/WhatsApp-Integration-25D366?logo=whatsapp&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)


## Features

- **Automated product collection:** Retrieves product offers through the Shopee Affiliate API.
- **Category-based discovery:** Collects products from configured categories.
- **Resilient collection:** Implements retries, progress tracking, and recovery from incomplete collection cycles.
- **Deal filtering:** Identifies products with a minimum discount threshold of 15%.
- **AI-powered copywriting:** Generates concise promotional titles and descriptions using Groq or OpenAI.
- **WhatsApp integration:** Publishes product images and promotional messages through the Evolution API.
- **Database management:** Stores product information and publication history using SQLAlchemy.
- **Publication control:** Prioritizes new offers and applies rules to prevent unwanted duplicate publications.
- **Scheduled execution:** Operates on a scheduled collection cycle within a fixed daily operating window.
- **Docker support:** Provides containerized execution and persistent data storage.

## Architecture

```mermaid
flowchart TD
    A[Scheduler] --> B[Shopee Affiliate API]
    B --> C[Product Collector]
    C --> D[Deal Filtering]
    D --> E[(Database)]
    E --> F[Publication Manager]
    F --> G[AI Copywriter]
    G --> H[WhatsApp Publisher]
    H --> I[Evolution API]
    I --> J[WhatsApp Group]
```

## Project Highlights

- **API Integration:** Integration with the Shopee Affiliate API.
- **Automation:** Scheduled collection and processing of product offers.
- **Data Management:** Relational database operations using SQLAlchemy.
- **AI Integration:** Automated promotional content generation.
- **Messaging Integration:** WhatsApp publishing through the Evolution API.
- **Deployment:** Docker-based containerized environment.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application |
| Shopee Affiliate API | Product and offer collection |
| SQLAlchemy | Database ORM |
| SQLite / PostgreSQL | Data persistence |
| Groq / OpenAI API | AI-powered message generation |
| Evolution API | WhatsApp integration |
| Docker | Containerization |
| Requests | HTTP communication |
| python-dotenv | Environment configuration |

## Project Structure

```text
DealHunter/
├── app/
│   ├── ai/
│   │   └── copywriter.py
│   ├── analyzers/
│   │   └── deals.py
│   ├── collectors/
│   │   ├── shopee.py
│   │   └── shopee_categories.py
│   ├── database/
│   │   ├── connection.py
│   │   ├── models.py
│   │   └── operations.py
│   ├── publishers/
│   │   └── whatsapp.py
│   ├── scheduler/
│   │   ├── runner.py
│   │   └── tasks.py
│   ├── config.py
│   └── main.py
├── data/
├── deploy/
├── logs/
├── .dockerignore
├── .env.example
├── .gitignore
├── compose.yaml
├── Dockerfile
├── requirements.txt
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.13
- Git
- Docker and Docker Compose (for containerized execution)
- Shopee Affiliate API credentials
- Groq or OpenAI API key
- Evolution API instance connected to WhatsApp

### Installation

Clone the repository:

```bash
git clone https://github.com/leandroalmeidadev/DealHunter.git
cd DealHunter
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it:

**Linux / macOS**

```bash
source .venv/bin/activate
```

**Windows**

```bash
.venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### Environment Configuration

Create your environment file:

```bash
cp .env.example .env
```

Configure the required variables in `.env`:

| Variable | Description |
|---|---|
| `SHOPEE_APP_ID` | Shopee Affiliate application ID |
| `SHOPEE_SECRET` | Shopee Affiliate application secret |
| `AI_PROVIDER` | AI provider (`groq` or `openai`) |
| `GROQ_API_KEY` | Groq API key |
| `OPENAI_API_KEY` | OpenAI API key, when using OpenAI |
| `AI_MODEL` | AI model identifier |
| `EVOLUTION_API_URL` | Evolution API endpoint |
| `EVOLUTION_API_KEY` | Evolution API authentication key |
| `EVOLUTION_INSTANCE` | WhatsApp instance name |
| `EVOLUTION_GROUP_ID` | Destination WhatsApp group identifier |
| `PUBLICACAO_AUTOMATICA` | Enables or disables automatic publishing |
| `DATABASE_URL` | Database connection URL |
| `INTERVALO_COLETA_HORAS` | Collection interval in hours |
| `INTERVALO_VERIFICACAO_SEGUNDOS` | Scheduler verification interval |
| `RETRY_COLETA_MINUTOS` | Retry interval after an unsuccessful collection |

**Important:** Keep automatic publishing disabled during initial setup and testing.

### Running Locally

Start the application:

```bash
python -m app.main
```

The scheduler manages collection and publication tasks automatically.

The default operating window is 07:00–20:00.

### Running with Docker

Make sure Docker is running, the `.env` file is configured, and the external Evolution API network exists.

Create the persistent directories and database file:

```bash
mkdir -p data logs
touch dealhunter.db
```

Build and start the application:

```bash
docker compose up --build -d
```
**Note:** Automatic publishing is explicitly disabled in the Docker Compose configuration, regardless of the value in `.env`. This prevents unintended WhatsApp publications during initial deployment.

View application logs:

```bash
docker compose logs -f dealhunter
```

Stop the application:

```bash
docker compose down
```

## Automation Workflow

1. The scheduler checks whether a new collection is required.
2. The collector retrieves product offers from the Shopee Affiliate API.
3. Collection progress is saved to allow recovery from interruptions.
4. Completed collections are synchronized with the database.
5. Eligible offers are selected according to discount and publication rules.
6. AI generates promotional copy for new offers.
7. Product images and messages are sent through the Evolution API.
8. Publication attempts and successful deliveries are recorded in the database.

## Configuration and Operational Rules

- Default minimum discount: 15%.
- Default collection interval: 6 hours.
- Collection retry interval: 15 minutes.
- Scheduler verification interval: 60 seconds.
- Minimum interval between publication attempts: 10 minutes.
- Minimum interval before an eligible republication: 5 hours.
- Default automatic publishing setting: disabled.

Collection intervals and retry settings can be adjusted through environment variables. The minimum discount threshold, publication intervals, and daily operating window are currently defined in the application code.

## Security

- API credentials are stored in environment variables.
- The `.env` file must never be committed to version control.
- Database files, logs, backups, and operational collection data are excluded from the repository.
- Automatic publishing should be tested carefully before being enabled.

## Project Status

**DealHunter is an ongoing development project.**

The current implementation focuses on automated Shopee offer collection, discount filtering, AI-generated promotional content, database persistence, and WhatsApp publishing.

Future improvements may include enhanced monitoring, observability, and further automation capabilities.

---

**Developed as a personal software engineering project to explore API integration, Python automation, database management, AI applications, and containerized systems.**

## License

This project is licensed under the [MIT License](LICENSE).