#!/bin/bash
echo "Starting HR Shortlisting Agent..."
python -m spacy download en_core_web_sm
streamlit run app/ui/streamlit_app.py
