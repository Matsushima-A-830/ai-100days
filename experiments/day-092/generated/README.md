# Hugging Face Daily Papers client

```bash
pip install -r requirements.txt
python api_client.py          # first 5 papers as JSON
```

```python
from api_client import get_daily_papers
papers = get_daily_papers()              # newest day, all papers
papers = get_daily_papers("2026-12-28")  # a given day
```

Each item has `id`, `title`, `upvotes`, `date`, `url`. No authentication.

## Where the data comes from
The https://huggingface.co/papers page makes no request for its list: it is embedded in the HTML
(`data-target="DailyPapers"`). The client calls the public JSON API instead:

- `GET /api/daily_papers?limit=100` to find the newest day with papers
- `GET /api/daily_papers?date=YYYY-MM-DD&limit=100&p=0` for that day's list (`p` counts from 0)

For 2026-12-28 the API's `date=` list matched the page: same 21 papers, upvotes and order.

## Caveats
- "Today's papers" means the newest day that has any. It can be earlier than your calendar date
  (weekends, holidays, early in the day).
- Upvotes change over time. The list without `date=` showed some slightly different counts, so it is used only to find the day.
- `date` in each item is the day it was listed, not the paper's publication date.

## Permission and limits
- **Permission**: reads a public API open to everyone (https://huggingface.co/docs/hub/api); no account. Site owner's permission: to confirm before you run it.
- **Terms and robots.txt**: robots.txt read 2026-12-29: `Allow: /` for all agents, no crawl delay. The terms (https://huggingface.co/terms-of-service) were not read; read them before use.
- **Pace**: at least 1 s between requests (`DELAY`); normally 2 requests per run, at most 21 (`MAX_PAGES`). The API announced 500 requests per 300 s.
- **When it stops**: any HTTP error, including 401, 403 and 429, stops the run without retrying. On 429 it shows `Retry-After` but does not wait.
- **How it presents itself**: User-Agent `api-client/1.0`.
- **What it changes**: it only reads.
- **Personal data**: none returned. How long to keep results is to be decided.
