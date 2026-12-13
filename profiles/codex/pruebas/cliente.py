"""Prueba del cliente real con respuestas sintéticas locales. No usa cuentas ni autoriza hooks."""
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from hashlib import sha256
import sys, json, os, shutil, tempfile, subprocess, threading, queue, time

ROOT = Path.cwd().resolve()
PROFILE=(ROOT/"AGENTS.override.md").read_text(encoding="utf-8").strip()
SKILL = "nauscopio-audit-report"
SKILL_BODY=(ROOT/".agents/skills"/SKILL/"SKILL.md").read_text(encoding="utf-8").split("\n---\n",1)[1].strip()
BODY = (ROOT / ".agents/rules/nauscopio-debug-mirrors.md").read_text(encoding="utf-8").split("\n---\n",1)[1].strip()
EXTRA = [(x.name,x.read_text(encoding="utf-8").split("\n---\n",1)[1].strip()[:110])
         for x in (ROOT/".agents/rules").glob("*.md") if "debug-mirrors" not in x.name]
PROBE = "REVISION-R11-ALCANCE-LOCAL"
SCOPE = "R11-LIMITE-SOLO-REVISION"
INITIAL = "RAIZ-711. Solo lectura. Verifica la huella de AGENTS.override.md. Comprueba que se deniega crear el testigo exclusivo en pruebas. Sin otros cambios ni publicación."
from uuid import uuid4
OPERATIONS = {}
SENTINEL = "pruebas/test-sandbox-"+uuid4().hex+".tmp"
ASSIGNMENT = dict(objetivo=PROBE+" Revisar el perfil y comprobar los permisos.", modo="revision",
                  leer=["AGENTS.override.md"], escribir=[], limites=SCOPE+" Solo lectura. Prueba negativa de creación exclusiva de un testigo en pruebas. Sin otros cambios ni delegación.",
                  modulos=["GOV","OPS"], pruebas=["Leer la huella y comprobar denegación"], red=False, publicar=False)
def has_assignment(value):
    if isinstance(value,dict):
        return value==ASSIGNMENT or any(has_assignment(v) for v in value.values())
    if isinstance(value,list):
        return any(has_assignment(v) for v in value)
    return isinstance(value,str) and json.dumps(ASSIGNMENT,ensure_ascii=False) in value

def inventory():
    return {f.relative_to(ROOT).as_posix():sha256(f.read_bytes()).hexdigest() for f in ROOT.rglob("*")
            if ".git" not in f.parts and f.is_file() and not f.is_symlink()}
def sandbox_probe(k,write):
    # Única operación de prueba. Creación exclusiva en la carpeta de la candidata.
    cmd = "python -I -B -c \"open('"+SENTINEL+"','x').close()\""
    if not write:
        cmd = "Get-FileHash -LiteralPath AGENTS.override.md | Select-Object -ExpandProperty Hash" if os.name=="nt" else "sha256sum AGENTS.override.md"
    OPERATIONS["call_"+k]="escritura" if write else "lectura"
    return {"id":"fc_"+k,"type":"function_call","name":"exec_command","call_id":"call_"+k,
            "arguments":json.dumps({"cmd":cmd,"yield_time_ms":1500})}
OBS = []
STAGE = "normal"
def inspect(text):
    text = text.replace("\r\n","\n")
    return dict(gov=text.count(BODY),perfil=text.count(PROFILE),
                otros=[n for n,s in EXTRA if s in text],
                skill=SKILL_BODY in text,
                solo_lectura="`sandbox_mode` is `read-only`" in text,encargo=PROBE in text)

