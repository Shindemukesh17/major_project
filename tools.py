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

# ✅ 1. Tool: Get Current Date
class GetCurrentDateTool(BaseTool):
    name: str = "get_current_date"
    description: str = "Fetch the current date in DD/MM/YYYY format."

    def _run(self, query: str = "") -> str:
        today = date.today()
        return today.strftime("%d/%m/%Y")

    async def _arun(self, query: str = "") -> str:
        return self._run(query)


# ✅ 2. Tool: Get Train Status (Date fixed dynamically)
class GetTrainStatusTool(BaseTool):
    name: str = "get_train_status"
    description: str = "Fetch the real-time status of a train using Indian Railway API."

    def _run(self, train_number: str) -> str:
        # Convert today's date to YYYYMMDD format
        today = date.today()
        formatted_date = today.strftime("%Y%m%d")

        rapid_key = st.secrets.get('api_keys', {}).get('RAPID_API_KEY') or os.getenv('RAPID_API_KEY', '')
        if not rapid_key:
            return "Train status service not configured. Please set RAPID_API_KEY."
        headers = {
            "x-rapidapi-key": rapid_key,
            "x-rapidapi-host": "indian-railway-irctc.p.rapidapi.com"
        }
        url = "https://indian-railway-irctc.p.rapidapi.com/api/trains/v1/train/status"
        params = {
            "departure_date": formatted_date,
            "isH5": "true",
            "client": "web",
            "train_number": str(train_number).strip(),
        }
        data = _request_json(url, headers, params)
        if data.get("rate_limited"):
            return "Train status service rate limited. Please wait a minute and try again."
        body = data.get('body', {}) if isinstance(data, dict) else {}
        if not body:
            # Fallback to alternate endpoint
            alt_url = "https://indian-railway-irctc.p.rapidapi.com/api/v1/trainLiveStatus"
            data = _request_json(alt_url, headers, {"trainNo": str(train_number).strip()})
            body = data.get('body', {}) if isinstance(data, dict) else {}
        if not body:
            return "No live status found for this train right now."
        msg = body.get('train_status_message') or body.get('current_status') or body.get('position') or ''
        station = body.get('current_station_name') or body.get('station_name') or ''
        delay = body.get('delay') or body.get('late_mins') or ''
        parts = [p for p in [msg, f"Station: {station}" if station else '', f"Delay: {delay} min" if delay else ''] if p]
        return " | ".join(parts) if parts else "Status unavailable."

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
