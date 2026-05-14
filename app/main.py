from typing import List, Dict, Any, TypedDict
from langgraph.graph import StateGraph, START, END
import json

from app.agents.jd_parser import parse_job_description, JobDescriptionInfo
from app.agents.resume_parser import parse_resume
from app.agents.linkedin_parser import parse_linkedin_profile, merge_profiles
from app.agents.scorer import score_candidate
from app.agents.ranker import rank_candidates
from app.agents.report_generator import generate_pdf_report, generate_html_report, generate_json_report
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Define the State of the LangGraph
class AgentState(TypedDict):
    jd_text: str
    candidates_raw: List[Dict[str, Any]] # [{"resume_text": "", "linkedin_data": "", "filename": ""}]
    
    # Processed Data
    parsed_jd: JobDescriptionInfo
    parsed_candidates: List[Dict[str, Any]] # List of merged profiles
    scored_candidates: List[Dict[str, Any]] # List with score attached
    ranked_candidates: List[Dict[str, Any]] # Final ranked list
    
    # Output paths
    report_paths: Dict[str, str]


def parse_jd_node(state: AgentState):
    logger.info("Node: Parsing JD")
    jd_info = parse_job_description(state["jd_text"])
    return {"parsed_jd": jd_info}

def parse_candidates_node(state: AgentState):
    logger.info("Node: Parsing Candidates")
    parsed_list = []
    
    for raw in state["candidates_raw"]:
        res_info = None
        li_info = None
        
        if raw.get("resume_text"):
            res_info = parse_resume(raw["resume_text"])
            
        if raw.get("linkedin_data"):
            # Assume it's a JSON string
            li_info = parse_linkedin_profile(raw["linkedin_data"])
            
        merged = merge_profiles(res_info, li_info)
        merged["filename"] = raw.get("filename", "Unknown")
        parsed_list.append(merged)
        
    return {"parsed_candidates": parsed_list}

def score_candidates_node(state: AgentState):
    logger.info("Node: Scoring Candidates")
    jd = state["parsed_jd"]
    scored_list = []
    
    for cand in state["parsed_candidates"]:
        score_result = score_candidate(jd, cand)
        
        scored_list.append({
            "profile": cand,
            "score": score_result.dict()
        })
        
    return {"scored_candidates": scored_list}

def rank_candidates_node(state: AgentState):
    logger.info("Node: Ranking Candidates")
    ranked = rank_candidates(state["scored_candidates"])
    return {"ranked_candidates": ranked}

def generate_reports_node(state: AgentState):
    logger.info("Node: Generating Reports")
    import os
    os.makedirs("data/reports", exist_ok=True)
    
    pdf_path = generate_pdf_report(state["ranked_candidates"], "data/reports/shortlist_report.pdf")
    html_path = generate_html_report(state["ranked_candidates"], "data/reports/shortlist_report.html")
    json_path = generate_json_report(state["ranked_candidates"], "data/reports/shortlist_report.json")
    
    return {"report_paths": {"pdf": pdf_path, "html": html_path, "json": json_path}}

def build_graph():
    """Builds and compiles the LangGraph workflow."""
    workflow = StateGraph(AgentState)
    
    workflow.add_node("parse_jd", parse_jd_node)
    workflow.add_node("parse_candidates", parse_candidates_node)
    workflow.add_node("score_candidates", score_candidates_node)
    workflow.add_node("rank_candidates", rank_candidates_node)
    workflow.add_node("generate_reports", generate_reports_node)
    
    workflow.add_edge(START, "parse_jd")
    workflow.add_edge(START, "parse_candidates")
    workflow.add_edge("parse_jd", "score_candidates")
    workflow.add_edge("parse_candidates", "score_candidates")
    workflow.add_edge("score_candidates", "rank_candidates")
    workflow.add_edge("rank_candidates", "generate_reports")
    workflow.add_edge("generate_reports", END)
    
    return workflow.compile()

def run_workflow(jd_text: str, candidates_raw: List[Dict[str, Any]]) -> Dict:
    """Executes the workflow graph."""
    app = build_graph()
    
    initial_state = {
        "jd_text": jd_text,
        "candidates_raw": candidates_raw
    }
    
    final_state = app.invoke(initial_state)
    return final_state
