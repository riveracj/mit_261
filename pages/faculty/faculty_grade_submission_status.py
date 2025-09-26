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
st.set_page_config(layout="wide", page_title="Grade Submission Status")

st.title("🎓 Grade Submission Status")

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

teacher_input = st.selectbox("Select Teacher", teachers)

if teacher_input:
    # -------------------------------
    # Query Grades for selected teacher
    # -------------------------------
    data = list(gradesCollection.find({"Teachers": teacher_input}))

    records = []
    for doc in data:
        student_id = doc.get("StudentID")
        subject_codes = doc.get("SubjectCodes", [])
        grades = doc.get("Grades", [])
        teachers = doc.get("Teachers", [])

        for i in range(len(subject_codes)):
            if teachers[i] == teacher_input:  # Only subjects taught by this teacher
                records.append({
                    "StudentID": student_id,
                    "SubjectCode": subject_codes[i],
                    "Grade": grades[i] if i < len(grades) else None,
                    "SemesterID": doc.get("SemesterID") 
                })

    df = pd.DataFrame(records)

    if df.empty:
        st.warning("⚠️ No student records found for this teacher.")
    else:
        # -------------------------------
        # Map subject descriptions
        # -------------------------------
        subj_map = {s["_id"]: s.get("Description", "") for s in subjectsCollection.find({})}
        df["SubjectDescription"] = df["SubjectCode"].map(subj_map)

        # -------------------------------
        # Submission stats
        # -------------------------------
        #df["Submitted"] = df["Grade"].apply(lambda x: 1 if x is not None else 0)
        df["Submitted"] = df["Grade"].apply(
            lambda x: 1 if pd.notnull(x) and x != "" else 0
        )

        summary = df.groupby(
            ["SemesterID", "SubjectCode", "SubjectDescription"]
        ).agg(
            TotalStudents=("StudentID", "count"),
            SubmittedGrades=("Submitted", "sum")
        ).reset_index()

        summary["NoGrades"] = summary["TotalStudents"] - summary["SubmittedGrades"]

        summary["SubmissionRate (%)"] = (summary["SubmittedGrades"] / summary["TotalStudents"] * 100).round(2)

        # -------------------------------
        # Final table
        # -------------------------------
        # result = summary[[
        #     "SubjectCode", "SubjectDescription", "SemesterID", "SubmittedGrades", "TotalStudents", "SubmissionRate (%)"
        # ]]
        result = summary[[
            "SemesterID", "SubjectCode", "SubjectDescription",
            "SubmittedGrades", "NoGrades", "TotalStudents", "SubmissionRate (%)"
        ]]

        st.subheader(f"📑 Grade Submission Summary for {teacher_input}")
        st.dataframe(result)

        st.info("Page shows list of subjects, under the selected teacher, together with its submission rate. Teacher may need to revisit subjects with high number of no grades or submission rate not reaching 100%.")
