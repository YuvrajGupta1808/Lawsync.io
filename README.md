# LawSync.io

**Gemini Computer Use agent for SF Bay Area county legal document extraction.**

LawSync automates the discovery, scraping, and structured extraction of legal documents (court rules, local forms, fee schedules, etc.) from San Francisco Bay Area county court websites. It uses Google's Gemini model with Computer Use capabilities to navigate complex government portals, download PDFs, and convert them into clean, structured data stored in a local database.

## Supported Counties

- San Francisco
- Alameda
- Contra Costa
- San Mateo
- Santa Clara

## Quickstart

1. **Clone the repo**
   ```bash
   git clone <repo-url> && cd lawsync
   ```

2. **Install dependencies**
   ```bash
   make install
   ```

3. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env and add your GEMINI_API_KEY
   ```

4. **Start the dev server**
   ```bash
   make dev
   ```

5. **Open the API docs**
   Visit [http://localhost:8000/docs](http://localhost:8000/docs)

## Development

| Command        | Description                        |
| -------------- | ---------------------------------- |
| `make install` | Install package + dev deps + Playwright |
| `make dev`     | Run FastAPI dev server (port 8000) |
| `make test`    | Run pytest suite                   |
| `make scrape`  | Run the scraper agent              |

## Project Structure

```
src/lawsync/
├── main.py          # FastAPI app entry-point
├── config.py        # pydantic-settings configuration
├── agents/          # Gemini Computer Use agents
├── processors/      # Document processing pipelines
├── models/          # Pydantic / SQLAlchemy models
├── db/              # Database engine & session management
└── api/routes/      # API route handlers
```
