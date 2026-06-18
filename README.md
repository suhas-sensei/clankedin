# Clankedin

Dockerized LinkedIn Easy Apply job collector with an isolated Chrome profile, Selenium runner, local fit scoring, and a Hermes/Rubric workflow dashboard.

## What This Does

- Runs Chrome inside Docker with a separate persistent profile.
- Lets you log into LinkedIn manually through noVNC.
- Searches LinkedIn Jobs with the Easy Apply filter.
- Extracts and ranks matching jobs from `config/interests.json`.
- Writes review files to `output/`.
- Emits live workflow events to the Rubric dashboard built from the Hermes-Migration repository.

It does not submit applications automatically.

## Start

```bash
make build
make up
make login
```

When `make login` is running, open:

```text
http://localhost:7900
```

Use VNC password:

```text
linkedin
```

Log into LinkedIn in that browser. Do not paste your LinkedIn password into chat or config files.

The Rubric/Hermes workflow dashboard runs at:

```text
http://localhost:5050
```

## Collect Jobs

After login succeeds:

```bash
make collect
```

Outputs:

```text
output/linkedin_easy_apply_jobs.json
output/linkedin_easy_apply_jobs.jsonl
output/linkedin_easy_apply_jobs.csv
```

For a smaller first run:

```bash
docker compose run --rm runner collect --role-count 5 --location-count 3 --max-searches 10 --limit-per-query 5 --max-jobs 25
```

## Resume

Put your resume files in `resume/`. The current collector does not upload or submit the resume. That should stay human-reviewed unless you explicitly decide on a per-application workflow.

## Hermes Hook

The linked Hermes-Migration repository currently provides Rubric workflow UI templates, not a packaged LinkedIn CLI. This setup uses the Rubric dashboard directly and also exposes an optional hook:

```bash
HERMES_HOOK_CMD="./your-hermes-enricher" make collect
```

The hook receives one job JSON object on stdin and may return JSON on stdout. The output is stored under the job's `hermes` field.

