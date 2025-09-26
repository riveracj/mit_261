
# -*- coding: utf-8 -*-
import encoding_config  # Global encoding setup
import streamlit as st
import streamlit.components.v1 as components
from typing import Dict, Optional, Tuple
from pymongo import MongoClient
import hashlib
import bcrypt
import sys 

@st.cache_resource
def get_database_connection():
    """Get MongoDB connection with caching"""
    try:
        # Connect to admin database
        uri = "mongodb+srv://admin:admin@cluster0.dzuvnix.mongodb.net/mit261n"
        client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        # Test the connection
        client.admin.command('ping')
        db = client["mit261n"]
        return db
    except Exception as e:
        print(f"Database connection error: {e}")
        return None

def verify_password(password: str, hashed: str) -> bool:
    """Verify password against hash (supports both SHA-256 and bcrypt)"""
    try:
        # Try bcrypt first (for existing users)
        if hashed.startswith('$2b$'):
            return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
        else:
            # Try SHA-256 (for new users)
            return hashlib.sha256(password.encode()).hexdigest() == hashed
    except:
        return False

def authenticate_user_db(username: str, password: str) -> Tuple[bool, Optional[Dict], str]:
    """Authenticate user against database"""
    try:
        db = get_database_connection()
        if db is None:
            return False, None, "Database connection failed"
        
        users_collection = db["users"]
        
        # Find user by username
        user = users_collection.find_one({"username": username})
        
        if not user:
            return False, None, "Invalid username or password"
        
        # Verify password using the appropriate method
        if not verify_password(password, user.get("password", "")):
            return False, None, "Invalid username or password"
        
        # Check if user is active
        if user.get("active") is False:
            return False, None, "Account is inactive"
        
        # Remove password from returned data
        user_data = {
            "username": user["username"],
            "role": user["role"],
            "name": user.get("name", "N/A"),
            "email": user.get("email", "N/A"),
            "active": user.get("active", True)
        }
        
        return True, user_data, "Authentication successful"
        
    except Exception as e:
        return False, None, f"Authentication error: {e}"

def authenticate_student_db(search_term: str) -> Tuple[bool, Optional[Dict], str]:
    """Authenticate student from database"""
    try:
        db = get_database_connection()
        if db is None:
            return False, None, "Database connection failed"
        
        students_collection = db["students"]
        
        # Search by student ID or name
        student = students_collection.find_one({
            "$or": [
                {"StudentID": search_term},
                {"Name": {"$regex": search_term, "$options": "i"}}
            ]
        })
        
        if not student:
            return False, None, "Student not found"
        
        student_data = {
            "student_id": student.get("StudentID", ""),
            "name": student.get("Name", ""),
            "email": student.get("Email", ""),
            "program": student.get("Program", ""),
            "year": student.get("Year", "")
        }
        
        return True, student_data, "Student found"
        
    except Exception as e:
        return False, None, f"Student authentication error: {e}"

def init_session_state():
    """Initialize session state variables for authentication"""
    if 'logged_in' not in st.session_state:
        st.session_state.logged_in = False
    if 'user_role' not in st.session_state:
        st.session_state.user_role = None
    if 'user_data' not in st.session_state:
        st.session_state.user_data = None
    if 'redirect_to' not in st.session_state:
        st.session_state.redirect_to = None

def authenticate_user(username: str, password: str, role: str) -> bool:
    """
    Authenticate user based on username, password, and role using database
    
    Args:
        username: User's username
        password: User's password
        role: User's role (student, faculty, registrar)
    
    Returns:
        bool: True if authentication successful, False otherwise
    """
    try:
        success, user_data, message = authenticate_user_db(username, password)
        if success and user_data and user_data.get("role") == role.lower():
            return True
        return False
    except Exception as e:
        st.error(f"Authentication error: {e}")
        return False

