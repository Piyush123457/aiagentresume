import streamlit as st
import sys
import os
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import json

# Ensure we can import app modules from the root path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from app.utils.file_loader import load_file
from app.utils.text_cleaner import clean_text
from app.main import run_workflow
from app.core.database import SessionLocal, CandidateScore, JobListing

def save_listing_to_db(jd_text, results):
    """Saves the pipeline results (JobListing and CandidateScores) to the database."""
    try:
        db = SessionLocal()
        role = results.get("parsed_jd").role if results.get("parsed_jd") else "Unknown Role"
        listing = JobListing(
            role=role,
            jd_text=jd_text
        )
        db.add(listing)
        db.flush()
        
        for c in results.get("ranked_candidates", []):
            profile = c.get("profile", {})
            score = c.get("score", {})
            
            cs = CandidateScore(
                listing_id=listing.id,
                candidate_name=profile.get("name", "Unknown"),
                email=profile.get("email"),
                skills_score=score.get("skills_score", 0.0),
                experience_score=score.get("experience_score", 0.0),
                education_score=score.get("education_score", 0.0),
                projects_score=score.get("projects_score", 0.0),
                communication_score=score.get("communication_score", 0.0),
                weighted_total=score.get("weighted_total", 0.0),
                recommendation=c.get("recommendation", "Reject"),
                justifications=score.get("justifications", ""),
                profile_json=json.dumps(profile)
            )
            db.add(cs)
            db.flush()
            c["db_id"] = cs.id
            
        db.commit()
        results["listing_id"] = listing.id
        db.close()
    except Exception as e:
        st.error(f"Failed to auto-save listing to database: {str(e)}")

st.set_page_config(page_title="HR Shortlisting Agent", page_icon="🕵️", layout="wide")

st.title("🕵️ HR Resume & LinkedIn Shortlisting Agent")

# Sidebar Configuration
st.sidebar.header("Configuration")
st.sidebar.info("Using models configured in `.env`")

# Past Listings History
st.sidebar.header("Listing History")
db = SessionLocal()
try:
    listings = db.query(JobListing).order_by(JobListing.created_at.desc()).all()
except Exception as e:
    listings = []
    st.sidebar.error(f"Error fetching history: {e}")
db.close()

if listings:
    listing_options = {f"{l.role} ({l.created_at.strftime('%Y-%m-%d %H:%M')})": l.id for l in listings}
    selected_listing_label = st.sidebar.selectbox("Load Past Listing", options=list(listing_options.keys()))
    
    if st.sidebar.button("Load Selected Listing"):
        selected_id = listing_options[selected_listing_label]
        db = SessionLocal()
        loaded_listing = db.query(JobListing).filter(JobListing.id == selected_id).first()
        if loaded_listing:
            # Reconstruct workflow_results state
            ranked_candidates = []
            for rank_idx, cs in enumerate(db.query(CandidateScore).filter(CandidateScore.listing_id == selected_id).order_by(CandidateScore.weighted_total.desc()).all(), 1):
                try:
                    profile = json.loads(cs.profile_json) if cs.profile_json else {}
                except:
                    profile = {}
                
                profile["name"] = cs.candidate_name
                profile["email"] = cs.email
                
                # Use overridden score/recommendation if present
                rec = cs.recommendation
                score_val = cs.weighted_total
                justs = cs.justifications
                
                if cs.is_overridden == 1:
                    # Parse recommendation from the override message
                    if "Changed recommendation to " in cs.hr_override_reason:
                        rec = cs.hr_override_reason.split("Changed recommendation to ")[1].split(". Reason:")[0]
                    score_val = cs.hr_override_score
                    justs = cs.justifications + f"\n\n**[HR OVERRIDE]:** {cs.hr_override_reason}"
                
                ranked_candidates.append({
                    "rank": rank_idx,
                    "profile": profile,
                    "score": {
                        "skills_score": cs.skills_score,
                        "experience_score": cs.experience_score,
                        "education_score": cs.education_score,
                        "projects_score": cs.projects_score,
                        "communication_score": cs.communication_score,
                        "weighted_total": score_val,
                        "justifications": justs
                    },
                    "recommendation": rec,
                    "db_id": cs.id
                })
            
            # Reconstruct dummy parsed_jd object
            from app.agents.jd_parser import JobDescriptionInfo
            parsed_jd = JobDescriptionInfo(
                role=loaded_listing.role,
                skills_required=[],
                skills_optional=[],
                experience="",
                education="",
                certifications=[],
                domain="",
                seniority="",
                responsibilities=[],
                keywords=[]
            )
            
            st.session_state.workflow_results = {
                "parsed_jd": parsed_jd,
                "ranked_candidates": ranked_candidates,
                "listing_id": loaded_listing.id
            }
            st.sidebar.success(f"Loaded {loaded_listing.role} listing!")
        db.close()
        st.rerun()
