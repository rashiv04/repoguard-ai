.PHONY: up down test web-test
up:
	docker compose up --build
down:
	docker compose down
test:
	PYTHONPATH=apps/api pytest tests -m "not real"
web-test:
	cd apps/web && npm test
