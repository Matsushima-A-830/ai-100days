"""graphify-mcp を stdio で起動し、ツール一覧の取得とクエリ呼び出しを行う最小クライアント。
usage: python mcp_client.py <graphify-mcp実行ファイル> <graph.json>
"""
import asyncio, json, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

CALLS = [
    ("query_graph", {"question": "How is the order total calculated?"}),
    ("get_node", {"label": "calculate_total"}),
    ("shortest_path", {"source": "checkout_demo", "target": "apply_tax"}),
]


async def main(exe, graph):
    params = StdioServerParameters(command=exe, args=[graph])
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            init = await s.initialize()
            print("server:", init.server_info.name, init.server_info.version)
            tools = (await s.list_tools()).tools
            print(f"tools ({len(tools)}):")
            for t in tools:
                print(" -", t.name, "|", list(t.input_schema.get("properties", {}).keys()))
            names = {t.name for t in tools}
            for name, args in CALLS:
                if name not in names:
                    print(f"\n### {name}: not provided"); continue
                res = await s.call_tool(name, args)
                text = "\n".join(c.text for c in res.content if hasattr(c, "text"))
                print(f"\n### {name}({args}) isError={res.is_error} chars={len(text)}\n{text[:1500]}")

asyncio.run(main(sys.argv[1], sys.argv[2]))