else:
    st.sidebar.write("No past listings found.")

# Session State for storing workflow results
if 'workflow_results' not in st.session_state:
    st.session_state.workflow_results = None

# Tabs for workflow
tab1, tab2, tab3 = st.tabs(["1. Data Input", "2. Analysis & Dashboard", "3. HR Override & Reports"])

with tab1:
    st.header("Upload Job Description & Candidates")
    
    # Checkbox for using demo data
    use_demo = st.checkbox("Use Pre-configured Demo Data (Senior Python Developer)", value=False, help="Loads a demo job description and candidate (John Doe) from disk for testing.")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Job Description")
        jd_file = st.file_uploader("Upload JD (PDF, DOCX, TXT)", type=["pdf", "docx", "txt"], disabled=use_demo)
        
    with col2:
        st.subheader("Candidates")
        resume_files = st.file_uploader("Upload Resumes (PDF, DOCX, TXT)", type=["pdf", "docx", "txt"], accept_multiple_files=True, disabled=use_demo)
        linkedin_files = st.file_uploader("Upload LinkedIn Profiles (JSON)", type=["json"], accept_multiple_files=True, disabled=use_demo)
        
    if st.button("Start Shortlisting Agent", type="primary"):
        if use_demo:
            with st.spinner("Loading demo files..."):
                try:
                    with open("data/demo/job_description.txt", "r", encoding="utf-8") as f:
                        jd_text = clean_text(f.read())
                    with open("data/demo/resume_john_doe.txt", "r", encoding="utf-8") as f:
                        r_text = clean_text(f.read())
                    with open("data/demo/linkedin_john_doe.json", "r", encoding="utf-8") as f:
                        l_text = f.read()
                    
                    candidates_raw = [{
                        "filename": "resume_john_doe.txt",
                        "resume_text": r_text,
                        "linkedin_data": l_text
                    }]
                except Exception as e:
                    st.error(f"Error loading demo files: {str(e)}")
                    st.stop()
            
            with st.spinner("Running LangGraph Agent Workflow (Parsing, Scoring, Ranking)... This might take a few minutes depending on LLM latency."):
                results = run_workflow(jd_text, candidates_raw)
                save_listing_to_db(jd_text, results)
                st.session_state.workflow_results = results
                st.success("Workflow completed successfully!")
        else:
            if not jd_file:
                st.error("Please upload a Job Description.")
            elif not resume_files and not linkedin_files:
                st.error("Please upload at least one Candidate Resume or LinkedIn Profile.")
            else:
                with st.spinner("Extracting and cleaning text..."):
                    # Load JD
                    jd_bytes = jd_file.read()
                    jd_text = clean_text(load_file(jd_file.name, jd_bytes))
                    
                    # Load Resumes
                    candidates_raw = []
                    # Map files by name (without extension) to try and match resume to linkedin
                    # For simplicity, we just add them sequentially here. 
                    # A robust system would try to merge based on candidate name.
                    
                    for rf in resume_files:
                        r_bytes = rf.read()
                        r_text = clean_text(load_file(rf.name, r_bytes))
                        candidates_raw.append({
                            "filename": rf.name,
                            "resume_text": r_text,
                            "linkedin_data": None
                        })
                        
                    # If there are standalone linkedin JSONs
                    for lf in linkedin_files:
                        l_bytes = lf.read()
                        try:
                            l_text = l_bytes.decode('utf-8')
                        except:
                            l_text = ""
                        candidates_raw.append({
                            "filename": lf.name,
                            "resume_text": None,
                            "linkedin_data": l_text
                        })
                
                with st.spinner("Running LangGraph Agent Workflow (Parsing, Scoring, Ranking)... This might take a few minutes depending on LLM latency."):
                    results = run_workflow(jd_text, candidates_raw)
                    save_listing_to_db(jd_text, results)
                    st.session_state.workflow_results = results
                    st.success("Workflow completed successfully!")

