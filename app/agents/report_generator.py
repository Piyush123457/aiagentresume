import json
import os
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from jinja2 import Template
from typing import List, Dict

def generate_json_report(candidates: List[Dict], output_path: str = "data/report.json"):
    """Exports the ranked candidate list as JSON."""
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(candidates, f, indent=4)
    return output_path

def generate_pdf_report(candidates: List[Dict], output_path: str = "data/report.pdf"):
    """Generates a PDF report using ReportLab."""
    doc = SimpleDocTemplate(output_path, pagesize=letter)
    styles = getSampleStyleSheet()
    elements = []
    
    elements.append(Paragraph("HR Shortlisting Agent - Final Report", styles['Title']))
    elements.append(Spacer(1, 12))
    
    for cand in candidates:
        name = cand.get('profile', {}).get('name', 'Unknown')
        score = cand.get('score', {})
        total = score.get('weighted_total', 0.0)
        rec = cand.get('recommendation', 'Unknown')
        rank = cand.get('rank', 0)
        
        elements.append(Paragraph(f"Rank {rank}: {name}", styles['Heading2']))
        elements.append(Paragraph(f"Recommendation: {rec} (Score: {total}/10)", styles['Normal']))
        elements.append(Spacer(1, 6))
        
        # Scores Table
        data = [
            ["Dimension", "Score"],
            ["Skills Match (30%)", f"{score.get('skills_score', 0)}/10"],
            ["Experience (25%)", f"{score.get('experience_score', 0)}/10"],
            ["Education (15%)", f"{score.get('education_score', 0)}/10"],
            ["Projects (20%)", f"{score.get('projects_score', 0)}/10"],
            ["Communication (10%)", f"{score.get('communication_score', 0)}/10"]
        ]
        
        t = Table(data, colWidths=[200, 100])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        elements.append(t)
        elements.append(Spacer(1, 12))
        
        elements.append(Paragraph("Justifications:", styles['Heading3']))
        justifications = score.get('justifications', '').split('\n')
        for line in justifications:
            if line.strip():
                elements.append(Paragraph(line, styles['Normal']))
                
        elements.append(Spacer(1, 24))

    doc.build(elements)
    return output_path

def generate_html_report(candidates: List[Dict], output_path: str = "data/report.html"):
    """Generates an HTML report using Jinja2."""
    template_str = """
    <html>
    <head>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; }
            h1 { color: #333; }
            .candidate { border: 1px solid #ccc; padding: 20px; margin-bottom: 20px; border-radius: 5px; }
            .score-table { width: 100%; border-collapse: collapse; margin-top: 10px; }
            .score-table th, .score-table td { border: 1px solid #ddd; padding: 8px; text-align: left; }
            .score-table th { background-color: #f2f2f2; }
            .strong-hire { color: green; font-weight: bold; }
            .reject { color: red; font-weight: bold; }
        </style>
    </head>
    <body>
        <h1>HR Shortlisting Agent - Final Report</h1>
        {% for cand in candidates %}
        <div class="candidate">
            <h2>#{{ cand.rank }}: {{ cand.profile.name }}</h2>
            <p><strong>Recommendation:</strong> <span class="{{ cand.recommendation | lower | replace(' ', '-') }}">{{ cand.recommendation }}</span></p>
            <p><strong>Total Score:</strong> {{ cand.score.weighted_total }}/10</p>
            
            <table class="score-table">
                <tr><th>Dimension</th><th>Score</th></tr>
                <tr><td>Skills Match</td><td>{{ cand.score.skills_score }}</td></tr>
                <tr><td>Experience Relevance</td><td>{{ cand.score.experience_score }}</td></tr>
                <tr><td>Education & Certifications</td><td>{{ cand.score.education_score }}</td></tr>
                <tr><td>Projects / Portfolio</td><td>{{ cand.score.projects_score }}</td></tr>
                <tr><td>Communication Quality</td><td>{{ cand.score.communication_score }}</td></tr>
            </table>
            
            <h3>Justifications:</h3>
            <pre style="white-space: pre-wrap;">{{ cand.score.justifications }}</pre>
        </div>
        {% endfor %}
    </body>
    </html>
    """
    template = Template(template_str)
    html_content = template.render(candidates=candidates)
    
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html_content)
        
    return output_path
