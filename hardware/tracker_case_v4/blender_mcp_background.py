"""Run the installed Blender MCP addon in a separate background Blender.

The normal desktop addon uses Blender's UI timer. In background mode, this
adapter drains the same addon queue on the main thread; the MCP protocol and
all command handlers remain the installed addon's implementation.
Stop by creating validation/stop_background, or Ctrl-C in the launch terminal.
"""
import bpy, sys, time, os, socket, threading
from pathlib import Path
ROOT=Path(__file__).resolve().parent
os.environ['DISABLE_TELEMETRY']='true'
sys.path.insert(0,str(Path.home()/'Library/Application Support/Blender/5.2/scripts/addons'))
import blender_mcp
blender_mcp.register()
server=blender_mcp.BlenderMCPServer(host='localhost',port=9876)
# The stock start() requires a UI timer, so its background-mode guard is
# correct for the stock addon. This adapter provides the missing main loop.
server.socket=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
server.socket.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
server.socket.bind((server.host,server.port));server.socket.listen(5)
server.running=True
server.server_thread=threading.Thread(target=server._server_loop,daemon=True)
server.server_thread.start()
blender_mcp._register_edit_capture_handlers()
stop=ROOT/'validation/stop_background'
print('BACKGROUND BLENDER MCP READY localhost:9876',flush=True)
try:
    while not stop.exists():
        server._drain_command_queue()
        time.sleep(.025)
finally:
    server.stop()
