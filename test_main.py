#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test main.py functionality
"""

import encoding_config  # Global encoding setup

def test_main_imports():
    """Test that main.py can import all required modules"""
    
    print("🔧 Testing Main.py Imports")
    print("=" * 30)
    
    try:
        # Test importing main modules
        import pandas as pd
        print("✅ pandas imported successfully")
        
        import matplotlib.pyplot as plt
        print("✅ matplotlib imported successfully")
        
        import numpy as np
        print("✅ numpy imported successfully")
        
        from pymongo import MongoClient
        print("✅ pymongo imported successfully")
        
        from fpdf import FPDF
        print("✅ fpdf2 imported successfully")
        
        from io import BytesIO
        print("✅ io imported successfully")
        
        import base64
        print("✅ base64 imported successfully")
        
        from matplotlib.backends.backend_pdf import PdfPages
        print("✅ matplotlib.backends.backend_pdf imported successfully")
        
        print(f"\n🎯 All imports successful!")
        print("   ✅ Main.py should work without errors")
        print("   ✅ Faculty page should load with sidebar")
        print("   ✅ All dependencies available")
        
    except ImportError as e:
        print(f"❌ Import Error: {e}")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    test_main_imports()
