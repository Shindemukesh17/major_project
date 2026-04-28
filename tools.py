from crewai.tools import BaseTool
from datetime import date
import http.client
import json
import requests
import wikipediaapi
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
import os
import streamlit as st
from typing import Dict, Any


# Small HTTP helper with retries/backoff
def _request_json(url: str, headers: Dict[str, str], params: Dict[str, Any], retries: int = 2, timeout: int = 20) -> Dict[str, Any]:
    backoff = 4
    for attempt in range(retries + 1):
        try:
            resp = requests.get(url, headers=headers, params=params, timeout=timeout)
            if resp.status_code == 200:
                return resp.json()
            if resp.status_code == 429:
                return {"rate_limited": True}
        except Exception:
            pass
        if attempt < retries:
            try:
                import time as _t
                _t.sleep(backoff)
                backoff *= 2
            except Exception:
                pass
    return {}


def fetch_live_train_status_dict(train_number: str) -> dict:
    """Fetch train info + live running status and return as a structured dict for UI rendering."""
    import os, streamlit as st
    from datetime import date

    train_number = str(train_number).strip()
    today = date.today()
    formatted_date = today.strftime("%Y%m%d")

    rapid_key = st.secrets.get('api_keys', {}).get('RAPID_API_KEY') or os.getenv('RAPID_API_KEY', '')
    if not rapid_key:
        return {"error": "API key not configured. Please set RAPID_API_KEY."}

    headers = {
        "x-rapidapi-key": rapid_key,
        "x-rapidapi-host": "indian-railway-irctc.p.rapidapi.com",
        "x-rapid-api": "rapid-api-database"
    }

    def _safe_dict(val):
        if isinstance(val, dict):
            return val
        if isinstance(val, list) and len(val) > 0:
            for item in val:
                if isinstance(item, dict):
                    return item
        return {}

    # ---------- 1. Fetch Train Info ----------
    train_info = {}
    try:
        info_url = f"https://indian-railway-irctc.p.rapidapi.com/api/trains-search/v1/train/{train_number}"
        info_params = {"isH5": "true", "client": "web"}
        info_data = _request_json(info_url, headers, info_params)
        if isinstance(info_data, dict):
            body = info_data.get('body') or info_data.get('data') or info_data
            train_info = _safe_dict(body)
        elif isinstance(info_data, list):
            train_info = _safe_dict(info_data)
    except Exception:
        pass

    # ---------- 2. Fetch Live Running Status ----------
    live_status = {}
    try:
        status_url = "https://indian-railway-irctc.p.rapidapi.com/api/trains/v1/train/status"
        status_params = {
            "departure_date": formatted_date,
            "isH5": "true",
            "client": "web",
            "train_number": train_number,
        }
        status_data = _request_json(status_url, headers, status_params)
        if isinstance(status_data, dict):
            body = status_data.get('body') or status_data.get('data') or status_data
            live_status = _safe_dict(body)
        elif isinstance(status_data, list):
            live_status = _safe_dict(status_data)
    except Exception:
        pass

    # ---------- 3. Build structured result ----------
    result = {"train_number": train_number, "found": False}

    train_name = (train_info.get('train_name') or train_info.get('trainName') or
                  live_status.get('train_name') or live_status.get('trainName') or '')
    source = (train_info.get('source') or train_info.get('from') or
              train_info.get('from_station_name') or train_info.get('source_stn_name') or '')
    dest = (train_info.get('destination') or train_info.get('to') or
            train_info.get('to_station_name') or train_info.get('dstn_stn_name') or '')
    dep_time = train_info.get('departure_time') or train_info.get('from_std') or train_info.get('dep_time') or ''
    arr_time = train_info.get('arrival_time') or train_info.get('to_sta') or train_info.get('arr_time') or ''
    run_days = train_info.get('run_days') or train_info.get('running_days') or train_info.get('runDays') or ''
    if isinstance(run_days, list):
        run_days = ', '.join(str(d) for d in run_days)
    train_type = train_info.get('train_type') or train_info.get('type') or ''
    classes = train_info.get('classes') or train_info.get('class_type') or ''
    if isinstance(classes, list):
        classes = ', '.join(str(c) for c in classes)
    duration = train_info.get('duration') or train_info.get('travel_time') or ''

    # Live status fields
    status_msg = (live_status.get('train_status_message') or live_status.get('current_status') or
                  live_status.get('position') or '')
    current_stn = live_status.get('current_station_name') or live_status.get('station_name') or ''
    delay = live_status.get('delay') or live_status.get('late_mins') or ''
    last_updated = live_status.get('updated_time') or live_status.get('lastUpdated') or ''

    # Station list from live status (if available)
    stations = live_status.get('stations') or live_status.get('route') or []

    if train_name or source or dest or status_msg or current_stn:
        result["found"] = True

    result.update({
        "train_name": train_name,
        "source": source,
        "destination": dest,
        "departure_time": dep_time,
        "arrival_time": arr_time,
        "run_days": run_days,
        "train_type": train_type,
        "classes": classes,
        "duration": duration,
        "status_message": status_msg,
        "current_station": current_stn,
        "delay": str(delay) if delay else '',
        "last_updated": last_updated,
        "stations": stations if isinstance(stations, list) else [],
    })

    return result


