import os
import json
import ast
import streamlit as st
import random
import time 

file_path = 'log_file.json'

def all_logs(dep=None):
    with open(file_path, 'r') as file:
        complaints = json.load(file)
        all_comp = []
        for item in complaints:
            if dep is None or item['department'] in dep:
                all_comp.append(item)
        
        if len(all_comp) == 0:
            st.warning("No complaints found for this department.")
            all_comp = complaints
        return all_comp
    
def logger(log):
    if os.path.exists(file_path):
        with open(file_path, 'r') as file:
            my_list = json.load(file)
    else:
        my_list = []
    my_list.append(log)
    with open(file_path, 'w') as file:
        json.dump(my_list, file, indent=4)

def plotter(train_number=None):
    if os.path.exists(file_path):
        with open(file_path, 'r') as file:
            logs = json.load(file)
        all_issues = []
        for item in logs:
            if train_number is None or item['train_number'] == train_number:
                all_issues += ast.literal_eval(item['issues'])
        if(len(all_issues) == 0):
            for item in logs:
                all_issues += ast.literal_eval(item['issues'])
            st.error("No Trains found.")
        return all_issues
    else:
        return ['Train Delay']
    
def pie_plotter():
    if os.path.exists(file_path):
        with open(file_path, 'r') as file:
            logs = json.load(file)
        departments = [log['department'] for log in logs]
        return departments
    else: 
        return ['Commercial','Medical']
    
def date_plotter():
    if os.path.exists(file_path):
        with open(file_path, 'r') as file:
            logs = json.load(file)
        dates = [log['date_of_problem'] for log in logs]
        return dates
    else: 
        return ['12-09-2024', '14-09-2024']

def generate_unique_id(length=9):
    return ''.join([str(random.randint(0, 9)) for _ in range(length)])

def word_generator(text, delay:float=0.07):
    for word in text.split(): 
        yield word + ' '
        time.sleep(delay)

# ------------------ Offline fallback helpers ------------------
def simple_extract_issues(complaint_text:str):
    text = complaint_text.lower()
    keywords = [
        'clean', 'washroom', 'toilet', 'ac', 'air conditioning', 'delay',
        'late', 'staff', 'behavior', 'food', 'meal', 'ticket', 'refund',
        'theft', 'security', 'robbery', 'medical', 'doctor', 'first aid',
        'coach', 'seat', 'crowd', 'overcharge', 'charging', 'socket'
    ]
    found = sorted({k for k in keywords if k in text})
    # Return at least one generic issue if none found
    return found if len(found) > 0 else ['general complaint']

def simple_route_department(complaint_text:str):
    text = complaint_text.lower()
    mapping = [
        ('medical', ['medical', 'doctor', 'first aid', 'injury', 'health']),
        ('security', ['theft', 'security', 'robbery', 'harassment']),
        ('commercial', ['ticket', 'refund', 'overcharge', 'food', 'meal']),
        ('electrical', ['ac', 'air conditioning', 'charging', 'socket', 'light']),
        ('mechanical', ['coach', 'seat', 'brake', 'wheel']),
        ('traffic', ['delay', 'late', 'schedule']),
        ('engineering', ['track', 'bridge', 'maintenance']),
        ('public relations', ['staff', 'behavior', 'rude']),
    ]
    for dept, keys in mapping:
        if any(k in text for k in keys):
            return dept.title()
    return 'Commercial'

def simple_priority(complaint_text:str):
    text = complaint_text.lower()
    if any(k in text for k in ['bleeding', 'injury', 'medical emergency', 'unsafe', 'robbery', 'assault']):
        return 5
    if any(k in text for k in ['urgent', 'immediately', 'emergency']):
        return 4
    if any(k in text for k in ['ac', 'washroom', 'toilet', 'food', 'theft', 'delay']):
        return 3
    if any(k in text for k in ['unclean', 'dirty', 'crowd']):
        return 2
    return 1

def build_acknowledgement(department:str, issues:list, priority:int):
    issues_line = ', '.join(issues[:5])
    return (
        f"Dear Passenger,\n\n"
        f"Thank you for lodging your complaint. We have routed it to the {department} department. "
        f"Based on your description, the key issues identified are: {issues_line}. "
        f"Your case has been assigned a priority level of {priority} (1 low – 5 high). Our team will review and respond with updates shortly.\n\n"
        f"Regards,\nRail-Madad Support"
    )