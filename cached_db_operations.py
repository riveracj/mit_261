# -*- coding: utf-8 -*-
"""
Cached database operations for improved performance
"""
import streamlit as st
import pandas as pd
from typing import List, Dict, Any, Optional
from authenticate import get_database_connection

@st.cache_data(ttl=300)  # Cache for 5 minutes
def get_all_students() -> List[Dict[str, Any]]:
    """Get all students with caching"""
    db = get_database_connection()
    if db is None:
        return []
    
    students_collection = db["new_students"]
    return list(students_collection.find({}))

@st.cache_data(ttl=300)  # Cache for 5 minutes
def get_all_subjects() -> List[Dict[str, Any]]:
    """Get all subjects with caching"""
    db = get_database_connection()
    if db is None:
        return []
    
    subjects_collection = db["new_subjects"]
    return list(subjects_collection.find({}))

@st.cache_data(ttl=300)  # Cache for 5 minutes
def get_all_semesters() -> List[Dict[str, Any]]:
    """Get all semesters with caching"""
    db = get_database_connection()
    if db is None:
        return []
    
    semesters_collection = db["new_semesters"]
    return list(semesters_collection.find({}))

@st.cache_data(ttl=180)  # Cache for 3 minutes (grades change more frequently)
def get_all_grades() -> List[Dict[str, Any]]:
    """Get all grades with caching"""
    db = get_database_connection()
    if db is None:
        return []
    
    grades_collection = db["new_grades"]
    return list(grades_collection.find({}))

@st.cache_data(ttl=300)  # Cache for 5 minutes
def get_grades_by_teacher(teacher_name: str) -> List[Dict[str, Any]]:
    """Get grades filtered by teacher with caching"""
    db = get_database_connection()
    if db is None:
        return []
    
    grades_collection = db["new_grades"]
    return list(grades_collection.find({"TeacherName": teacher_name}))

@st.cache_data(ttl=300)  # Cache for 5 minutes
def get_grades_by_student(student_name: str) -> List[Dict[str, Any]]:
    """Get grades filtered by student with caching"""
    db = get_database_connection()
    if db is None:
        return []
    
    grades_collection = db["new_grades"]
    return list(grades_collection.find({"StudentName": student_name}))

@st.cache_data(ttl=300)  # Cache for 5 minutes
def get_grades_by_subject(subject_code: str) -> List[Dict[str, Any]]:
    """Get grades filtered by subject with caching"""
    db = get_database_connection()
    if db is None:
        return []
    
    grades_collection = db["new_grades"]
    return list(grades_collection.find({"SubjectCode": subject_code}))

@st.cache_data(ttl=300)  # Cache for 5 minutes
def get_grades_by_semester(semester: str) -> List[Dict[str, Any]]:
    """Get grades filtered by semester with caching"""
    db = get_database_connection()
    if db is None:
        return []
    
    grades_collection = db["new_grades"]
    return list(grades_collection.find({"Semester": semester}))

@st.cache_data(ttl=300)  # Cache for 5 minutes
def get_teacher_subjects(teacher_name: str) -> List[Dict[str, Any]]:
    """Get subjects taught by a specific teacher with caching"""
    db = get_database_connection()
    if db is None:
        return []
    
    subjects_collection = db["new_subjects"]
    return list(subjects_collection.find({"TeacherName": teacher_name}))

@st.cache_data(ttl=300)  # Cache for 5 minutes
def get_student_grades_summary(student_name: str) -> Dict[str, Any]:
    """Get student grades summary with caching"""
    db = get_database_connection()
    if db is None:
        return {}
    
    grades_collection = db["new_grades"]
    pipeline = [
        {"$match": {"StudentName": student_name}},
        {
            "$group": {
                "_id": None,
                "total_grades": {"$sum": 1},
                "average_grade": {"$avg": "$Grade"},
                "max_grade": {"$max": "$Grade"},
                "min_grade": {"$min": "$Grade"},
                "subjects": {"$addToSet": "$SubjectCode"}
            }
        }
    ]
    
    result = list(grades_collection.aggregate(pipeline))
    return result[0] if result else {}

@st.cache_data(ttl=300)  # Cache for 5 minutes
def get_subject_difficulty_analysis() -> Dict[str, Any]:
    """Get subject difficulty analysis with caching"""
    db = get_database_connection()
    if db is None:
        return {}
    
    grades_collection = db["new_grades"]
    pipeline = [
        {
            "$group": {
                "_id": "$SubjectCode",
                "average_grade": {"$avg": "$Grade"},
                "total_students": {"$sum": 1},
                "pass_rate": {
                    "$avg": {
                        "$cond": [{"$gte": ["$Grade", 75]}, 1, 0]
                    }
                }
            }
        },
        {
            "$sort": {"average_grade": 1}  # Sort by difficulty (lowest average first)
        }
    ]
    
    result = list(grades_collection.aggregate(pipeline))
    return {"subjects": result}

@st.cache_data(ttl=300)  # Cache for 5 minutes
def get_grade_distribution() -> Dict[str, Any]:
    """Get grade distribution statistics with caching"""
    db = get_database_connection()
    if db is None:
        return {}
    
    grades_collection = db["new_grades"]
    pipeline = [
        {
            "$group": {
                "_id": None,
                "total_grades": {"$sum": 1},
                "average_grade": {"$avg": "$Grade"},
                "grade_ranges": {
                    "$push": {
                        "$switch": {
                            "branches": [
                                {"case": {"$lt": ["$Grade", 60]}, "then": "F"},
                                {"case": {"$lt": ["$Grade", 70]}, "then": "D"},
                                {"case": {"$lt": ["$Grade", 80]}, "then": "C"},
                                {"case": {"$lt": ["$Grade", 90]}, "then": "B"},
                                {"case": {"$gte": ["$Grade", 90]}, "then": "A"}
                            ],
                            "default": "Unknown"
                        }
                    }
                }
            }
        }
    ]
    
    result = list(grades_collection.aggregate(pipeline))
    if result:
        grade_counts = {}
        for grade in result[0]["grade_ranges"]:
            grade_counts[grade] = grade_counts.get(grade, 0) + 1
        
        return {
            "total_grades": result[0]["total_grades"],
            "average_grade": result[0]["average_grade"],
            "grade_distribution": grade_counts
        }
    
    return {}

def clear_all_caches():
    """Clear all cached data"""
    st.cache_data.clear()
    st.cache_resource.clear()

def clear_grades_cache():
    """Clear only grades-related cache"""
    # Note: Streamlit doesn't provide granular cache clearing
    # This would require restarting the app or using a different caching strategy
    st.cache_data.clear()
