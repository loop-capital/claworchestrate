#!/usr/bin/env python3
"""
PC2 Agent Dispatcher — receives tasks from PC1 via HTTP and triggers local agents.
Run on PC2: python3 dispatcher.py
PC1 sends: curl -X POST http://PC2_IP:9876/dispatch -d '{"agent":"byondedu-ceo","message":"..."}'
"""

from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import subprocess
import threading
import os

PORT = 9876
OPENCLAW = os.path.expanduser("~/.local/bin/openclaw")

class DispatchHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path == "/dispatch":
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length)
            try:
                data = json.loads(body)
                agent_id = data.get("agent", "")
                message = data.get("message", "")
                
                if not agent_id or not message:
                    self.send_response(400)
                    self.end_headers()
                    self.wfile.write(b'{"error":"missing agent or message"}')
                    return
                
                # Trigger agent in background
                threading.Thread(
                    target=self.trigger_agent,
                    args=(agent_id, message),
                    daemon=True
                ).start()
                
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps({"status": "dispatched", "agent": agent_id}).encode())
                
            except json.JSONDecodeError:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b'{"error":"invalid json"}')
        else:
            self.send_response(404)
            self.end_headers()
    
    def do_GET(self):
        if self.path == "/health":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"status":"ok"}')
        else:
            self.send_response(404)
            self.end_headers()
    
    def trigger_agent(self, agent_id, message):
        """Run openclaw agent in background."""
        try:
            subprocess.Popen(
                [OPENCLAW, "agent", "--agent", agent_id, "--message", message, "--timeout", "120"],
                stdout=open(f"/tmp/dispatch-{agent_id}.log", "a"),
                stderr=subprocess.STDOUT
            )
            print(f"Dispatched to {agent_id}: {message[:50]}...")
        except Exception as e:
            print(f"Error dispatching to {agent_id}: {e}")

if __name__ == "__main__":
    print(f"Agent Dispatcher running on port {PORT}")
    print(f"POST /dispatch {{'agent': 'byondedu-ceo', 'message': '...'}}")
    print(f"GET /health")
    server = HTTPServer(("0.0.0.0", PORT), DispatchHandler)
    server.serve_forever()
