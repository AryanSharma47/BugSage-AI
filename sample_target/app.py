"""
Sample Target — Flask Login Application
Contains intentional bugs for BugSage AI to detect and fix.
BUG: Signup button doesn't work because button type is "button" instead of "submit"
"""
from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)

# Simple in-memory user database
USERS_DB = {
    "admin": "admin123",
    "alice": "alice456",
    "bob": "bob789",
}

# HTML template with BUGGY signup button
LOGIN_HTML_BUGGY = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Authentication Portal</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { 
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; 
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            display: flex;
            justify-content: center;
            align-items: center;
            height: 100vh;
            color: #333;
        }
        .card { 
            background: white;
            padding: 2rem;
            border-radius: 12px;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
            width: 100%;
            max-width: 400px;
            border: 1px solid rgba(0, 0, 0, 0.1);
        }
        h2 { 
            margin-top: 0;
            color: #667eea;
            text-align: center;
            margin-bottom: 1.5rem;
            font-size: 1.8rem;
        }
        .tabs { 
            display: flex;
            margin-bottom: 1.5rem;
            border-bottom: 2px solid #e0e0e0;
        }
        .tab { 
            flex: 1;
            text-align: center;
            padding: 0.75rem;
            cursor: pointer;
            color: #999;
            font-weight: 500;
            transition: all 0.3s;
            border-bottom: 3px solid transparent;
            margin-bottom: -2px;
        }
        .tab.active { 
            color: #667eea;
            border-bottom-color: #667eea;
        }
        .form-section { 
            display: none;
        }
        .form-section.active { 
            display: block;
        }
        input { 
            width: 100%;
            padding: 0.75rem;
            margin: 0.75rem 0;
            border: 1px solid #e0e0e0;
            border-radius: 6px;
            font-size: 0.95rem;
            transition: border-color 0.2s;
        }
        input:focus { 
            outline: none;
            border-color: #667eea;
            box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
        }
        button { 
            width: 100%;
            padding: 0.75rem;
            background: #667eea;
            color: white;
            border: none;
            border-radius: 6px;
            font-weight: 600;
            cursor: pointer;
            margin-top: 1rem;
            transition: background 0.2s;
            font-size: 1rem;
        }
        button:hover { 
            background: #5568d3;
        }
        button:active { 
            transform: scale(0.98);
        }
        #message { 
            text-align: center;
            margin-top: 1rem;
            font-size: 0.9rem;
            padding: 0.75rem;
            border-radius: 6px;
            display: none;
        }
        #message.success { 
            display: block;
            background: #d4edda;
            color: #155724;
            border: 1px solid #c3e6cb;
        }
        #message.error { 
            display: block;
            background: #f8d7da;
            color: #721c24;
            border: 1px solid #f5c6cb;
        }
        .form-group { margin-bottom: 1rem; }
        .form-group label { 
            display: block;
            margin-bottom: 0.5rem;
            font-weight: 500;
            color: #333;
        }
    </style>
