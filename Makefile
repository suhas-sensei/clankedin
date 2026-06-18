.PHONY: build up down login collect shell logs

build:
	docker compose build

up:
	docker compose up -d browser rubric

down:
	docker compose down

login:
	docker compose run --rm runner login

collect:
	docker compose run --rm runner collect --max-searches 30 --limit-per-query 8 --max-jobs 80

apply:
	docker compose run --rm runner apply --limit 5 --max-attempts 20

shell:
	docker compose run --rm --entrypoint /bin/bash runner

logs:
	docker compose logs -f browser rubric
