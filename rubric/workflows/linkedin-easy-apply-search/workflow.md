# LinkedIn Easy Apply Search

This workflow runs inside Docker:

1. Start a Selenium Chrome browser with a persistent isolated profile.
2. Let the user log into LinkedIn manually through noVNC.
3. Search LinkedIn Jobs with the Easy Apply filter.
4. Extract job details without submitting applications.
5. Score each job against `config/interests.json`.
6. Write ranked review files under `output/`.

The runner emits workflow events to the Rubric/Hermes dashboard when `RUBRIC_EVENTS_URL` is set.

