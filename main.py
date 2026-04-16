from agents import Main_agents, ChatAgents
from tasks import Main_Tasks, Sub_tasks
from crewai import Crew

# Initialize agent and task classes
main_agents = Main_agents()
main_tasks = Main_Tasks()
chat_agents = ChatAgents()

def get_main_crew():
    # --- Initialize Agents ---
    complaint_analyzer = main_agents.complaint_analysis_agent()
    department_router = main_agents.department_routing_agent()
    scheduler = main_agents.scheduler()
    writer = main_agents.support_agent()
    editor = main_agents.support_quality_assurance_agent()

    # --- Initialize Main Tasks ---
    complaintAnalysis = main_tasks.extract_main_issues(complaint_analyzer)
    routing = main_tasks.categorize_into_departments(department_router, [complaintAnalysis])
    scheduling = main_tasks.schedule(scheduler, [complaintAnalysis, routing])
    respond = main_tasks.write_response(writer, [complaintAnalysis, routing, scheduling])
    proof_read = main_tasks.proof_read(editor, [respond])

    # --- Main Crew (handles complaints) ---
    return Crew(
        agents=[complaint_analyzer, department_router, scheduler, writer, editor],
        tasks=[complaintAnalysis, routing, scheduling, respond, proof_read],
    )

def get_flash_crew():
    # Fallback (flash) agents
    complaint_analyzer_flash = main_agents.complaint_analysis_agent_flash()
    department_router_flash = main_agents.department_routing_agent_flash()
    scheduler_flash = main_agents.scheduler_flash()
    writer_flash = main_agents.support_agent_flash()
    editor_flash = main_agents.support_quality_assurance_agent_flash()

    # --- Initialize Main Tasks ---
    complaintAnalysis = main_tasks.extract_main_issues(complaint_analyzer_flash)
    routing = main_tasks.categorize_into_departments(department_router_flash, [complaintAnalysis])
    scheduling = main_tasks.schedule(scheduler_flash, [complaintAnalysis, routing])
    respond = main_tasks.write_response(writer_flash, [complaintAnalysis, routing, scheduling])
    proof_read = main_tasks.proof_read(editor_flash, [respond])

    # Fallback crew for complaint lodger
    return Crew(
        agents=[complaint_analyzer_flash, department_router_flash, scheduler_flash, writer_flash, editor_flash],
        tasks=[complaintAnalysis, routing, scheduling, respond, proof_read],
    )

def get_chat_crew():
    chatter = chat_agents.chatagent()
    livechat = main_tasks.chatting(chatter)
    
    # --- Chat Crew (for user queries) ---
    return Crew(
        agents=[chatter],
        tasks=[livechat],
        memory=False  # Disable memory for stateless chatting
    )

def get_chat_flash_crew():
    chatter_flash = chat_agents.chatagent_flash()
    livechat_flash = main_tasks.chatting(chatter_flash)

    # Fallback chat crew using lighter model
    return Crew(
        agents=[chatter_flash],
        tasks=[livechat_flash],
        memory=False
    )

def get_analysis_crew():
    analyzer = main_agents.complaint_details_agent()
    analysis_task = main_tasks.analyze_complaint_structurally(analyzer)
    return Crew(
        agents=[analyzer],
        tasks=[analysis_task],
        memory=False
    )

def get_analysis_flash_crew():
    analyzer_flash = main_agents.complaint_details_agent_flash()
    analysis_task_flash = main_tasks.analyze_complaint_structurally(analyzer_flash)
    return Crew(
        agents=[analyzer_flash],
        tasks=[analysis_task_flash],
        memory=False
    )
