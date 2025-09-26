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
st.set_page_config(layout="wide", page_title="Subject Difficulty Heatmap")

st.title("🎓 Subject Difficulty Heatmap")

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

    # Normalize arrays
    records = []
    for doc in data:
        subject_codes = doc.get("SubjectCodes", [])
        grades = doc.get("Grades", [])
        teachers = doc.get("Teachers", [])
        for i in range(len(subject_codes)):
            if teachers[i] == teacher_input:  # Only include this teacher’s subjects
                records.append({
                    "StudentID": doc.get("StudentID"),
                    "CourseCode": subject_codes[i],
                    "Grade": grades[i] if i < len(grades) else None,
                })

    df = pd.DataFrame(records)

    if df.empty:
        st.warning("⚠️ No records found for this teacher.")
    else:
        # -------------------------------
        # Map course descriptions
        # -------------------------------
        subj_map = {s["_id"]: s.get("Description", "") for s in subjectsCollection.find({})}
        df["CourseDescription"] = df["CourseCode"].map(subj_map)

        # -------------------------------
        # Fail / Dropout Calculation
        # -------------------------------
        df["Success"] = df["Grade"].apply(lambda x: 1 if (x is not None and x >= 75) else 0)
        df["Fail"] = df["Grade"].apply(lambda x: 1 if (x is not None and x < 75) else 0)
        #df["Dropout"] = df["Grade"].apply(lambda x: 1 if x is None else 0)
        #df["Dropout"] = df["Grade"].apply(lambda g: sum(pd.isnull(x) for x in g)).sum()
        df["Dropout"] = df["Success"] - df["Fail"]

        summary = df.groupby(["CourseCode", "CourseDescription"]).agg(
            total=("StudentID", "count"),
            success=("Success", "sum"),
            fail=("Fail", "sum"),
            dropout=("Dropout", "sum")
        ).reset_index()

        summary["Success Rate (%)"] = (summary["success"] / summary["total"] * 100).round(2)
        summary["Fail Rate (%)"] = (summary["fail"] / summary["total"] * 100).round(2)
        summary["Dropout Rate (%)"] = (summary["dropout"] / summary["total"] * 100).round(2)

        # -------------------------------
        # Difficulty Level classification
        # -------------------------------
        def classify_difficulty(rate):
            if rate >= 40:
                return "Very Hard"
            elif rate >= 25:
                return "Hard"
            elif rate >= 10:
                return "Moderate"
            else:
                return "Easy"

        summary["Difficulty Level"] = summary["Fail Rate (%)"].apply(classify_difficulty)

        # -------------------------------
        # Final Table
        # -------------------------------
        result = summary[[
            "CourseCode", "CourseDescription", "Success Rate (%)",  "Fail Rate (%)", "Dropout Rate (%)", "Difficulty Level"
        ]]

        st.subheader(f"📑 Performance Summary for {teacher_input}")
        st.table(result)

        st.info("Difficulty Level is determined through the Fail Rate. If less than 10, then Easy, if 10-24 thn Moderate, if 25-39 then Hard, if 40 above then it is Difficult")