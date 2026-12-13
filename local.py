from http.server import HTTPServer, SimpleHTTPRequestHandler
from api.index import handler
class Local(SimpleHTTPRequestHandler):
 def do_POST(self): handler.do_POST(self)
HTTPServer(('0.0.0.0',8000),Local).serve_forever()
