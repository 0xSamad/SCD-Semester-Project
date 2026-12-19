# NewsHub — Detailed Product Backlog

**Course:** Software Construction and Development
**Document Status:** Active
**Team Members:** Abdul Samad Orakzai, Muhammad Mansoor

## 1. Purpose

This document breaks the initial NewsHub requirements into manageable development tasks. The team should update task statuses as work progresses and discuss priorities during team meetings.

## 2. Priority Definitions

- **Must Have:** Essential for the first working version.
- **Should Have:** Important improvement after core functionality.
- **Could Have:** Optional feature if time permits.

## 3. Development Tasks

| ID | Task | Priority | Suggested Owner | Status |
|---|---|---|---|---|
| PB-01 | Review requirements and agree on the initial scope | Must Have | All members | Done |
| PB-02 | Organize repository folders and project documentation | Must Have | Muhammad Mansoor | Done |
| PB-03 | Set up the Flask application and entry point | Must Have | Abdul Samad | Done |
| PB-04 | Select a suitable news API and document setup instructions | Must Have | Abdul Samad | Done |
| PB-05 | Fetch news articles from the selected API | Must Have | Abdul Samad | Done |
| PB-06 | Display Technology, Sports, Business, and World categories | Must Have | Abdul Samad | Done |
| PB-07 | Display article headlines and available source, date, description, and image | Must Have | Abdul Samad | Done |
| PB-08 | Link each headline to its original article | Must Have | Abdul Samad | Done |
| PB-09 | Handle API errors and empty news results | Must Have | Abdul Samad | Done |
| PB-10 | Add keyword-based news search | Should Have | Abdul Samad | Done |
| PB-11 | Add a refresh option | Should Have | Abdul Samad | Done |
| PB-12 | Test category selection, article links, and error handling | Must Have | All members | Done |
| PB-13 | Add optional article bookmarking | Could Have | Muhammad Mansoor | Done |
| PB-14 | Update README with installation and run instructions | Must Have | All members | Done |
| PB-15 | Review the final changes and prepare a release tag | Should Have | All members | Done |
| PB-16 | Add previous/next pagination for category and search results | Should Have | Abdul Samad | Done |
| PB-17 | Add bookmark reading-list export and clear-all controls | Could Have | Abdul Samad | Done |
| PB-18 | Add light/dark theme toggle and suggested search topics | Could Have | Abdul Samad | Done |
| PB-19 | Add keyword search and source filtering on Bookmarks page | Could Have | Muhammad Mansoor | Done |

*Note: Suggested owners and statuses must be confirmed by the team. Change a status to Done only after the task has actually been completed.*

## 4. Definition of Done

A task may be marked Done when:

1. Its agreed work has been completed.
2. The changes have been tested where applicable.
3. Relevant documentation has been updated.
4. The work has been committed to Git with a descriptive message.
5. The team has reviewed or accepted the change according to its workflow.

## 5. Team Workflow

1. Agree on the task and its owner before starting work.
2. Create a separate Git branch for a substantial change.
3. Make small, meaningful commits.
4. Push the branch and open a pull request when the team uses pull requests.
5. Review and merge the change into the main branch.
6. Update this backlog to reflect actual progress.

## 6. Progress Update — 17 December 2026

Implemented the working application features:

- Flask application factory with a development entry point.
- NewsAPI.org integration for Technology, Sports, Business, and World.
- Category navigation and responsive headline cards.
- Keyword search with newest-first results and a header search box.
- Refresh controls for category and search pages.
- Session-backed article bookmarking with a dedicated `/bookmarks` page and card save/remove toggles.
- Article links, image fallback, error states, and empty states.
- 27 automated tests covering the news client, bookmarking, and web routes.

Added the second feature increment:

- Previous/next pagination for category and search pages, with validated page numbers and query preservation.
- Bookmark reading-list export as a downloadable Markdown file and a clear-all action with confirmation.
- Light/dark theme toggle remembered in browser storage and applied before paint.
- Suggested search topics on the empty search page.
- 49 automated tests covering the news client, pagination, bookmarks, export, routes, and theme assets.

## 7. Release preparation

- `v0.3.0` includes bookmark keyword search, source filtering, and updated unit and route tests. PR #3 merged these changes into `main`.
- Release polish adds visible filter labels, a clearer Remove action, mobile layouts, and keyboard focus styles. The Bookmarks filter has its own input value, and pagination stops at the last requestable page.
- All 52 automated tests passed. Desktop and mobile Chromium checks using sample NewsAPI responses covered category and search pagination, both themes, bookmark filters, export, and removal.
- The `v1.0.0` tag was published after the sample-response checks.

## 8. Live verification with World News API

- Added World News API as an optional provider on `main`. Setup instructions are in the [README](../README.md#3-configure-the-news-api).
- Live desktop and mobile Chromium checks covered all four category feeds, category and keyword search pagination, theme persistence, and filtering bookmarks saved from two different publishers. Export, removal, and clear confirmation also passed.
- All 57 automated tests passed. The default NewsAPI.org provider was checked in Chromium with sample responses. Live NewsAPI.org verification still requires a developer key for that provider.
