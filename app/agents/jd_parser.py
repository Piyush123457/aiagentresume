import json
from pydantic import BaseModel, Field
from typing import List, Optional
from langchain_core.prompts import PromptTemplate
from app.core.llm import get_llm
from app.utils.logger import get_logger

logger = get_logger(__name__)

class JobDescriptionInfo(BaseModel):
    role: str = Field(description="The job title or role.")
    skills_required: List[str] = Field(description="List of mandatory skills required.")
    skills_optional: List[str] = Field(description="List of nice-to-have or optional skills.")
    experience: str = Field(description="Required years of experience.")
    education: str = Field(description="Required educational background or degree.")
    certifications: List[str] = Field(description="List of required or preferred certifications.")
    domain: str = Field(description="Industry or domain of the role.")
    seniority: str = Field(description="Seniority level (e.g., Junior, Mid, Senior, Lead).")
    responsibilities: List[str] = Field(description="Key responsibilities.")
    keywords: List[str] = Field(description="Important keywords for ATS matching.")

def parse_job_description(jd_text: str) -> JobDescriptionInfo:
    """Uses LLM to extract structured data from a raw JD text."""
    logger.info("Parsing Job Description...")
    llm = get_llm(temperature=0.0)
    structured_llm = llm.with_structured_output(JobDescriptionInfo)
    
    prompt = PromptTemplate(
        template="Extract the following information from the Job Description below.\n\nJD:\n{jd}\n",
        input_variables=["jd"]
    )
    
    chain = prompt | structured_llm
    
    try:
        result = chain.invoke({"jd": jd_text[:15000]}) # limit text length for context window safety
        logger.info("Successfully parsed JD.")
        return result
    except Exception as e:
        logger.error(f"Error parsing JD: {str(e)}")
        # Return empty structured on failure
        return JobDescriptionInfo(
            role="Unknown",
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
