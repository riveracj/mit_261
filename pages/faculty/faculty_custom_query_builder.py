# -*- coding: utf-8 -*-
import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import encoding_config  # Global encoding setup

import streamlit as st
import pandas as pd
from pymongo import MongoClient
from dotenv import load_dotenv
from pymongo.errors import ConnectionFailure
import matplotlib.pyplot as plt
import numpy as np

st.markdown("""
<style>
    .dataframe .index { display: none !important; }
    .dataframe th:first-child, .dataframe td:first-child { display: none !important; }
    table .index { display: none !important; }
    table th:first-child, table td:first-child { display: none !important; }
    
    .dataframe th:nth-child(2), .dataframe td:nth-child(2) { text-align: center !important; }
    
    table th:nth-child(2), table td:nth-child(2) { text-align: center !important; }
    table th:nth-child(3), table td:nth-child(3) { text-align: left !important; }
    table th:nth-child(4), table td:nth-child(4) { text-align: center !important; }
    table th:nth-child(5), table td:nth-child(5) { text-align: left !important; }
    table th:nth-child(6), table td:nth-child(6) { text-align: left !important; }
    table th:nth-child(7), table td:nth-child(7) { text-align: center !important; }
    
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
            
</style>
""", unsafe_allow_html=True)


# Use centralized database connection
from authenticate import get_database_connection
from cached_db_operations import get_all_grades, get_all_students, get_all_subjects, get_all_semesters

# Get database connection
db = get_database_connection()
if db is None:
    st.error("❌ Could not connect to database. Please check your connection.")
    st.stop()

subjectsCollection = db["new_subjects"]  
studentsCollection = db["new_students"]  
semestersCollection = db["new_semesters"]  
gradesCollection = db["new_grades"]
    
# Checkboxes for filters
filter_subject = st.checkbox("Filter by SubjectCode")
filter_teacher = st.checkbox("Filter by TeacherName")
filter_student = st.checkbox("Filter by StudentName")

query = {}

# Input fields depending on selected filters
if filter_subject:
    subject_code = st.text_input("Enter Subject Code")
    if subject_code:
        #query["SubjectCodes"] = subject_code
        query["SubjectCodes"] = {"$in": [subject_code]}

if filter_teacher:
    teacher_name = st.text_input("Enter Teacher Name")
    if teacher_name:
        query["Teachers"] = teacher_name

if filter_student:
    student_name = st.text_input("Enter Student Name")
    if student_name:
        student_doc = studentsCollection.find_one({"Name": {"$regex": student_name, "$options": "i"}})
        if student_doc:
            query["StudentID"] = student_doc["_id"]
        else:
            st.warning("⚠️ No student found with that name.")

# -----------------------------
# Query Execution
# -----------------------------
if st.button("🔍 Search", key="faculty_query_search"):
    
    with st.spinner("⏳ Fetching records..."):
        data = list(gradesCollection.find(query))
    records = []

    with st.spinner("⏳ Building table to display data. One moment please..."):
        for doc in data:
            student_id = doc.get("StudentID")
            subject_codes = doc.get("SubjectCodes", [])
            grades = doc.get("Grades", [])
            teachers = doc.get("Teachers", [])
            semester_id = doc.get("SemesterID")   

            # lookup student name
            student_doc = studentsCollection.find_one({"_id": student_id})
            student_name = student_doc["Name"] if student_doc else "Unknown"

            # CASE 1: Both SubjectCode + Teacher filter applied
            if filter_subject and subject_code and filter_teacher and teacher_name:
                for i, subj_code in enumerate(subject_codes):
                    teacher = teachers[i] if i < len(teachers) else None
                    if subj_code == subject_code and teacher == teacher_name:
                        grade = grades[i] if i < len(grades) else None
                        subj_doc = subjectsCollection.find_one({"_id": subj_code})
                        subj_desc = subj_doc["Description"] if subj_doc else "Unknown"

                        records.append({
                            "StudentID": student_id,
                            "StudentName": student_name,
                            "SubjectCode": subj_code,
                            "SubjectDescription": subj_desc,
                            "Teacher": teacher,
                            "Grade": grade,
                            "SemesterID": semester_id
                        })

            # CASE 2: Only Subject filter applied
            elif filter_subject and subject_code:
                if subject_code in subject_codes:
                    idx = subject_codes.index(subject_code)
                    grade = grades[idx] if idx < len(grades) else None
                    teacher = teachers[idx] if idx < len(teachers) else None
                    subj_doc = subjectsCollection.find_one({"_id": subject_code})
                    subj_desc = subj_doc["Description"] if subj_doc else "Unknown"

                    records.append({
                        "StudentID": student_id,
                        "StudentName": student_name,
                        "SubjectCode": subject_code,
                        "SubjectDescription": subj_desc,
                        "Teacher": teacher,
                        "Grade": grade,
                        "SemesterID": semester_id
                    })

            # CASE 3: Only Teacher filter applied
            elif filter_teacher and teacher_name:
                for i, teacher in enumerate(teachers):
                    if teacher == teacher_name:
                        subj_code = subject_codes[i] if i < len(subject_codes) else None
                        grade = grades[i] if i < len(grades) else None
                        subj_doc = subjectsCollection.find_one({"_id": subj_code})
                        subj_desc = subj_doc["Description"] if subj_doc else "Unknown"

                        records.append({
                            "StudentID": student_id,
                            "StudentName": student_name,
                            "SubjectCode": subj_code,
                            "SubjectDescription": subj_desc,
                            "Teacher": teacher,
                            "Grade": grade,
                            "SemesterID": semester_id
                        })

            # CASE 4: No subject/teacher filter → show all
            else:
                for i, subj_code in enumerate(subject_codes):
                    grade = grades[i] if i < len(grades) else None
                    teacher = teachers[i] if i < len(teachers) else None
                    subj_doc = subjectsCollection.find_one({"_id": subj_code})
                    subj_desc = subj_doc["Description"] if subj_doc else "Unknown"

                    records.append({
                        "StudentID": student_id,
                        "StudentName": student_name,
                        "SubjectCode": subj_code,
                        "SubjectDescription": subj_desc,
                        "Teacher": teacher,
                        "Grade": grade,
                        "SemesterID": semester_id
                    })

                    
        df = pd.DataFrame(records)

        if df.empty:
            st.warning("⚠️ No records found.")
        else:
            st.dataframe(df)