import sys
import os
import json

# Add project root to sys.path
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

from app.main import run_workflow
from app.utils.text_cleaner import clean_text

def run_demo():
    print("Loading demo files...")
    with open("data/demo/job_description.txt", "r", encoding="utf-8") as f:
        jd_text = clean_text(f.read())
        
    with open("data/demo/resume_john_doe.txt", "r", encoding="utf-8") as f:
        resume_text = clean_text(f.read())
        
    with open("data/demo/linkedin_john_doe.json", "r", encoding="utf-8") as f:
        linkedin_data = f.read()
        
    candidates_raw = [
        {
            "filename": "resume_john_doe.txt",
            "resume_text": resume_text,
            "linkedin_data": linkedin_data
        }
    ]
    
    print("Running LangGraph workflow...")
    results = run_workflow(jd_text, candidates_raw)
    
    print("\n--- Workflow completed successfully! ---")
    
    parsed_jd = results.get("parsed_jd")
    if parsed_jd:
        print(f"Parsed Job Role: {parsed_jd.role}")
    else:
        print("Parsed Job Role: Unknown")
    
    ranked = results.get("ranked_candidates", [])
    print(f"Ranked candidates count: {len(ranked)}")
    for candidate in ranked:
        profile = candidate.get("profile", {})
        score = candidate.get("score", {})
        print(f"Name: {profile.get('name')}")
        print(f"Recommendation: {candidate.get('recommendation')}")
        print(f"Weighted Total Score: {score.get('weighted_total')}/10")
        print("Scores Breakdown:")
        print(f"  Skills: {score.get('skills_score')}")
        print(f"  Experience: {score.get('experience_score')}")
        print(f"  Education: {score.get('education_score')}")
        print(f"  Projects: {score.get('projects_score')}")
        print(f"  Communication: {score.get('communication_score')}")
        print("Justifications:")
        print(score.get("justifications"))
        
    reports = results.get("report_paths", {})
    print(f"\nGenerated Reports:")
    print(f"  PDF: {reports.get('pdf')}")
    print(f"  HTML: {reports.get('html')}")
    print(f"  JSON: {reports.get('json')}")

if __name__ == "__main__":
    run_demo()
