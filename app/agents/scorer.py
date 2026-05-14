from pydantic import BaseModel
from typing import Dict, Any, List
from app.agents.jd_parser import JobDescriptionInfo
from app.agents.resume_parser import ResumeInfo
from app.utils.similarity import calculate_list_similarity, calculate_cosine_similarity
from app.core.llm import get_llm
from langchain_core.prompts import PromptTemplate
from app.utils.logger import get_logger
import json

logger = get_logger(__name__)

class ScoreResult(BaseModel):
    skills_score: float
    experience_score: float
    education_score: float
    projects_score: float
    communication_score: float
    weighted_total: float
    justifications: str

def evaluate_with_llm(dimension: str, jd_context: str, candidate_context: str) -> float:
    """Fallback LLM-based evaluator for complex matching (0 to 10 scale)."""
    llm = get_llm(temperature=0.0)
    prompt = PromptTemplate(
        template="""Rate the candidate's '{dimension}' on a scale of 0 to 10 compared to the job requirements.
        Return ONLY a single number from 0 to 10.
        
        Job Requirements: {jd}
        
        Candidate Details: {candidate}
        """,
        input_variables=["dimension", "jd", "candidate"]
    )
    chain = prompt | llm
    try:
        res = chain.invoke({"dimension": dimension, "jd": jd_context, "candidate": candidate_context})
        return min(10.0, max(0.0, float(res.content.strip())))
    except:
        return 5.0 # Neutral fallback

def generate_justifications(jd: JobDescriptionInfo, profile: Dict, scores: Dict[str, float], total: float) -> str:
    """Uses LLM to write a professional justification based on the scores."""
    llm = get_llm(temperature=0.0)
    prompt = PromptTemplate(
        template="""Write a short, professional bulleted list justifying the candidate's scores based on their profile and the JD.
        
        Scores: {scores}
        Total: {total}/10
        
        Profile: {profile}
        JD: {jd}
        
        Format as:
        - Skills: [reasoning]
        - Experience: [reasoning]
        - Education: [reasoning]
        - Projects: [reasoning]
        - Communication: [reasoning]
        """,
        input_variables=["scores", "total", "profile", "jd"]
    )
    try:
        chain = prompt | llm
        res = chain.invoke({
            "scores": json.dumps(scores),
            "total": total,
            "profile": str(profile)[:2000],
            "jd": jd.json()
        })
        return res.content
    except Exception as e:
        logger.error(f"Error generating justification: {e}")
        return "Failed to generate justifications."

def score_candidate(jd: JobDescriptionInfo, candidate_profile: Dict) -> ScoreResult:
    """Scores a candidate against the JD using semantic matching and LLM evaluation."""
    logger.info(f"Scoring candidate...")
    
    # Weights
    W_SKILLS = 0.30
    W_EXP = 0.25
    W_EDU = 0.15
    W_PROJ = 0.20
    W_COMM = 0.10
    
    # 1. Skills Match (0-10)
    skills_jd = jd.skills_required + jd.skills_optional
    skills_candidate = candidate_profile.get("skills", [])
    sim_skills = calculate_list_similarity(skills_jd, skills_candidate)
    s_skills = sim_skills * 10.0
    
    # 2. Experience Relevance (0-10)
    exp_jd = f"{jd.experience} in {jd.domain} as {jd.role}. {jd.seniority}"
    exp_cand = " ".join(candidate_profile.get("experience", []))
    sim_exp = calculate_cosine_similarity(exp_jd, exp_cand)
    s_exp = sim_exp * 10.0
    
    # 3. Education & Certifications (0-10)
    edu_jd = f"{jd.education}. Certs: {', '.join(jd.certifications)}"
    edu_cand = " ".join(candidate_profile.get("education", [])) + " " + " ".join(candidate_profile.get("certifications", []))
    sim_edu = calculate_cosine_similarity(edu_jd, edu_cand)
    s_edu = sim_edu * 10.0
    
    # 4. Projects / Portfolio (0-10)
    proj_jd = " ".join(jd.responsibilities)
    proj_cand = " ".join(candidate_profile.get("projects", []))
    if not proj_cand.strip():
        s_proj = 0.0
    else:
        sim_proj = calculate_cosine_similarity(proj_jd, proj_cand)
        s_proj = sim_proj * 10.0
    
    # 5. Communication Quality (0-10)
    # This comes from the LLM assessment during parsing
    comm_raw = candidate_profile.get("grammar_and_structure_quality", "5/10")
    try:
        s_comm = float(comm_raw.split('/')[0].strip()[-1]) # extremely naive parsing of "X/10"
    except:
        s_comm = 7.0 # Default if parsing fails
        
    # Calculate weighted total
    total = (s_skills * W_SKILLS) + (s_exp * W_EXP) + (s_edu * W_EDU) + (s_proj * W_PROJ) + (s_comm * W_COMM)
    
    # Generate Justifications
    scores_dict = {
        "Skills": round(s_skills, 1),
        "Experience": round(s_exp, 1),
        "Education": round(s_edu, 1),
        "Projects": round(s_proj, 1),
        "Communication": round(s_comm, 1)
    }
    
    justification = generate_justifications(jd, candidate_profile, scores_dict, round(total, 1))
    
    return ScoreResult(
        skills_score=round(s_skills, 1),
        experience_score=round(s_exp, 1),
        education_score=round(s_edu, 1),
        projects_score=round(s_proj, 1),
        communication_score=round(s_comm, 1),
        weighted_total=round(total, 1),
        justifications=justification
    )
