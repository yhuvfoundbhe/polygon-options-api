
#!/usr/bin/env python3

"""
Main entry point for the Options Trading Scanner application.
This file serves as the entry point that imports and runs the Flask app.
"""

if __name__ == '__main__':
    from app import app
    import os
    from config import Config
    
    # Get port from environment or default to 5000
    port = int(os.environ.get('PORT', 5000))
    
    # Run the Flask application
    print(f"Starting Options Trading Scanner on port {port}")
    app.run(host='0.0.0.0', port=port, debug=Config.DEBUG)
