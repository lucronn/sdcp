"""Public move-tool interface for one ephemeral Astra race session."""
import base64
import json
from pathlib import Path
import queue
import subprocess
import threading
from time import perf_counter

MODEL = "gpt-6.3-astra"
EFFORT = "ultra"
TIER = "priority"
RULES = """Play Off Line, a 20-frame-per-second driving game. Stay on the green scoring stripe, avoid orange blocks and collect blue squares to heal. The blue or purple square near the bottom is your car. Colored objects scroll toward you. You get one current organizer JPEG, the clock, held keys and the pending key program. The road continues moving while you respond. Call the drive tool once per observation. Use only this tool. Its caption is a short public broadcast callout about the visible scene and the move, in plain English. After the tool receipt answer only OK."""
DRIVE = {
    "type": "function", "name": "drive", "deferLoading": False,
    "description": "Send a key program to the organizer game and a public caption for the spectator. L/R/U/D are arrows, S is Space, N is no key. For example R2 N6 L2, N4 or KEEP. The clock advances while you decide.",
    "inputSchema": {"type": "object", "properties": {
        "keys": {"type": "string", "description": "A space-separated key program such as R2 N6 L2, or KEEP."},
        "caption": {"type": "string", "description": "One short public sentence describing a visible cue and your move."}
    }, "required": ["keys", "caption"], "additionalProperties": False}
}


class ModelLane:
    def __init__(self, folder):
        self.folder = Path(folder).resolve()
        self.folder.mkdir(parents=True, exist_ok=True)
        self.process = subprocess.Popen(["codex", "app-server", "--listen", "stdio://",
            "-c", 'model_reasoning_effort="ultra"', "-c", 'features.multi_agent=false',
            "-c", 'features.multi_agent_v2=false'], cwd=self.folder, stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
        self.seq = 0
        self.events = queue.Queue()
        threading.Thread(target=self.receive, daemon=True).start()
        try:
            self.call("initialize", {"clientInfo": {"name":"race_broadcast","version":"1.0"},
                                    "capabilities":{"experimentalApi":True}})
            self.send({"method":"initialized"})
            result=self.call("thread/start",{"model":MODEL,"serviceTier":TIER,"ephemeral":True,
                "cwd":str(self.folder),"sandbox":"read-only","approvalPolicy":"never",
                "baseInstructions":"You are the screenshot driver in an offline racing game. Use only the spectator drive tool.",
                "developerInstructions":RULES,"dynamicTools":[DRIVE],
                "config":{"model_reasoning_effort":EFFORT,"web_search":"disabled"}})
            self.thread=result["thread"]["id"]
            self.identity={k:result.get(k) for k in ("model","modelProvider","serviceTier","reasoningEffort")}
            if (self.identity["model"],self.identity["serviceTier"],self.identity["reasoningEffort"])!=(MODEL,TIER,EFFORT):
                raise RuntimeError("Unexpected race session configuration: "+str(self.identity))
        except BaseException:
            self.close()
            raise

    def send(self, message):
        self.process.stdin.write(json.dumps(message,separators=(",",":"))+"\n")
        self.process.stdin.flush()

    def receive(self):
        for line in self.process.stdout:
            try: message=json.loads(line)
            except ValueError: continue
            method=message.get("method")
            if method is None and "id" in message:
                self.events.put(message)
            elif method=="item/tool/call":
                self.events.put(message)
            elif method=="turn/completed":
                turn=message["params"]["turn"]
                self.events.put({"method":method,"params":{"id":turn["id"],"status":turn["status"]}})
            elif "id" in message and method:
                self.send({"id":message["id"],"error":{"code":-32601,"message":"Only the drive tool is available."}})
        self.events.put(None)

    def get(self):
        event=self.events.get(timeout=180)
        if event is None:raise RuntimeError("Model session closed")
        return event

    def call(self, method, params):
        self.seq+=1
        self.send({"id":self.seq,"method":method,"params":params})
        while True:
            msg=self.get()
            if msg.get("id")==self.seq and not msg.get("method"):
                if "error" in msg: raise RuntimeError(str(msg["error"])[:350])
                return msg["result"]

    def move(self, jpeg, prompt):
        inputs=[{"type":"text","text":prompt}]
        if jpeg is not None:
            inputs.append({"type":"image","url":"data:image/jpeg;base64,"+base64.b64encode(jpeg).decode()})
        start=perf_counter()
        turn=self.call("turn/start",{"threadId":self.thread,"input":inputs,"effort":EFFORT,"serviceTier":TIER})["turn"]["id"]
        while True:
            msg=self.get()
            if msg.get("method")=="item/tool/call":
                p=msg["params"]
                if p["turnId"]!=turn or p["tool"].split(".")[-1]!="drive":
                    raise RuntimeError("Unexpected game tool request: "+str(p.get("tool")))
                args=p["arguments"]
                if isinstance(args,str):args=json.loads(args)
                if set(args)!={"keys","caption"} or not all(isinstance(v,str) for v in args.values()):
                    raise ValueError("Invalid drive tool arguments")
                return {"turn":turn,"call":p["callId"],"rpc":msg["id"],"name":p["tool"],"arguments":args,
                        "dispatch_ms":1000*(perf_counter()-start)}
            if msg.get("method")=="turn/completed":raise RuntimeError("The model's turn ended without a drive call")

    def acknowledge(self, move, receipt):
        self.send({"id":move["rpc"],"result":{"contentItems":[{"type":"inputText","text":json.dumps(receipt,separators=(",",":"))}],"success":True}})
        while True:
            msg=self.get()
            if msg.get("method")=="turn/completed" and msg["params"]["id"]==move["turn"]:
                if msg["params"]["status"]!="completed":raise RuntimeError("Model turn did not complete")
                return
            if msg.get("method")=="item/tool/call":
                self.send({"id":msg["id"],"result":{"contentItems":[{"type":"inputText","text":"One command per observation."}],"success":False}})
                raise RuntimeError("Second call for a single camera")

    def close(self):
        if self.process.poll() is None:
            self.process.stdin.close()
            try:self.process.wait(timeout=3)
            except subprocess.TimeoutExpired:self.process.terminate();self.process.wait(timeout=5)


if __name__=="__main__":
    import sys
    lane=ModelLane(sys.argv[1])
    try:
        print(lane.identity,flush=True)
        m=lane.move(None,"Protocol warm-up before the race. Call drive with KEEP and the public caption Ready.")
        lane.acknowledge(m,{"warmup":True})
        print({k:m[k] for k in ("name","arguments","dispatch_ms")},flush=True)
    finally:lane.close()
