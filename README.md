# NewsHub — News Aggregator

A Python-based news aggregator that brings headlines from Technology, Sports, Business, and World news into one place.

## Project Overview

NewsHub is a semester project developed for the **Software Construction and Development** course. The goal is to build a simple application that fetches news from an external news API and presents headlines through a user-friendly interface.

The project is developed incrementally using software engineering principles, Git version control, and collaborative development practices.

## Objectives

- Provide news headlines from multiple categories in one place.
- Allow users to browse news by category or search for a keyword.
- Display relevant article information, such as headlines, sources, publication dates, descriptions, and images when available.
- Provide links to original articles for complete news coverage.
- Practice collaborative software development, requirements engineering, and version control.

See the [software requirements](docs/requirements.md) and [product backlog](docs/product-backlog.md) for the semester project scope and progress.

## Technologies

- **Python** — application logic
- **Flask** — web application framework
- **HTML, CSS, and JavaScript** — responsive user interface and theme toggle
- **Requests** — HTTP requests to the news API
- **pytest** — automated tests
- **Git and GitHub** — version control and team collaboration

## Project Structure

```text
SCD-Semester-Project/
├── newshub/
│   ├── __init__.py          # application factory
│   ├── bookmarks.py         # session bookmark helpers and Markdown export
│   ├── config.py            # environment-based configuration
│   ├── news.py              # NewsAPI client, pagination, and article normalization
│   ├── routes.py            # category, search, and bookmark routes
│   ├── static/
│   │   ├── css/style.css
│   │   └── js/app.js        # theme toggle and confirmation prompts
│   └── templates/
│       ├── _article_grid.html
│       ├── _error_notice.html
│       ├── _pagination.html
│       ├── base.html
│       ├── bookmarks.html
│       ├── error.html
│       ├── news.html
│       └── search.html
├── tests/
│   ├── conftest.py
│   ├── test_bookmarks.py
│   ├── test_news.py
│   ├── test_pagination.py
│   └── test_routes.py
├── docs/
│   ├── requirements.md
│   └── product-backlog.md
├── .env.example
├── .gitignore
├── pytest.ini
├── requirements.txt
├── run.py
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.10 or newer.
- An API key for [NewsAPI.org](https://newsapi.org/register) or [World News API](https://worldnewsapi.com/docs/authentication/) to fetch live headlines.

### 1. Create and activate a virtual environment

Windows (PowerShell):

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure the news API

Copy `.env.example` to `.env`. For the default NewsAPI.org provider, set `NEWS_API_KEY`.

```text
NEWS_API_KEY=your_key_here
```

To use World News API, set the provider and its own key.

```text
NEWS_PROVIDER=worldnewsapi
WORLD_NEWS_API_KEY=your_key_here
```

The `.env` file is ignored by Git. API keys must never be committed to the repository.

### 4. Run the application

```bash
python run.py
```

Open <http://127.0.0.1:5000> in a browser.

Alternatively, use the Flask CLI:

```bash
flask --app run.py run --debug
```

### 5. Run the tests

```bash
python -m pytest
```

The tests run with sample API responses and need no NewsAPI key.

### Live browser checklist

Set `NEWS_PAGE_SIZE=2` in `.env` and restart the app so a category or search with at least three results shows pagination.

1. Open Technology and use Next and Previous. Run a news search such as `climate` and verify that pagination and Refresh preserve the query.
2. Bookmark two headlines from different sources. On Bookmarks, try a keyword, a source, and both together. Confirm the result count, try a keyword with no matches, and use Reset to restore the list.
3. Switch between dark and light themes. Reload or navigate to another page after each switch to check that the preference persists.
4. Export the reading list and confirm the Markdown includes both headlines. Test Clear all by cancelling the prompt, then accepting it and checking the empty state.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `NEWS_PROVIDER` | `newsapi` | Selects `newsapi` or `worldnewsapi`. |
| `NEWS_API_KEY` | *(none)* | NewsAPI.org key for live headlines. |
| `WORLD_NEWS_API_KEY` | *(none)* | World News API key for live headlines. |
| `NEWS_PAGE_SIZE` | `12` | Number of headlines requested per page (1–100). |
| `NEWS_REQUEST_TIMEOUT` | `10` | Timeout in seconds for each news API request. |

## How It Works

1. `newshub/news.py` validates the category or search query, calls the configured provider, and normalizes its response into an `ArticlePage` list with page metadata.
2. Keyword searches return results newest first.
3. `newshub/routes.py` serves the category, search, and bookmark pages.
4. The templates render a responsive card grid. Articles without images receive a category placeholder, and unusable articles are skipped.
5. API and configuration errors are caught at the route boundary and displayed as friendly notices.

### Pages and endpoints

| URL | Purpose |
|---|---|
| `/` | Redirects to the default Technology category. |
| `/news/<category>` | Category headlines with optional `page` parameter. |
| `/search?q=<keyword>` | Keyword search with the query preserved across pages. |
| `/bookmarks` | Saved articles for the current session, with optional `q` and `source` filters. |
| `/bookmarks/export` | Downloads the full saved reading list as Markdown. |
| `/bookmarks/clear` | POST-only action that removes all saved bookmarks. |

### Reader tools

- Category and search results offer Previous and Next links when available. NewsHub accepts page numbers from 1 to 100. Provider plan limits can reduce the available results.
- On Bookmarks, filter by source or search saved titles, descriptions, and source names by keyword. You can combine both filters and reset them with one click.
- Export downloads all saved articles as `newshub-reading-list.md`. Clear all removes all saved articles after confirmation. Both apply to the full list, even while filters are active.
- The theme starts with your browser's preferred color scheme. The header button switches themes and saves your choice in browser storage.
- The empty search page offers suggested topics.

### Categories and API mapping

| NewsHub URL | Display name | NewsAPI.org category | World News API category |
|---|---|---|---|
| `/news/technology` | Technology | `technology` | `technology` |
| `/news/sports` | Sports | `sports` | `sports` |
| `/news/business` | Business | `business` | `business` |
| `/news/world` | World | `general` | All categories |

Search is available at `/search?q=<keyword>` or through the search box in the header.

### News API notes

- NewsHub uses the [NewsAPI.org](https://newsapi.org) top-headlines endpoint for categories and the everything endpoint for keyword search.
- World News API uses its search endpoint for category feeds and keyword searches. World shows recent English-language articles across categories. Bookmarks use the article's hostname as the source. Keyword searches require at least three characters. [World News API search docs](https://worldnewsapi.com/docs/search-news/)
- Result counts, available pages, and request quotas depend on your provider and plan.
- If the key is missing, the application explains how to configure it instead of failing with a traceback.

## Team Members

| Name | GitHub Username |
|---|---|
| Abdul Samad Orakzai | 0xSamad |
| Muhammad Mansoor | mansoorauraxai |

## Development Workflow

The team uses Git and GitHub to collaborate on the project.

- Maintain a shared public repository.
- Use feature branches where appropriate.
- Make meaningful commits with descriptive messages.
- Review and integrate changes from team members.
- Maintain project requirements and the product backlog as development progresses.
- Use Git tags to mark significant project versions.

## Course Information

**Course:** Software Construction and Development  
**Instructor:** Engr. Muhammad Umer Haroon  
**Project:** NewsHub — News Aggregator

---

This project is developed for educational purposes as part of the semester coursework.
