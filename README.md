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

## Current Progress

The first working version of the application is in place:

- [x] Flask application factory and development entry point.
- [x] NewsAPI.org integration with category mapping.
- [x] Category navigation for Technology, Sports, Business, and World.
- [x] Keyword-based news search with a newest-first results page.
- [x] One-click refresh for category and search results.
- [x] Headline cards with source, publication date, description, image, and original article links.
- [x] Friendly messages for missing API keys, API failures, and empty results.
- [x] Session-backed article bookmarking with a dedicated Bookmarks view.
- [x] Previous/next pagination for category and search results.
- [x] Suggested search topics on the empty search page.
- [x] Bookmark reading-list export (Markdown) and clear-all controls.
- [x] Light/dark theme toggle with a remembered preference.
- [x] 49 unit and route tests with pytest.
- [ ] Final UI polish and release tag.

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
- A free NewsAPI.org developer key from <https://newsapi.org/register>.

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

Copy `.env.example` to `.env` and add your key:

```text
NEWS_API_KEY=your_key_here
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
pytest
```

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `NEWS_API_KEY` | *(none)* | NewsAPI.org key; required for live headlines. |
| `NEWS_PAGE_SIZE` | `12` | Number of headlines requested per page (1–100). |
| `NEWS_REQUEST_TIMEOUT` | `10` | Timeout in seconds for each news API request. |

## How It Works

1. `newshub/news.py` validates the category or search query, requests the matching NewsAPI.org endpoint, and normalizes each article into an `Article` object. Results come back as an `ArticlePage` list with page metadata.
2. Keyword searches use the NewsAPI.org everything endpoint, sorted newest first.
3. `newshub/routes.py` serves the category, search, and bookmark pages.
4. The templates render a responsive card grid. Articles without images receive a category placeholder, and unusable articles are skipped.
5. API and configuration errors are caught at the route boundary and displayed as friendly notices.

### Pages and endpoints

| URL | Purpose |
|---|---|
| `/` | Redirects to the default Technology category. |
| `/news/<category>` | Category headlines; add `?page=2` for later pages. |
| `/search?q=<keyword>` | Keyword search; pagination keeps the query. |
| `/bookmarks` | Saved articles for the current session. |
| `/bookmarks/export` | Downloads the saved reading list as Markdown. |
| `/bookmarks/clear` | POST-only action that removes all saved bookmarks. |

### Reader tools

- **Pagination:** category and search results show Previous/Next controls when NewsAPI reports more pages. Page numbers are validated and capped so bad query strings cannot break a page.
- **Bookmark reading list:** saved articles can be exported as `newshub-reading-list.md` or cleared in one click from the Bookmarks page.
- **Theme toggle:** the header button switches between light and dark themes. The choice is stored in `localStorage` and applied before the page paints to avoid a flash.
- **Suggested topics:** the empty search page offers one-click topic suggestions to get started.

### Categories and API mapping

| NewsHub URL | Display name | NewsAPI category |
|---|---|---|
| `/news/technology` | Technology | `technology` |
| `/news/sports` | Sports | `sports` |
| `/news/business` | Business | `business` |
| `/news/world` | World | `general` |

Search is available at `/search?q=<keyword>` or through the search box in the header.

### News API notes

- NewsHub uses the [NewsAPI.org](https://newsapi.org) top-headlines endpoint for categories and the everything endpoint for keyword search.
- The free developer plan is intended for development and has request limits. Total result counts and available pages depend on the plan.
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

## Project Status

**Current phase:** Core features plus reader tools complete; preparing for final review.

NewsHub now supports category browsing, keyword search, refresh controls, pagination, bookmark export/clear tools, a saved light/dark theme preference, suggested search topics, and friendly error handling, all covered by 49 automated tests. Final manual verification and a release tag remain.

## Course Information

**Course:** Software Construction and Development  
**Instructor:** Engr. Muhammad Umer Haroon  
**Project:** NewsHub — News Aggregator

---

This project is developed for educational purposes as part of the semester coursework.