def authenticate_student(search_term: str) -> Optional[Dict]:
    """
    Authenticate student based on Student ID or Name from database
    
    Args:
        search_term: Student ID or Name to search for
    
    Returns:
        Dict: Student data if found, None otherwise
    """
    try:
        success, student_data, message = authenticate_student_db(search_term)
        if success and student_data:
            # Convert to expected format
            return {
                "_id": student_data["student_id"],
                "Name": student_data["name"],
                "Student_ID": student_data["student_number"],
                "Course": student_data["course"]
            }
        return None
    except Exception as e:
        st.error(f"Student authentication error: {e}")
        # Fallback to sample data if database fails
        sample_students = [
            {"_id": "STU001", "Name": "John Doe", "Student_ID": "2024001", "Course": "Computer Science"},
            {"_id": "STU002", "Name": "Jane Smith", "Student_ID": "2024002", "Course": "Information Technology"},
            {"_id": "STU003", "Name": "Mike Johnson", "Student_ID": "2024003", "Course": "Data Science"}
        ]
        
        # Search by Student ID or Name
        for student in sample_students:
            if (search_term.lower() in student.get("Student_ID", "").lower() or 
                search_term.lower() in student.get("Name", "").lower()):
                return student
        
        return None

def login_user(username: str, password: str, role: str) -> Tuple[bool, str]:
    """
    Login user and set session state using database authentication
    
    Args:
        username: User's username
        password: User's password
        role: User's role
    
    Returns:
        Tuple[bool, str]: (success, message)
    """
    try:
        success, user_data, message = authenticate_user_db(username, password)
        if success and user_data and user_data.get("role") == role.lower():
            st.session_state.logged_in = True
            st.session_state.user_role = role.lower()
            st.session_state.user_data = user_data
            return True, message
        else:
            return False, "Invalid credentials or role mismatch. Please try again."
    except Exception as e:
        st.error(f"Login error: {e}")
        # Fallback to old method
        if authenticate_user(username, password, role):
            st.session_state.logged_in = True
            st.session_state.user_role = role.lower()
            st.session_state.user_data = {"username": username, "role": role.lower()}
            return True, f"Welcome, {username}! You are logged in as {role.title()}."
        else:
            return False, "Invalid credentials. Please try again."

def login_student(search_term: str) -> Tuple[bool, str, Optional[Dict]]:
    """
    Login student and set session state using database authentication
    
    Args:
        search_term: Student ID or Name to search for
    
    Returns:
        Tuple[bool, str, Optional[Dict]]: (success, message, student_data)
    """
    try:
        success, student_data, message = authenticate_student_db(search_term)
        if success and student_data:
            # Convert to expected format
            formatted_data = {
                "_id": student_data["student_id"],
                "Name": student_data["name"],
                "Student_ID": student_data["student_number"],
                "Course": student_data["course"]
            }
            st.session_state.logged_in = True
            st.session_state.user_role = "student"
            st.session_state.user_data = formatted_data
            return True, message, formatted_data
        else:
            return False, message, None
    except Exception as e:
        st.error(f"Student login error: {e}")
        # Fallback to old method
        student_data = authenticate_student(search_term)
        if student_data:
            st.session_state.logged_in = True
            st.session_state.user_role = "student"
            st.session_state.user_data = student_data
            return True, f"Welcome, {student_data.get('Name', 'Student')}!", student_data
        else:
            return False, "Student not found. Please check your Student ID or Name and try again.", None

def logout_user():
    """Logout user and clear session state"""
    st.session_state.logged_in = False
    st.session_state.user_role = None
    st.session_state.user_data = None
    st.session_state.redirect_to = None

def redirect_based_on_role():
    """
    Redirect user to appropriate page based on their role
    This function should be called after successful authentication
    """
    if not st.session_state.logged_in:
        return

    user_role = st.session_state.user_role

    # Redirect to appropriate page based on role
    if user_role == "student":
        st.switch_page("pages/student.py")
    elif user_role == "faculty":
        # Faculty will be handled by main.py
        st.rerun()
    elif user_role == "registrar":
        st.switch_page("pages/registrar.py")

def check_authentication_required(required_role: str = None) -> bool:
    """
    Check if user is authenticated and has required role
    
    Args:
        required_role: Required role to access the page (optional)
    
    Returns:
        bool: True if user can access, False otherwise
    """
    if not st.session_state.logged_in:
        return False
    
    if required_role and st.session_state.user_role != required_role:
        return False
    
    return True

