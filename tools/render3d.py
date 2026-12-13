"""Render the glasses with three.js in headless Chromium (software WebGL).
Used by make_media.py.  Needs:  cd cad/webgl && npm install   and   pip install playwright pillow
"""
import io, json, os, threading, functools, http.server, socketserver
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class Renderer:
    def __init__(self, w=1280, h=720, port=8766):
        socketserver.TCPServer.allow_reuse_address = True
        self.srv = socketserver.TCPServer(("127.0.0.1", port), functools.partial(_Q, directory=ROOT))
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.pw = sync_playwright().start()
        self.browser = self.pw.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        self.page = self.browser.new_page(viewport={"width": w, "height": h})
        self.page.goto(f"http://127.0.0.1:{port}/cad/webgl/index.html?w={w}&h={h}")
        self.page.evaluate("window.ready")
        self.w, self.h = w, h

    def frame(self, **params):
        anchors = self.page.evaluate("p => window.draw(p)", params)
        png = self.page.screenshot(omit_background=True)
        return Image.open(io.BytesIO(png)).convert("RGBA"), anchors

    def close(self):
        self.browser.close(); self.pw.stop(); self.srv.shutdown()
