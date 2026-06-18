import asyncio
import json
import sys
import argparse
from playwright.async_api import async_playwright

async def extract_details(job_url, profile_dir):
    async with async_playwright() as p:
        context = await p.chromium.launch_persistent_context(
            user_data_dir=profile_dir,
            headless=True,
            args=["--no-first-run", "--no-default-browser-check"]
        )
        page = context.pages[0] if context.pages else await context.new_page()
        await page.set_viewport_size({"width": 1280, "height": 800})
        
        await page.goto(job_url)
        await page.wait_for_timeout(4000)
        
        # Extract title
        title = "N/A"
        title_el = await page.query_selector(".job-details-jobs-unified-top-card__job-title, h1[class*='title']")
        if title_el:
            title = (await title_el.inner_text()).strip()
            
        # Extract company
        company = "N/A"
        company_el = await page.query_selector(".job-details-jobs-unified-top-card__company-name, .jobs-unified-top-card__company-name")
        if company_el:
            company = (await company_el.inner_text()).strip()
            
        # Extract description
        description = "N/A"
        desc_el = await page.query_selector("#job-details, .jobs-description__content, .jobs-box__html-content")
        if desc_el:
            description = (await desc_el.inner_text()).strip()
            
        await context.close()
        
        result = {
            'title': title,
            'company': company,
            'url': job_url,
            'description': description
        }
        print(json.dumps(result))

def main():
    parser = argparse.ArgumentParser(description="Extract job details from LinkedIn job URL")
    parser.add_argument("--url", required=True, help="LinkedIn Job URL")
    parser.add_argument("--profile-dir", required=True, help="Path to Chrome profile directory")
    
    args = parser.parse_args()
    asyncio.run(extract_details(args.url, args.profile_dir))

if __name__ == "__main__":
    main()
