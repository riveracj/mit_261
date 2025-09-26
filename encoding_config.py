# -*- coding: utf-8 -*-
"""
Global encoding configuration for Windows charmap issues
"""

import sys
import os

def setup_encoding():
    """Setup UTF-8 encoding for Windows systems"""
    if sys.platform.startswith('win'):
        try:
            # Set environment variable for UTF-8
            os.environ['PYTHONIOENCODING'] = 'utf-8'
            
            # Set default encoding
            if hasattr(sys, 'setdefaultencoding'):
                sys.setdefaultencoding('utf-8')
                
            # Configure stdout/stderr for UTF-8 with error handling
            import io
            try:
                if hasattr(sys.stdout, 'buffer'):
                    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
                if hasattr(sys.stderr, 'buffer'):
                    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
            except (AttributeError, OSError):
                # If buffer access fails, try alternative approach
                pass
                
        except Exception as e:
            # If encoding setup fails, continue without it
            pass

# Auto-setup when imported
setup_encoding()
