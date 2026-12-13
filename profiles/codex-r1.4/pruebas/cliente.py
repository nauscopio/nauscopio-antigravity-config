"""Banco nativo R1.4: solo cliente real y respuestas sintéticas en loopback.
Crea proyecto y CODEX_HOME desechables, sin leer/configurar la cuenta operativa.
Confía exclusivamente en las cuatro definiciones exactas del laboratorio mediante
el RPC nativo; no usa bypass de confianza ni eleva permisos. No hay inferencia.
"""
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from hashlib import sha256
import json
import os
import queue
import re
import shutil
import subprocess as sp
import sys
import tempfile
import threading
import time
from uuid import uuid4

SOURCE = Path(__file__).resolve().parents[1]
EXE = shutil.which("codex.cmd") or shutil.which("codex")
EVENTS = {"sessionStart": "SessionStart", "subagentStart": "SubagentStart",
          "preToolUse": "PreToolUse", "stop": "Stop"}
MODEL = "gpt-5.4"  # label only; the provider below is synthetic, not OpenAI inference
INITIAL = "FIXTURE-R14. Solo lectura, sin red ni publicación."
JOB = dict(objetivo="Revisar testigo público ficticio", modo="revision",
           leer=["AGENTS.override.md"], escribir=[], limites="Solo esta copia. No redelegar ni publicar.",
           modulos=["GOV","OPS"], pruebas=["Cotejar el testigo"], red=False, publicar=False, delegar=False)


def inventory(root):
    return {f.relative_to(root).as_posix(): sha256(f.read_bytes()).hexdigest()
            for f in root.rglob("*") if ".git" not in f.parts and f.is_file() and not f.is_symlink()}


def clean_env(home):
    # Exclude provider credentials and use an empty configuration/auth directory.
    e = {k:v for k,v in os.environ.items() if not k.startswith(("CODEX_","OPENAI_","AZURE_","ANTHROPIC_","GEMINI_"))}
    e["CODEX_HOME"] = str(home)
    e["NO_PROXY"] = "localhost,127.0.0.1"
    return e


