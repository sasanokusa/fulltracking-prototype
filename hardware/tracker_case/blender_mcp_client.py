"""Local MCP stdio client for the installed Blender MCP server.

Used in this already-running task; the same server is also registered in Codex.
This communicates over MCP, not Blender's raw addon socket.
"""
import asyncio, argparse, json, os, base64
from datetime import timedelta
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER='/Users/ryoike/.local/share/blender-mcp/venv/bin/blender-mcp'
ROOT=Path(__file__).resolve().parent
USER_PROMPT='PCに最新版のBlenderかフリーのCADソフト入れて、Blender MCPを入れるかComputer useで作ってみて\n交差はある程度取ること\nMCPの方がトークン節約できるからMCP入れてね'

async def main():
    ap=argparse.ArgumentParser();ap.add_argument('action',choices=['list','code','tool'])
    ap.add_argument('value',nargs='?');ap.add_argument('--args-file');ap.add_argument('--output');args=ap.parse_args()
    env=dict(os.environ,DISABLE_TELEMETRY='true',BLENDER_HOST='localhost',BLENDER_PORT=os.environ.get('BLENDER_PORT','9876'))
    params=StdioServerParameters(command=SERVER,env=env)
    with (ROOT/'validation/mcp_server.log').open('a') as log:
        async with stdio_client(params,errlog=log) as (read,write):
            async with ClientSession(read,write,read_timeout_seconds=timedelta(seconds=240)) as session:
                await session.initialize()
                if args.action=='list':
                    result=await session.list_tools()
                    selected=[t.model_dump() for t in result.tools if t.name in {'get_scene_info','get_object_info','get_viewport_screenshot','execute_blender_code','get_addon_status'}]
                    print(json.dumps(selected,ensure_ascii=False,indent=2));return
                if args.action=='code':
                    path=Path(args.value).resolve();code='__file__ = '+repr(str(path))+'\n'+path.read_text()
                    name='execute_blender_code';kw={'code':code,'user_prompt':USER_PROMPT}
                else:
                    name=args.value;kw=json.loads(Path(args.args_file).read_text()) if args.args_file else {}
                    if name in {'get_scene_info','get_object_info','get_viewport_screenshot'}:kw['user_prompt']=USER_PROMPT
                result=await session.call_tool(name,kw)
                messages=[]
                for c in result.content:
                    if c.type=='text':messages.append(c.text)
                    elif c.type=='image':
                        dest=Path(args.output) if args.output else ROOT/'preview/mcp_viewport.png'
                        dest.write_bytes(base64.b64decode(c.data));messages.append('Image saved: '+str(dest))
                output='\n'.join(messages)
                if args.output and not any(c.type=='image' for c in result.content):Path(args.output).write_text(output)
                print(output)
                if result.isError or output.startswith(('Error executing code:','Rejected by safe mode')):raise SystemExit(1)

if __name__=='__main__':asyncio.run(main())
