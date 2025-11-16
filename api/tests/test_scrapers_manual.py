"""
Manual test script to verify scrapers are working.
Run this to check if scrapers can actually fetch data.
"""
from app.scrapers import scrape_greenhouse, scrape_lever, scrape_workday
from app.skill_extract import extract_skills


def test_greenhouse():
    print("\n=== Testing Greenhouse Scraper ===")
    try:
        jobs = scrape_greenhouse("stripe")
        print(f"✓ Successfully scraped {len(jobs)} jobs from Stripe")
        if jobs:
            print(f"  Example: {jobs[0]['title']} at {jobs[0]['location']}")
            skills = extract_skills(jobs[0].get("description", ""))
            print(f"  Skills found: {skills}")
    except Exception as e:
        print(f"✗ Error: {e}")


def test_lever():
    print("\n=== Testing Lever Scraper ===")
    try:
        jobs = scrape_lever("notion")
        print(f"✓ Successfully scraped {len(jobs)} jobs from Notion")
        if jobs:
            print(f"  Example: {jobs[0]['title']} at {jobs[0]['location']}")
            skills = extract_skills(jobs[0].get("description", ""))
            print(f"  Skills found: {skills}")
    except Exception as e:
        print(f"✗ Error: {e}")


if __name__ == "__main__":
    test_greenhouse()
    test_lever()
    print("\n=== Manual Test Complete ===")