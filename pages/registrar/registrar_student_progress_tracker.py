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
st.set_page_config(layout="wide", page_title="Student Progress Tracker")

st.title("🎓 Student Progress Tracker")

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
semesters = gradesCollection.distinct("SemesterID")


# Input filters
filter_type = st.radio("Filter by:", ["Subject", "Course", "YearLevel"])

if filter_type == "Subject":
    subjects = subjectsCollection.distinct("Description")
    selected_value = st.selectbox("Select Subject", subjects)

elif filter_type == "Course":
    courses = studentsCollection.distinct("Course")
    selected_value = st.selectbox("Select Course", courses)

else:  # YearLevel
    years = studentsCollection.distinct("YearLevel")
    selected_value = st.selectbox("Select Year Level", years)



if selected_value:
    # Build student filter if Course or YearLevel
    student_filter = {}
    if filter_type == "Course":
        student_filter["Course"] = selected_value
    elif filter_type == "YearLevel":
        student_filter["YearLevel"] = selected_value

    student_map = {s["_id"]: s for s in studentsCollection.find(student_filter)}

    # Query Grades
    if filter_type == "Subject":
        subj_doc = subjectsCollection.find_one({"Description": selected_value})
        subject_code = subj_doc["_id"] if subj_doc else None
        if subject_code:
            data = list(gradesCollection.find({"SubjectCodes": subject_code}))
        else:
            data = []
    else:
        data = list(gradesCollection.find({"StudentID": {"$in": list(student_map.keys())}}))

    # Normalize arrays
    records = []
    for doc in data:
        subject_codes = doc.get("SubjectCodes", [])
        grades = doc.get("Grades", [])
        for i in range(len(subject_codes)):
            records.append({
                "StudentID": doc.get("StudentID"),
                "SubjectCode": subject_codes[i],
                "Grade": grades[i] if i < len(grades) else None,
                "SemesterID": doc.get("SemesterID")
            })

    df = pd.DataFrame(records)

    if df.empty:
        st.warning("⚠️ No records found.")
    else:
        # --------------------------
        # PROCESS DATA
        # --------------------------
        # Compute average grade per student per semester
        avg_per_sem = df.groupby(["StudentID", "SemesterID"])["Grade"].mean().reset_index()

        # Pivot: one row per student, semesters as columns
        pivot = avg_per_sem.pivot(index="StudentID", columns="SemesterID", values="Grade").reset_index()

        # Merge with student names
        pivot["Name"] = pivot["StudentID"].map(lambda x: student_map.get(x, {}).get("Name", "Unknown"))

        # Compute trend (compare first vs last semester grade)
        trends = []
        for _, row in pivot.iterrows():
            grades_series = row.drop(["StudentID", "Name"]).dropna()
            if len(grades_series) >= 2:
                first = grades_series.iloc[0]
                last = grades_series.iloc[-1]
                if last > first:
                    trends.append("↑ Improving")
                elif last < first:
                    trends.append("↓ Declining")
                else:
                    trends.append("→ Stable")
            else:
                trends.append("–")
        pivot["Overall Trend"] = trends

        # Move Name next to StudentID
        cols = ["StudentID", "Name"] + [c for c in pivot.columns if c not in ["StudentID", "Name", "Overall Trend"]] + ["Overall Trend"]
        result = pivot[cols]

        # --------------------------
        # DISPLAY
        # --------------------------
        st.subheader("📑 Student Grade Trends by Semester")
        st.dataframe(result)