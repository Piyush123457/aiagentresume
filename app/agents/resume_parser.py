from pydantic import BaseModel, Field
from typing import List, Optional
from langchain_core.prompts import PromptTemplate
from app.core.llm import get_llm
from app.utils.logger import get_logger

logger = get_logger(__name__)

class ResumeInfo(BaseModel):
    name: str = Field(description="Full name of the candidate.")
    email: Optional[str] = Field(description="Email address.")
    phone: Optional[str] = Field(description="Phone number.")
    education: List[str] = Field(description="List of educational degrees and institutions.")
    skills: List[str] = Field(description="List of all technical and soft skills mentioned.")
    experience: List[str] = Field(description="List of work experiences with titles and durations.")
    certifications: List[str] = Field(description="List of certifications.")
    projects: List[str] = Field(description="List of projects mentioned.")
    github: Optional[str] = Field(description="GitHub URL if present.")
    linkedin: Optional[str] = Field(description="LinkedIn URL if present.")
    portfolio: Optional[str] = Field(description="Portfolio URL if present.")
    total_years_experience: str = Field(description="Estimated total years of experience.")
    grammar_and_structure_quality: str = Field(description="Rate the communication and grammar out of 10 with a brief comment.")

def parse_resume(resume_text: str) -> ResumeInfo:
    """Uses LLM to extract structured data from a raw Resume text."""
    logger.info("Parsing Resume...")
    llm = get_llm(temperature=0.0)
    structured_llm = llm.with_structured_output(ResumeInfo)
    
    prompt = PromptTemplate(
        template="Extract the following information from the Resume below. Be as detailed as possible.\n\nResume:\n{resume}\n",
        input_variables=["resume"]
    )
    
    chain = prompt | structured_llm
    
    try:
        result = chain.invoke({"resume": resume_text[:15000]})
        logger.info(f"Successfully parsed resume for candidate: {result.name}")
        return result
    except Exception as e:
        logger.error(f"Error parsing resume: {str(e)}")
        return ResumeInfo(
            name="Unknown Candidate",
            email=None, phone=None, education=[], skills=[], experience=[],
            certifications=[], projects=[], github=None, linkedin=None, portfolio=None,
            total_years_experience="", grammar_and_structure_quality="5/10 - Error parsing"
        )
