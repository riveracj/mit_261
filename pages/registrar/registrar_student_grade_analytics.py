# -*- coding: utf-8 -*-
import os
import sys
import pandas as pd
import streamlit as st
from pymongo import MongoClient
import matplotlib.pyplot as plt
from fpdf import FPDF
from io import BytesIO
import base64
from matplotlib.backends.backend_pdf import PdfPages
import io
import numpy as np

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
    page_title="Faculty Student Grade Analytics",
    page_icon="📊",
    layout="wide"
)

# Require registrar authentication
require_auth("registrar")

# Get user info
user_info = get_user_info()

# Header with user info and logout
st.title("📊 Registrar Student Grade Analytics")
st.markdown(f"Welcome, {user_info['data'].get('username', 'Registrar')}!")

# Sidebar with user info and logout
with st.sidebar:
    st.markdown("### Registrar Information")
    st.write(f"**Username:** {user_info['data'].get('username', 'N/A')}")
    st.write(f"**Role:** {user_info['role'].title()}")
    
    if st.button("🚪 Logout", use_container_width=True, key="registrar_analytics_logout"):
        logout_user()
        st.rerun()

st.markdown("""
<style>
    .dataframe .index { display: none !important; }
    .dataframe th:first-child, .dataframe td:first-child { display: none !important; }
    table .index { display: none !important; }
    table th:first-child, table td:first-child { display: none !important; }
    
    .dataframe th:nth-child(2), .dataframe td:nth-child(2) { text-align: center !important; }
    table th:nth-child(2), table td:nth-child(2) { text-align: center !important; }
            
    table th:nth-child(5), table td:nth-child(5) { text-align: center !important; }
    table th:nth-child(6), table td:nth-child(6) { text-align: center !important; }
    
    .dataframe th, table th { 
        background-color: #1976d2 !important; 
        font-weight: bold !important; 
        text-align: center !important;
        padding: 8px !important;
        color: white !important;
    }
    
    .dataframe td, table td { 
        padding: 6px !important; 
        border-bottom: 1px solid #e0e0e0 !important;
    }
            
    #T_6c6a7 { text-align: center !important; }
    

</style>
""", unsafe_allow_html=True)

# Use centralized database connection
from authenticate import get_database_connection
from cached_db_operations import get_all_grades, get_all_students, get_all_subjects, get_all_semesters

@st.cache_data(ttl=300)  # Cache for 5 minutes
def faculty_get_teacher_subjects_with_semester(teacher_name: str):
    pipeline = [
        # Unwind SubjectCodes with index to align with Grades and Teachers
        {
            "$unwind": {
                "path": "$SubjectCodes",
                "includeArrayIndex": "idx"
            }
        },
        # Align Grades and Teachers by index
        {
            "$project": {
                "SubjectCode": "$SubjectCodes",
                "Teacher": { "$arrayElemAt": ["$Teachers", "$idx"] },
                "SemesterID": 1
            }
        },
        # Match documents where the teacher matches
        {
            "$match": {
                "Teacher": { "$regex": teacher_name, "$options": "i" }  # Case-insensitive search
            }
        },
        # Lookup semester info from 'semesters' collection
        {
            "$lookup": {
                "from": "new_semesters",
                "localField": "SemesterID",
                "foreignField": "_id",
                "as": "sem_info"
            }
        },
        { "$unwind": "$sem_info" },
        # Final projection
        {
            "$project": {
                "_id": 0,
                "SubjectCode": 1,
                "Teacher": 1,
                "SchoolYear": "$sem_info.SchoolYear",
                "Semester": "$sem_info.Semester"
            }
        },
        # Optional: Remove duplicates
        {
            "$group": {
                "_id": {
                    "SubjectCode": "$SubjectCode",
                    "Teacher": "$Teacher",
                    "SchoolYear": "$SchoolYear",
                    "Semester": "$Semester"
                }
            }
        },
        # Flatten group output
        {
            "$project": {
                "_id": 0,
                "SubjectCode": "$_id.SubjectCode",
                "Teacher": "$_id.Teacher",
                "SchoolYear": "$_id.SchoolYear",
                "Semester": "$_id.Semester"
            }
        },
        # Optional: sort results
        {
            "$sort": {
                "SchoolYear": 1,
                "Semester": 1,
                "SubjectCode": 1
            }
        }
    ]

    return list(gradesCollection.aggregate(pipeline))