# ✅ 1. Tool: Get Current Date
class GetCurrentDateTool(BaseTool):
    name: str = "get_current_date"
    description: str = "Fetch the current date in DD/MM/YYYY format."

    def _run(self, query: str = "") -> str:
        today = date.today()
        return today.strftime("%d/%m/%Y")

    async def _arun(self, query: str = "") -> str:
        return self._run(query)


# ✅ 2. Tool: Get Train Info & Live Status
class GetTrainStatusTool(BaseTool):
    name: str = "get_train_status"
    description: str = "Fetch train details (name, route, schedule) and real-time live status using Indian Railway API."

    def _run(self, train_number: str) -> str:
        train_number = str(train_number).strip()
        today = date.today()
        formatted_date = today.strftime("%Y%m%d")

        rapid_key = st.secrets.get('api_keys', {}).get('RAPID_API_KEY') or os.getenv('RAPID_API_KEY', '')
        if not rapid_key:
            return "Train status service not configured. Please set RAPID_API_KEY."
        headers = {
            "x-rapidapi-key": rapid_key,
            "x-rapidapi-host": "indian-railway-irctc.p.rapidapi.com",
            "x-rapid-api": "rapid-api-database"
        }

        # Helper: safely extract a dict from API response (may be list, dict, or None)
        def _safe_dict(val):
            if isinstance(val, dict):
                return val
            if isinstance(val, list) and len(val) > 0:
                # Return first dict element from the list
                for item in val:
                    if isinstance(item, dict):
                        return item
            return {}

        # ---------- 1. Fetch Train Info (name, route, schedule) ----------
        train_info = {}
        try:
            info_url = f"https://indian-railway-irctc.p.rapidapi.com/api/trains-search/v1/train/{train_number}"
            info_params = {"isH5": "true", "client": "web"}
            info_data = _request_json(info_url, headers, info_params)
            if isinstance(info_data, dict):
                body = info_data.get('body') or info_data.get('data') or info_data
                train_info = _safe_dict(body)
            elif isinstance(info_data, list):
                train_info = _safe_dict(info_data)
        except Exception:
            pass

        # ---------- 2. Fetch Live Status ----------
        live_status = {}
        try:
            status_url = "https://indian-railway-irctc.p.rapidapi.com/api/trains/v1/train/status"
            status_params = {
                "departure_date": formatted_date,
                "isH5": "true",
                "client": "web",
                "train_number": train_number,
            }
            status_data = _request_json(status_url, headers, status_params)
            if isinstance(status_data, dict):
                body = status_data.get('body') or status_data.get('data') or status_data
                live_status = _safe_dict(body)
            elif isinstance(status_data, list):
                live_status = _safe_dict(status_data)
        except Exception:
            pass

        # ---------- 3. Build Rich Response ----------
        parts = []

        # Train Name & Number
        train_name = (train_info.get('train_name') or train_info.get('trainName') or
                      live_status.get('train_name') or live_status.get('trainName') or '')
        if train_name:
            parts.append(f"🚆 **{train_name}** ({train_number})")
        else:
            parts.append(f"🚆 **Train {train_number}**")

        # Source → Destination
        source = (train_info.get('source') or train_info.get('from') or
                  train_info.get('from_station_name') or train_info.get('source_stn_name') or '')
        dest = (train_info.get('destination') or train_info.get('to') or
                train_info.get('to_station_name') or train_info.get('dstn_stn_name') or '')
        if source and dest:
            parts.append(f"📍 Route: **{source}** → **{dest}**")

        # Departure & Arrival Time
        dep_time = train_info.get('departure_time') or train_info.get('from_std') or train_info.get('dep_time') or ''
        arr_time = train_info.get('arrival_time') or train_info.get('to_sta') or train_info.get('arr_time') or ''
        if dep_time or arr_time:
            time_str = f"🕐 Departure: **{dep_time}**" if dep_time else ""
            if arr_time:
                time_str += f" | Arrival: **{arr_time}**"
            parts.append(time_str)

        # Days of running
        run_days = (train_info.get('run_days') or train_info.get('running_days') or
                    train_info.get('runDays') or '')
        if isinstance(run_days, list):
            run_days = ', '.join(str(d) for d in run_days)
        if run_days:
            parts.append(f"📅 Runs on: **{run_days}**")

        # Train type / classes
        train_type = train_info.get('train_type') or train_info.get('type') or ''
        classes = train_info.get('classes') or train_info.get('class_type') or ''
        if isinstance(classes, list):
            classes = ', '.join(str(c) for c in classes)
        if train_type:
            parts.append(f"🏷️ Type: **{train_type}**")
        if classes:
            parts.append(f"💺 Classes: **{classes}**")

        # Duration
        duration = train_info.get('duration') or train_info.get('travel_time') or ''
        if duration:
            parts.append(f"⏱️ Duration: **{duration}**")

        # Live Status
        status_msg = (live_status.get('train_status_message') or live_status.get('current_status') or
                      live_status.get('position') or '')
        current_stn = (live_status.get('current_station_name') or live_status.get('station_name') or '')
        delay = live_status.get('delay') or live_status.get('late_mins') or ''

        if status_msg or current_stn or delay:
            parts.append("")  # blank line separator
            parts.append("**📡 Live Status:**")
            if status_msg:
                parts.append(f"  • {status_msg}")
            if current_stn:
                parts.append(f"  • Current Station: **{current_stn}**")
            if delay:
                parts.append(f"  • Delay: **{delay} min**")
        elif not train_info:
            # Neither info nor status found
            return f"❌ No information found for Train **{train_number}**. Please verify the train number."

        return "\n".join(parts) if parts else f"No details available for Train {train_number}."

    async def _arun(self, train_number: str) -> str:
        return self._run(train_number)


