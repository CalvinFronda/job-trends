import pytest
import responses
from app.scrapers import scrape_greenhouse, scrape_lever, scrape_workday


class TestGreenhouseScraper:
    @responses.activate
    def test_scrape_greenhouse_success(self):
        """Test successful scraping from Greenhouse API"""
        mock_response = {
            "jobs": [
                {
                    "id": 12345,
                    "title": "Senior Software Engineer",
                    "location": {"name": "San Francisco, CA"},
                    "content": "We are looking for a Python developer with React experience.",
                    "absolute_url": "https://boards.greenhouse.io/stripe/jobs/12345"
                },
                {
                    "id": 12346,
                    "title": "Data Scientist",
                    "location": {"name": "Remote"},
                    "content": "Must know Python, SQL, and machine learning.",
                    "absolute_url": "https://boards.greenhouse.io/stripe/jobs/12346"
                }
            ]
        }
        
        responses.add(
            responses.GET,
            "https://boards-api.greenhouse.io/v1/boards/stripe/jobs",
            json=mock_response,
            status=200
        )
        
        jobs = scrape_greenhouse("stripe")
        
        assert len(jobs) == 2
        assert jobs[0]["title"] == "Senior Software Engineer"
        assert jobs[0]["company"] == "stripe"
        assert jobs[0]["source"] == "greenhouse"
        assert jobs[0]["external_id"] == "12345"
        assert "Python" in jobs[0]["description"]
    
    @responses.activate
    def test_scrape_greenhouse_empty(self):
        """Test handling of empty job listings"""
        responses.add(
            responses.GET,
            "https://boards-api.greenhouse.io/v1/boards/test/jobs",
            json={"jobs": []},
            status=200
        )
        
        jobs = scrape_greenhouse("test")
        assert jobs == []
    
    @responses.activate
    def test_scrape_greenhouse_api_error(self):
        """Test handling of API errors"""
        responses.add(
            responses.GET,
            "https://boards-api.greenhouse.io/v1/boards/invalid/jobs",
            status=404
        )
        
        with pytest.raises(Exception):
            scrape_greenhouse("invalid")


class TestLeverScraper:
    @responses.activate
    def test_scrape_lever_success(self):
        """Test successful scraping from Lever API"""
        mock_response = [
            {
                "id": "abc123",
                "text": "Backend Engineer",
                "categories": {"location": "New York, NY"},
                "description": "Looking for Go and Kubernetes expertise.",
                "applyUrl": "https://jobs.lever.co/notion/abc123"
            }
        ]
        
        responses.add(
            responses.GET,
            "https://api.lever.co/v0/postings/notion?mode=json",
            json=mock_response,
            status=200
        )
        
        jobs = scrape_lever("notion")
        
        assert len(jobs) == 1
        assert jobs[0]["title"] == "Backend Engineer"
        assert jobs[0]["company"] == "notion"
        assert jobs[0]["source"] == "lever"
        assert "Go" in jobs[0]["description"]


class TestWorkdayScraper:
    @responses.activate
    def test_scrape_workday_success(self):
        """Test successful scraping from Workday API"""
        mock_response = {
            "jobPostings": [
                {
                    "jobPostingId": "wd123",
                    "title": "Full Stack Developer",
                    "locationsText": "Seattle, WA",
                    "description": "Experience with React, Node.js, and AWS required.",
                    "externalUrl": "https://company.wd1.myworkdayjobs.com/jobs/wd123"
                }
            ]
        }
        
        test_url = "https://company.wd1.myworkdayjobs.com/wday/cxs/company/Careers/jobs"
        responses.add(
            responses.GET,
            test_url,
            json=mock_response,
            status=200
        )
        
        jobs = scrape_workday(test_url)
        
        assert len(jobs) == 1
        assert jobs[0]["title"] == "Full Stack Developer"
        assert jobs[0]["source"] == "workday"
        assert "React" in jobs[0]["description"]