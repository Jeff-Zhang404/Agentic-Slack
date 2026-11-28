
import pytest
from fastapi.testclient import TestClient
from main import create_app
import tempfile
import os

# Test the channel creation endpoint
def test_create_channel():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test.sqlite3")
        app = create_app(db_path)
        with TestClient(app) as client:
            # Test creating a valid channel
            response = client.post("/channels", json={"name": "general"})
            print(f"Create 'general': {response.status_code} - {response.json()}")
            assert response.status_code == 201
            assert response.json() == {"id": 1, "name": "general"}
            
            # Test creating a duplicate channel
            response = client.post("/channels", json={"name": "general"})
            print(f"Create duplicate 'general': {response.status_code} - {response.json()}")
            assert response.status_code == 409
            
            # Test creating with empty name
            response = client.post("/channels", json={"name": ""})
            print(f"Create empty name: {response.status_code} - {response.json()}")
            assert response.status_code == 400
            
            # Test creating with whitespace-only name
            response = client.post("/channels", json={"name": "   "})
            print(f"Create whitespace name: {response.status_code} - {response.json()}")
            assert response.status_code == 400
            
            # Test creating another valid channel
            response = client.post("/channels", json={"name": "random"})
            print(f"Create 'random': {response.status_code} - {response.json()}")
            assert response.status_code == 201
            assert response.json() == {"id": 2, "name": "random"}

            # Test creating channel without name key in request
            response = client.post("/channels", json={})
            print(f"Create without name: {response.status_code} - {response.json()}")
            assert response.status_code == 400

            # Test creating channel with None as name
            response = client.post("/channels", json={"name": None})
            print(f"Create with None name: {response.status_code} - {response.json()}")
            assert response.status_code == 400

            # Test creating channel with non-string name
            response = client.post("/channels", json={"name": 123})
            print(f"Create with int name: {response.status_code} - {response.json()}")

            # Verify health endpoint still works
            response = client.get("/health")
            print(f"Health check: {response.status_code} - {response.json()}")
            assert response.status_code == 200
            assert response.json() == {"status": "ok"}

            print("All tests passed!")

if __name__ == "__main__":
    test_create_channel()
