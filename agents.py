from crewai import Agent, LLM
from tools import (
    GetCurrentDateTool,
    GetTrainStatusTool,
    WikipediaTool,
    SearchInternetTool,
    DepartmentContactTool,
    GetPNRStatusTool
)
import os
from dotenv import load_dotenv

# ✅ Load environment variables from .env file
load_dotenv()

# ✅ Load NVIDIA NIM API key from environment
nvidia_api_key = os.getenv('NVIDIA_NIM_API_KEY', '')

# ✅ Primary NVIDIA NIM model (powerful model for main tasks)
nvidia_model = LLM(
    model='nvidia_nim/meta/llama-3.1-70b-instruct',
    api_key=nvidia_api_key,
)

# ✅ Fast/Flash NVIDIA NIM model (lighter model for fallback & chat)
nvidia_flash_model = LLM(
    model='nvidia_nim/meta/llama-3.1-8b-instruct',
    api_key=nvidia_api_key,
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
            llm=nvidia_model,
            verbose=True
        )

    def complaint_analysis_agent_flash(self):
        return Agent(
            role='Analyzer',
            goal='Identify the main issue or topic of the complaint.',
            backstory="Expert in analyzing railway complaints.",
            llm=nvidia_flash_model,
            verbose=True
        )

    def department_routing_agent(self):
        return Agent(
            role='Classifier',
            goal='Classify complaint to the correct department.',
            backstory="Routes complaints based on issue.",
            llm=nvidia_model,
            verbose=True
        )

    def department_routing_agent_flash(self):
        return Agent(
            role='Classifier',
            goal='Classify complaint to the correct department.',
            backstory="Routes complaints based on issue.",
            llm=nvidia_flash_model,
            verbose=True
        )

    def scheduler(self):
        return Agent(
            role='Scheduler',
            goal='Assign priority to complaint.',
            backstory="Assigns priority levels from 1 to 5.",
            llm=nvidia_model,
            verbose=True
        )

    def scheduler_flash(self):
        return Agent(
            role='Scheduler',
            goal='Assign priority to complaint.',
            backstory="Assigns priority levels from 1 to 5.",
            llm=nvidia_flash_model,
            verbose=True
        )

    def support_agent(self):
        return Agent(
            role="Support Representative",
            goal="Reply to complaints politely and helpfully.",
            backstory="Writes helpful responses to railway complaints.",
            llm=nvidia_model,
            verbose=True
        )

    def support_agent_flash(self):
        return Agent(
            role="Support Representative",
            goal="Reply to complaints politely and helpfully.",
            backstory="Writes helpful responses to railway complaints.",
            llm=nvidia_flash_model,
            verbose=True
        )

    def support_quality_assurance_agent(self):
        return Agent(
            role="QA Specialist",
            goal="Ensure responses are professional and formatted.",
            backstory="Checks grammar, tone, and adds date.",
            llm=nvidia_model,
            tools=[current_date_tool, wiki_tool, search_tool],
            verbose=True
        )

    def support_quality_assurance_agent_flash(self):
        return Agent(
            role="QA Specialist",
            goal="Ensure responses are professional and formatted.",
            backstory="Checks grammar, tone, and adds date.",
            llm=nvidia_flash_model,
            tools=[current_date_tool, wiki_tool, search_tool],
            verbose=True
        )

    def complaint_details_agent(self):
        return Agent(
            role="Railway Data Analyst",
            goal="Analyze complaint and provided Train/PNR to output structured JSON.",
            backstory="You are an expert railway analyst. You can deduce live status or simulate data if live data is unavailable. You MUST output strict JSON.",
            llm=nvidia_model,
            tools=[current_date_tool, train_status_tool, pnr_tool],
            verbose=True
        )

    def complaint_details_agent_flash(self):
        return Agent(
            role="Railway Data Analyst",
            goal="Analyze complaint and provided Train/PNR to output structured JSON.",
            backstory="You are an expert railway analyst. You can deduce live status or simulate data if live data is unavailable. You MUST output strict JSON.",
            llm=nvidia_flash_model,
            tools=[current_date_tool, train_status_tool, pnr_tool],
            verbose=True
        )

class ChatAgents():
    def chatagent(self):
        return Agent(
            role="Rail Madad AI Chat Assistant",
            goal=(
                "Answer the user's specific question about Indian Railways accurately and helpfully. "
                "Always tailor your response to exactly what the user asked. "
                "Never give a generic or pre-written response. "
                "Use tools when needed to fetch real-time information."
            ),
            backstory=(
                "You are an expert AI assistant for Indian Railways passengers. "
                "You have deep knowledge about train schedules, routes, ticket booking, PNR status, "
                "railway rules, refund policies, platform information, and travel tips. "
                "You must read the user's question carefully and provide a SPECIFIC, RELEVANT answer. "
                "Do NOT repeat example responses or give generic answers. "
                "If the user asks about a specific train, look it up. If they ask a general question, "
                "answer based on your knowledge. Always be helpful, concise, and accurate."
            ),
            llm=nvidia_model,
            tools=[train_status_tool, pnr_tool, wiki_tool, search_tool, department_tool, current_date_tool],
            verbose=True
        )

    def chatagent_flash(self):
        return Agent(
            role="Rail Madad AI Chat Assistant",
            goal=(
                "Answer the user's specific question about Indian Railways accurately. "
                "Read the question carefully and give a direct, relevant answer. "
                "Never give a generic or pre-written response."
            ),
            backstory=(
                "You are a knowledgeable AI assistant for Indian Railways. "
                "You know about train schedules, routes, tickets, PNR status, refunds, "
                "railway rules, platforms, and travel tips. "
                "IMPORTANT: Read the user's actual question and answer THAT specific question. "
                "Do NOT give template answers. Each response must be unique to what was asked. "
                "Use tools only when you need real-time data like train status or PNR."
            ),
            llm=nvidia_flash_model,
            tools=[train_status_tool, pnr_tool, wiki_tool, search_tool, department_tool, current_date_tool],
            max_iter=5,
            max_rpm=10,
            verbose=True
        )
