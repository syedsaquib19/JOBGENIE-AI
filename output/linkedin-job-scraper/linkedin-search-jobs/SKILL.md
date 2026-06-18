---
name: linkedin-search-jobs
description: "Search for jobs on LinkedIn. Use when user wants to find or list job openings on LinkedIn for specific keywords and locations."
---

# LinkedIn — Search Jobs

> search-jobs: keywords, location, max_jobs, profile_dir → list of job titles and links (JSON)

## Objective

Search for job postings on LinkedIn based on keywords and location and extract their URLs.

## Prerequisites

- Local Chrome profile path available (or imported in browser-act).
- User is logged in to LinkedIn (recommended to bypass login walls).

## Capability Components

```bash
uv run --with playwright python scripts/search-jobs.py --keywords "AI Engineer" --location "Bangalore" --max-jobs 10 --profile-dir "/path/to/profile"
```

### Parameters:
- `--keywords`: The search terms (e.g., "AI Engineer")
- `--location`: The target city or region
- `--max-jobs`: Number of jobs to extract (default 10)
- `--profile-dir`: Absolute path to the browser-act profile folder containing active LinkedIn cookies

### Output Example:
```json
[
  {
    "title": "Gen AI Engineer",
    "href": "https://www.linkedin.com/jobs/view/..."
  }
]
```