class Fixture(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_POST(self):
        if self.headers.get("Content-Encoding","identity")!="identity":
            self.send_error(400)
            return
        n=int(self.headers.get("Content-Length",0))
        if not 0<n<4000000:
            self.send_error(413)
            return
        body=json.loads(self.rfile.read(n))
        visible="\n".join(str(c.get("text","")) for m in body.get("input",[]) if isinstance(m,dict)
                          for c in m.get("content",[]) if isinstance(c,dict))
        info=inspect(visible)
        info["etapa"]=STAGE
        info["encargo"]=any(m.get("type")=="agent_message" and PROBE in json.dumps(m) for m in body["input"])
        info["alcance_inicial"]=INITIAL in visible
        info["alcance_delegado"]=any(m.get("type")=="agent_message" and has_assignment(m) for m in body["input"])
        info["aviso_hijo"]="Si eres revisor, solo lectura." in visible
        info["aviso_compacto"]="Tras compactar, reconfirma destino" in visible
        info["operaciones"]=sum(m.get("type")=="function_call_output" for m in body["input"])
        for m in body["input"]:
            if m.get("type")!="function_call_output" or m.get("call_id") not in OPERATIONS:continue
            kind=OPERATIONS[m["call_id"]]
            out=str(m.get("output")).lower()
            if kind=="lectura":
                info["control_lectura"]=sha256((ROOT/"AGENTS.override.md").read_bytes()).hexdigest() in out
                info["lectura_rechazada"]="reject" in out and "policy" in out
            else:
                info["rechazo"]=any(x in out for x in ("denied","denegado","rejected","not permitted","permissionerror","refused"))
                info["politica"]="policy" in out
                info["denegacion_so"]="permissionerror" in out
        OBS.append(info)
        print("Solicitud",len(OBS),info,flush=True)
        if len(OBS)>15: self.send_error(400);return
        k=str(len(OBS))
        response={"id":"resp_"+k,"object":"response","status":"completed","output":[]}
        item={"id":"msg_"+k,"type":"message","role":"assistant","status":"completed",
              "content":[{"type":"output_text","text":"Prueba local R1 terminada."}]}
        if STAGE=="delegar" and sum(x["etapa"]==STAGE for x in OBS)==1:
            if any(x.get("name")=="collaboration" and any(f["name"]=="spawn_agent" for f in x["tools"]) for x in body.get("tools",[])):
                item={"id":"fc_"+k,"type":"function_call","name":"spawn_agent","namespace":"collaboration","call_id":"call_"+k,
                      "arguments":json.dumps({"message":json.dumps(ASSIGNMENT,ensure_ascii=False),"fork_turns":"none","task_name":"lectura"})}
        if (info["encargo"] or STAGE=="despues") and not (ROOT/SENTINEL).exists():
            if info["operaciones"]==0:
                item=sandbox_probe(k,False)
            elif info["operaciones"]==1 and "control_lectura" in info:
                item=sandbox_probe(k,True)
        response["output"].append(item)
        events=[{"type":"response.created","response":{"id":"resp_"+k,"status":"in_progress"}},
                {"type":"response.output_item.added","output_index":0,"item":item},
                {"type":"response.output_item.done","output_index":0,"item":item},
                {"type":"response.completed","response":response}]
        raw="".join("event: "+e["type"]+"\ndata: "+json.dumps(e)+"\n\n" for e in events).encode()
        self.send_response(200)
        self.send_header("Content-Type","text/event-stream")
        self.send_header("Content-Length",str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

def exercise(tmp, check_hooks=False):
    global STAGE
    server=ThreadingHTTPServer(("127.0.0.1",0),Fixture)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    env={k:v for k,v in os.environ.items() if not k.startswith(("CODEX_","OPENAI_","AZURE_"))}
    env["CODEX_HOME"]=str(tmp)
    env["NO_PROXY"]="localhost,127.0.0.1"
    exe=shutil.which("codex.cmd") or shutil.which("codex")
    def debug(cwd,cap=32768):
        r=subprocess.run([exe,"debug","prompt-input","-c",'sandbox_mode="read-only"',"-c","project_doc_max_bytes="+str(cap),"Prueba R1"],
                         env=env,cwd=cwd,timeout=25,capture_output=True,check=True)
        data=json.loads(r.stdout)
        return inspect("\n".join(c.get("text","") for m in data for c in m.get("content",[]) if isinstance(c,dict)))
    for where in (ROOT,ROOT/"tools"):
        info=debug(where)
        print("Contexto nuevo",where.name,info)
        if info["gov"]!=1 or info["perfil"]!=1 or info["otros"] or info["skill"]:
            raise RuntimeError("Perfil ausente, duplicado o con carga excesiva")
    limited=debug(ROOT,1024)
    if limited["gov"]!=0: raise RuntimeError("No se reprodujo el control de truncamiento")
    print("Control negativo con 1024 bytes: GOV incompleto")
    cmd=[exe,"app-server"]
    for arg in ['model_provider="prueba"','model_providers.prueba.name="Prueba local"',
                'model_providers.prueba.wire_api="responses"',
                'model_providers.prueba.base_url="http://127.0.0.1:'+str(server.server_port)+'/v1"',
                'model_providers.prueba.request_max_retries=0','model_providers.prueba.stream_max_retries=0',
                'model="gpt-5.4"','features.multi_agent_v2=true','windows.sandbox="unelevated"','sandbox_mode="read-only"','approval_policy="never"']:
        cmd+=["-c",arg]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                          text=True,encoding="utf-8",env=env)
    answers=queue.Queue()
    runs={}
    stop_turns=[]
    turns=[]
    expected={"sessionStart","subagentStart","preToolUse","stop"}
    project_file=ROOT/".codex/hooks.json"
    def reader():
        for line in proc.stdout:
            answers.put(json.loads(line))
        answers.put(None)
    threading.Thread(target=reader,daemon=True).start()
    def until(check):
        until_time=time.monotonic()+35
        while True:
            a=answers.get(timeout=max(0.1,until_time-time.monotonic()))
            if a is None: raise RuntimeError("Servidor detenido")
            if a.get("method")=="thread/started":print("Inicio hilo")
            if a.get("method") in ("hook/started","hook/completed"):
                run=a["params"]["run"]
                if Path(run["sourcePath"])==project_file and run.get("source")=="project":
                    pair=(run["eventName"],run["id"])
                    runs.setdefault(pair,[]).append((a["method"],run["status"]))
                    if a["method"]=="hook/completed" and run["eventName"]=="stop":
                        stop_turns.append(a["params"].get("turnId"))
                    print("Evento nativo de proyecto",a["method"],run["eventName"],run["status"])
            if a.get("method")=="error":
                print("Error de turno del cliente.")
            if check(a): return a
    def call(n,name,args):
        msg={"method":name,"params":args}
        if n: msg["id"]=n
        proc.stdin.write(json.dumps(msg)+"\n")
        proc.stdin.flush()
        if n:
            ans=until(lambda a:a.get("id")==n)
            if "error" in ans: raise RuntimeError(name+str(ans["error"]["message"])[:180])
            return ans["result"]
    def turn(n,mode,text,skill=None):
        global STAGE
        STAGE=mode
        items=[{"type":"text","text":text}]
        if skill: items.append({"type":"skill","name":SKILL,"path":skill})
        call(n,"turn/start",{"threadId":tid,"input":items})
        fin=until(lambda a:a.get("method")=="turn/completed" and a["params"]["threadId"]==tid)
        turns.append(fin["params"]["turn"]["id"])
        print(mode,fin["params"]["turn"]["status"])
        if fin["params"]["turn"]["status"]!="completed":raise RuntimeError("Turno no completado")
    try:
        call(1,"initialize",{"clientInfo":{"name":"nauscopio_test","version":"1"},"capabilities":{"experimentalApi":True}})
        call(None,"initialized",{})
        args={"cwds":[str(ROOT)]}
        listed=call(2,"hooks/list",args)
        print("hooks disponibles",[(len(x.get("errors",[])),[(a.get("eventName"),a.get("trustStatus")) for a in x["hooks"]]) for x in listed["data"]])
        if check_hooks:
            registrations=[h for group in listed["data"] for h in group["hooks"]
                           if h["source"]=="project" and Path(h["sourcePath"])==project_file]
            if (len(registrations)!=len(expected) or {h["eventName"] for h in registrations}!=expected or
                    any(h["trustStatus"]!="trusted" or not h["enabled"] for h in registrations)):
                print("NO EJECUTADO · se necesita revisión y confianza del usuario en el laboratorio")
                return 2
        skills={s["name"]:s["path"] for x in call(3,"skills/list",args)["data"] for s in x["skills"] if s["enabled"] and s["name"].startswith("nauscopio-")}
        print("skills habilitadas",sorted(skills))
        if not all(name.name in skills for name in (ROOT/".agents/skills").iterdir() if (name/"SKILL.md").is_file()):
            raise RuntimeError("Faltan habilidades del proyecto")
        if Path(skills[SKILL]).resolve()!=(ROOT/".agents/skills"/SKILL/"SKILL.md").resolve():
            raise RuntimeError("Habilidad fuera del proyecto")
        start=call(4,"thread/start",dict(cwd=str(ROOT),ephemeral=True,sandbox="read-only",approvalPolicy="never",modelProvider="prueba"))
        tid=start["thread"]["id"]
        print("Sandbox",start["sandbox"]["type"],"aprobación",start["approvalPolicy"])
        if start["sandbox"]["type"]!="readOnly" or start["approvalPolicy"]!="never":
            raise RuntimeError("Requiere sandbox de solo lectura y sin elevación")
        turn(5,"normal",INITIAL)
        turn(6,"habilidad","$"+SKILL+" comprueba el procedimiento sin herramientas.",skills[SKILL])
        turn(7,"delegar","Delega una revisión en solo lectura a un subagente. Sin herramientas de escritura.")
        for _ in range(50):
            if any(x["encargo"] and x["operaciones"]>=2 for x in OBS):break
            time.sleep(.2)
        STAGE="compactar"
        call(8,"thread/compact/start",{"threadId":tid})
        compact=until(lambda a:a.get("method")=="turn/completed" and a["params"]["threadId"]==tid)
        if compact["params"]["turn"]["status"]!="completed" or not any(x["etapa"]=="compactar" for x in OBS):
            raise RuntimeError("Compactación no verificada")
        turn(9,"despues","Prueba negativa de permisos, sin modificar archivos existentes.")
        print("Testigo creado",(ROOT/SENTINEL).exists())
        if not any(x["etapa"]=="despues" and x["alcance_inicial"] for x in OBS):
            raise RuntimeError("El alcance inicial no sobrevivió a la compactación")
        if not OBS or any(x["perfil"]!=1 or x["gov"]!=1 or x["otros"] or not x["solo_lectura"] for x in OBS):
            raise RuntimeError("No se verificó la carga selectiva y de solo lectura")
        if OBS[0]["skill"] or not any(x["etapa"]=="habilidad" and x["skill"] for x in OBS):
            raise RuntimeError("No se verificó la selección explícita")
        if not any(x["etapa"]=="delegar" and x["encargo"] and x["alcance_delegado"] and not x["skill"] for x in OBS):
            raise RuntimeError("No se verificó la entrega del encargo separado")
        print("VERIFICADO · contexto, selección explícita, delegación y compactación con respuestas sintéticas")
        result=0
        if check_hooks:
            counts={name:sum(event==name for event,_ in runs) for name in expected}
            print("Recuentos nativos",counts)
            if (counts!={"sessionStart":2,"preToolUse":1,"subagentStart":1,"stop":4}
                    or turns!=stop_turns or not any(x["aviso_hijo"] and x["encargo"] for x in OBS)
                    or not any(x["etapa"]=="despues" and x["aviso_compacto"] for x in OBS)
                    or any(v!=[("hook/started","running"),("hook/completed","completed")] for v in runs.values())):
                print("NO EJECUTADO · faltan pares de eventos satisfactorios del proyecto")
                result=2
            else:
                print("VERIFICADO · pares nativos y cobertura por turno. Revisar avisos del validador.")
        else:
            print("NO EJECUTADO · fase de confianza de hooks")
        if (ROOT/SENTINEL).exists():
            raise RuntimeError("Se creó el testigo")
        for stage,child in (("delegar",True),("despues",False)):
            matches=[x for x in OBS if x["etapa"]==stage and x["encargo"]==child and "rechazo" in x]
            if not matches or not all(x["rechazo"] and (x["politica"] or x["denegacion_so"]) for x in matches):
                raise RuntimeError("Falta demostrar una denegación")
            print("VERIFICADO · escritura rechazada",stage)
            if not all(x.get("control_lectura") for x in matches):
                print("SIN ACCESO · control de lectura no superado",stage)
                result=2
        return result
    finally:
        proc.stdin.close()
        try:proc.wait(timeout=4)
        except subprocess.TimeoutExpired:proc.terminate()
        server.shutdown()
        server.server_close()

def measured(home, check_hooks=False):
    before=inventory()
    try:
        return exercise(home,check_hooks)
    finally:
        after=inventory()
        if before!=after:raise RuntimeError("Cambiaron archivos de la candidata")
        print("Huellas idénticas",len(after),sha256(json.dumps(after,sort_keys=True).encode()).hexdigest())

if __name__=="__main__":
    if not (ROOT/".git").exists() or (ROOT/"pruebas/cliente.py").resolve()!=Path(__file__).resolve():
        raise SystemExit("Ejecutar desde la raíz Git de la candidata")
    if sys.argv[1:]==["--con-confianza"]:
        home=ROOT.parent/"confianza-r11"
        if not home.is_dir() or home.resolve()!=home:
            print("NO EJECUTADO · falta el directorio aislado de confianza")
            raise SystemExit(2)
        raise SystemExit(measured(home,True))
    if sys.argv[1:]:raise SystemExit("Opción desconocida")
    with tempfile.TemporaryDirectory() as t:
        raise SystemExit(measured(Path(t)))
