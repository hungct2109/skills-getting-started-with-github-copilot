import copy
import pytest
from fastapi.testclient import TestClient

from src.app import app, activities

# Store original activities for resetting
original_activities = copy.deepcopy(activities)


@pytest.fixture(autouse=True)
def reset_activities():
    """Reset activities to original state before each test"""
    global activities
    activities.clear()
    activities.update(copy.deepcopy(original_activities))


@pytest.fixture
def client():
    """Create a test client for the FastAPI app"""
    return TestClient(app)


def test_root_redirect(client):
    """Test root endpoint redirects to static index"""
    response = client.get("/", follow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"] == "/static/index.html"


def test_get_activities(client):
    """Test getting all activities"""
    response = client.get("/activities")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, dict)
    assert len(data) == 9  # Number of activities
    assert "Chess Club" in data
    assert data["Chess Club"]["description"] == "Learn strategies and compete in chess tournaments"


def test_signup_success(client):
    """Test successful signup for an activity"""
    email = "newstudent@mergington.edu"
    response = client.post("/activities/Chess Club/signup", params={"email": email})
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert email in data["message"]
    assert email in activities["Chess Club"]["participants"]


def test_signup_activity_not_found(client):
    """Test signup for non-existent activity"""
    response = client.post("/activities/Nonexistent Activity/signup", params={"email": "test@mergington.edu"})
    assert response.status_code == 404
    data = response.json()
    assert "detail" in data
    assert "Activity not found" in data["detail"]


def test_signup_already_signed_up(client):
    """Test signup when student is already signed up"""
    email = "michael@mergington.edu"  # Already in Chess Club
    response = client.post("/activities/Chess Club/signup", params={"email": email})
    assert response.status_code == 400
    data = response.json()
    assert "detail" in data
    assert "Student already signed up" in data["detail"]


def test_signup_max_participants_not_enforced(client):
    """Test that max participants limit is not currently enforced"""
    # Chess Club has max_participants: 12, currently 2 participants
    activity = "Chess Club"
    initial_count = len(activities[activity]["participants"])
    max_participants = activities[activity]["max_participants"]

    # Sign up until we exceed max_participants
    for i in range(max_participants - initial_count + 1):  # +1 to exceed
        email = f"extra{i}@mergington.edu"
        response = client.post(f"/activities/{activity}/signup", params={"email": email})
        assert response.status_code == 200  # Currently allows even when over limit

    # Verify we exceeded the limit
    assert len(activities[activity]["participants"]) > max_participants


def test_unregister_success(client):
    """Test successful unregistration from an activity"""
    email = "michael@mergington.edu"
    activity = "Chess Club"
    assert email in activities[activity]["participants"]

    response = client.delete(f"/activities/{activity}/signup", params={"email": email})
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert email in data["message"]
    assert email not in activities[activity]["participants"]


def test_unregister_activity_not_found(client):
    """Test unregister from non-existent activity"""
    response = client.delete("/activities/Nonexistent Activity/signup", params={"email": "test@mergington.edu"})
    assert response.status_code == 404
    data = response.json()
    assert "detail" in data
    assert "Activity not found" in data["detail"]


def test_unregister_not_signed_up(client):
    """Test unregister when student is not signed up"""
    email = "notsigned@mergington.edu"
    activity = "Chess Club"
    assert email not in activities[activity]["participants"]

    response = client.delete(f"/activities/{activity}/signup", params={"email": email})
    assert response.status_code == 400
    data = response.json()
    assert "detail" in data
    assert "Student not signed up" in data["detail"]