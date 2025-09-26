#!/usr/bin/env python3
"""
Script to retrieve and display all users from the database
"""

import sys
import os
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure

def get_database_connection():
    """Get MongoDB connection"""
    try:
        # Try multiple connection strings
        connection_strings = [
            "mongodb+srv://admin:admin@cluster0.dzuvnix.mongodb.net/mit261n",
            "mongodb+srv://admin:admin@cluster0.dzuvnix.mongodb.net/myDatabase"
        ]
        
        for uri in connection_strings:
            try:
                if uri:
                    client = MongoClient(uri, serverSelectionTimeoutMS=5000)
                    # Test the connection
                    client.admin.command('ping')
                    db = client["mit261n"]
                    return db
            except Exception as e:
                print(f"Connection failed with URI: {uri[:50]}... Error: {str(e)[:100]}")
                continue
        
        print("All database connection attempts failed")
        return None
        
    except Exception as e:
        print(f"Database connection error: {e}")
        return None

def retrieve_all_users():
    """Retrieve all users from the users collection"""
    print("🔍 Retrieving Users from Database")
    print("=" * 50)
    
    # Connect to database
    db = get_database_connection()
    if db is None:
        print("❌ Failed to connect to database")
        return
    
    print("✅ Database connection successful")
    
    try:
        # Get users collection
        users_collection = db["users"]
        
        # Count total users
        total_users = users_collection.count_documents({})
        print(f"\n📊 Total users in database: {total_users}")
        
        if total_users == 0:
            print("ℹ️ No users found in the database")
            return
        
        # Retrieve all users
        users = list(users_collection.find())
        
        print(f"\n👥 Users in Database:")
        print("-" * 50)
        
        for i, user in enumerate(users, 1):
            print(f"\n{i}. User ID: {user.get('_id')}")
            print(f"   Username: {user.get('username', 'N/A')}")
            print(f"   Role: {user.get('role', 'N/A')}")
            print(f"   Name: {user.get('name', 'N/A')}")
            print(f"   Email: {user.get('email', 'N/A')}")
            print(f"   Active: {user.get('active', 'N/A')}")
            print(f"   Password Hash: {user.get('password', 'N/A')[:20]}..." if user.get('password') else "   Password: Not set")
        
        # Group by role
        print(f"\n📈 Users by Role:")
        print("-" * 30)
        
        role_counts = {}
        for user in users:
            role = user.get('role', 'unknown')
            role_counts[role] = role_counts.get(role, 0) + 1
        
        for role, count in role_counts.items():
            print(f"   {role.title()}: {count}")
        
        # Show active vs inactive
        active_count = sum(1 for user in users if user.get('active', False))
        inactive_count = total_users - active_count
        
        print(f"\n🔐 Account Status:")
        print("-" * 20)
        print(f"   Active: {active_count}")
        print(f"   Inactive: {inactive_count}")
        
        return users
        
    except Exception as e:
        print(f"❌ Error retrieving users: {e}")
        return None

def retrieve_users_by_role(role):
    """Retrieve users by specific role"""
    print(f"\n🔍 Retrieving {role.title()} Users")
    print("=" * 40)
    
    db = get_database_connection()
    if db is None:
        print("❌ Failed to connect to database")
        return
    
    try:
        users_collection = db["users"]
        users = list(users_collection.find({"role": role}))
        
        if not users:
            print(f"ℹ️ No {role} users found")
            return
        
        print(f"📊 Found {len(users)} {role} user(s):")
        print("-" * 30)
        
        for i, user in enumerate(users, 1):
            print(f"{i}. {user.get('username', 'N/A')} - {user.get('name', 'N/A')}")
            print(f"   Email: {user.get('email', 'N/A')}")
            print(f"   Active: {user.get('active', 'N/A')}")
        
        return users
        
    except Exception as e:
        print(f"❌ Error retrieving {role} users: {e}")
        return None

def main():
    """Main function"""
    print("🗄️ Database Users Retrieval Tool")
    print("=" * 50)
    
    # Retrieve all users
    users = retrieve_all_users()
    
    if users:
        # Show specific role users
        print("\n" + "="*50)
        retrieve_users_by_role("registrar")
        retrieve_users_by_role("faculty")
        retrieve_users_by_role("student")
        
        # Show database info
        print(f"\n📋 Database Information:")
        print("-" * 25)
        db = get_database_connection()
        if db is not None:
            collections = db.list_collection_names()
            print(f"   Collections: {', '.join(collections)}")
            
            # Show users collection stats
            users_collection = db["users"]
            print(f"   Users collection size: {users_collection.estimated_document_count()} documents")

if __name__ == "__main__":
    main()
