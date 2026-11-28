"""Small, transparent skill dictionary for the classroom MVP.

This is not a complete ontology. Add domain-specific aliases after manual review.
"""
from __future__ import annotations

import re
from functools import lru_cache
from typing import Dict, Set

SKILLS: Dict[str, tuple[str, ...]] = {
    "Python": ("python",),
    "SQL": ("sql", "postgresql", "mysql", "sql server"),
    "Excel": ("excel", "spreadsheets", "pivot tables", "pivot table"),
    "R": ("r programming", "r language", "r studio", "rstudio"),
    "Tableau": ("tableau",),
    "Power BI": ("power bi", "powerbi"),
    "Looker": ("looker", "looker studio"),
    "Machine Learning": ("machine learning", "predictive modeling", "predictive modelling"),
    "Statistics": ("statistics", "statistical analysis", "statistical modeling", "statistical modelling"),
    "Data Visualization": ("data visualization", "data visualisation", "data viz", "visual analytics"),
    "Data Cleaning": ("data cleaning", "data cleansing", "data preprocessing", "data wrangling"),
    "Data Analysis": ("data analysis", "data analytics", "analyzing data", "analysing data"),
    "Data Modeling": ("data modeling", "data modelling", "data models", "data model"),
    "Data Engineering": ("data engineering", "etl", "data pipelines", "data pipeline"),
    "Pandas": ("pandas",),
    "Scikit-learn": ("scikit-learn", "sklearn"),
    "TensorFlow": ("tensorflow",),
    "PyTorch": ("pytorch",),
    "NLP": ("nlp", "natural language processing"),
    "LLM": ("llm", "large language models", "large language model", "generative ai", "genai"),
    "Prompt Engineering": ("prompt engineering",),
    "Streamlit": ("streamlit",),
    "Git": ("git", "github", "version control"),
    "Docker": ("docker", "containerization", "containers"),
    "AWS": ("aws", "amazon web services"),
    "Azure": ("azure", "microsoft azure"),
    "GCP": ("gcp", "google cloud platform", "google cloud"),
    "Snowflake": ("snowflake",),
    "dbt": ("dbt", "data build tool"),
    "Airflow": ("airflow", "apache airflow"),
    "Spark": ("apache spark", "pyspark", "spark sql"),
    "Java": ("java",),
    "JavaScript": ("javascript", "node.js", "nodejs"),
    "API": ("api", "apis", "rest api", "restful"),
    "A/B Testing": ("a/b testing", "ab testing", "a-b testing", "experimentation"),
    "Forecasting": ("forecasting", "forecast models", "time series", "demand planning"),
    "Financial Modeling": ("financial modeling", "financial modelling", "financial models"),
    "Risk Analysis": ("risk analysis", "risk assessment", "risk management"),
    "Stakeholder Communication": ("stakeholder communication", "stakeholder management", "stakeholder engagement"),
    "Requirements Gathering": ("requirements gathering", "requirements elicitation", "business requirements"),
    "Project Management": ("project management", "project planning", "project coordination"),
    "Agile": ("agile", "scrum", "sprint planning"),
    "Jira": ("jira",),
    "Salesforce": ("salesforce", "salesforce crm"),
    "CRM": ("crm", "customer relationship management"),
    "Marketing Analytics": ("marketing analytics", "campaign analytics", "marketing attribution"),
    "Product Analytics": ("product analytics", "product metrics", "product analysis"),
    "User Research": ("user research", "usability research", "user interviews"),
    "Business Strategy": ("business strategy", "strategic planning", "competitive analysis"),
    "Presentation": ("presentations", "presentation", "public speaking", "presenting to"),
    "Customer Service": ("customer service", "customer support", "client support"),
    "Operations": ("operations management", "business operations", "operational analysis"),
}

@lru_cache(maxsize=1)
def _patterns():
    compiled = {}
    for skill, aliases in SKILLS.items():
        all_aliases = sorted(set((skill.lower(), *aliases)), key=len, reverse=True)
        compiled[skill] = [(alias, re.compile(r"(?<!\w)" + re.escape(alias) + r"(?!\w)", re.I))
                           for alias in all_aliases]
    return compiled


def skill_mentions(text: str) -> dict[str, str]:
    """Skill => exact phrase found. This detects mentions, not verified competence."""
    text = text or ""
    found = {}
    for skill, aliases in _patterns().items():
        for _alias, pattern in aliases:
            match = pattern.search(text)
            if match:
                found[skill] = match.group(0)
                break
    return found


def extract_skills(text: str) -> Set[str]:
    return set(skill_mentions(text))
