"""Voz da professora: gera MP3 com a voz neural Thalita (pt-BR) da Microsoft."""
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import asyncio
import re
import edge_tts

VOICES = {
    "thalita": "pt-BR-ThalitaMultilingualNeural",
    "francisca": "pt-BR-FranciscaNeural",
}


async def synth(text, voice, rate):
    com = edge_tts.Communicate(text, voice, rate=rate, pitch="+0Hz")
    buf = bytearray()
    async for chunk in com.stream():
        if chunk["type"] == "audio":
            buf.extend(chunk["data"])
    return bytes(buf)


class handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype, cache):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", cache)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        q = parse_qs(urlparse(self.path).query)
        text = (q.get("t", [""])[0]).strip()[:1200]
        voice = VOICES.get(q.get("v", ["thalita"])[0], VOICES["thalita"])
        rate = q.get("r", ["-8%"])[0]
        if not re.fullmatch(r"[+-]\d{1,2}%", rate):
            rate = "-8%"
        if not text:
            self._send(400, b"texto vazio", "text/plain; charset=utf-8", "no-store")
            return
        try:
            audio = asyncio.run(synth(text, voice, rate))
            if not audio:
                raise RuntimeError("sem audio")
        except Exception as e:  # noqa: BLE001
            self._send(502, str(e).encode()[:300], "text/plain; charset=utf-8", "no-store")
            return
        self._send(200, audio, "audio/mpeg",
                   "public, max-age=31536000, s-maxage=31536000, immutable")
