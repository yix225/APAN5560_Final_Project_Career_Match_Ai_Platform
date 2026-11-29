"""Small, transparent skill dictionary for the classroom MVP.

This is not a complete ontology. Add domain-specific aliases after manual review.
"""
from __future__ import annotations

import re
from functools import lru_cache
from typing import Dict, Set

SKILLS: Dict[str, tuple[str, ...]] = {
    "A/B Testing": ("a/b testing", "ab testing", "a-b testing", "experimentation"),
    "Agile": ("agile", "scrum", "sprint planning"),
    "Airflow": ("airflow", "apache airflow"),
    "API": ("api", "apis", "rest api", "restful"),
    "AWS": ("aws", "amazon web services"),
    "Azure": ("azure", "microsoft azure"),
    "Apache Spark": ("apache spark", "pyspark", "spark sql"),
    "Business Strategy": ("business strategy", "strategic planning", "competitive analysis"),
    "CRM": ("crm", "customer relationship management"),
    "Customer Service": ("customer service", "customer support", "client support"),
    "C++": ("c++", "c++ programming", "c++ language", "c++ development"),
    "C#": ("c#", "c# programming", "c# language", "c# development"),
    "CSS": ("css", "css3"),
    "CI/CD": ("ci/cd", "continuous integration", "continuous delivery"),
    "Cloud Computing": ("cloud computing", "cloud services", "cloud infrastructure"),
    "Data Analysis": ("data analysis", "data analytics", "analyzing data", "analysing data"),
    "Data Cleaning": ("data cleaning", "data cleansing", "data preprocessing", "data wrangling"),
    "Data Engineering": ("data engineering", "etl", "data pipelines", "data pipeline"),
    "Data Modeling": ("data modeling", "data modelling", "data models", "data model"),
    "Data Visualization": ("data visualization", "data visualisation", "data viz", "visual analytics"),
    "dbt": ("dbt", "data build tool"),
    "Docker": ("docker", "containerization", "containers"),
    "Excel": ("excel", "spreadsheets", "pivot tables", "pivot table"),
    "Financial Modeling": ("financial modeling", "financial modelling", "financial models"),
    "Forecasting": ("forecasting", "forecast models", "time series", "demand planning"),
    "Figma": ("figma",),
    "Flutter": ("flutter",),
    "FastAPI": ("fastapi", "fast api"),
    "GCP": ("gcp", "google cloud platform", "google cloud"),
    "Git": ("git", "github", "version control"),
    "Java": ("java", "core java"),
    "JavaScript": ("javascript", "node.js", "nodejs"),
    "Jira": ("jira",),
    "Kubernetes": ("kubernetes", "k8s"),
    "LLM": ("llm", "large language models", "large language model", "generative ai", "genai"),
    "Looker": ("looker", "looker studio"),
    "Machine Learning": ("machine learning", "predictive modeling", "predictive modelling"),
    "Marketing Analytics": ("marketing analytics", "campaign analytics", "marketing attribution"),
    "NLP": ("nlp", "natural language processing"),
    "Operations": ("operations management", "business operations", "operational analysis"),
    "Pandas": ("pandas",),
    "Power BI": ("power bi", "powerbi"),
    "Presentation": ("presentations", "presentation", "public speaking", "presenting to"),
    "Product Analytics": ("product analytics", "product metrics", "product analysis"),
    "Project Management": ("project management", "project planning", "project coordination"),
    "Prompt Engineering": ("prompt engineering",),
    "Python": ("python",),
    "PyTorch": ("pytorch",),
    "R": ("r programming", "r language", "r studio", "rstudio"),
    "Requirements Gathering": ("requirements gathering", "requirements elicitation", "business requirements"),
    "Risk Analysis": ("risk analysis", "risk assessment", "risk management"),
    "Ruby": ("ruby", "ruby on rails", "rails"),
    "Rust": ("rust",),
    "Redis": ("redis",),
    "Rest API": ("rest api", "restful api","restful services"),
    "React": ("react","reactjs","react.js","react.jsx","react.ts","react.tsx"),
    "React Native": ("react native",),
    "Scala": ("scala",),
    "Solidity": ("solidity",),
    "Salesforce": ("salesforce", "salesforce crm"),
    "Scikit-learn": ("scikit-learn", "sklearn"),
    "Snowflake": ("snowflake",),
    "Spark": ("apache spark", "pyspark", "spark sql"),
    "SQL": ("sql", "postgresql", "mysql", "sql server"),
    "Stakeholder Communication": ("stakeholder communication", "stakeholder management", "stakeholder engagement"),
    "Statistics": ("statistics", "statistical analysis", "statistical modeling", "statistical modelling"),
    "Streamlit": ("streamlit",),
    "Swift": ("swift",),
    "SwiftUI": ("swiftui",),
    "Spring Boot": ("spring boot","springboot","spring framework"),
    "Tableau": ("tableau",),
    "TensorFlow": ("tensorflow",),
    "User Research": ("user research", "usability research", "user interviews"),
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