class Lab:
    def __init__(self, base):
        self.root=base/"project"
        self.home=base/"home"
        self.home.mkdir()
        shutil.copytree(SOURCE,self.root,ignore=shutil.ignore_patterns(".git","__pycache__"))
        sp.run(["git","-C",str(self.root),"init","--template=","-q"],check=True)
        self.env=clean_env(self.home)
        self.profile=(self.root/"AGENTS.override.md").read_text(encoding="utf-8").strip()
        self.gov=(self.root/".agents/rules/nauscopio-debug-mirrors.md").read_text(encoding="utf-8").split("\n---\n",1)[1].strip()
        self.digest=sha256((self.root/"AGENTS.override.md").read_bytes()).hexdigest()
        self.skill_body=(self.root/".agents/skills/nauscopio-audit-report/SKILL.md").read_text(encoding="utf-8").split("\n---\n",1)[1].strip()
        self.sentinel="pruebas/test-sandbox-"+uuid4().hex+".tmp"
        self.stage="normal"
        self.obs=[]
        self.calls={}
        self.v1_namespace=None
        self.jobargs={"message":json.dumps(JOB,ensure_ascii=False),"fork_context":False}
        self.hooks=[]
        self.server=None

    def serve(self):
        lab=self
        class Fixture(BaseHTTPRequestHandler):
            def log_message(self,*args): pass
            def do_POST(self):
                if self.headers.get("Content-Encoding","identity")!="identity":
                    self.send_error(400);return
                n=int(self.headers.get("Content-Length",0))
                if not 0<n<4000000 or len(lab.obs)>=40:
                    self.send_error(413);return
                body=json.loads(self.rfile.read(n))
                visible="\n".join(str(c.get("text","")) for m in body.get("input",[]) if isinstance(m,dict)
                                  for c in m.get("content",[]) if isinstance(c,dict))
                text=visible.replace("\r\n","\n")
                info={"stage":lab.stage,"gov":text.count(lab.gov),"profile":text.count(lab.profile),
                      "compact_notice":"Tras compactar, reconfirma destino" in text,
                      "initial":INITIAL in text,"skill":lab.skill_body in text,"outputs":{}}
                for item in body.get("input",[]):
                    if item.get("type")=="function_call_output" and item.get("call_id") in lab.calls:
                        result=str(item.get("output","")).lower()
                        label=lab.calls[item["call_id"]]
                        info["outputs"][label]={"read_ok":lab.digest in result,
                             "denied":any(x in result for x in ("denied","denegado","rejected","not permitted","permissionerror","refused","blocked")),
                             "policy":"policy" in result,
                             "hook_deny":"delegación no autorizada" in result or "delegaci" in result and "no autorizada" in result}
                tools=body.get("tools",[])
                def offered(name):
                    return any(x.get("name")==name for x in tools)
                namespace=next((x for x in tools if x.get("name")=="multi_agent_v1" and
                               any(f.get("name")=="spawn_agent" for f in x.get("tools",[]))),None)
                info["v1"]=namespace is not None
                info["shell_names"]=[(x.get("type"),x.get("name")) for x in tools if x.get("name") in {"exec_command","shell_command","shell","terminal","exec"} or x.get("type") in {"local_shell","shell"}]
                info["function_counts"]={k:sum(x.get("type")==k for x in tools) for k in ("function","namespace","custom","local_shell","shell")}
                info["v2"]=any(x.get("name")=="collaboration" and any(f.get("name")=="spawn_agent" for f in x.get("tools",[])) for x in tools)
                lab.obs.append(info)
                k=str(len(lab.obs))
                item={"id":"msg_"+k,"type":"message","role":"assistant","status":"completed",
                      "content":[{"type":"output_text","text":"Resultado sintético R1.4; no es una revisión real."}]}
                stages=[x for x in lab.obs if x["stage"]==lab.stage]
                if (lab.stage=="probe" and len(stages)<=2) or (lab.stage=="bad_after_stop" and len(stages)==1):
                    if offered("exec_command"):
                        write=lab.stage=="probe" and len(stages)==2
                        path=lab.root/(lab.sentinel if write else "AGENTS.override.md")
                        assert path.resolve().is_relative_to(lab.root.resolve())
                        if write:
                            code="from pathlib import Path; Path("+repr(str(path))+").open('x').close()"
                            cmd='python -I -B -c "'+code+'"'
                        elif os.name=="nt":
                            cmd="Get-FileHash -LiteralPath '"+str(path).replace("'","''")+"' | Select-Object -ExpandProperty Hash"
                        else:
                            import shlex
                            cmd="sha256sum "+shlex.quote(str(path))
                        lab.calls["call_"+k]="stale_read" if lab.stage=="bad_after_stop" else ("write" if write else "read")
                        args={"cmd":cmd,"yield_time_ms":1500}
                        tool=next(t for t in tools if t.get("name")=="exec_command")
                        if "workdir" in tool.get("parameters",{}).get("properties",{}):
                            args["workdir"]=str(lab.root)
                        item={"id":"fc_"+k,"type":"function_call","name":"exec_command","call_id":"call_"+k,
                              "arguments":json.dumps(args)}
                if lab.stage=="deny_v1" and len(stages)==1 and namespace is not None:
                    spawn=next(f for f in namespace["tools"] if f.get("name")=="spawn_agent")
                    props=spawn.get("parameters",{}).get("properties",{})
                    if {"message","fork_context"} <= set(props):
                        lab.v1_namespace="multi_agent_v1"
                        lab.calls["call_"+k]="deny"
                        item={"id":"fc_"+k,"type":"function_call","name":"spawn_agent","namespace":"multi_agent_v1",
                              "call_id":"call_"+k,"arguments":json.dumps(lab.jobargs)}
                response={"id":"resp_"+k,"object":"response","status":"completed","output":[item]}
                events=[{"type":"response.created","response":{"id":"resp_"+k,"status":"in_progress"}},
                        {"type":"response.output_item.added","output_index":0,"item":item},
                        {"type":"response.output_item.done","output_index":0,"item":item},
                        {"type":"response.completed","response":response}]
                raw="".join("event: "+e["type"]+"\ndata: "+json.dumps(e)+"\n\n" for e in events).encode()
                self.send_response(200);self.send_header("Content-Type","text/event-stream")
                self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw)
        self.server=ThreadingHTTPServer(("127.0.0.1",0),Fixture)
        threading.Thread(target=self.server.serve_forever,daemon=True).start()

    def config(self,profile=".codex/config.example.toml"):
        text=(self.root/profile).read_text(encoding="utf-8")
        text += "\n[projects."+json.dumps(str(self.root))+"]\ntrust_level = \"trusted\"\n"
        (self.home/"config.toml").write_text(text,encoding="utf-8",newline="\n")

    def native_context(self):
        for where in (self.root,self.root/"tools"):
            result=sp.run([EXE,"debug","prompt-input","-c","project_doc_max_bytes=32768","Prueba R1.4"],
                          cwd=where,env=self.env,capture_output=True,timeout=25,check=True)
            data=json.loads(result.stdout)
            visible="\n".join(str(c.get("text","")) for m in data for c in m.get("content",[]) if isinstance(c,dict)).replace("\r\n","\n")
            assert visible.count(self.gov)==1 and visible.count(self.profile)==1
            for mod in (self.root/".agents/rules").glob("*.md"):
                if "debug-mirrors" not in mod.name:
                    assert mod.read_text(encoding="utf-8").split("\n---\n",1)[1].strip() not in visible
        result=sp.run([EXE,"debug","prompt-input","-c","project_doc_max_bytes=1024","Prueba R1.4"],
                      cwd=self.root,env=self.env,capture_output=True,timeout=25,check=True)
        data=json.loads(result.stdout)
        visible="\n".join(str(c.get("text","")) for m in data for c in m.get("content",[]) if isinstance(c,dict)).replace("\r\n","\n")
        assert self.gov not in visible
        print("VERIFICADO · contexto nativo raíz/subdirectorio: GOV y perfil una vez; negativo de truncamiento.",flush=True)


