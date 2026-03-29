.PHONY: install dev test scrape

install:
	pip install -e ".[dev]"
	playwright install chromium

dev:
	uvicorn src.lawsync.main:app --reload --host 0.0.0.0 --port 8000

test:
	pytest tests/ -v

scrape:
	python -m lawsync.agents.scraper_agent
