import asyncio
import json
import sys
import argparse
from playwright.async_api import async_playwright

async def search_jobs(keywords, location, max_jobs, profile_dir):
    async with async_playwright() as p:
        context = await p.chromium.launch_persistent_context(
            user_data_dir=profile_dir,
            headless=True,
            args=["--no-first-run", "--no-default-browser-check"]
        )
        page = context.pages[0] if context.pages else await context.new_page()
        await page.set_viewport_size({"width": 1280, "height": 800})
        
        url = f"https://www.linkedin.com/jobs/search?keywords={keywords.replace(' ', '+')}&location={location.replace(' ', '+')}"
        await page.goto(url)
        await page.wait_for_timeout(5000)
        
        # Scroll down list
        job_list_el = await page.query_selector("div[class*='jobs-search-results']")
        if job_list_el:
            for i in range(3):
                await page.evaluate("(el) => el.scrollTop = el.scrollHeight", job_list_el)
                await page.wait_for_timeout(1500)
                
        # Locate job card links
        card_selectors = [
            "a.job-card-list__title",
            "a.job-card-container__link",
            ".job-card-list__title a",
            "a[href*='/jobs/view/']"
        ]
        
        job_links = []
        for selector in card_selectors:
            links = await page.query_selector_all(selector)
            for link in links:
                href = await link.get_attribute("href")
                title = await link.inner_text()
                title = title.strip().split("\n")[0]
                if href and href not in [l['href'] for l in job_links]:
                    job_links.append({'title': title, 'href': href})
            if len(job_links) >= max_jobs:
                break
                
        await context.close()
        
        # Print JSON output
        print(json.dumps(job_links[:max_jobs]))

def main():
    parser = argparse.ArgumentParser(description="Search jobs on LinkedIn")
    parser.add_argument("--keywords", required=True, help="Job search keywords")
    parser.add_argument("--location", required=True, help="Job location")
    parser.add_argument("--max-jobs", type=int, default=10, help="Max jobs to return")
    parser.add_argument("--profile-dir", required=True, help="Path to Chrome profile directory")
    
    args = parser.parse_args()
    asyncio.run(search_jobs(args.keywords, args.location, args.max_jobs, args.profile_dir))

if __name__ == "__main__":
    main()
