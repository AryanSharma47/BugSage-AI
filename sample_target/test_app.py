"""
Test suite for login authentication app.
Tests the login and signup functionality.
"""
import pytest
from app import app


@pytest.fixture
def client():
    """Create a test client for the Flask app."""
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


def test_index_page_loads(client):
    """Test that the index page loads successfully."""
    response = client.get('/')
    assert response.status_code == 200
    assert 'Auth Portal' in response.data.decode()


def test_login_success(client):
    """Test successful login with correct credentials."""
    response = client.post('/login', data={
        'username': 'admin',
        'password': 'admin123'
    })
    assert response.status_code == 200
    assert 'Welcome back' in response.json['message']


def test_login_invalid_password(client):
    """Test login with wrong password returns 401."""
    response = client.post('/login', data={
        'username': 'admin',
        'password': 'wrongpassword'
    })
    assert response.status_code == 401
    assert 'Invalid username or password' in response.json['message']


def test_login_nonexistent_user(client):
    """Test login with non-existent user returns 401."""
    response = client.post('/login', data={
        'username': 'nonexistent',
        'password': 'anypassword'
    })
    assert response.status_code == 401


def test_login_missing_credentials(client):
    """Test login with missing credentials returns 400."""
    response = client.post('/login', data={})
    assert response.status_code == 400
    assert 'required' in response.json['message']


def test_login_missing_username(client):
    """Test login with missing username returns 400."""
    response = client.post('/login', data={'password': 'test123'})
    assert response.status_code == 400


def test_login_missing_password(client):
    """Test login with missing password returns 400."""
    response = client.post('/login', data={'username': 'admin'})
    assert response.status_code == 400


def test_signup_success(client):
    """Test successful signup creates new user."""
    response = client.post('/signup', data={
        'username': 'newuser',
        'password': 'newpass123'
    })
    assert response.status_code == 201
    assert 'Account created successfully' in response.json['message']


def test_signup_duplicate_user(client):
    """Test signup with existing username returns 409."""
    # First signup
    client.post('/signup', data={
        'username': 'testuser',
        'password': 'testpass'
    })
    # Attempt duplicate
    response = client.post('/signup', data={
        'username': 'testuser',
        'password': 'anotherpass'
    })
    assert response.status_code == 409
    assert 'already exists' in response.json['message']


def test_signup_missing_credentials(client):
    """Test signup with missing credentials returns 400."""
    response = client.post('/signup', data={})
    assert response.status_code == 400


def test_signup_new_user_can_login(client):
    """Test that newly signed up user can login."""
    # Sign up
    signup_response = client.post('/signup', data={
        'username': 'testlogin',
        'password': 'testpass123'
    })
    assert signup_response.status_code == 201
    
    # Login with new account
    login_response = client.post('/login', data={
        'username': 'testlogin',
        'password': 'testpass123'
    })
    assert login_response.status_code == 200
    assert 'Welcome back' in login_response.json['message']


def test_existing_users_can_login(client):
    """Test that all pre-existing users can login."""
    test_users = [
        ('admin', 'admin123'),
        ('alice', 'alice456'),
        ('bob', 'bob789'),
    ]
    
    for username, password in test_users:
        response = client.post('/login', data={
            'username': username,
            'password': password
        })
        assert response.status_code == 200, f"Failed to login as {username}"


def test_signup_button_type_is_submit():
    """
    CRITICAL TEST: Verify that signup button is type="submit".
    This test ensures the bug fix has been applied.
    If button type is "button", this test will FAIL.
    """
    with app.test_client() as client:
        response = client.get('/')
        html = response.data.decode()
        
        # Check that there's NO type="button" on signup button
        assert 'type="button"' not in html, \
            'FAIL: Signup button still has type="button" - form will not submit!'
        
        # Check that signup button is type="submit"
        assert 'type="submit"' in html and 'Create Account' in html, \
            'FAIL: Signup button must be type="submit" to submit the form!'


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
