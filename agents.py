from crewai import Agent, LLM
from tools import (
    GetCurrentDateTool,
    GetTrainStatusTool,
    WikipediaTool,
    SearchInternetTool,
    DepartmentContactTool,
    GetPNRStatusTool
)
import streamlit as st

# ✅ Load Gemini API keys
gemini_api_key = st.secrets['api_keys']['GEMINI_API_KEY']
gemini_model_name = st.secrets['model']['GEMINI_MODEL_NAME']

def _normalize_gemini_model(model_name: str) -> str:
    """Ensure model name is LiteLLM-compatible, e.g., 'gemini/gemini-1.5-pro'."""
    if not model_name:
        return 'gemini/gemini-1.5-pro'
    base = model_name.split('/')[-1]  # handles 'models/gemini-1.5-pro' -> 'gemini-1.5-pro'
    if '/' in model_name and not model_name.startswith('models/'):
        return model_name  # already provider-prefixed
    return f'gemini/{base}'

gemini_model = LLM(
    model=_normalize_gemini_model(gemini_model_name),
    api_key=gemini_api_key,
)

# Primary model as gemini-1.5-pro
gemini_flash_model = LLM(
    model=_normalize_gemini_model('gemini-1.5-pro'),
    api_key=gemini_api_key,
)

# Secondary fallback model
gemini_fallback_model = LLM(
    model=_normalize_gemini_model('gemini-pro'),
    api_key=gemini_api_key,
)

# ✅ Tools list
current_date_tool = GetCurrentDateTool()
train_status_tool = GetTrainStatusTool()
wiki_tool = WikipediaTool()
search_tool = SearchInternetTool()
department_tool = DepartmentContactTool()
pnr_tool = GetPNRStatusTool()

class Main_agents():
    def complaint_analysis_agent(self):
        return Agent(
            role='Analyzer',
            goal='Identify the main issue or topic of the complaint.',
            backstory="Expert in analyzing railway complaints.",
            llm=gemini_model,
            verbose=True
        )

    def complaint_analysis_agent_flash(self):
        return Agent(
            role='Analyzer',
            goal='Identify the main issue or topic of the complaint.',
            backstory="Expert in analyzing railway complaints.",
            llm=gemini_flash_model,
            verbose=True
        )

    def department_routing_agent(self):
        return Agent(
            role='Classifier',
            goal='Classify complaint to the correct department.',
            backstory="Routes complaints based on issue.",
            llm=gemini_model,
            verbose=True
        )

    def department_routing_agent_flash(self):
        return Agent(
            role='Classifier',
            goal='Classify complaint to the correct department.',
            backstory="Routes complaints based on issue.",
            llm=gemini_flash_model,
            verbose=True
        )

    def scheduler(self):
        return Agent(
            role='Scheduler',
            goal='Assign priority to complaint.',
            backstory="Assigns priority levels from 1 to 5.",
            llm=gemini_model,
            verbose=True
        )

    def scheduler_flash(self):
        return Agent(
            role='Scheduler',
            goal='Assign priority to complaint.',
            backstory="Assigns priority levels from 1 to 5.",
            llm=gemini_flash_model,
            verbose=True
        )

    def support_agent(self):
        return Agent(
            role="Support Representative",
            goal="Reply to complaints politely and helpfully.",
            backstory="Writes helpful responses to railway complaints.",
            llm=gemini_model,
            verbose=True
        )

    def support_agent_flash(self):
        return Agent(
            role="Support Representative",
            goal="Reply to complaints politely and helpfully.",
            backstory="Writes helpful responses to railway complaints.",
            llm=gemini_flash_model,
            verbose=True
        )

    def support_quality_assurance_agent(self):
        return Agent(
            role="QA Specialist",
            goal="Ensure responses are professional and formatted.",
            backstory="Checks grammar, tone, and adds date.",
            llm=gemini_model,
            tools=[current_date_tool, wiki_tool, search_tool],
            verbose=True
        )

    def support_quality_assurance_agent_flash(self):
        return Agent(
            role="QA Specialist",
            goal="Ensure responses are professional and formatted.",
            backstory="Checks grammar, tone, and adds date.",
            llm=gemini_flash_model,
            tools=[current_date_tool, wiki_tool, search_tool],
            verbose=True
        )

    def complaint_details_agent(self):
        return Agent(
            role="Railway Data Analyst",
            goal="Analyze complaint and provided Train/PNR to output structured JSON.",
            backstory="You are an expert railway analyst. You can deduce live status or simulate data if live data is unavailable. You MUST output strict JSON.",
            llm=gemini_model,
            tools=[current_date_tool, train_status_tool, pnr_tool],
            verbose=True
        )

    def complaint_details_agent_flash(self):
        return Agent(
            role="Railway Data Analyst",
            goal="Analyze complaint and provided Train/PNR to output structured JSON.",
            backstory="You are an expert railway analyst. You can deduce live status or simulate data if live data is unavailable. You MUST output strict JSON.",
            llm=gemini_flash_model,
            tools=[current_date_tool, train_status_tool, pnr_tool],
            verbose=True
        )

class ChatAgents():
    def chatagent(self):
        return Agent(
            role="Chat Assistant",
            goal="Answer Indian Railways related questions.",
            backstory="Provides real-time info.",
            llm=gemini_model,
            tools=[train_status_tool, pnr_tool, wiki_tool, search_tool, department_tool, current_date_tool],
            verbose=True
        )

    def chatagent_flash(self):
        return Agent(
            role="Chat Assistant (Fast)",
            goal="Answer Indian Railways related questions.",
            backstory="Provides real-time info with a lighter model.",
            llm=gemini_flash_model,
            tools=[train_status_tool, pnr_tool, department_tool, current_date_tool], # Removed web/wiki tools to save LLM tokens and API calls
            max_iter=2,
            max_rpm=10,
            verbose=True
        )
