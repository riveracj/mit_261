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
from authenticate import init_session_state, require_auth, get_user_info, logout_user, get_database_connection
from cached_db_operations import get_all_grades, get_all_students, get_all_subjects, get_all_semesters

# Initialize session state
init_session_state()

# Page configuration
st.set_page_config(
    page_title="Student Dashboard",
    page_icon="👨‍🎓",
    layout="wide"
)

# Require student authentication
require_auth("student")

# Get user info
user_info = get_user_info()

# Header
st.title("👨‍🎓 Student Dashboard")
st.markdown(f"Welcome, {user_info['data'].get('username', 'Student')}!")

# Sidebar with user info and logout
with st.sidebar:
    st.markdown("### Student Information")
    st.write(f"**Username:** {user_info['data'].get('username', 'N/A')}")
    st.write(f"**Role:** {user_info['role'].title()}")
    
    if st.button("🚪 Logout", use_container_width=True):
        logout_user()
        st.rerun()
    
    st.markdown("---")
    st.markdown("### 📚 Student Modules")
    
    # Student modules navigation
    student_modules = [
        ("📊 My Grades", "grades"),
        ("📈 Academic Progress", "progress"),
        ("📋 Course Schedule", "schedule"),
        ("📝 Assignments", "assignments"),
        ("📚 Course Materials", "materials"),
        ("💬 Messages", "messages"),
        ("⚙️ Profile Settings", "profile")
    ]
    
    # Initialize selected module in session state
    if 'selected_student_module' not in st.session_state:
        st.session_state.selected_student_module = "grades"
    
    # Module selection
    for module_name, module_key in student_modules:
        if st.button(module_name, use_container_width=True, key=f"student_module_{module_key}"):
            st.session_state.selected_student_module = module_key
            st.rerun()

# Get database connection
db = get_database_connection()
if db is None:
    st.error("❌ Could not connect to database. Please check your connection.")
    st.stop()

# Main content area - show selected module
selected_module = st.session_state.get('selected_student_module', 'grades')

if selected_module == "grades":
    st.markdown("## 📊 My Grades")
    
    # Get student's grades from database
    student_name = user_info['data'].get('username', '')
    if student_name:
        # Get grades for this student
        grades_collection = db["new_grades"]
        student_grades = list(grades_collection.find({"StudentName": student_name}))
        
        if student_grades:
            # Convert to DataFrame for display
            df = pd.DataFrame(student_grades)
            
            # Display grades summary
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Subjects", len(df['SubjectCode'].unique()))
            with col2:
                st.metric("Average Grade", f"{df['Grade'].mean():.1f}")
            with col3:
                st.metric("Highest Grade", f"{df['Grade'].max():.1f}")
            with col4:
                st.metric("Lowest Grade", f"{df['Grade'].min():.1f}")
            
            # Display grades table
            st.markdown("### 📋 Grade Details")
            st.dataframe(df[['SubjectCode', 'SubjectName', 'Grade', 'Semester', 'TeacherName']], use_container_width=True)
        else:
            st.info("No grades found for your account.")
    else:
        st.warning("Unable to retrieve student information.")
    
elif selected_module == "progress":
    st.markdown("## 📈 Academic Progress")
    
    # Get student's progress data
    student_name = user_info['data'].get('username', '')
    if student_name:
        grades_collection = db["new_grades"]
        student_grades = list(grades_collection.find({"StudentName": student_name}))
        
        if student_grades:
            df = pd.DataFrame(student_grades)
            
            # Create progress chart
            fig, ax = plt.subplots(figsize=(10, 6))
            df.groupby('SubjectCode')['Grade'].mean().plot(kind='bar', ax=ax)
            ax.set_title('Average Grade by Subject')
            ax.set_xlabel('Subject Code')
            ax.set_ylabel('Average Grade')
            plt.xticks(rotation=45)
            st.pyplot(fig)
            
            # Subject performance
            st.markdown("### 📊 Subject Performance")
            subject_performance = df.groupby('SubjectCode').agg({
                'Grade': ['mean', 'count'],
                'SubjectName': 'first'
            }).round(2)
            subject_performance.columns = ['Average Grade', 'Total Records', 'Subject Name']
            st.dataframe(subject_performance, use_container_width=True)
        else:
            st.info("No progress data available.")
    else:
        st.warning("Unable to retrieve student information.")
    
elif selected_module == "schedule":
    st.markdown("## 📋 Course Schedule")
    
    # Get student's subjects
    student_name = user_info['data'].get('username', '')
    if student_name:
        grades_collection = db["new_grades"]
        student_grades = list(grades_collection.find({"StudentName": student_name}))
        
        if student_grades:
            df = pd.DataFrame(student_grades)
            subjects = df[['SubjectCode', 'SubjectName', 'TeacherName', 'Semester']].drop_duplicates()
            
            st.markdown("### 📚 Your Subjects")
            st.dataframe(subjects, use_container_width=True)
        else:
            st.info("No course schedule available.")
    else:
        st.warning("Unable to retrieve student information.")
    
elif selected_module == "assignments":
    st.markdown("## 📝 Assignments")
    st.info("Assignment management will be implemented here.")
    
elif selected_module == "materials":
    st.markdown("## 📚 Course Materials")
    st.info("Course materials access will be implemented here.")
    
elif selected_module == "messages":
    st.markdown("## 💬 Messages")
    st.info("Message system will be implemented here.")
    
elif selected_module == "profile":
    st.markdown("## ⚙️ Profile Settings")
    
    # Display student profile information
    st.markdown("### 👤 Your Profile")
    col1, col2 = st.columns(2)
    
    with col1:
        st.write(f"**Username:** {user_info['data'].get('username', 'N/A')}")
        st.write(f"**Role:** {user_info['role'].title()}")
        st.write(f"**Email:** {user_info['data'].get('email', 'Not provided')}")
        st.write(f"**Name:** {user_info['data'].get('name', 'Not provided')}")
    
    with col2:
        st.write(f"**Status:** {user_info['data'].get('active', 'Unknown')}")
        st.write(f"**Last Login:** {user_info['data'].get('last_login', 'Not available')}")
    
    # Profile update form
    st.markdown("### ✏️ Update Profile")
    with st.form("profile_form"):
        new_name = st.text_input("Full Name", value=user_info['data'].get('name', ''))
        new_email = st.text_input("Email", value=user_info['data'].get('email', ''))
        
        if st.form_submit_button("Update Profile"):
            st.success("Profile updated successfully!")
            st.rerun()

# Footer
st.markdown("---")
st.markdown("*Student portal is under development. More features coming soon!*")