with tab2:
    if st.session_state.workflow_results:
        results = st.session_state.workflow_results
        ranked_candidates = results.get("ranked_candidates", [])
        jd_info = results.get("parsed_jd")
        
        st.header(f"Dashboard: {jd_info.role if jd_info else 'Unknown Role'}")
        
        # Prepare DataFrame for Leaderboard
        df_data = []
        for c in ranked_candidates:
            df_data.append({
                "Rank": c.get("rank"),
                "Name": c.get("profile", {}).get("name", "Unknown"),
                "Recommendation": c.get("recommendation"),
                "Total Score": c.get("score", {}).get("weighted_total"),
                "Skills": c.get("score", {}).get("skills_score"),
                "Experience": c.get("score", {}).get("experience_score"),
                "Education": c.get("score", {}).get("education_score"),
                "Projects": c.get("score", {}).get("projects_score"),
                "Comm.": c.get("score", {}).get("communication_score")
            })
            
        df = pd.DataFrame(df_data)
        
        # Colors for Recommendations
        def color_recommendation(val):
            if val == 'Strong Hire': return 'color: green; font-weight: bold'
            elif val == 'Hire': return 'color: lightgreen; font-weight: bold'
            elif val == 'Maybe': return 'color: orange; font-weight: bold'
            else: return 'color: red; font-weight: bold'

        st.subheader("Leaderboard")
        # Use .map for pandas >= 2.1.0, fallback to .applymap for older versions
        styler = df.style
        if hasattr(styler, 'map'):
            styled_df = styler.map(color_recommendation, subset=['Recommendation'])
        else:
            styled_df = styler.applymap(color_recommendation, subset=['Recommendation'])
        st.dataframe(styled_df, use_container_width=True, hide_index=True)
        
        # Charts
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Score Distribution")
            fig = px.histogram(df, x="Total Score", nbins=10, title="Total Score Distribution", color_discrete_sequence=['#4CAF50'])
            st.plotly_chart(fig, use_container_width=True)
            
        with col2:
            st.subheader("Recommendation Breakdown")
            rec_counts = df['Recommendation'].value_counts().reset_index()
            rec_counts.columns = ['Recommendation', 'Count']
            color_map = {'Strong Hire': 'green', 'Hire': 'lightgreen', 'Maybe': 'orange', 'Reject': 'red'}
            fig2 = px.pie(rec_counts, names='Recommendation', values='Count', title="Candidate Recommendations", color='Recommendation', color_discrete_map=color_map)
            st.plotly_chart(fig2, use_container_width=True)
            
        st.subheader("Candidate Score Cards")
        for c in ranked_candidates:
            with st.expander(f"#{c.get('rank')} - {c.get('profile', {}).get('name', 'Unknown')} ({c.get('score', {}).get('weighted_total', 0)}/10)"):
                scol1, scol2 = st.columns([1, 2])
                with scol1:
                    st.write(f"**Recommendation:** {c.get('recommendation')}")
                    st.write(f"**Skills:** {c.get('score', {}).get('skills_score')}")
                    st.write(f"**Experience:** {c.get('score', {}).get('experience_score')}")
                    st.write(f"**Education:** {c.get('score', {}).get('education_score')}")
                    st.write(f"**Projects:** {c.get('score', {}).get('projects_score')}")
                    st.write(f"**Communication:** {c.get('score', {}).get('communication_score')}")
                    st.write(f"**Filename:** {c.get('profile', {}).get('filename', '')}")
                with scol2:
                    st.write("**Justifications:**")
                    st.markdown(c.get('score', {}).get('justifications', ''))
    else:
        st.info("Run the analysis in the Data Input tab to view the dashboard.")

