import json
from pydantic import BaseModel, Field
from typing import List, Optional, Dict
from langchain_core.prompts import PromptTemplate
from app.core.llm import get_llm
from app.utils.logger import get_logger

logger = get_logger(__name__)

class LinkedInInfo(BaseModel):
    name: str = Field(description="Name of the person.")
    headline: str = Field(description="LinkedIn headline.")
    experience: List[str] = Field(description="List of work experiences.")
    skills: List[str] = Field(description="List of endorsed skills.")
    education: List[str] = Field(description="Education details.")
    certifications: List[str] = Field(description="Certifications.")
    projects: List[str] = Field(description="Projects.")

def parse_linkedin_profile(linkedin_data: str) -> LinkedInInfo:
    """Parses exported LinkedIn profile (JSON/Text) into a structured schema via LLM."""
    logger.info("Parsing LinkedIn Profile...")
    llm = get_llm(temperature=0.0)
    structured_llm = llm.with_structured_output(LinkedInInfo)
    
    prompt = PromptTemplate(
        template="Extract the following information from the LinkedIn data below.\n\nData:\n{data}\n",
        input_variables=["data"]
    )
    
    chain = prompt | structured_llm
    
    try:
        result = chain.invoke({"data": linkedin_data[:15000]})
        logger.info(f"Successfully parsed LinkedIn profile for candidate: {result.name}")
        return result
    except Exception as e:
        logger.error(f"Error parsing LinkedIn: {str(e)}")
        return LinkedInInfo(
            name="Unknown", headline="", experience=[], skills=[], education=[], certifications=[], projects=[]
        )

def merge_profiles(resume: Optional[BaseModel], linkedin: Optional[BaseModel]) -> Dict:
    """Merges resume and linkedin data, giving preference to the most comprehensive data."""
    # This is a simplified merge. In reality, you'd want an LLM to unify them.
    merged = {}
    if resume:
        merged = resume.dict()
    
    if linkedin:
        li_dict = linkedin.dict()
        # Append unique skills and experiences
        if not merged:
            merged = li_dict
        else:
            merged['skills'] = list(set(merged.get('skills', []) + li_dict.get('skills', [])))
            merged['experience'] = list(set(merged.get('experience', []) + li_dict.get('experience', [])))
            
    return merged
