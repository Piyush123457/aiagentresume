# HR Resume & LinkedIn Shortlisting Agent

An AI-powered HR agent that evaluates candidates by semantically matching their Resumes and LinkedIn profiles against Job Descriptions (JDs). Built with LangGraph, Streamlit, and FastAPI.

## Features
- **Multi-format Ingestion**: Supports PDF, DOCX, and TXT files for both JD and Resumes.
- **LinkedIn Profile Support**: Upload exported LinkedIn profile JSONs.
- **Intelligent Parsing**: Extracts structured skills, experience, education, etc. using LLMs.
- **Semantic Matching**: Leverages dense embeddings (OpenAI or Local HuggingFace models) for true capability matching.
- **Rigorous Scoring**: Weighted scoring system (Skills 30%, Exp 25%, Edu 15%, Projects 20%, Communication 10%).
- **Automated Reporting**: Generates detailed PDF and HTML reports with justifications.
- **Human-in-the-Loop**: HR professionals can review and override AI decisions with logged justifications.

## Setup Instructions

### 1. Installation

Clone the repository and move into the directory:
```bash
git clone <repo>
cd hr-shortlisting-agent
```

Install the required dependencies:
```bash
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

### 2. Environment Setup

Copy the example environment file and add your API keys:
```bash
cp .env.example .env
```
Edit `.env` to add your preferred LLM provider key (e.g., `OPENAI_API_KEY`).

### 3. Running the App Locally

You can run the full UI using Streamlit:
```bash
streamlit run app/ui/streamlit_app.py
```
Or, you can use the provided bash script:
```bash
bash run.sh
```

### 4. Docker Deployment (Optional)

To run the application via Docker:
```bash
docker-compose up --build
```

## How to Use
1. **Upload JD**: Go to the "Job Description" tab in the UI and upload your JD document (PDF/DOCX/TXT).
2. **Upload Resumes**: Go to the "Resumes & LinkedIn" tab and upload candidate resumes.
3. **Run Analysis**: Click "Start Shortlisting Agent" to kick off the LangGraph workflow.
4. **View Results**: Check the Dashboard for the ranked leaderboard, detailed scorecards, and AI justifications.
5. **Override (Optional)**: Provide human feedback on specific candidate evaluations to override the AI recommendation.
6. **Download Reports**: Export the final shortlisting reports in PDF or HTML.

## Technologies Used
- **Agent Framework**: LangGraph, LangChain
- **UI**: Streamlit
- **Backend Framework**: FastAPI (for extending to REST API)
- **Database**: SQLite with SQLAlchemy ORM
- **Document Parsing**: PyMuPDF, pdfplumber, python-docx
- **Embeddings**: Sentence-Transformers / OpenAI
- **Visualization**: Plotly
