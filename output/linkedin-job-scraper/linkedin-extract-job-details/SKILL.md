---
name: linkedin-extract-job-details
description: "Extract job descriptions and company details from a LinkedIn job detail URL."
---

# LinkedIn — Extract Job Details

> extract-job-details: url, profile_dir → job details (JSON)

## Objective

Extract details (title, company, description) for a specific job URL on LinkedIn.

## Prerequisites

- Local Chrome profile path available (or imported in browser-act).
- User is logged in to LinkedIn.

## Capability Components

```bash
uv run --with playwright python scripts/extract-job-details.py --url "https://www.linkedin.com/jobs/view/..." --profile-dir "/path/to/profile"
```

### Parameters:
- `--url`: The LinkedIn Job detail URL
- `--profile-dir`: Absolute path to the browser-act profile folder containing active LinkedIn cookies

### Output Example:
```json
{
  "title": "Gen AI Engineer",
  "company": "Barclays",
  "url": "https://www.linkedin.com/jobs/view/...",
  "description": "Join us as a GenAI Engineer at Barclays..."
}
```
