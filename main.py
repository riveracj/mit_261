# -*- coding: utf-8 -*-
import encoding_config  # Global encoding setup
import streamlit as st
import sys
import os
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from pymongo import MongoClient
from fpdf import FPDF
from io import BytesIO
import base64
from matplotlib.backends.backend_pdf import PdfPages
import io
from authenticate import init_session_state, check_authentication_required, show_login_form, get_user_info, logout_user

# Initialize session state
init_session_state()

# Page configuration
st.set_page_config(
    page_title="Academic Management System",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS for better styling
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 10px;
        margin-bottom: 2rem;
        text-align: center;
        color: white;
    }
    
    .role-card {
        background: white;
        padding: 1.5rem;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        margin: 1rem 0;
        border-left: 4px solid #667eea;
    }
    
    .role-card:hover {
        box-shadow: 0 4px 8px rgba(0,0,0,0.15);
        transform: translateY(-2px);
        transition: all 0.3s ease;
    }
    
    .login-prompt {
        text-align: center;
        padding: 2rem;
        background: #f8f9fa;
        border-radius: 10px;
        margin: 2rem 0;
    }
</style>
""", unsafe_allow_html=True)

def show_faculty_page():
    """Show faculty page with navigation sidebar"""
    # Get user info
    user_info = get_user_info()
    
    # Faculty page header
    st.title("👨‍🏫 Faculty Dashboard")
    st.markdown(f"Welcome, {user_info['data'].get('username', 'Faculty')}!")
    
    # Sidebar navigation
    with st.sidebar:
        st.markdown("### Faculty Information")
        st.write(f"**Username:** {user_info['data'].get('username', 'N/A')}")
        st.write(f"**Role:** {user_info['role'].title()}")
        
        if st.button("🚪 Logout", use_container_width=True):
            logout_user()
            st.rerun()
        
        st.markdown("---")
        st.markdown("### 📊 Analytics Modules")
        
        # Cache management
        if st.button("🔄 Refresh Data", use_container_width=True, key="refresh_data"):
            from cached_db_operations import clear_all_caches
            clear_all_caches()
            st.success("Data cache cleared! Data will be refreshed on next load.")
            st.rerun()
        
        # Faculty modules navigation
        faculty_modules = [
            ("📈 Student Grade Analytics", "analytics"),
            ("📊 Grade Distribution", "distribution"),
            ("📋 Grade Submission Status", "submission"),
            ("🎯 Intervention Candidates", "intervention"),
            ("📈 Student Progress Tracker", "progress"),
            ("🔥 Subject Difficulty Heatmap", "heatmap"),
            ("🔍 Custom Query Builder", "query")
        ]
        
        # Initialize selected module in session state
        if 'selected_faculty_module' not in st.session_state:
            st.session_state.selected_faculty_module = "analytics"
        
        # Module selection
        for module_name, module_key in faculty_modules:
            if st.button(module_name, use_container_width=True, key=f"module_{module_key}"):
                st.session_state.selected_faculty_module = module_key
                st.rerun()
    
    # Main content area - show selected module
    selected_module = st.session_state.get('selected_faculty_module', 'analytics')
    
    try:
        if selected_module == "analytics":
            load_faculty_module('pages/faculty/faculty_student_grade_analytics.py')
        elif selected_module == "distribution":
            load_faculty_module('pages/faculty/faculty_grade_distribution.py')
        elif selected_module == "submission":
            load_faculty_module('pages/faculty/faculty_grade_submission_status.py')
        elif selected_module == "intervention":
            load_faculty_module('pages/faculty/faculty_intervention_candidates_list.py')
        elif selected_module == "progress":
            load_faculty_module('pages/faculty/faculty_student_progress_tracker.py')
        elif selected_module == "heatmap":
            load_faculty_module('pages/faculty/faculty_subject_difficulty_heatmap.py')
        elif selected_module == "query":
            load_faculty_module('pages/faculty/faculty_custom_query_builder.py')
        else:
            load_faculty_module('pages/faculty/faculty_student_grade_analytics.py')
            
    except Exception as e:
        st.error(f"Error loading faculty module: {e}")
        st.write("Please check the faculty module file.")

def load_faculty_module(module_path):
    """Load and execute a faculty module"""
    import sys
    import os
    
    # Add current directory to path for imports
    current_dir = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, current_dir)
    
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
        
        # Execute the module content directly
        exec(content, exec_globals)
        
    except Exception as e:
        st.error(f"Error loading module {module_path}: {e}")
        st.write("Please check the module file.")

def show_registrar_page():
    """Show registrar page with navigation sidebar"""
    # Get user info
    user_info = get_user_info()
    
    # Registrar page header
    st.title("📋 Registrar Dashboard")
    st.markdown(f"Welcome, {user_info['data'].get('username', 'Registrar')}!")
    
    # Sidebar navigation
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
    
    # Handle faculty analytics modules
    if selected_module.startswith("faculty_"):
        module_key = selected_module.replace("faculty_", "")
        
        if module_key == "analytics":
            load_faculty_module('pages/registrar/registrar_student_grade_analytics.py')
        elif module_key == "distribution":
            load_faculty_module('pages/registrar/registrar_grade_distribution.py')
        elif module_key == "submission":
            load_faculty_module('pages/registrar/registrar_grade_submission_status.py')
        elif module_key == "intervention":
            load_faculty_module('pages/registrar/registrar_intervention_candidates_list.py')
        elif module_key == "progress":
            load_faculty_module('pages/registrar/registrar_student_progress_tracker.py')
        elif module_key == "heatmap":
            load_faculty_module('pages/registrar/registrar_subject_difficulty_heatmap.py')
        elif module_key == "query":
            load_faculty_module('pages/registrar/registrar_custom_query_builder.py')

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

def main():
    """Main application function"""
    
    # Check if user is authenticated and redirect if needed
    if st.session_state.logged_in:
        user_role = st.session_state.user_role
        if user_role == "faculty":
            # Show faculty page content directly with proper sidebar
            show_faculty_page()
            return
        elif user_role == "student":
            # Redirect to student dashboard
            st.switch_page("pages/student/student_dashboard.py")
        elif user_role == "registrar":
            # Show registrar page content directly with proper sidebar
            show_registrar_page()
            return
        else:
            # Invalid role
            st.error("Access denied. Invalid user role.")
            st.session_state.logged_in = False
            st.session_state.user_role = None
            st.session_state.user_data = None
            st.rerun()
    
    # Header
    st.markdown("""
    <div class="main-header">
        <h1>🎓 Academic Management System</h1>
        <p>Comprehensive platform for students, faculty, and administrators</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Show login screen
    show_login_screen()