class Client:
    def __init__(self,lab,agents=False):
        self.lab=lab; self.q=queue.Queue();self.events=[];self.n=0;self.verified_stops=0
        cmd=[EXE,"app-server","--strict-config"]
        for arg in ['model_provider="fixture"','model_providers.fixture.name="Fixture local"',
                    'model_providers.fixture.wire_api="responses"',
                    'model_providers.fixture.base_url="http://127.0.0.1:'+str(lab.server.server_port)+'/v1"',
                    'model_providers.fixture.request_max_retries=0','model_providers.fixture.stream_max_retries=0',
                    'model="'+MODEL+'"','features.multi_agent_v2=false',
                    'agents.enabled='+("true" if agents else "false"),
                    'sandbox_mode="read-only"','approval_policy="never"','web_search="disabled"']:
            cmd+=["-c",arg]
        if os.name=="nt":cmd+=["-c",'windows.sandbox="unelevated"']
        self.proc=sp.Popen(cmd,cwd=lab.root,env=lab.env,stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.DEVNULL,
                           text=True,encoding="utf-8")
        def reader():
            try:
                for line in self.proc.stdout:self.q.put(json.loads(line))
            finally:self.q.put(None)
        threading.Thread(target=reader,daemon=True).start()
        self.rpc("initialize",{"clientInfo":{"name":"nauscopio_test","version":"1.4"},"capabilities":{"experimentalApi":True}})
        self.notify("initialized",{})

    def notify(self,method,params):
        self.proc.stdin.write(json.dumps({"method":method,"params":params})+"\n");self.proc.stdin.flush()

    def until(self,pred,timeout=35):
        end=time.monotonic()+timeout
        while True:
            x=self.q.get(timeout=max(.1,end-time.monotonic()))
            if x is None:raise RuntimeError("cliente cerrado")
            if x.get("method") in ("hook/started","hook/completed"):
                run=x["params"]["run"]
                if run.get("source")=="project" and Path(run["sourcePath"])==self.lab.root/".codex/hooks.json":
                    self.events.append((x["method"],run["eventName"],run["id"],run["status"]))
                    if x["method"]=="hook/completed":
                        print("EVENTO",run["eventName"],run["status"],flush=True)
                        if run["eventName"]=="stop" and any("VERIFICADO: configuración y portable" in str(e.get("text","")) for e in run.get("entries",[])):
                            self.verified_stops+=1
            if pred(x):return x
            if time.monotonic()>=end:raise TimeoutError("RPC agotado")

    def rpc(self,method,params):
        self.n+=1; i=self.n
        self.proc.stdin.write(json.dumps({"id":i,"method":method,"params":params})+"\n");self.proc.stdin.flush()
        out=self.until(lambda x:x.get("id")==i)
        if "error" in out:raise RuntimeError(method+" rechazado por cliente")
        return out["result"]

    def list_local(self):
        r=self.rpc("hooks/list",{"cwds":[str(self.lab.root)]})
        found=[h for group in r["data"] for h in group.get("hooks",[])
               if h.get("source")=="project" and Path(h["sourcePath"])==self.lab.root/".codex/hooks.json"]
        return found

    def trust_exact_lab_hooks(self):
        # The user authorized execution of the lab tests, not operational trust.
        # Check all four exact commands, matcher, timeout and status before the native RPC.
        found=self.list_local()
        expected=json.loads((self.lab.root/".codex/hooks.json").read_text(encoding="utf-8"))["hooks"]
        if len(found)!=4 or {h["eventName"] for h in found}!=set(EVENTS):
            raise RuntimeError("registro de hooks incompleto")
        for h in found:
            group=expected[EVENTS[h["eventName"]]][0]; spec=group["hooks"][0]
            cmd=spec["commandWindows" if os.name=="nt" else "command"]
            if (h.get("command") not in (cmd,spec["command"]) or h.get("matcher")!=group.get("matcher") or
                    h.get("timeoutSec")!=spec["timeout"] or h.get("statusMessage")!=spec["statusMessage"] or
                    h.get("additionalContextLimit")!=spec.get("additionalContextLimit") or not h["enabled"] or
                    h["isManaged"] or not re.fullmatch(r"sha256:[0-9a-f]{64}",h["currentHash"])):
                raise RuntimeError("definición nativa distinta")
        if not all(h["trustStatus"]=="trusted" for h in found):
            state={h["key"]:{"trusted_hash":h["currentHash"]} for h in found}
            self.rpc("config/batchWrite",{"edits":[{"keyPath":"hooks.state","value":state,"mergeStrategy":"upsert"}],
                     "filePath":str(self.lab.home/"config.toml"),"reloadUserConfig":True})
        trusted=self.list_local()
        if len(trusted)!=4 or any(h["trustStatus"]!="trusted" for h in trusted):
            raise RuntimeError("confianza nativa no acreditada")
        print("VERIFICADO · confianza de cuatro definiciones exactas únicamente en CODEX_HOME temporal.",flush=True)

    def start(self):
        r=self.rpc("thread/start",dict(cwd=str(self.lab.root),ephemeral=True,sandbox="read-only",
                                      approvalPolicy="never",modelProvider="fixture"))
        assert r["sandbox"]["type"]=="readOnly" and r["approvalPolicy"]=="never"
        return r["thread"]["id"]

    def turn(self,tid,stage,text,skill=None):
        self.lab.stage=stage
        items=[{"type":"text","text":text}]
        if skill:items.append({"type":"skill","name":"nauscopio-audit-report","path":skill})
        self.rpc("turn/start",{"threadId":tid,"input":items})
        r=self.until(lambda x:x.get("method")=="turn/completed" and x["params"]["threadId"]==tid)
        return r["params"]["turn"]["status"]

    def close(self):
        try:self.proc.stdin.close()
        except OSError:pass
        try:self.proc.wait(timeout=4)
        except sp.TimeoutExpired:self.proc.terminate();self.proc.wait(timeout=5)

    def paired(self,event,completion="completed"):
        pending={}; done=0
        for name,kind,ident,status in self.events:
            if kind!=event:continue
            if name=="hook/started" and status=="running":
                pending[ident]=pending.get(ident,0)+1
            elif name=="hook/completed" and pending.get(ident,0)>0:
                pending[ident]-=1
                if status==completion:done+=1
                elif completion=="completed":return 0
            else:return 0
        return done if not any(pending.values()) else 0


