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
    table th:nth-child(5), table td:nth-child(5) { text-align: center !important; }
    table th:nth-child(6), table td:nth-child(6) { text-align: center !important; }
    table th:nth-child(7), table td:nth-child(7) { text-align: center !important; }
    table th:nth-child(8), table td:nth-child(8) { text-align: center !important; }
    table th:nth-child(9), table td:nth-child(9) { text-align: center !important; color:red; font-weight:bold; }
    table th:nth-child(10), table td:nth-child(10) { text-align: center !important; }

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






#####################################
# Main Program
#####################################

# Page Config
st.set_page_config(layout="wide", page_title="Intervention Candidates List")

st.title("🎓 Intervention Candidates List")

# Get database connection
db = get_database_connection()
if db is None:
    st.error("❌ Could not connect to database. Please check your connection.")
    st.stop()  
subjectsCollection = db["new_subjects"]  
studentsCollection = db["new_students"]  
semestersCollection = db["new_semesters"]  
gradesCollection = db["new_grades"]
    
teachers = gradesCollection.distinct("Teachers")


# -------------------------------
# Input: Teacher name
# -------------------------------
# Extract teacher names (flattened list)
teacher_list = []
for doc in gradesCollection.find({}, {"Teachers": 1}):
    teacher_list.extend(doc.get("Teachers", []))
teacher_list = sorted(set(teacher_list))

teacher_input = st.selectbox("Select Teacher", teacher_list)


if teacher_input:
    # -------------------------------
    # Query Grades for this teacher
    # -------------------------------
    data = list(gradesCollection.find({"Teachers": teacher_input}))

    records = []
    for doc in data:
        student_id = doc.get("StudentID")
        subject_codes = doc.get("SubjectCodes", [])
        grades = doc.get("Grades", [])
        teachers = doc.get("Teachers", [])
        semester = doc.get("SemesterID")

        for i in range(len(subject_codes)):
            if teachers[i] == teacher_input:  # keep only subjects taught by this teacher
                 
                records.append({
                    "StudentID": student_id,
                    "SubjectCode": subject_codes[i],
                    "CurrentGrade": grades[i] if i < len(grades) else None,
                    "Semester": semester
                })

    df = pd.DataFrame(records)

    if df.empty:
        st.warning("⚠️ No student records found for this teacher.")
    else:
        # -------------------------------
        # Map student names
        # -------------------------------
        student_map = {s["_id"]: s.get("Name", "") for s in studentsCollection.find({})}
        df["StudentName"] = df["StudentID"].map(student_map)

        # Map subject descriptions
        subj_map = {s["_id"]: s.get("Description", "") for s in subjectsCollection.find({})}
        df["SubjectDescription"] = df["SubjectCode"].map(subj_map)

        # -------------------------------
        # Risk Flag
        # -------------------------------
        def risk_flag(grade):
            if pd.isna(grade) or grade == "": 
                return "Missing Grade"
            elif grade < 75:
                return "At Risk (<75)"
            else:
                return "Safe"

        df["RiskFlag"] = df["CurrentGrade"].apply(risk_flag)

        # -------------------------------
        # Final table
        # -------------------------------
        result = df[[
            "StudentID", "StudentName", "SubjectCode", "SubjectDescription", "Semester", "CurrentGrade", "RiskFlag"
        ]]

        result_unsafe = result[result["RiskFlag"] != "Safe"]
        st.subheader(f"📑 Student Performance for {teacher_input}")
        st.dataframe(result_unsafe)

        st.info("List only show students and their respective subjects with RiskFlag of At Risk (<75) and Missing Grades. ")