def faculty_get_student_grades_by_subject_teacher(subject_code, teacher_name, semester_id):
    #st.write(f"{subject_code} --- {teacher_name} --- {semester_id}")
    pipeline = [
        {
            "$match": {
                "SubjectCodes": subject_code,
                "Teachers": teacher_name,
                "SemesterID": semester_id


            }
        },
        {
            "$project": {
                "StudentID": 1,
                "SubjectIndex": { "$indexOfArray": ["$SubjectCodes", subject_code] },
                "Grades": 1,
                "Teachers": 1
            }
        },
        {
            "$project": {
                "StudentID": 1,
                "Grade": { "$arrayElemAt": ["$Grades", "$SubjectIndex"] }
            }
        },
        {
            "$lookup": {
                "from": "new_students",
                "localField": "StudentID",
                "foreignField": "_id",
                "as": "student_info"
            }
        },
        {
            "$unwind": "$student_info"
        },
        {
            "$project": {
                "_id": 1,
                "Name": "$student_info.Name",
                "Course" : "$student_info.Course",
                "YearLevel" : "$student_info.YearLevel",
                "Grade": 1
            }
        }
    ]

    results =pd.DataFrame(gradesCollection.aggregate(pipeline))

    # results['Status'] = np.where(results['Grade'] >= 75, 'Pass', 'Fail')

    if "Grade" not in results.columns:
        results["Grade"] = None

    # Convert to numeric (invalid → NaN)
    #results["Grade"] = pd.to_numeric(results["Grade"], errors="coerce")

    conditions = [
        results["Grade"].isna(),             # Grade is NaN / empty
        results["Grade"] >= 75,              # Passing grade
        results["Grade"] < 75                # Failing grade
    ]

    choices = [
        "Missing Grade",
        "Pass",
        "Fail"
    ]

    results["Status"] = np.select(conditions, choices, default="Missing Grade")
    #results["Grade"] = results["Grade"].where(~results["Grade"].isna(), "")

    # results["Grade"] = pd.to_numeric(results["Grade"], errors="coerce")

    # # Format only non-NaN values
    # results["Grade"] = results["Grade"].apply(
    #     lambda x: f"{x:.2f}" if pd.notna(x) else x
    # )

    
    return results

def faculty_highlight_low_grades(val):
    if isinstance(val, (int, float)) and val < 75:
        return 'background-color: tomato;'  # light red
    return ''

def render_bar_graph_grades_count():
    graph1Data = studentList['Grade'].value_counts().reset_index()
    graph1Data.columns = ['Grade', 'count']

    #st.write(graph1Data)
    # Plot the bar chart
    plt.figure(figsize=(8, 4))
    bars = plt.bar(graph1Data['Grade'], graph1Data['count'], color='#1976d2')

    for bar in bars:
        height = bar.get_height()
        plt.text(bar.get_x() + bar.get_width()/2, height + 0.1, str(height),
                ha='center', va='bottom', fontsize=8, fontweight='regular')


    plt.xlabel('Grade')
    plt.ylabel('Frequency')
    plt.title('Grade Distribution for ' + selectedSubject)
    plt.grid(axis='y', linestyle='--', alpha=0.7)
    plt.tight_layout()
    st.pyplot(plt)

def render_bar_graph_passing_count():
    graph2Data = studentList['Status'].value_counts().reset_index()
    graph2Data.columns = ['Status', 'count']

    #st.write(graph1Data)
    # Plot the bar chart
    # Define colors by status
    colors = graph2Data['Status'].map({
        "Pass": "#1976d2",         # green
        "Fail": "red",         # blue
        "Missing Grade": "orange" # red
    })

    plt.figure(figsize=(8, 4))
    bars = plt.bar(graph2Data['Status'], graph2Data['count'], color=colors)

    for bar in bars:
        height = bar.get_height()
        plt.text(bar.get_x() + bar.get_width()/2, height + 0.1, str(height),
                ha='center', va='bottom', fontsize=8, fontweight='regular')

    plt.xlabel('Grade')
    plt.ylabel('Frequency')
    plt.title('Pass vs Fail for ' + selectedSubject)
    plt.grid(axis='y', linestyle='--', alpha=0.7)
    plt.tight_layout()
    st.pyplot(plt)


