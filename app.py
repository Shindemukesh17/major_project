#import os
import threading
import signal

# --- PATCH: Fix for 'signal only works in main thread' error in Streamlit ---
# CrewAI/LangChain sometimes try to register signal handlers, which fails in Streamlit's 
# threaded execution model. We override signal.signal to do nothing if not in the main thread.
try:
    if threading.current_thread() is not threading.main_thread():
        _original_signal = signal.signal
        def _noop_signal(sig, handler):
            pass
        signal.signal = _noop_signal
except Exception as e:
    pass
# ---------------------------------------------------------------------------

import streamlit as st
from vars import *
from main import (
    get_main_crew, get_flash_crew,
    get_chat_crew, get_chat_flash_crew
)
from helperfunctions import *
from tools import GetPNRStatusTool, GetTrainStatusTool
import plotly.express as px
from collections import Counter
from datetime import date
import pandas as pd
import requests
from streamlit_lottie import st_lottie
import html
import streamlit.components.v1 as components

st.set_page_config(page_title='Rail-Madad', page_icon="raillogo.png", layout='wide')

pages = ["Home", "LiveChat", "Complaints Directory", "Complaint Lodger"]
page = st.sidebar.selectbox("Menu", pages)

with open("style.css") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

if 'messages' not in st.session_state:
    st.session_state['messages'] = [{"role": "assistant", "content": "Hi👋, How may I help you?"}]

if page == "Home":
    st.sidebar.image("raillogo.png")
    st.markdown('<h1 class="gradient-text">Welcome to Rail Madad</h1>', unsafe_allow_html=True)

    st.markdown('### 📊 Railway Complaint Insights')
    st.caption("Real-time analysis of complaints based on user-submitted data")
    
    col1, col2 = st.columns([3, 1])
    with col1:
        train_number_input = st.text_input("Enter Train Number to Filter Analytics", '')
    with col2:
        st.write("") # Spacing alignment
        st.write("")
        if st.button("Refresh Analytics 🔄"):
            st.rerun()

    all_issues = plotter(train_number_input if train_number_input else None)

    if all_issues:
        issue_counts = Counter(all_issues)
        
        # Summary Insights
        total_complaints = sum(issue_counts.values())
        most_common_issue, most_common_count = issue_counts.most_common(1)[0]
        
        st.markdown(f"**Total Complaints:** {total_complaints}")
        st.markdown(f"**Most Common Issue:** {most_common_issue.title()} ({most_common_count})")
        
        # Improved Graph Section
        labels, values = zip(*issue_counts.items())
        fig = px.bar(x=labels, y=values, title='Issue Frequency Analysis', color=labels)
        st.plotly_chart(fig, use_container_width=True)
    else:
        # Error Handling / Empty State
        st.info("No complaint data available. Please add complaints.")

