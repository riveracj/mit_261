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
st.set_page_config(layout="wide", page_title="Grade Monitoring")

st.title("🎓 Grade Distribution")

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

# display the controls
col1, col2 = st.columns(2)
with col1:
    teacher_input = st.selectbox("Select Teacher", teachers)
with col2:          
    semester_input = st.selectbox("Select Semester", semesters)

if teacher_input and semester_input:
    # Query Grades collection
    data = list(gradesCollection.find({
        "Teachers": teacher_input,
        "SemesterID": semester_input
    }))

    #st.table(data)

    # Normalize arrays into rows
    records = []
    for doc in data:
        subject_codes = doc.get("SubjectCodes", [])
        grades = doc.get("Grades", [])
        teachers = doc.get("Teachers", [])

        # for i in range(len(subject_codes)):
        #     records.append({
        #         "StudentID": doc.get("StudentID"),
        #         "SubjectCode": subject_codes[i],
        #         "Grade": grades[i] if i < len(grades) else None,
        #         "Teacher": teachers[i] if i < len(teachers) else None,
        #         "SemesterID": doc.get("SemesterID")
        #     })

        for i in range(len(subject_codes)):
            teacher = teachers[i] if i < len(teachers) else None
            if teacher == teacher_input:   # ✅ keep only the selected teacher
                records.append({
                    "StudentID": doc.get("StudentID"),
                    "SubjectCode": subject_codes[i],
                    "Grade": grades[i] if i < len(grades) else None,
                    "Teacher": teacher,
                    "SemesterID": doc.get("SemesterID")
                })
            
    df = pd.DataFrame(records)
    #st.table(df)

    if df.empty:
        st.warning("⚠️ No records found for the selected teacher and semester.")
    else:
        # Optional join with Subjects collection to get Subject Description
        subj_map = {}
        for subj in subjectsCollection.find({}):
            subj_map[subj["_id"]] = subj.get("Description", "")

        #df["Description"] = df["SubjectCodes"].map(subj_map)
        df["SubjectDescription"] = df["SubjectCode"].map(subj_map)

        # Define bins
        bins = [0, 74, 79, 84, 89, 94, 100]
        labels = ["Below 75", "75-79", "80-84", "85-89", "90-94", "95-100"]

        df["GradeRange"] = pd.cut(df["Grade"], bins=bins, labels=labels, include_lowest=True)
        
        # ✅ Mark missing/null grades as "No Grade"
        df["GradeRange"] = df["GradeRange"].cat.add_categories(["No Grade"])
        df["GradeRange"] = df["GradeRange"].fillna("No Grade")

        # Pivot table
        pivot = pd.pivot_table(
            df,
            index=["SubjectCode", "SubjectDescription"],
            columns=["GradeRange"],
            values="StudentID",
            aggfunc="count",
            fill_value=0,
        )

        # Add total
        pivot["Total"] = pivot.sum(axis=1)

        # remove row with zero total
        pivot = pivot[pivot["Total"] > 0]

        # Reorder columns
        # ordered_cols = ["95-100", "90-94", "85-89", "80-84", "75-79", "Below 75", "Total"]
        # pivot = pivot.reindex(columns=ordered_cols)
        ordered_cols = ["95-100", "90-94", "85-89", "80-84", "75-79", "Below 75", "No Grade", "Total"]
        pivot = pivot.reindex(columns=ordered_cols, fill_value=0)

        # Reset index for display
        pivot = pivot.reset_index()

        st.subheader("📑 Grade Distribution per Subject")
        st.dataframe(pivot)

