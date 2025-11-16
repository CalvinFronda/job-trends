import React, { useEffect, useState } from "react";
import axios from "axios";
import SkillChart from "./components/SkillChart";

export default function App(){
  const [skills, setSkills] = useState<{skill:string,count:number}[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [scraping, setScraping] = useState(false);

  const loadSkills = async () => {
    try {
      setLoading(true);
      setError(null);
      const res = await axios.get("http://localhost:8001/skills/aggregate?days=30");
      setSkills(res.data);
    } catch (err: any) {
      console.error("Error loading skills:", err);
      setError(err.message || "Failed to load data");
    } finally {
      setLoading(false);
    }
  };

  const triggerScrape = async () => {
    try {
      setScraping(true);
      await axios.post("http://localhost:8001/scrape/run");
      // Wait a bit for scraping to complete, then reload
      setTimeout(() => {
        loadSkills();
        setScraping(false);
      }, 5000); // Wait 5 seconds
    } catch (err: any) {
      console.error("Error triggering scrape:", err);
      setScraping(false);
    }
  };

  useEffect(() => {
    loadSkills();
  }, []);

  if (loading && skills.length === 0) {
    return (
      <div style={{padding:20}}>
        <h1>Local Skill Demand (30 days)</h1>
        <p>Loading...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div style={{padding:20}}>
        <h1>Local Skill Demand (30 days)</h1>
        <p style={{color: 'red'}}>Error: {error}</p>
        <button onClick={triggerScrape} disabled={scraping}>
          {scraping ? "Scraping..." : "Scrape Jobs Now"}
        </button>
      </div>
    );
  }

  if (skills.length === 0) {
    return (
      <div style={{padding:20}}>
        <h1>Local Skill Demand (30 days)</h1>
        <p>No data available. Click the button to scrape jobs.</p>
        <button onClick={triggerScrape} disabled={scraping}>
          {scraping ? "Scraping..." : "Scrape Jobs Now"}
        </button>
      </div>
    );
  }

  return (
    <div style={{padding:20}}>
      <h1>Local Skill Demand (30 days)</h1>
      <div style={{marginBottom: 20}}>
        <button onClick={loadSkills} style={{marginRight: 10}}>Refresh</button>
        <button onClick={triggerScrape} disabled={scraping}>
          {scraping ? "Scraping..." : "Scrape New Jobs"}
        </button>
      </div>
      <p>Showing top {Math.min(skills.length, 20)} skills from {skills.length} total</p>
      <SkillChart data={skills.slice(0,20)} />
    </div>
  )
}