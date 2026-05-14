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
from app.core.database import SessionLocal, CandidateScore

st.set_page_config(page_title="HR Shortlisting Agent", page_icon="🕵️", layout="wide")

st.title("🕵️ HR Resume & LinkedIn Shortlisting Agent")

# Sidebar Configuration
st.sidebar.header("Configuration")
st.sidebar.info("Using models configured in `.env`")

# Session State for storing workflow results
if 'workflow_results' not in st.session_state:
    st.session_state.workflow_results = None

# Tabs for workflow
tab1, tab2, tab3 = st.tabs(["1. Data Input", "2. Analysis & Dashboard", "3. HR Override & Reports"])

with tab1:
    st.header("Upload Job Description & Candidates")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Job Description")
        jd_file = st.file_uploader("Upload JD (PDF, DOCX, TXT)", type=["pdf", "docx", "txt"])
        
    with col2:
        st.subheader("Candidates")
        resume_files = st.file_uploader("Upload Resumes (PDF, DOCX, TXT)", type=["pdf", "docx", "txt"], accept_multiple_files=True)
        linkedin_files = st.file_uploader("Upload LinkedIn Profiles (JSON)", type=["json"], accept_multiple_files=True)
        
    if st.button("Start Shortlisting Agent", type="primary"):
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
        st.dataframe(df.style.applymap(color_recommendation, subset=['Recommendation']), use_container_width=True, hide_index=True)
        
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
        
        pdf_path = results.get("report_paths", {}).get("pdf")
        html_path = results.get("report_paths", {}).get("html")
        
        with col1:
            if pdf_path and os.path.exists(pdf_path):
                with open(pdf_path, "rb") as f:
                    st.download_button("Download PDF Report", f, file_name="shortlist_report.pdf", mime="application/pdf")
        with col2:
            if html_path and os.path.exists(html_path):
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