elif page == "Complaints Directory":
    url = requests.get("https://lottie.host/f4e79009-dce8-4792-9301-3c170d8bd054/jzWvnKQ6Xx.json")
    if url.status_code == 200:
        with st.sidebar:
            st_lottie(url.json())

    # --- Filters in MAIN section ---
    st.markdown('<h2 class="gradient-text">Complaints Directory</h2>', unsafe_allow_html=True)

    dept_options = list(departments.keys()) if isinstance(departments, dict) else []

    # Initialize/Reset filter state BEFORE widgets render
    import datetime as _dt_init
    _today_init = _dt_init.date.today()
    if st.session_state.get("cd_reset", False) or not all(k in st.session_state for k in ["cd_depts", "cd_train", "cd_ucid", "cd_sort"]):
        st.session_state["cd_depts"] = st.session_state.get("cd_depts", []) if not st.session_state.get("cd_reset", False) else []
        st.session_state["cd_train"] = st.session_state.get("cd_train", "") if not st.session_state.get("cd_reset", False) else ""
        st.session_state["cd_ucid"] = st.session_state.get("cd_ucid", "") if not st.session_state.get("cd_reset", False) else ""
        st.session_state["cd_sort"] = st.session_state.get("cd_sort", "Date") if not st.session_state.get("cd_reset", False) else "Date"
        st.session_state["cd_reset"] = False
    with st.container():
        col1, col2, col3, col4 = st.columns([2, 1.5, 1.5, 1.5])
        with col1:
            selected_depts = st.multiselect("Filter by Department", dept_options, key="cd_depts")
        with col2:
            train_filter = st.text_input("Filter by train_no.", key="cd_train")
        with col3:
            ucid_filter = st.text_input("Filter by UCID", key="cd_ucid")
        with col4:
            sort_by = st.selectbox("Sort by", ["Date", "Department", "Complaint Number"], key="cd_sort")

        c5, c6, c7 = st.columns([2, 1.2, 0.8])
        with c5:
            # Date filter removed; show all dates by default
            date_range = None
            st.caption("Date filter disabled — showing all dates")
        with c6:
            apply_filters = st.button("Apply Filters")
        with c7:
            if st.button("Clear Filters"):
                st.session_state["cd_reset"] = True
                st.rerun()

    # Load logs with graceful fallback if file is missing
    try:
        logs = all_logs(dep=selected_depts if len(selected_depts) > 0 else None)
    except FileNotFoundError:
        st.warning("No complaints log found yet.")
        logs = []
    except Exception as e:
        st.error("Failed to load complaints.")
        st.caption("Details: " + str(e))
        logs = []

    # Apply client-side filters
    def _parse_date(d):
        try:
            # supports formats like '06/09/2024' or '06-09-2024'
            if isinstance(d, str):
                d = d.replace('-', '/').strip()
                return pd.to_datetime(d, dayfirst=True, errors='coerce').date()
        except Exception:
            return None
        return None

    if len(logs) > 0:
        # Date filter disabled: do not constrain by date
        pass

        if train_filter:
            logs = [c for c in logs if str(c.get('train_number', '')).strip() == train_filter.strip()]
        if ucid_filter:
            logs = [c for c in logs if str(c.get('cno', '')).strip() == ucid_filter.strip()]

        # Sort
        if sort_by == "Date":
            logs.sort(key=lambda c: (_parse_date(c.get('date_of_problem', '')) or pd.Timestamp.min.date()), reverse=True)
        elif sort_by == "Department":
            logs.sort(key=lambda c: str(c.get('department', '')))
        elif sort_by == "Complaint Number":
            logs.sort(key=lambda c: str(c.get('cno', '')))

    # --- Cards grid ---
    st.caption(f"Showing {len(logs)} complaints after filters.")
    if len(logs) == 0:
        st.info("No complaints match the selected filters.")
    else:
        # Render as responsive CSS grid to keep cards aligned
        grid_css = """
        <style>
        .complaints-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
            gap: 16px;
            align-items: stretch;
        }
        .complaint-card {
            background: linear-gradient(180deg, #8A2BE2, #7B68EE);
            padding: 16px;
            border-radius: 12px;
            color: white;
            min-height: 180px;
            display: flex;
            flex-direction: column;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }
        .complaint-card h4 {
            margin: 0 0 6px 0;
            font-size: 18px;
            font-weight: 700;
        }
        .complaint-card .meta {
            font-size: 14px;
            opacity: 0.9;
            line-height: 1.4;
            margin-bottom: 4px;
        }
        .complaint-card .issues-label {
            margin-top: 8px;
            font-weight: 600;
            font-size: 14px;
        }
        .complaint-card .issues {
            font-size: 13px;
            max-height: 60px;
            overflow: hidden;
            text-overflow: ellipsis;
            opacity: 0.95;
        }
        </style>
        """
        cards_html = [grid_css, '<div class="complaints-grid">']
        for c in logs:
            cno = html.escape(str(c.get('cno', '')))
            tn = html.escape(str(c.get('train_number', '')))
            dept = html.escape(str(c.get('department', '')))
            dt = html.escape(str(c.get('date_of_problem', '')))
            issues = html.escape(str(c.get('issues', '')))
            cards_html.append(
                f"""
                <div class="complaint-card">
                    <h4>{cno}</h4>
                    <div class="meta">🚆 {tn}</div>
                    <div class="meta">🏢 {dept}</div>
                    <div class="meta">📅 {dt}</div>
                    <div class="issues-label">Issues:</div>
                    <div class="issues">{issues}</div>
                </div>
                """
            )
        cards_html.append('</div>')
        html_block = "\n".join(cards_html)

        # Responsive height calculation
        import math as _m
        rows = _m.ceil(len(logs) / 3)
        dynamic_height = max(400, rows * 220 + 50)

        components.html(html_block, height=dynamic_height, scrolling=True)

        # Optional: download filtered results
        normalized = [{
            'Complaint No': c.get('cno', ''),
            'Department': c.get('department', ''),
            'Train Number': c.get('train_number', ''),
            'Date': c.get('date_of_problem', ''),
            'Issues': c.get('issues', ''),
            'Description': c.get('complaint', c.get('description', '')),
        } for c in logs]
        df = pd.DataFrame(normalized)
        csv = df.to_csv(index=False).encode('utf-8')
        st.download_button("Download CSV", data=csv, file_name="complaints.csv", mime="text/csv")