# ✅ 3. Tool: Wikipedia Search
class WikipediaTool(BaseTool):
    name: str = "wikipedia_search"
    description: str = "Fetch the summary of a Wikipedia page."

    def _run(self, page_title: str) -> str:
        wiki = wikipediaapi.Wikipedia("en")
        page = wiki.page(page_title)
        return page.summary if page.exists() else "Page not found."

    async def _arun(self, page_title: str) -> str:
        return self._run(page_title)


# ✅ 4. Tool: Internet Search
class SearchInternetTool(BaseTool):
    name: str = "internet_search"
    description: str = "Search the internet using Serper API and return top 5 results."

    def _run(self, query: str) -> str:
        url = "https://google.serper.dev/search"
        payload = {"q": query, "num": 5, "gl": "in"}
        headers = {
            "X-API-KEY": "f20945f6f014c9be3893e683a3590a3e3176ab4e",
            "content-type": "application/json"
        }
        response = requests.post(url, headers=headers, json=payload)
        data = response.json()
        if "organic" not in data:
            return "No results found or API error."
        results = data["organic"]
        return "\n".join(f"{r['title']}: {r['snippet']}" for r in results[:5])

    async def _arun(self, query: str) -> str:
        return self._run(query)


# ✅ 5. Tool: Department Contact
class DepartmentContactTool(BaseTool):
    name: str = "department_contact"
    description: str = "Retrieve contact information for a railway department."

    def _run(self, department_name: str) -> str:
        contacts = {
            "Customer Service": "customer.service@railways.com",
            "Technical Support": "tech.support@railways.com",
            "Maintenance": "maintenance@railways.com"
        }
        return contacts.get(department_name, "Department not found.")

    async def _arun(self, department_name: str) -> str:
        return self._run(department_name)


