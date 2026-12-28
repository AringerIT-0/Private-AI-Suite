"""Nachgebildete Dienste für den Test: Opper, Melious, Presenton und Hermes. Kein Teil der Installation."""
import base64, hashlib, http.server, json, os, pathlib, struct, threading, zlib
LOG = open(os.environ.get("MOCK_LOG", "/tmp/stack-mock.log"), "a", buffering=1)
FAST, SPARE = "verda/deepseek-v4.1-flash-1214", "inceptron/deepseek-ai/DeepSeek-V4.1-Flash-1214"
chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
PNG = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(b"\0\1\2\3")) + chunk(b"IEND", b"")
def server(port, get, post):
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *_): pass
        def out(self, o, code=200, kind="application/json", extra=()):
            b = o if isinstance(o, bytes) else json.dumps(o).encode()
            self.send_response(code); self.send_header("Content-Type", kind); self.send_header("Content-Length", str(len(b)))
            for k, v in extra: self.send_header(k, v)
            self.end_headers(); self.wfile.write(b)
        def do_GET(self): get(self)
        def do_POST(self):
            raw = self.rfile.read(int(self.headers.get("Content-Length") or 0)); b = json.loads(raw)
            LOG.write(json.dumps({"port": port, "path": self.path, "auth": self.headers.get("Authorization") or self.headers.get("x-key"), "body": b}) + "\n"); post(self, b)
    threading.Thread(target=http.server.ThreadingHTTPServer(("0.0.0.0", port), H).serve_forever).start()
def chat(h, b, text):
    m = b["model"]
    if b.get("response_format", {}).get("type") == "json_schema":
        q = json.loads(b["messages"][-1]["content"]); text = json.dumps({x["name"]: 0.95 if "[schwer]" in q["input"] and "demanding and needs" in json.dumps(x) or "[mittel]" in q["input"] and "medium difficulty" in json.dumps(x) else 0.05 for x in q["questions"]})
    if b.get("stream"):
        body = "".join("data: " + json.dumps({"id": "x", "object": "chat.completion.chunk", "created": 1, "model": m, "choices": [{"index": 0, "delta": d, "finish_reason": f}]}) + "\n\n" for d, f in (({"role": "assistant", "content": text}, None), ({}, "stop"))) + "data: [DONE]\n\n"
        return h.out(body.encode(), kind="text/event-stream")
    h.out({"id": "x", "object": "chat.completion", "created": 1, "model": m, "choices": [{"index": 0, "message": {"role": "assistant", "content": text}, "finish_reason": "stop"}]})
def opper_get(h):
    if h.headers.get("Authorization") != "Bearer op-test": return h.out({"error": "key"}, 401)
    if "/audio/voices" in h.path: return h.out({"data": [{"id": "de_lena", "object": "voice", "type": "preset", "provider": "mistral"}] if "language=de" in h.path else []})
    h.out({"object": "list", "data": [{"id": i, "object": "model", "architecture": {"input_modalities": k}} for i, k in ((FAST, ["text", "image"]), (SPARE, ["text", "image"]), ("acme/nur-text", ["text"]))]})
def opper_post(h, b):
    if h.headers.get("Authorization") != "Bearer op-test": return h.out({"error": {"message": "key"}}, 401)
    if h.path.endswith("/embeddings"):
        t = b["input"] if isinstance(b["input"], list) else [b["input"]]
        return h.out({"data": [{"index": n, "embedding": [hashlib.md5(x[:20].encode()).digest()[k % 16] / 255 for k in range(4096)]} for n, x in enumerate(t)]})
    if h.path == "/v3/audio/transcriptions": return h.out({"id": "1", "text": "Hallo Diktat"} if str(b.get("audio", "")).startswith("data:audio/") else {"error": {"message": "audio fehlt"}}, 200 if "audio" in b else 400)
    if h.path == "/v3/compat/audio/speech": return h.out(b"ID3" + b"\0" * 200, kind="audio/mpeg")
    if h.path == "/v3/images": return h.out({"id": "1", "created": 1, "data": [{"b64_json": base64.b64encode(PNG).decode()}]})
    if h.path == "/v3/compat/chat/completions": return chat(h, b, "BILDTEXT 4711" if "Beschreibe das Bild" in json.dumps(b, ensure_ascii=False) else "Antwort")
    h.out({"error": {"message": "404"}}, 404)
def mel_post(h, b):
    if "[ausfall]" in json.dumps(b): return h.out({"error": {"message": "Guthaben leer"}}, 402)
    if "[verboten]" in json.dumps(b): return h.out({"error": {"message": "content_policy_violation"}}, 400)
    if h.path == "/v1/embeddings" and h.headers.get("Authorization") == "Bearer mel-test":
        h.headers.replace_header("Authorization", "Bearer op-test"); return opper_post(h, b)
    ok = h.headers.get("Authorization") == "Bearer mel-test" and h.path == "/v1/images/generations" and b.get("response_format") == "b64_json"
    h.out({"created": 1, "data": [{"b64_json": base64.b64encode(PNG).decode()}]} if ok and b.get("size") in ("1024x1024", "1792x1024", "1024x1792") else {"error": {"message": "Invalid size"}}, 200 if ok else 401)
def pres_post(h, b):
    if h.path.endswith("login"): return h.out({"user": {"id": "u-1"}}, extra=[("Set-Cookie", "s=1; Path=/")])
    h.out({"token": "pk-1"} if h.headers.get("Cookie") == "s=1" and b["user_id"] == "u-1" else {}, 200)
def hermes_post(h, b):
    n = h.headers.get("Host", "").split(":")[0].split("-")[-1]; env = pathlib.Path(f"/basis/agent-{n}/hermes/.env")
    key = env.read_text().split("API_SERVER_KEY=")[1].split("\n")[0] if env.exists() else None
    chat(h, b, f"Hier ist Agent {n}") if key and h.path == "/v1/chat/completions" and h.headers.get("Authorization") == f"Bearer {key}" else h.out({"error": {"message": "key"}}, 401)
if __name__ == "__main__":
    server(9900, opper_get, opper_post); server(9902, lambda h: h.out({}), mel_post); server(80, lambda h: h.out({}), pres_post); server(8642, lambda h: h.out({"data": []}), hermes_post)
