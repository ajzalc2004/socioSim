import sys
import os

# Add backend directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_3d_graph_endpoint():
    response = client.get("/api/simulations/graph/3d")
    print(f"Status Code: {response.status_code}")
    assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
    data = response.json()
    assert "nodes" in data, "Response missing 'nodes' array"
    assert "links" in data, "Response missing 'links' array"
    print(f"Loaded {len(data['nodes'])} nodes and {len(data['links'])} links.")

    if len(data['nodes']) > 0:
        first_node = data['nodes'][0]
        print(f"Sample Node 0 ID: {first_node['id']}, Name: {first_node['name']}, Stance: {first_node['demographics']['stance']}")
        assert "id" in first_node
        assert "color" in first_node
        assert "demographics" in first_node
        assert "stance" in first_node["demographics"]

        # Test Agent Dialogue Endpoint (Prompt 2)
        node_id = first_node["id"]
        dlg_resp = client.post("/api/simulations/agent-dialogue/3d", json={"agent_id": str(node_id)})
        print(f"Dialogue Status Code: {dlg_resp.status_code}")
        assert dlg_resp.status_code == 200, f"Expected 200, got {dlg_resp.status_code}"
        dlg_data = dlg_resp.json()
        print(f"Dialogue Response for Agent #{node_id}: {dlg_data['dialogue']}")
        assert "dialogue" in dlg_data
        assert isinstance(dlg_data['dialogue'], str) and len(dlg_data['dialogue'].strip()) > 10, f"Expected non-empty dialogue, got: {dlg_data['dialogue']}"
        assert "stance" in dlg_data

if __name__ == "__main__":
    test_3d_graph_endpoint()
    print("ALL 3D GRAPH & DIALOGUE BACKEND TESTS PASSED SUCCESSFULLY!")
