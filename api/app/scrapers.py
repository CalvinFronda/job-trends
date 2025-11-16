import requests
from bs4 import BeautifulSoup
import hashlib
import datetime


def scrape_greenhouse(company_slug):
    url = f"https://boards-api.greenhouse.io/v1/boards/{company_slug}/jobs"
    r = requests.get(url, timeout=10)
    r.raise_for_status()
    jobs = r.json().get("jobs", [])
    out = []
    for j in jobs:
        # Some greenhouse posts have 'content' or 'absolute_url'
        external_id = str(j.get("id") or j.get("absolute_url") or j.get("url"))
        desc = j.get("content", "")
        out.append(
            {
                "external_id": external_id,
                "title": j.get("title"),
                "location": j.get("location", {}).get("name"),
                "description": desc,
                "post_url": j.get("absolute_url") or "",
                "source": "greenhouse",
                "company": company_slug,
                "raw": j,
            }
        )
    return out


def scrape_lever(company_slug):
    url = f"https://api.lever.co/v0/postings/{company_slug}?mode=json"
    r = requests.get(url, timeout=10)
    r.raise_for_status()
    jobs = r.json()
    out = []
    for j in jobs:
        external_id = j.get("id") or j.get("text")
        out.append(
            {
                "external_id": external_id,
                "title": j.get("text"),
                "location": j.get("categories", {}).get("location"),
                "description": j.get("description", ""),
                "post_url": j.get("applyUrl") or j.get("hostedUrl") or "",
                "source": "lever",
                "company": company_slug,
                "raw": j,
            }
        )
    return out


def scrape_workday(base_url):
    # Example base_url: "https://company.wd1.myworkdayjobs.com/wday/cxs/company/Careers/jobs"
    r = requests.get(base_url, timeout=10)
    r.raise_for_status()
    data = r.json()
    jobs = data.get("jobPostings", []) or data.get("jobs", [])
    out = []
    for j in jobs:
        external_id = str(
            j.get("jobPostingId")
            or j.get("id")
            or j.get("externalUrl")
            or j.get("postNumber")
        )
        out.append(
            {
                "external_id": external_id,
                "title": j.get("title"),
                "location": j.get("locationsText") or j.get("location"),
                "description": j.get("description", ""),
                "post_url": j.get("externalUrl") or "",
                "source": "workday",
                "company": base_url,  # keep base_url to trace
                "raw": j,
            }
        )
    return out