def show_login_form(role: str = None):
    """
    Show appropriate login form based on role
    
    Args:
        role: Specific role to show login form for (student, faculty, registrar)
    """
    if role == "student":
        show_student_login_form()
    elif role == "faculty":
        show_faculty_login_form()
    elif role == "registrar":
        show_registrar_login_form()
    else:
        show_general_login_form()

def show_student_login_form():
    """Show student-specific login form"""
    st.markdown("""
    <div style="background: #667eea; padding: 1rem; text-align: center; border-radius: 10px; margin: 1rem 0;">
        <h2 style="color: white; margin: 0; font-size: 1.5rem; font-weight: 600;">👨‍🎓 Student Portal</h2>
    </div>
    """, unsafe_allow_html=True)
    
    with st.form("student_login"):
        search_term = st.text_input(
            "Search Student", 
            placeholder="Enter Student ID or Name",
            label_visibility="collapsed",
            help="Type your Student ID or full name to search"
        )
        
        col1, col2 = st.columns(2)
        with col1:
            login_button = st.form_submit_button("Login", use_container_width=True, type="primary")
        with col2:
            search_button = st.form_submit_button("Search", use_container_width=True)
        
        if login_button or search_button:
            if search_term:
                success, message, student_data = login_student(search_term)
                if success:
                    st.success(message)
                    st.rerun()  # Refresh to trigger redirect
                else:
                    st.error(message)
                    st.info("💡 **Tip**: Try using the Search function to find your exact details.")
            else:
                st.error("Please enter your Student ID or Name.")

def show_faculty_login_form():
    """Show faculty-specific login form"""
    st.markdown("### 👨‍🏫 Faculty Login")
    
    with st.form("faculty_login"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Login")
        
        if submitted:
            success, message = login_user(username, password, "faculty")
            if success:
                st.success(message)
                st.rerun()  # Refresh to trigger redirect
            else:
                st.error(message)
                st.info("Please use your database credentials to login")

def show_registrar_login_form():
    """Show registrar-specific login form"""
    st.markdown("### 🏛️ Registrar Login")
    
    with st.form("registrar_login"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Login")
        
        if submitted:
            success, message = login_user(username, password, "registrar")
            if success:
                st.success(message)
                st.rerun()  # Refresh to trigger redirect
            else:
                st.error(message)
                st.info("Please use your database credentials to login")

def show_general_login_form():
    """Show general login form with role selection"""
    st.markdown("### 🔐 Login")
    
    # Role selection
    role = st.selectbox("Select Role", ["student", "faculty", "registrar"])
    
    if role == "student":
        show_student_login_form()
    elif role == "faculty":
        show_faculty_login_form()
    elif role == "registrar":
        show_registrar_login_form()

def get_user_info() -> Dict:
    """Get current user information"""
    return {
        "logged_in": st.session_state.logged_in,
        "role": st.session_state.user_role,
        "data": st.session_state.user_data
    }

def require_auth(required_role: str = None):
    """
    Decorator-like function to require authentication for a page
    
    Args:
        required_role: Required role to access the page
    """
    if not check_authentication_required(required_role):
        if required_role:
            st.error(f"Access denied. This page requires {required_role} role.")
        else:
            st.error("Access denied. Please login to continue.")
        
        show_login_form(required_role)
        st.stop()

# CSS for login forms
def get_login_css():
    """Return CSS styles for login forms"""
    return """
    <style>
    .login-container {
        max-width: 400px;
        margin: 0 auto;
        padding: 2rem;
        background: white;
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }
    
    .role-selector {
        margin-bottom: 1rem;
    }
    
    .login-button {
        width: 100%;
        margin-top: 1rem;
    }
    
    .error-message {
        color: #e74c3c;
        background: #fdf2f2;
        padding: 0.75rem;
        border-radius: 5px;
        margin: 1rem 0;
    }
    
    .success-message {
        color: #27ae60;
        background: #f0f9f0;
        padding: 0.75rem;
        border-radius: 5px;
        margin: 1rem 0;
    }
    </style>
    """