# ✅ 6. Tool: PNR Status
class GetPNRStatusTool(BaseTool):
    name: str = "get_pnr_status"
    description: str = "Fetch PNR status: train, boarding, reservation status, and chart status."

    def _run(self, pnr_number: str) -> str:
        pnr = str(pnr_number).strip()
        if not pnr.isdigit() or len(pnr) != 10:
            return "Invalid PNR. Please provide a 10-digit numeric PNR."

        # Primary endpoint
        url = "https://indian-railway-irctc.p.rapidapi.com/api/v1/pnr-status"
        rapid_key = st.secrets.get('api_keys', {}).get('RAPID_API_KEY') or os.getenv('RAPID_API_KEY', '')
        if not rapid_key:
            return "PNR service not configured. Please set RAPID_API_KEY in secrets or environment."
        headers = {
            "x-rapidapi-key": rapid_key,
            "x-rapidapi-host": "indian-railway-irctc.p.rapidapi.com"
        }
        data = {}
        try:
            resp = requests.get(url, headers=headers, params={"pnrNumber": pnr}, timeout=20)
            if resp.status_code == 200:
                data = resp.json()
            elif resp.status_code == 429:
                return "PNR service rate limited. Please wait a minute and try again."
            else:
                data = {}
        except Exception:
            data = {}

        # Fallback endpoint if primary shape fails
        if not isinstance(data, dict) or not data:
            try:
                alt_url = "https://indian-railway-irctc.p.rapidapi.com/api/v1/getPNRStatus"
                resp2 = requests.get(alt_url, headers=headers, params={"pnr_number": pnr}, timeout=20)
                if resp2.status_code == 200:
                    data = resp2.json()
                elif resp2.status_code == 429:
                    return "PNR service rate limited. Please wait a minute and try again."
            except Exception:
                pass

        body = data.get('body', {}) if isinstance(data, dict) else {}
        if not body and isinstance(data, dict):
            if data.get('status') is True and data.get('data'):
                body = data['data']
            elif data.get('pnrStatus'):
                body = data['pnrStatus']
        if not body:
            return "PNR not found or API error. Please verify the PNR."

        train = body.get('train_number', '')
        train_name = body.get('train_name', '')
        doj = body.get('date_of_journey', '')
        from_st = body.get('from', '') or body.get('boarding_station', '')
        to_st = body.get('to', '') or body.get('reservation_upto', '')
        cls = body.get('class', '') or body.get('class_name', '')
        chart = body.get('chart_status', '')

        passengers = body.get('passenger_status', []) or body.get('passengerList', []) or body.get('passengers', [])
        if isinstance(passengers, list) and len(passengers) > 0:
            p0 = passengers[0]
            current = p0.get('current_status', p0.get('currentStatus', ''))
            booking = p0.get('booking_status', p0.get('bookingStatus', ''))
        else:
            current = booking = ''

        summary = [
            f"Train: {train} {train_name}",
            f"Journey: {from_st} → {to_st} on {doj}",
            f"Class: {cls} | Chart: {chart}",
        ]
        if booking or current:
            summary.append(f"Status: {current or 'NA'} (Booked: {booking or 'NA'})")
        return " | ".join([s for s in summary if s])

    async def _arun(self, pnr_number: str) -> str:
        return self._run(pnr_number)