with tab3:
    if st.session_state.workflow_results:
        results = st.session_state.workflow_results
        ranked_candidates = results.get("ranked_candidates", [])
        
        st.header("Reports")
        col1, col2 = st.columns(2)
        
        # Dynamically generate reports on-the-fly to ensure any override is included
        from app.agents.report_generator import generate_pdf_report, generate_html_report
        os.makedirs("data/reports", exist_ok=True)
        pdf_path = "data/reports/shortlist_report.pdf"
        html_path = "data/reports/shortlist_report.html"
        
        try:
            generate_pdf_report(ranked_candidates, pdf_path)
            generate_html_report(ranked_candidates, html_path)
        except Exception as e:
            st.error(f"Failed to generate reports: {e}")
            
        with col1:
            if os.path.exists(pdf_path):
                with open(pdf_path, "rb") as f:
                    st.download_button("Download PDF Report", f, file_name="shortlist_report.pdf", mime="application/pdf")
        with col2:
            if os.path.exists(html_path):
                with open(html_path, "rb") as f:
                    st.download_button("Download HTML Report", f, file_name="shortlist_report.html", mime="text/html")
        
        st.divider()
        
        st.header("Human-in-the-Loop Override")
        st.write("Adjust scores or recommendations and log reasons to the database.")
        
        # Save initially to DB if not exists (Simplified logic)
        db = SessionLocal()
        
        override_candidate = st.selectbox("Select Candidate to Override", options=[c.get('profile', {}).get('name', 'Unknown') for c in ranked_candidates])
        if override_candidate:
            cand = next((c for c in ranked_candidates if c.get('profile', {}).get('name') == override_candidate), None)
            
            if cand:
                with st.form("override_form"):
                    st.write(f"**Current Score:** {cand.get('score', {}).get('weighted_total')} | **Recommendation:** {cand.get('recommendation')}")
                    
                    new_score = st.number_input("New Score (0-10)", min_value=0.0, max_value=10.0, value=float(cand.get('score', {}).get('weighted_total', 0.0)))
                    new_rec = st.selectbox("New Recommendation", ["Strong Hire", "Hire", "Maybe", "Reject"], index=["Strong Hire", "Hire", "Maybe", "Reject"].index(cand.get('recommendation', 'Reject')))
                    reason = st.text_area("Reason for Override", help="Please provide a detailed reason for the override.")
                    
                    if st.form_submit_button("Save Override"):
                        if not reason:
                            st.error("Override reason is required.")
                        else:
                            # Save to DB
                            cs = None
                            if cand.get("db_id"):
                                cs = db.query(CandidateScore).filter(CandidateScore.id == cand["db_id"]).first()
                            
                            if not cs:
                                # Fallback search by listing_id and name
                                listing_id = results.get("listing_id")
                                cs = db.query(CandidateScore).filter(
                                    CandidateScore.listing_id == listing_id,
                                    CandidateScore.candidate_name == cand.get('profile', {}).get('name')
                                ).first()
                                
                            if cs:
                                # Update existing record
                                cs.is_overridden = 1
                                cs.hr_override_score = new_score
                                cs.hr_override_reason = f"Changed recommendation to {new_rec}. Reason: {reason}"
                            else:
                                # Create new record
                                cs = CandidateScore(
                                    candidate_name=cand.get('profile', {}).get('name'),
                                    email=cand.get('profile', {}).get('email'),
                                    skills_score=cand.get('score', {}).get('skills_score'),
                                    experience_score=cand.get('score', {}).get('experience_score'),
                                    education_score=cand.get('score', {}).get('education_score'),
                                    projects_score=cand.get('score', {}).get('projects_score'),
                                    communication_score=cand.get('score', {}).get('communication_score'),
                                    weighted_total=cand.get('score', {}).get('weighted_total'),
                                    recommendation=cand.get('recommendation'),
                                    justifications=cand.get('score', {}).get('justifications'),
                                    is_overridden=1,
                                    hr_override_score=new_score,
                                    hr_override_reason=f"Changed recommendation to {new_rec}. Reason: {reason}"
                                )
                                db.add(cs)
                                
                            try:
                                db.commit()
                                cand["db_id"] = cs.id
                                st.success("Override saved to database successfully!")
                                # Update session state dynamically to reflect changes in UI
                                cand['score']['weighted_total'] = new_score
                                cand['recommendation'] = new_rec
                                cand['score']['justifications'] += f"\n\n**[HR OVERRIDE]:** Changed recommendation to {new_rec}. Reason: {reason}"
                            except Exception as e:
                                db.rollback()
                                st.error(f"Failed to save to database: {str(e)}")
        
        db.close()
    else:
        st.info("Run the analysis to access the override panel and reports.")
