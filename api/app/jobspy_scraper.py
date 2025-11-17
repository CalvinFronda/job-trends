from jobspy import scrape_jobs
import pandas as pd
from typing import List, Dict, Optional, Any
from datetime import datetime, date
import json


def _make_json_serializable(obj: Any) -> Any:
    """
    Recursively convert date/datetime objects to strings for JSON serialization.
    """
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    elif isinstance(obj, pd.Timestamp):
        return obj.isoformat()
    elif isinstance(obj, dict):
        return {key: _make_json_serializable(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [_make_json_serializable(item) for item in obj]
    elif pd.isna(obj):
        return None
    else:
        return obj


def scrape_with_jobspy(
    search_term: str,
    location: Optional[str] = None,
    site_name: List[str] = None,
    results_wanted: int = 50000,
    hours_old: Optional[int] = None,
    is_remote: Optional[bool] = None,
    job_type: Optional[str] = None,
    country_indeed: str = "USA",
) -> List[Dict]:
    """
    Scrape jobs using JobSpy and convert to our internal format.
    
    Args:
        search_term: Job search term (e.g., "software engineer")
        location: Location string (e.g., "San Francisco, CA")
        site_name: List of sites to scrape (e.g., ["indeed", "linkedin"])
        results_wanted: Number of results per site
        hours_old: Filter jobs by hours since posted
        is_remote: Filter for remote jobs
        job_type: fulltime, parttime, internship, contract
        country_indeed: Country for Indeed/Glassdoor searches
    
    Returns:
        List of job dictionaries in our internal format
    """
    if site_name is None:
        site_name = ["indeed", "linkedin", "zip_recruiter"]  # Default sites
    
    try:
        # Build parameters dict, only including non-None values
        # JobSpy doesn't accept None for boolean/optional parameters
        scrape_params = {
            "site_name": site_name,
            "search_term": search_term,
            "results_wanted": results_wanted,
            "country_indeed": country_indeed,
            "verbose": 1,  # Only errors and warnings
        }
        
        # Only add optional parameters if they're not None
        if location is not None:
            scrape_params["location"] = location
        if hours_old is not None:
            scrape_params["hours_old"] = hours_old
        if is_remote is not None:
            scrape_params["is_remote"] = is_remote
        if job_type is not None:
            scrape_params["job_type"] = job_type
        
        # Scrape jobs using JobSpy
        jobs_df = scrape_jobs(**scrape_params)
        
        if jobs_df is None or jobs_df.empty:
            print("No jobs found")
            return []
        
        # Convert DataFrame to our internal format
        jobs_list = []
        for _, row in jobs_df.iterrows():
            # Extract company name - handle different location formats
            company = row.get("company", "Unknown")
            
            # Extract location string
            location_str = None
            if pd.notna(row.get("location")):
                location_str = str(row.get("location"))
            elif pd.notna(row.get("city")) and pd.notna(row.get("state")):
                location_str = f"{row.get('city')}, {row.get('state')}"
            
            # Use job_url as external_id if available, otherwise generate from title+company
            external_id = str(row.get("job_url", "")) or f"{company}_{row.get('title', '')}"
            
            # Get source from the SITE column
            source = str(row.get("site", "unknown")).lower() if pd.notna(row.get("site")) else "unknown"
            
            # Parse date_posted if available
            posted_at = None
            if pd.notna(row.get("date_posted")):
                try:
                    posted_at = pd.to_datetime(row.get("date_posted"))
                    # Convert to Python datetime if it's a pandas Timestamp
                    if isinstance(posted_at, pd.Timestamp):
                        posted_at = posted_at.to_pydatetime()
                except:
                    posted_at = datetime.utcnow()
            
            # Convert row to dict and make it JSON serializable
            raw_dict = row.to_dict()
            raw_dict_serializable = _make_json_serializable(raw_dict)
            
            job_dict = {
                "external_id": external_id,
                "title": str(row.get("title", "")) if pd.notna(row.get("title")) else "",
                "location": location_str or "",
                "description": str(row.get("description", "")) if pd.notna(row.get("description")) else "",
                "post_url": str(row.get("job_url", "")) if pd.notna(row.get("job_url")) else "",
                "source": source,
                "company": str(company) if pd.notna(company) else "Unknown",
                "posted_at": posted_at,
                "raw": raw_dict_serializable,  # Store entire row as raw data (JSON serializable)
            }
            jobs_list.append(job_dict)
        
        print(f"JobSpy scraped {len(jobs_list)} jobs from {site_name}")
        return jobs_list
        
    except Exception as e:
        print(f"Error scraping with JobSpy: {e}")
        import traceback
        traceback.print_exc()
        return []