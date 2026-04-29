from http.server import BaseHTTPRequestHandler, HTTPServer
import time
import random

start_time = time.time()
requests_total = 0

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        global requests_total
        requests_total += 1

        if self.path == "/":
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(b"App de teste rodando")
            return

        if self.path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"status":"ok"}')
            return

        if self.path == "/metrics":
            uptime = int(time.time() - start_time)
            random_value = random.randint(1, 100)

            metrics = "# HELP demo_requests_total Total de requisicoes\n"
            metrics += "# TYPE demo_requests_total counter\n"
            metrics += f"demo_requests_total {requests_total}\n"
            metrics += "\n"
            metrics += "# HELP demo_uptime_seconds Tempo de vida\n"
            metrics += "# TYPE demo_uptime_seconds gauge\n"
            metrics += f"demo_uptime_seconds {uptime}\n"
            metrics += "\n"
            metrics += "# HELP demo_random_value Valor aleatorio\n"
            metrics += "# TYPE demo_random_value gauge\n"
            metrics += f"demo_random_value {random_value}\n"

            self.send_response(200)
            self.send_header("Content-Type", "text/plain; version=0.0.4")
            self.end_headers()
            self.wfile.write(metrics.encode("utf-8"))
            return

        self.send_response(404)
        self.end_headers()

    def log_message(self, format, *args):
        print(f"{self.address_string()} - {format % args}")

if __name__ == "__main__":
    server = HTTPServer(("0.0.0.0", 8000), Handler)
    print("Servidor rodando na porta 8000")
    server.serve_forever()