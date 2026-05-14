from typing import List, Dict

def determine_recommendation(score: float) -> str:
    """Assigns a categorical recommendation based on the weighted score."""
    if score >= 8.5:
        return "Strong Hire"
    elif score >= 7.0:
        return "Hire"
    elif score >= 5.0:
        return "Maybe"
    else:
        return "Reject"

def rank_candidates(candidates: List[Dict]) -> List[Dict]:
    """Sorts candidates by weighted score in descending order and assigns rank."""
    sorted_candidates = sorted(candidates, key=lambda x: x.get('score', {}).get('weighted_total', 0.0), reverse=True)
    
    for rank, cand in enumerate(sorted_candidates, start=1):
        cand['rank'] = rank
        cand['recommendation'] = determine_recommendation(cand.get('score', {}).get('weighted_total', 0.0))
        
    return sorted_candidates
