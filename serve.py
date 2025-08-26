#!/usr/bin/env python3
import http.server
import socketserver
import urllib.request
import urllib.parse
import sys
import os

ROOT = os.path.join(os.path.dirname(__file__), 'build', 'web')
PROXY_BASE = 'https://pygame-web.github.io'
PORT = int(os.environ.get('PORT', '8000'))


class ProxyHandler(http.server.SimpleHTTPRequestHandler):
    # Serve files from ROOT
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def do_OPTIONS(self):
        # Handle preflight CORS requests
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, HEAD, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', '*')
        self.end_headers()

    def do_GET(self):
        # Proxy /archives/* to the pygame-web CDN
        if self.path.startswith('/archives/'):
            self.proxy_to_cdn()
            return
        super().do_GET()

    def do_HEAD(self):
        if self.path.startswith('/archives/'):
            self.proxy_to_cdn(head_only=True)
            return
        super().do_HEAD()

    def proxy_to_cdn(self, head_only: bool = False):
        target = urllib.parse.urljoin(PROXY_BASE, self.path)
        try:
            req = urllib.request.Request(target, method='HEAD' if head_only else 'GET')
            # Pass through a UA to avoid some CDNs blocking empty UA
            req.add_header('User-Agent', self.headers.get('User-Agent', 'Python-urllib/3'))
            with urllib.request.urlopen(req) as resp:
                self.send_response(resp.getcode())
                # Copy essential headers first
                content_type = resp.getheader('Content-Type')
                if content_type:
                    self.send_header('Content-Type', content_type)
                content_length = resp.getheader('Content-Length')
                if content_length:
                    self.send_header('Content-Length', content_length)
                
                # Add CORS headers to allow cross-origin access
                self.send_header('Access-Control-Allow-Origin', '*')
                self.send_header('Access-Control-Allow-Methods', 'GET, HEAD, OPTIONS')
                self.send_header('Access-Control-Allow-Headers', '*')
                
                # Copy other headers but skip problematic ones
                skip = {'transfer-encoding', 'content-encoding', 'connection', 'content-type', 'content-length'}
                for k, v in resp.getheaders():
                    if k.lower() in skip:
                        continue
                    self.send_header(k, v)
                
                self.end_headers()
                if not head_only:
                    self.wfile.write(resp.read())
        except Exception as e:
            print(f"Error proxying {target}: {e}")
            self.send_error(502, f'Bad Gateway proxying {target}: {e}')


def main():
    with socketserver.TCPServer(('', PORT), ProxyHandler) as httpd:
        sa = httpd.socket.getsockname()
        print(f"Serving {ROOT} on http://localhost:{sa[1]} (proxying /archives/* to {PROXY_BASE})")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print('\nShutting down...')


if __name__ == '__main__':
    main()