#######################################
# Main Program
#######################################

# Page Config
st.set_page_config(layout="wide", page_title="Student Grades Analytics")

st.title("Student Grades Analytics")

# Get database connection
db = get_database_connection()
if db is None:
    st.error("❌ Could not connect to database. Please check your connection.")
    st.stop()
# Database collections  
gradesCollection = db["new_grades"]  
studentsCollection = db["new_students"]  
semestersCollection = db["new_semesters"]  


teacher_name = st.text_input("Enter Name of Teacher : ")

if teacher_name:
    with st.spinner("⏳ Fetching teachers subjects..."):
        subjects = faculty_get_teacher_subjects_with_semester(teacher_name)

    #st.write(subjects)

    if not subjects:
        st.warning(f"No subjects found for teacher: {teacher_name}")
    else:
        df = pd.DataFrame(subjects)
        st.success(f"Found {len(df)} subject(s) taught by {teacher_name}")
        
        # Optional: Show as radio box
        subject_list = [
            f"{row['SubjectCode']} ({row['Semester']} - {row['SchoolYear']})"
            for _, row in df.iterrows()
        ]

        # Create a mapping from label to ID or full row
        label_to_row = {
            label: row
            for label, (_, row) in zip(subject_list, df.iterrows())
        }

        selectSubjectName = ""
        selectedSubject = st.radio("Select a subject + semester:", subject_list)

        if selectedSubject:
            st.success(f"You selected: {selectedSubject}")

            #selectSubjectName = label_to_row[selectedSubject].SubjectCode
            selected_row = label_to_row[selectedSubject]
            selectSubjectCode = selected_row.SubjectCode
            selectSemester = selected_row.Semester
            selectSchoolYear = selected_row.SchoolYear

            semester_obj = semestersCollection.find_one({
                "Semester": selectSemester,      # e.g., "1st Semester"
                "SchoolYear": selectSchoolYear   # e.g., "2025-2026"
            })

            if semester_obj:
                semester_id = semester_obj["_id"]
                #st.write(f"Found Semester ID: {semester_id}")
            #else:
                #st.warning(f"No semester found for {selectSemester} - {selectSchoolYear}")
                        
            #st.success(f"Semester = {selectSemester}; Year = {selectSchoolYear  }")
        
        studentList = faculty_get_student_grades_by_subject_teacher(selectSubjectCode, teacher_name, semester_id)

        if studentList.empty:
            st.warning(f"No students found for teacher: {teacher_name} for subject {selectedSubject}")
        else:
            ordered_columns = ['_id', 'Name', 'Course', "YearLevel", 'Grade', 'Status']
            df = studentList[ordered_columns].rename(columns={"_id": "StudentID"})
            df = df.reset_index(drop=True)
            styled_df = df.style.applymap(faculty_highlight_low_grades, subset=['Grade'])

            with st.spinner("⏳ Processing student records..."):
                st.dataframe(styled_df)


            # get summary
            highest_grade = df['Grade'].max()
            lowest_grade = df['Grade'].min()
            mean_grade = df['Grade'].mean()
            median_grade = df['Grade'].median()

            df_summary = pd.DataFrame(columns=["Mean", "Median", "Highest", "Lowest"])
            new_row = pd.DataFrame([{"Mean" : mean_grade, "Median": median_grade, "Highest": highest_grade, "Lowest" : lowest_grade}])

            # Insert at index 0
            df_summary = pd.concat([new_row, df_summary], ignore_index=True)
            styled_df_summary = df_summary.style.format({'Mean': '{:.2f}', 'Median': '{:.2f}', 'Highest': '{:.2f}', 'Lowest': '{:.2f}'})
            st.dataframe(styled_df_summary)


            # result set for graph1
            render_bar_graph_grades_count()
            
            # result set for graph2
            render_bar_graph_passing_count()