elif page == "LiveChat":
    col1, col2 = st.columns([5, 1])
    with col1:
        st.markdown('<h1 class="gradient-text">Rail Madad AI Assistant</h1>', unsafe_allow_html=True)
    with col2:
        if st.button("Reset Chat 🔄"):
            st.session_state['messages'] = [{"role": "assistant", "content": "Hi👋, How may I help you?"}]
            st.rerun()

    # Bot image in sidebar
    try:
        with st.sidebar:
            st.image("aibot.png", use_container_width=True)
    except Exception:
        pass
    
    # System tip
    st.caption("Tip: Ask 'PNR 1234567890' or 'Train status 22692' for instant lookups.")
    
    for msg in st.session_state['messages']:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

    prompt = st.chat_input("Ask anything about Indian railways...")
    if prompt:
        with st.chat_message("user"):
            st.write(prompt)

        # ----------------- SMART Intent Routing Before LLM -----------------
        import re as _re
        lower_prompt = prompt.lower()
        pnr_match = _re.search(r"\b(\d{10})\b", prompt)
        train_match = _re.search(r"\b(\d{4,6})\b", prompt)

        handled_directly = False
        
        # 1. Direct Tool Usage: 10-digit number -> PNR
        if pnr_match:
            try:
                with st.spinner("Checking PNR..."):
                    pnr_tool = GetPNRStatusTool()
                    pnr_result = pnr_tool._run(pnr_match.group(1))
                st.session_state['messages'].append({"role": "user", "content": prompt})
                with st.chat_message("assistant"):
                    st.write(pnr_result)
                st.session_state['messages'].append({"role": "assistant", "content": pnr_result})
                handled_directly = True
            except Exception as _e:
                pass
        
        # 2. Direct Tool Usage: 4-6 digit number AND train/status keyword
        elif train_match and ('train' in lower_prompt or 'status' in lower_prompt):
            try:
                with st.spinner(f"Checking Status for {train_match.group(1)}..."):
                    t_tool = GetTrainStatusTool()
                    t_result = t_tool._run(train_match.group(1))
                st.session_state['messages'].append({"role": "user", "content": prompt})
                with st.chat_message("assistant"):
                    st.write(t_result)
                st.session_state['messages'].append({"role": "assistant", "content": t_result})
                handled_directly = True
            except Exception as _e:
                pass

        if not handled_directly:
            # 3. OPTIMIZE TOKEN USAGE: Enforce max 2 messages history
            if len(st.session_state['messages']) > 5:
                st.session_state['messages'] = [st.session_state['messages'][0]] + st.session_state['messages'][-2:]
                
            history = st.session_state['messages'][-2:]
            inputs = {'prompt': prompt, 'history': history}

            max_retries = 2
            initial_delay = 3
            response = None
            
            with st.spinner("AI is thinking..."):
                for attempt in range(max_retries + 1):
                    try:
                        # 4. REDUCE LLM CALLS: Use single lightweight flash agent
                        crew = get_chat_flash_crew()
                        response = crew.kickoff(inputs=inputs)
                        break
                    except Exception as e:
                        msg = str(e).lower()
                        if "resource_exhausted" in msg or "ratelimit" in msg or "quota" in msg or "429" in msg:
                            retry_match = _re.search(r"retry in ([\d\.]+)s", msg)
                            delay = float(retry_match.group(1)) if retry_match else initial_delay * (2 ** attempt)
                            
                            if delay > 20:
                                break
                            
                            if attempt < max_retries:
                                st.toast(f"Rate limited. Retrying in {delay:.1f}s...", icon="⚠️")
                                import time as _t
                                _t.sleep(delay)
                                continue
                            
                        # Hide raw errors and fallback
                        response = None
                        break

            # 5. Response formulation
            st.session_state['messages'].append({"role": "user", "content": prompt})
            
            if response is not None and hasattr(response, 'raw') and len(response.raw) > 5:
                with st.chat_message("assistant"):
                    st.write_stream(word_generator(response.raw))
                st.session_state['messages'].append({"role": "assistant", "content": response.raw})
            else:
                # 6. EXACT FALLBACK MATCH
                fallback_msg = "I'm having trouble responding right now. Please try again."
                with st.chat_message("assistant"):
                    st.write(fallback_msg)
                st.session_state['messages'].append({"role": "assistant", "content": fallback_msg})