def show_login_screen():
    """Show login screen with role selection"""
    
    st.markdown("""
    <div class="login-prompt">
        <h2>🔐 Academic Management System</h2>
        <p>Please select your role and login to access the system</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Role selection
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        <div class="role-card">
            <h3>👨‍🎓 Student</h3>
            <p>Access your grades, courses, and academic progress</p>
        </div>
        """, unsafe_allow_html=True)
        
        if st.button("Login as Student", use_container_width=True, key="student_login_btn"):
            st.session_state.selected_role = "student"
            st.rerun()
    
    with col2:
        st.markdown("""
        <div class="role-card">
            <h3>👨‍🏫 Faculty</h3>
            <p>Manage courses, grades, and student analytics</p>
        </div>
        """, unsafe_allow_html=True)
        
        if st.button("Login as Faculty", use_container_width=True, key="faculty_login_btn"):
            st.session_state.selected_role = "faculty"
            st.rerun()
    
    with col3:
        st.markdown("""
        <div class="role-card">
            <h3>📋 Registrar</h3>
            <p>Administrative functions and system management</p>
        </div>
        """, unsafe_allow_html=True)
        
        if st.button("Login as Registrar", use_container_width=True, key="registrar_login_btn"):
            st.session_state.selected_role = "registrar"
            st.rerun()
    
    # Show login form if role is selected
    if hasattr(st.session_state, 'selected_role') and st.session_state.selected_role:
        st.markdown("---")
        show_login_form(st.session_state.selected_role)

if __name__ == "__main__":
    main()