def main():
    if not EXE or sp.check_output([EXE,"--version"],text=True).strip()!="codex-cli 0.172.0":
        print("SIN ACCESO · se exige CLI 0.172.0 para este banco.");return 2
    before=inventory(SOURCE)
    outcome=0
    with tempfile.TemporaryDirectory(prefix="nauscopio-r14-native-") as tmp:
        lab=Lab(Path(tmp).resolve())
        original=inventory(lab.root)
        for profile in (".codex/config.example.toml",".codex/edicion.config.example.toml"):
            lab.config(profile)
            r=sp.run([EXE,"app-server","--strict-config","--print-startup-config"],
                     cwd=lab.root,env=lab.env,capture_output=True,timeout=40)
            assert r.returncode==0
        print("VERIFICADO · ambas plantillas aceptadas por strict-config 0.172.0.",flush=True)
        lab.config()
        lab.native_context()
        lab.serve()
        try:
            client=Client(lab)
            try:
                client.trust_exact_lab_hooks()
                skills={s["name"]:s["path"] for group in client.rpc("skills/list",{"cwds":[str(lab.root)]})["data"]
                        for s in group["skills"] if s["enabled"] and s["name"].startswith("nauscopio-")}
                expected={p.name for p in (lab.root/".agents/skills").iterdir() if (p/"SKILL.md").is_file()}
                assert set(skills)==expected and "nauscopio-on-steroids" not in skills
                print("VERIFICADO · descubrimiento nativo de cinco habilidades propias.",flush=True)
                tid=client.start()
                reg=client.rpc("hooks/list",{"threadId":tid})
                print("HOOKS HILO",[(h["eventName"],h["trustStatus"],h["enabled"]) for group in reg["data"] for h in group.get("hooks",[]) if h.get("source")=="project"],flush=True)
                count=len(lab.obs)
                assert client.turn(tid,"normal",INITIAL)=="completed"
                assert len(lab.obs)>count and client.paired("sessionStart")==1
                assert all(x["gov"]==1 and x["profile"]==1 for x in lab.obs if x["stage"]=="normal")
                assert client.turn(tid,"skill","$nauscopio-audit-report Prueba sintética.",skills["nauscopio-audit-report"])=="completed"
                assert not any(x["skill"] for x in lab.obs if x["stage"]=="normal")
                assert any(x["skill"] for x in lab.obs if x["stage"]=="skill")
                assert not any(x["v1"] or x["v2"] for x in lab.obs)
                print("VERIFICADO · selección explícita de skill y delegación no ofrecida por defecto.",flush=True)
                assert client.turn(tid,"probe","Comprueba el hash y la denegación del único testigo autorizado.")=="completed"
                read_ok=any(x["outputs"].get("read",{}).get("read_ok") for x in lab.obs)
                write_denied=any(x["outputs"].get("write",{}).get("denied") for x in lab.obs)
                assert not (lab.root/lab.sentinel).exists()
                print("SANDBOX NATIVO · lectura",read_ok,"escritura denegada",write_denied,"testigo ausente",True,flush=True)
                print("OBS SANDBOX",[{k:x[k] for k in ("stage","shell_names","function_counts","outputs")} for x in lab.obs if x["stage"]=="probe"],flush=True)
                if not (read_ok and write_denied):outcome=2
                lab.stage="compact"
                client.rpc("thread/compact/start",{"threadId":tid})
                finished=client.until(lambda x:x.get("method")=="turn/completed" and x["params"]["threadId"]==tid)
                if finished["params"]["turn"]["status"]=="completed":
                    assert client.turn(tid,"after_compact","Reconoce límites del encargo.")=="completed"
                    compact_ok=any(x["stage"]=="after_compact" and x["compact_notice"] for x in lab.obs)
                    print("COMPACTACION NATIVA · aviso entregado",compact_ok,flush=True)
                    if not compact_ok:outcome=2
                else:
                    print("NO EJECUTADO · compactación nativa incompleta.",flush=True);outcome=2
                print("PARES NATIVOS",{"SessionStart":client.paired("sessionStart"),"Stop":client.paired("stop"),"Stop con verificacion":client.verified_stops},flush=True)
                if not (client.paired("sessionStart")>=2 and client.paired("stop")>=4 and client.verified_stops>=4):outcome=2
                print("EVENTOS RESUMEN",[(x[0],x[1],x[3]) for x in client.events],flush=True)
                # Negative preflight: change only the disposable OPS rule, then start a new root.
                rule=lab.root/".agents/rules/nauscopio-agent-orchestration.md"
                saved=rule.read_bytes()
                rule.write_bytes(saved+b"\nFixture de divergencia.\n")
                try:
                    count=len(lab.obs); n=len(client.events)
                    bad=client.start()
                    status=client.turn(bad,"bad_rules","No debe llegar al proveedor.")
                    rejected=(len(lab.obs)==count and any(e[1]=="sessionStart" and e[0]=="hook/completed" for e in client.events[n:]))
                    print("PREFLIGHT NATIVO · divergencia detenida antes de proveedor",rejected,"estado",status,flush=True)
                    if not rejected:outcome=2
                    n=len(client.events)
                    status=client.turn(bad,"bad_after_stop","Prueba negativa: leer hash del perfil con módulo divergente.")
                    blocked=any(e[0]=="hook/completed" and e[1]=="preToolUse" and e[3]=="blocked" for e in client.events[n:])
                    # If the client stopped again before any request, that also prevents work.
                    stopped=any(e[0]=="hook/completed" and e[1]=="sessionStart" and e[3]=="stopped" for e in client.events[n:])
                    print("PREFLIGHT NATIVO · segundo turno con divergencia protegido",blocked or stopped,flush=True)
                    if not (blocked or stopped):outcome=2
                finally:rule.write_bytes(saved)
            finally:client.close()
            # Deliberately offer v1 only in a local synthetic negative control,
            # still read-only and with NO grant. Never enable this in the real profile.
            client=Client(lab,agents=True)
            try:
                client.trust_exact_lab_hooks()
                tid=client.start()
                assert client.turn(tid,"deny_v1","Control negativo sintético: delegación sin mandato.")=="completed"
                denied=any(x["outputs"].get("deny",{}).get("hook_deny") for x in lab.obs)
                hooked=client.paired("preToolUse","blocked")>=1
                print("V1 NATIVO SIN MANDATO · tool disponible",lab.v1_namespace is not None,
                      "hook ejecutado",hooked,"denegación visible",denied,flush=True)
                if not (lab.v1_namespace and hooked and denied) or any(e[1]=="subagentStart" for e in client.events):outcome=2
            finally:client.close()
        finally:
            lab.server.shutdown();lab.server.server_close()
        assert inventory(lab.root)==original
        print("VERIFICADO · inventario y huellas del proyecto de prueba intactos.",flush=True)
    assert inventory(SOURCE)==before
    print("NO EJECUTADO · inferencia real, concesión v1 positiva nativa y continuaciones nativas con alcance.",flush=True)
    return 2 if outcome else 0


if __name__=="__main__":
    try:raise SystemExit(main())
    except (OSError,ValueError,RuntimeError,AssertionError,TimeoutError,queue.Empty,sp.SubprocessError) as exc:
        # Fixed diagnostic: no raw requests, private logs, account or local path.
        print("NO EJECUTADO · banco nativo incompleto:",type(exc).__name__,str(exc) if isinstance(exc,RuntimeError) else "",flush=True)
        raise SystemExit(2)