</head>
<body>
    <div class="card">
        <h2>🔐 Auth Portal</h2>
        
        <div class="tabs">
            <div class="tab active" onclick="switchTab('login')">Login</div>
            <div class="tab" onclick="switchTab('signup')">Sign Up</div>
        </div>

        <!-- Login Form -->
        <div id="login-form" class="form-section active">
            <form action="/login" method="POST" id="login-form-element">
                <div class="form-group">
                    <label for="login-username">Username</label>
                    <input type="text" id="login-username" name="username" placeholder="Enter username" required>
                </div>
                <div class="form-group">
                    <label for="login-password">Password</label>
                    <input type="password" id="login-password" name="password" placeholder="Enter password" required>
                </div>
                <button type="button">Sign In</button>
            </form>
        </div>

        <!-- Sign Up Form -->
        <div id="signup-form" class="form-section">
            <form action="/signup" method="POST" id="signup-form-element">
                <div class="form-group">
                    <label for="signup-username">Username</label>
                    <input type="text" id="signup-username" name="username" placeholder="Choose username" required>
                </div>
                <div class="form-group">
                    <label for="signup-password">Password</label>
                    <input type="password" id="signup-password" name="password" placeholder="Choose password" required>
                </div>
                <!-- BUG: This button is type="button" instead of type="submit" -->
                <!-- Because it's type="button", clicking it does NOT submit the form -->
                <!-- The signup request never reaches the server, so signup fails -->
                <button type="button" id="signup-btn">Create Account</button>
            </form>
        </div>

        <div id="message"></div>
    </div>

    <script>
        function switchTab(tab) {
            // Hide all form sections
            document.querySelectorAll('.form-section').forEach(s => s.classList.remove('active'));
            // Remove active class from all tabs
            document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
            
            // Show selected form
            document.getElementById(tab + '-form').classList.add('active');
            // Add active class to clicked tab
            event.target.classList.add('active');
            
            // Clear message
            document.getElementById('message').innerHTML = '';
            document.getElementById('message').className = '';
        }

        // Handle form submissions
        document.getElementById('login-form-element').addEventListener('submit', async (e) => {
            e.preventDefault();
            const formData = new FormData(e.target);
            const response = await fetch('/login', {
                method: 'POST',
                body: formData
            });
            const data = await response.json();
            const msgDiv = document.getElementById('message');
            if (response.ok) {
                msgDiv.className = 'success';
                msgDiv.innerHTML = '✅ ' + data.message;
            } else {
                msgDiv.className = 'error';
                msgDiv.innerHTML = '❌ ' + data.message;
            }
        });

        document.getElementById('signup-form-element').addEventListener('submit', async (e) => {
            e.preventDefault();
            const formData = new FormData(e.target);
            const response = await fetch('/signup', {
                method: 'POST',
                body: formData
            });
            const data = await response.json();
            const msgDiv = document.getElementById('message');
            if (response.ok) {
                msgDiv.className = 'success';
                msgDiv.innerHTML = '✅ ' + data.message;
            } else {
                msgDiv.className = 'error';
                msgDiv.innerHTML = '❌ ' + data.message;
            }
        });
    </script>
</body>
</html>
"""


@app.route('/')
def index():
    """Render the authentication page."""
    return render_template_string(LOGIN_HTML_BUGGY)


@app.route('/login', methods=['POST'])
def login():
    """Handle user login request.
    
    BUG CONTEXT: This endpoint works fine.
    The bug is in the frontend HTML - signup button doesn't submit.
    When pipeline analyzes code, it will find the HTML button bug.
    """
    username = request.form.get('username')
    password = request.form.get('password')
    
    if not username or not password:
        return jsonify({
            "status": "error",
            "message": "Username and password are required"
        }), 400
    
    # Check credentials
    if username in USERS_DB and USERS_DB[username] == password:
        return jsonify({
            "status": "success",
            "message": f"Welcome back, {username}! 🎉"
        }), 200
    
    return jsonify({
        "status": "error",
        "message": "Invalid username or password"
    }), 401


@app.route('/signup', methods=['POST'])
def signup():
    """Handle user registration request.
    
    BUG CONTEXT: This endpoint works fine too.
    The bug is that this endpoint is never called because the signup button
    has type="button" instead of type="submit", so form never submits.
    """
    username = request.form.get('username')
    password = request.form.get('password')
    
    if not username or not password:
        return jsonify({
            "status": "error",
            "message": "Username and password are required"
        }), 400
    
    # Check if user already exists
    if username in USERS_DB:
        return jsonify({
            "status": "error",
            "message": "Username already exists"
        }), 409
    
    # Add new user
    USERS_DB[username] = password
    return jsonify({
        "status": "success",
        "message": f"Account created successfully, {username}! ✅"
    }), 201


if __name__ == '__main__':
    app.run(port=5000, debug=True)
