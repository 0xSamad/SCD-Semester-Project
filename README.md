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
- [x] 27 unit and route tests with pytest.
- [ ] Final UI polish and release tag.

## Technologies

- **Python** — application logic
- **Flask** — web application framework
- **HTML and CSS** — user interface
- **Requests** — HTTP requests to the news API
- **pytest** — automated tests
- **Git and GitHub** — version control and team collaboration

## Project Structure

```text
SCD-Semester-Project/
├── newshub/
│   ├── __init__.py          # application factory
│   ├── config.py            # environment-based configuration
│   ├── news.py              # NewsAPI client and article normalization
│   ├── routes.py            # category and search routes
│   ├── static/css/style.css
│   └── templates/
│       ├── _article_grid.html
│       ├── _error_notice.html
│       ├── base.html
│       ├── error.html
│       ├── news.html
│       └── search.html
├── tests/
│   ├── conftest.py
│   ├── test_news.py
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
| `NEWS_PAGE_SIZE` | `12` | Number of headlines requested per category (1–100). |
| `NEWS_REQUEST_TIMEOUT` | `10` | Timeout in seconds for each news API request. |

## How It Works

1. `newshub/news.py` validates the category, requests the matching NewsAPI.org category, and normalizes each article into an `Article` object.
2. Keyword searches use the NewsAPI.org everything endpoint, sorted newest first.
3. `newshub/routes.py` serves `/` (which redirects to Technology), `/news/<category>`, and `/search?q=<keyword>`.
4. The templates render a responsive card grid. Articles without images receive a category placeholder, and unusable articles are skipped.
5. API and configuration errors are caught at the route boundary and displayed as friendly notices.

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
- The free developer plan is intended for development and has request limits.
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

**Current phase:** Feature-complete core, preparing for final review.

NewsHub now supports category browsing, keyword search, refresh controls, article links, and friendly error handling, all covered by 27 automated tests. Final polish and a release tag remain.

## Course Information

**Course:** Software Construction and Development  
**Instructor:** Engr. Muhammad Umer Haroon  
**Project:** NewsHub — News Aggregator

---

This project is developed for educational purposes as part of the semester coursework.