elif page == "Complaint Lodger":
    st.markdown('<h2 class="gradient-text">File Your Grievance</h2>', unsafe_allow_html=True)

    with st.form(key='complaint_form'):
        train_number = st.text_input('Train Number *')
        date_ = st.date_input('Date *')
        mail = st.text_input('Email *')
        complaint = st.text_area("Grievance Description *").strip()

        submit_button = st.form_submit_button(label='Submit')
        if submit_button:
            st.success("Your complaint has been successfully submitted.")
            if len(complaint) > 0:
                # Trim excessive input to reduce token usage
                trimmed_complaint = complaint[:2000]
                inputs = {"complaint": trimmed_complaint, "departments": departments}

                max_retries = 2
                delay = 8
                result = None
                for attempt in range(max_retries + 1):
                    try:
                        # Use factory function
                        crew = get_main_crew()
                        result = crew.kickoff(inputs=inputs)
                        break
                    except Exception as e:
                        msg = str(e)
                        if "RESOURCE_EXHAUSTED" in msg or "RateLimit" in msg:
                            # Try fallback crew once
                            try:
                                crew_flash = get_flash_crew()
                                result = crew_flash.kickoff(inputs=inputs)
                                break
                            except Exception as e2:
                                msg2 = str(e2)
                                if ("RESOURCE_EXHAUSTED" in msg2 or "RateLimit" in msg2) and attempt < max_retries:
                                    st.info(f"Rate limited. Retrying in {delay}s...")
                                    import time as _t
                                    _t.sleep(delay)
                                    delay *= 2
                                    continue
                                else:
                                    st.error("Complaint processing is temporarily unavailable. Please try again soon.")
                                    st.caption("Details: " + (msg2[:300] + ("..." if len(msg2) > 300 else "")))
                                    result = None
                                    break
                            if attempt < max_retries:
                                st.info(f"Rate limited. Retrying in {delay}s...")
                                import time as _t
                                _t.sleep(delay)
                                delay *= 2
                                continue
                        else:
                            st.error("Could not process your complaint right now.")
                            st.caption("Details: " + (msg[:300] + ("..." if len(msg) > 300 else "")))
                            result = None
                            break

                if result is not None:
                    st.write(result.raw)
                    # Log complaint with generated ID
                    try:
                        # Infer department from LLM response by matching known departments
                        inferred_dept = 'Pending'
                        try:
                            raw_text_lower = str(result.raw).lower()
                            for d in departments.keys():
                                if str(d).lower() in raw_text_lower:
                                    inferred_dept = d
                                    break
                        except Exception:
                            pass

                        # Try to infer issues from LLM response, fallback to simple extractor
                        inferred_issues = simple_extract_issues(trimmed_complaint)
                        log_entry = {
                            'cno': generate_unique_id(),
                            'department': inferred_dept,
                            'train_number': train_number,
                            'date_of_problem': str(date_),
                            'issues': str(inferred_issues),
                            'complaint': trimmed_complaint
                        }
                        logger(log_entry)
                        st.success(f"Saved complaint. Your complaint number is: {log_entry['cno']}")
                    except Exception as _e:
                        st.warning("Could not save complaint to log file.")
                else:
                    # Offline fallback
                    issues = simple_extract_issues(trimmed_complaint)
                    dept = simple_route_department(trimmed_complaint)
                    prio = simple_priority(trimmed_complaint)
                    ack = build_acknowledgement(dept, issues, prio)
                    st.info("AI service currently rate-limited. Generated an offline acknowledgement:")
                    st.write(ack)
                    # Log complaint with derived fields
                    try:
                        cno = generate_unique_id()
                        log_entry = {
                            'cno': cno,
                            'department': dept,
                            'train_number': train_number,
                            'date_of_problem': str(date_),
                            'issues': str(issues),
                            'complaint': trimmed_complaint,
                            'priority': prio
                        }
                        logger(log_entry)
                        st.success(f"Saved complaint. Your complaint number is: {cno}")
                        # Prompt user to view in directory
                        st.caption("You can view this in Complaints Directory. Click Clear Filters if you don't see it.")
                    except Exception as _e:
                        st.warning("Could not save complaint to log file.")
