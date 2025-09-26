# -*- coding: utf-8 -*-
import streamlit as st
import sys
import os
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from pymongo import MongoClient
import matplotlib.pyplot as plt
from fpdf import FPDF
from io import BytesIO
import base64
from matplotlib.backends.backend_pdf import PdfPages
import io

# Global encoding setup
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import encoding_config

# Add parent directory to path to import authenticate
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from authenticate import init_session_state, require_auth, get_user_info, logout_user

# Initialize session state
init_session_state()

# Page configuration
st.set_page_config(
    page_title="Registrar Dashboard",
    page_icon="📋",
    layout="wide"
)

# Require registrar authentication
require_auth("registrar")

# Get user info
user_info = get_user_info()

# Header
st.title("📋 Registrar Dashboard")
st.markdown(f"Welcome, {user_info['data'].get('username', 'Registrar')}!")

# Sidebar with user info and logout
with st.sidebar:
    st.markdown("### Registrar Information")
    st.write(f"**Username:** {user_info['data'].get('username', 'N/A')}")
    st.write(f"**Role:** {user_info['role'].title()}")
    
    if st.button("🚪 Logout", use_container_width=True):
        logout_user()
        st.rerun()
    
    st.markdown("---")
    st.markdown("### 📊 Analytics Modules")
    
    # Cache management
    if st.button("🔄 Refresh Data", use_container_width=True, key="registrar_refresh_data"):
        from cached_db_operations import clear_all_caches
        clear_all_caches()
        st.success("Data cache cleared! Data will be refreshed on next load.")
        st.rerun()
    
    # Faculty analytics modules (same as faculty)
    faculty_modules = [
        ("📈 Student Grade Analytics", "analytics"),
        ("📊 Grade Distribution", "distribution"),
        ("📋 Grade Submission Status", "submission"),
        ("🎯 Intervention Candidates", "intervention"),
        ("📈 Student Progress Tracker", "progress"),
        ("🔥 Subject Difficulty Heatmap", "heatmap"),
        ("🔍 Custom Query Builder", "query")
    ]
    
    st.markdown("---")
    st.markdown("### 🏛️ Administrative Modules")
    
    # Registrar-specific modules
    registrar_modules = [
        ("👥 Student Management", "students"),
        ("📚 Course Management", "courses"),
        ("📊 Enrollment Reports", "enrollment"),
        ("📋 Academic Records", "records"),
        ("⚙️ System Settings", "settings"),
        ("👤 User Management", "users")
    ]
    
    # Initialize selected module in session state
    if 'selected_registrar_module' not in st.session_state:
        st.session_state.selected_registrar_module = "analytics"
    
    # Faculty analytics module selection
    for module_name, module_key in faculty_modules:
        if st.button(module_name, use_container_width=True, key=f"faculty_module_{module_key}"):
            st.session_state.selected_registrar_module = f"faculty_{module_key}"
            st.rerun()
    
    # Registrar module selection
    for module_name, module_key in registrar_modules:
        if st.button(module_name, use_container_width=True, key=f"registrar_module_{module_key}"):
            st.session_state.selected_registrar_module = f"registrar_{module_key}"
            st.rerun()

# Main content area - show selected module
selected_module = st.session_state.get('selected_registrar_module', 'faculty_analytics')

# Import the faculty module loading function
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

def load_faculty_module_for_registrar(module_path):
    """Load and execute a faculty module for registrar"""
    try:
        with open(module_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Create a proper execution context with all required modules
        exec_globals = {
            '__name__': '__main__',
            '__file__': module_path,
            'os': os,
            'sys': sys,
            'st': st,
            'pd': pd,
            'plt': plt,
            'np': np,
            'MongoClient': MongoClient,
            'FPDF': FPDF,
            'BytesIO': BytesIO,
            'base64': base64,
            'PdfPages': PdfPages,
            'io': io
        }
        
        # Execute the module content
        exec(content, exec_globals)
        
    except Exception as e:
        st.error(f"Error loading module {module_path}: {e}")
        st.write("Please check the module file.")

# Handle faculty analytics modules
if selected_module.startswith("faculty_"):
    module_key = selected_module.replace("faculty_", "")
    
    if module_key == "analytics":
        load_faculty_module_for_registrar('pages/faculty/faculty_student_grade_analytics.py')
    elif module_key == "distribution":
        load_faculty_module_for_registrar('pages/faculty/faculty_grade_distribution.py')
    elif module_key == "submission":
        load_faculty_module_for_registrar('pages/faculty/faculty_grade_submission_status.py')
    elif module_key == "intervention":
        load_faculty_module_for_registrar('pages/faculty/faculty_intervention_candidates_list.py')
    elif module_key == "progress":
        load_faculty_module_for_registrar('pages/faculty/faculty_student_progress_tracker.py')
    elif module_key == "heatmap":
        load_faculty_module_for_registrar('pages/faculty/faculty_subject_difficulty_heatmap.py')
    elif module_key == "query":
        load_faculty_module_for_registrar('pages/faculty/faculty_custom_query_builder.py')

# Handle registrar-specific modules
elif selected_module.startswith("registrar_"):
    module_key = selected_module.replace("registrar_", "")
    
    if module_key == "students":
        st.markdown("## 👥 Student Management")
        st.info("Student management functionality will be implemented here.")
        
    elif module_key == "courses":
        st.markdown("## 📚 Course Management")
        st.info("Course management functionality will be implemented here.")
        
    elif module_key == "enrollment":
        st.markdown("## 📊 Enrollment Reports")
        st.info("Enrollment reporting will be implemented here.")
        
    elif module_key == "records":
        st.markdown("## 📋 Academic Records")
        st.info("Academic records management will be implemented here.")
        
    elif module_key == "settings":
        st.markdown("## ⚙️ System Settings")
        st.info("System configuration will be implemented here.")
        
    elif module_key == "users":
        st.markdown("## 👤 User Management")
        st.info("User account management will be implemented here.")

# Footer
st.markdown("---")
st.markdown("*Registrar portal is under development. More features coming soon!*")
