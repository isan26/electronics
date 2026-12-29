# Engineering Team

A local web app where a Crew of AI Specialists helps with the Projects in this repository.

## Run

```sh
cp .env.example .env               # then fill in ANTHROPIC_API_KEY
(cd frontend && npm install && npm run build)
uv run engineering-team            # serves http://127.0.0.1:8765 and opens the browser
```

Frontend development: `cd frontend && npm run dev` (proxies `/api` to the running server).

## Test

```sh
uv run pytest
```
