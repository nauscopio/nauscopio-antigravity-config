"""R1.4: pruebas offline en árboles desechables, sin cliente ni confianza operativa."""
import json
from hashlib import sha256
from pathlib import Path
import re
import runpy
import shlex
import shutil
import subprocess as sp
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ".codex/nauscopio.py"
API = runpy.run_path(str(ROOT / SCRIPT))
SETTINGS = json.loads((ROOT / API["CONFIG"]).read_text(encoding="utf-8"))
HOOKS = SETTINGS["hooks"]
JOB = dict(objetivo="Auditar la copia", modo="revision", leer=["casos/copia.html"], escribir=[],
           limites="Solo esta copia. No cambiar, publicar ni redelegar.", modulos=["GOV","OPS","COD","CNT"],
           pruebas=["Comprobar el ancla"], red=False, publicar=False, delegar=False)
V1 = "multi_agent_v1spawn_agent"
SEND = "multi_agent_v1send_input"
STOP_OK = "VERIFICADO: configuración y portable"


def spawn(job=JOB):
    return {"message": json.dumps(job, ensure_ascii=False), "fork_context": False}


def send(job=JOB, target="hijo-fixture"):
    return {"message": json.dumps(job, ensure_ascii=False), "target": target}


def fixture(name, cwd=ROOT, **patch):
    x = dict(hook_event_name=name, session_id="f", cwd=str(cwd), model="fixture",
             permission_mode="default", transcript_path=None)
    if name == "SessionStart":
        x.update(source="startup")
    elif name == "PreToolUse":
        x.update(turn_id="t", tool_use_id="c", tool_name=V1, tool_input=spawn())
    elif name == "Stop":
        x.update(turn_id="t", stop_hook_active=False, last_assistant_message=None)
    else:
        x.update(turn_id="t", agent_id="a", agent_type="reviewer")
    return dict(x, **patch)


def invoke(name, data, cwd, windows=False, limit=15, hooks=HOOKS):
    spec = hooks[name][0]["hooks"][0]
    command = spec["commandWindows" if sys.platform=="win32" else "command"]
    argv = shlex.split(command)
    if windows:
        argv = ["pwsh", "-NoProfile", "-NonInteractive", "-Command", spec["commandWindows"]]
    return sp.run(argv, cwd=cwd, input=data if isinstance(data,bytes) else json.dumps(data).encode(),
                  capture_output=True, timeout=limit)


def samples():
    # Keep seven historical wire vectors, plus additional positive scope/negative cases in unittest.
    for name in HOOKS:
        for extra in ([{},dict(source="compact")] if name=="SessionStart" else
                      [{},dict(stop_hook_active=True)] if name=="Stop" else
                      [{},dict(tool_input={"message":"Sin alcance"})] if name=="PreToolUse" else [{}]):
            obj=fixture(name,**extra)
            r=invoke(name,obj,ROOT)
            r.check_returncode()
            yield dict(event=name,entrada=obj,salida=json.loads(r.stdout))


class AdapterTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work=Path(tmp.name).resolve()/"copia con espacio y ñ"
        for rel in API["INTEGRITY_FILES"]:
            if rel==API["OVERRIDE"]:
                continue
            target=self.work/rel
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/rel,target)
        (self.work/".git").mkdir()
        (self.work/"casos").mkdir()
        for name in ("copia.html","otro.html"):
            (self.work/"casos"/name).write_text("<p>Testigo ficticio</p>",encoding="utf-8")
        self.scope="-"
        self.regenerate()

    def cli(self,*args):
        return sp.run([sys.executable,"-I","-B",SCRIPT,*args],cwd=self.work,capture_output=True,timeout=10)

    def regenerate(self, calls=None, session="f"):
        # ONLY laboratory fixtures; never mutate the original or trust state.
        for rel in (API["OVERRIDE"],API["MANIFEST"],API["CONFIG"],API["GRANT"]):
            (self.work/rel).unlink(missing_ok=True)
        self.scope="-"
        if calls is not None:
            data=json.dumps(dict(version=1,session_id=session,calls=calls),ensure_ascii=False).encode()
            (self.work/API["GRANT"]).write_bytes(data)
            self.scope=sha256(data).hexdigest()
        r=self.cli("--generate","--scope",self.scope)
        self.assertEqual(r.returncode,0,r.stdout)
        self.hooks=json.loads((self.work/API["CONFIG"]).read_text(encoding="utf-8"))["hooks"]
        self.pin=sha256((self.work/API["MANIFEST"]).read_bytes()).hexdigest()

    def grant(self, job=JOB, names=(V1,SEND)):
        self.regenerate([dict(tool=name,input=spawn(job) if name.endswith("spawn_agent") else send(job))
                         for name in names])

    def call(self,name="SessionStart",raw=None,folder=None,**patch):
        folder=folder or self.work
        data=fixture(name,folder)
        data.update(patch)
        r=invoke(name,raw if raw is not None else data,folder,hooks=self.hooks)
        self.assertEqual((r.returncode,r.stderr),(0,b""),(r.returncode,r.stderr))
        got=json.loads(r.stdout)
        self.assertNotIn("decision",got)
        self.assertNotIn("reason",got)
        self.assertNotIn("DATO_PRIVADO",str(got))
        return got

    def denied(self, **patch):
        return self.assertEqual(self.call("PreToolUse",**patch)["hookSpecificOutput"]["permissionDecision"],"deny")

    def test_build_reproducible_no_overwrite(self):
        self.assertEqual(self.cli("--check").returncode,0)
        self.assertEqual(self.cli("--preflight",self.pin).returncode,0)
        self.assertNotEqual(self.cli("--generate").returncode,0)
        for rel in (API["OVERRIDE"],API["MANIFEST"],API["CONFIG"]):
            self.assertEqual((self.work/rel).read_bytes(),(ROOT/rel).read_bytes())
        self.assertEqual(set(HOOKS),{"SessionStart","SubagentStart","Stop","PreToolUse"})
        for name,groups in HOOKS.items():
            self.assertEqual(len(groups),1)
            self.assertEqual(len(groups[0]["hooks"]),1)
            item=groups[0]["hooks"][0]
            self.assertEqual(item["timeout"],12 if name=="Stop" else 5)
            self.assertEqual(item["commandWindows"],item["command"].replace("python3 ","python ",1))

    def test_all_sources_and_nested_workspace(self):
        for src in ("startup","resume","fork","clear"):
            self.assertEqual(self.call(source=src,folder=self.work/"tools"),{})
        extra=self.call(source="compact")["hookSpecificOutput"]
        self.assertEqual(extra["hookEventName"],"SessionStart")
        self.assertIn("compactar",extra["additionalContext"])
        self.assertLess(len(extra["additionalContext"].encode()),512)

    def test_native_permission_mode_is_not_sandbox_attestation(self):
        # Observed in the native 0.172.0 synthetic readOnly+never root.
        self.assertEqual(self.call(permission_mode="bypassPermissions"),{})
        self.assertIn(STOP_OK,self.call("Stop",permission_mode="bypassPermissions")["systemMessage"])
        self.grant()
        self.denied(permission_mode="bypassPermissions")

    def test_subagent_has_no_authorization(self):
        self.assertIn("FALLIDO",self.call("SubagentStart")["systemMessage"])
        self.grant()
        ctx=self.call("SubagentStart",agent_type="DATO_PRIVADO")["hookSpecificOutput"]
        self.assertEqual(ctx["hookEventName"],"SubagentStart")
        self.assertIn("solo lectura",ctx["additionalContext"])
        self.assertLess(len(ctx["additionalContext"].encode()),512)
        self.assertIn("systemMessage",self.call("SubagentStart",agent_id=None))
        self.denied(agent_id="a",agent_type="reviewer")

    def test_stop_real_checker_and_continuation(self):
        msg=self.call("Stop",last_assistant_message="DATO_PRIVADO")["systemMessage"]
        self.assertIn(STOP_OK,msg)
        self.assertIn("NO EJECUTADO por Stop: aceptación",msg)
        self.assertIn("NO EJECUTADO",self.call("Stop",stop_hook_active=True)["systemMessage"])
        self.assertIn("FALLIDO",self.call("Stop",stop_hook_active="false")["systemMessage"])

    def test_stale_profile_and_gov(self):
        (self.work/"AGENTS.md").write_text("Cambio",encoding="utf-8")
        self.assertFalse(self.call()["continue"])
        self.assertIn("FALLIDO",self.call("Stop")["systemMessage"])
        self.assertNotEqual(self.cli("--check").returncode,0)
        (self.work/API["GOV"]).unlink()
        self.assertIn("SIN ACCESO",self.call()["systemMessage"])

    def test_portable_negative_missing_and_oversize(self):
        portable=self.work/API["SOURCES"][-1]
        portable.write_text("DATO_PRIVADO",encoding="utf-8")
        self.assertIn("FALLIDO",self.call("Stop")["systemMessage"])
        portable.write_bytes(b"x"*(API["LIMIT"]+1))
        self.assertIn("SIN ACCESO",self.call("Stop")["systemMessage"])
        portable.unlink()
        self.assertIn("SIN ACCESO",self.call("Stop")["systemMessage"])

    def test_invalid_payloads_do_not_leak(self):
        for bad in (b"{",b"",b"null",b"[]",b"\xff",b"x"*(API["LIMIT"]+1),b'{"x":NaN}'):
            self.assertFalse(self.call(raw=bad)["continue"])
        for patch in (dict(source="unknown"),dict(cwd=str(self.work.parent)),dict(permission_mode="unknown"),
                      dict(hook_event_name="Stop"),dict(extra=True),dict(model=None),dict(transcript_path=4)):
            self.assertFalse(self.call(**patch)["continue"])

    def test_checker_pin_missing_and_untrusted(self):
        path=self.work/API["CHECK"]
        path.write_text("open('prohibido','w')",encoding="utf-8")
        self.assertIn("FALLIDO",self.call("Stop")["systemMessage"])
        self.assertFalse((self.work/"prohibido").exists())
        self.assertFalse(self.call()["continue"])
        path.unlink()
        self.assertIn("SIN ACCESO",self.call("Stop")["systemMessage"])

    def test_git_marker_file_nested_missing(self):
        (self.work/".git").rmdir()
        if not any((p/".git").exists() for p in self.work.parents):
            r=invoke("SessionStart",fixture("SessionStart",self.work),self.work,hooks=self.hooks)
            self.assertEqual(r.returncode,0)
            self.assertFalse(json.loads(r.stdout)["continue"])
            self.assertIn("raiz Git",json.loads(r.stdout)["systemMessage"])
        (self.work/".git").write_text("gitdir: prueba",encoding="utf-8")
        self.assertEqual(self.call(folder=self.work/"tools"),{})
        nested=self.work/"tools"
        (nested/".git").mkdir()
        r=invoke("Stop",fixture("Stop",nested),nested,hooks=self.hooks)
        self.assertEqual(r.returncode,0)
        self.assertIn("ruta invalida",json.loads(r.stdout)["systemMessage"])

    def test_multiple_links(self):
        path=self.work/API["SOURCES"][2]
        try:
            (self.work/"segundo").hardlink_to(path)
        except PermissionError:
            self.skipTest("SIN ACCESO · el entorno deniega crear el enlace duro de prueba")
        self.assertIn("SIN ACCESO",self.call("Stop")["systemMessage"])

    def test_changed_hooks(self):
        (self.work/API["CONFIG"]).write_text("{}",encoding="utf-8")
        self.assertIn("FALLIDO",self.call("Stop")["systemMessage"])
        self.assertFalse(self.call()["continue"])
        self.denied()

    def test_duplicate_key_cannot_verify(self):
        path=self.work/API["CONFIG"]
        data=path.read_text(encoding="utf-8")
        path.write_text('{"hooks":{},'+data[1:],encoding="utf-8")
        self.assertIn("FALLIDO",self.call("Stop")["systemMessage"])
        self.assertNotEqual(self.cli("--verify").returncode,0)
        self.assertNotEqual(self.cli("--check").returncode,0)

    def test_adapter_pin(self):
        (self.work/SCRIPT).write_text("open('prohibido','w')",encoding="utf-8")
        r=invoke("Stop",fixture("Stop",self.work),self.work,hooks=self.hooks)
        self.assertEqual(r.returncode,0)
        self.assertIn("adaptador sin revisar",json.loads(r.stdout)["systemMessage"])
        self.assertFalse((self.work/"prohibido").exists())
        self.assertFalse(self.call()["continue"])

    def test_complete_sources_once_and_drift_after_compact(self):
        def read(rel): return (self.work/rel).read_text(encoding="utf-8-sig").strip()
        profile=read(API["OVERRIDE"])
        gov=read(API["GOV"]).split("\n---\n",1)[1].strip()
        self.assertEqual(profile.count(gov),1)
        self.assertEqual(profile.count(read("AGENTS.md")),1)
        for rel in API["SOURCES"][1:-1]:
            self.assertNotIn(read(rel).split("\n---\n",1)[1].strip(),profile)
        original=(self.work/API["GOV"]).read_bytes()
        (self.work/API["GOV"]).write_bytes(original+b"\nCambio de prueba\n")
        self.assertFalse(self.call(source="compact")["continue"])
        self.assertNotEqual(self.cli("--verify").returncode,0)
        self.assertIn("No act",self.call("SubagentStart")["hookSpecificOutput"]["additionalContext"])
        self.denied()
        (self.work/API["GOV"]).write_bytes(original)
        self.assertEqual(self.cli("--verify").returncode,0)

    def test_v2_flat_names(self):
        match=HOOKS["PreToolUse"][0]["matcher"]
        self.grant()
        for name in ("collaborationspawn_agent","collaborationfollowup_task",
                     "collaboration.spawn_agent","collaboration/followup_task","Agent","spawn_agent","followup_task",
                     "collaborationsend_message","send_message"):
            self.assertIsNotNone(re.fullmatch(match,name))
            self.denied(tool_name=name)
        for other in ("collaborationwait_agent","collaborationlist_agents",
                      "collaborationXspawn_agent","spawn_agent_extra"):
            self.assertIsNone(re.fullmatch(match,other))

    def test_p1_channels(self):
        matcher=HOOKS["PreToolUse"][0]["matcher"]
        aliases=("multi_agent_v1send_input","multi_agent_v1.spawn_agent","multi_agent_v1/spawn_agent")
        self.grant(names=aliases)
        for name in aliases:
            self.assertIsNotNone(re.fullmatch(matcher,name))
            args=spawn() if name.endswith("spawn_agent") else send()
            self.assertEqual(self.call("PreToolUse",tool_name=name,tool_input=args),{})
            partial={k:v for k,v in JOB.items() if k!="limites"}
            for invalid in (dict(args,message=json.dumps(partial)),dict(args,message="DATO_PRIVADO"),
                            {"items":[{"type":"text","text":json.dumps(JOB)}]},dict(args,items=[]),dict(args,message=JOB)):
                self.denied(tool_name=name,tool_input=invalid)
        for tool in ("send_input","collaborationsend_message","collaboration.followup_task"):
            self.assertIsNotNone(re.fullmatch(matcher,tool))
            self.denied(tool_name=tool)
        for tool in ("multi_agent_v1wait_agent",
                     "collaborationinterrupt_agent","multi_agent_v1send_input_more"):
            self.assertIsNone(re.fullmatch(matcher,tool))

    def test_pin_denies_pretooluse(self):
        (self.work/SCRIPT).write_text("open('prohibido','w')",encoding="utf-8")
        r=invoke("PreToolUse",fixture("PreToolUse",self.work),self.work,hooks=self.hooks)
        self.assertEqual(r.returncode,2)
        self.assertIn(b"adaptador sin revisar",r.stderr)
        self.assertFalse((self.work/"prohibido").exists())

    def test_delegation_content(self):
        self.denied()  # No grant is never authorization.
        self.grant()
        self.assertEqual(self.call("PreToolUse"),{})
        self.assertEqual(self.call("PreToolUse",tool_name=SEND,tool_input=send()),{})
        editing=dict(JOB,modo="edicion",escribir=["casos/copia.html"])
        self.denied(tool_input=spawn(editing))
        for prop in JOB:
            self.denied(tool_input=spawn({k:v for k,v in JOB.items() if k!=prop}))
        for change in (dict(escribir=["p.html"]),dict(lectura=[]),dict(leer=[]),dict(leer=["../origen.html"]),
                       dict(leer=["C:/privado"]),dict(modulos=[]),dict(limites=" "),dict(publicar=True)):
            self.denied(tool_input=spawn(dict(JOB,**change)))
        for bad in (b"{}",b"{",b"[]"):
            self.denied(raw=bad)

    def test_stop_no_evidence_no_credit(self):
        path=self.work/API["CHECK"]
        for code in (b"pass",b"print('VERIFICADO')",b"print('DATO_PRIVADO')"):
            path.write_bytes(code)
            self.regenerate()  # explicit new pin only in the laboratory
            self.assertIn("NO EJECUTADO",self.cli("--verify").stdout.decode(errors="ignore"))
            out=self.call("Stop")
            self.assertEqual(set(out),{"systemMessage"})
            self.assertIn("NO EJECUTADO",out["systemMessage"])
            self.assertNotIn("DATO_PRIVADO",out["systemMessage"])

    def test_persistent_mismatch_never_continues(self):
        path=self.work/API["SOURCES"][-1]
        previous=path.read_bytes()
        path.write_bytes(previous+b"\nextra\n")
        for _ in range(3):
            self.assertIn("FALLIDO",self.call("Stop")["systemMessage"])
            self.assertEqual(self.cli("--verify").returncode,1)
        self.assertIn("FALLIDO",self.call("Stop",stop_hook_active=True)["systemMessage"])
        path.write_bytes(previous)
        self.assertIn(STOP_OK,self.call("Stop")["systemMessage"])
        self.assertEqual(self.cli("--verify").returncode,0)

    def test_timeout_and_incomplete(self):
        for script in (b"raise SystemExit(2)",b"import time; time.sleep(20)"):
            (self.work/API["CHECK"]).write_bytes(script)
            self.regenerate()
            msg=self.call("Stop")["systemMessage"]
            self.assertIn("NO EJECUTADO",msg)
            if b"sleep" in script:self.assertIn("tiempo agotado",msg)

    @unittest.skipUnless(sys.platform=="win32" and shutil.which("pwsh"),"requiere PowerShell en Windows")
    def test_windows_powershell(self):
        self.grant()
        for name in HOOKS:
            r=invoke(name,fixture(name,self.work),self.work,windows=True,hooks=self.hooks)
            self.assertEqual(r.returncode,0)
            obj=json.loads(r.stdout)
            if name=="Stop":self.assertIn(STOP_OK,obj["systemMessage"])
            else:self.assertNotIn("systemMessage",obj)
            if name=="PreToolUse": self.assertEqual(obj,{})

    # Additional R1.4 regression cases, separate from the historical test names.
    def test_preflight_all_rules_missing_and_divergent(self):
        for rel in API["SOURCES"]:
            p=self.work/rel
            before=p.read_bytes()
            p.unlink()
            self.assertNotEqual(self.cli("--check").returncode,0)
            self.assertFalse(self.call()["continue"])
            self.denied()
            p.write_bytes(before+b"\nCambio\n")
            self.assertNotEqual(self.cli("--preflight",self.pin).returncode,0)
            self.assertFalse(self.call(source="compact")["continue"])
            self.denied()
            p.write_bytes(before)
        self.assertEqual(self.cli("--preflight",self.pin).returncode,0)

    def test_integrity_gate_on_supported_local_tools(self):
        names=("Bash","exec_command","shell_command","apply_patch","Edit","Write","mcp__fixture__read")
        matcher=HOOKS["PreToolUse"][0]["matcher"]
        for name in names:
            self.assertIsNotNone(re.fullmatch(matcher,name))
            self.assertEqual(self.call("PreToolUse",tool_name=name,tool_input={"command":"fixture"}),{})
        rule=self.work/API["SOURCES"][4]
        before=rule.read_bytes()
        rule.write_bytes(before+b"\\nDivergencia")
        self.assertFalse(self.call()["continue"])
        for name in names:
            self.denied(tool_name=name,tool_input={"command":"fixture"})
        rule.write_bytes(before)

    def test_manifest_external_anchor_and_no_silent_repin(self):
        self.assertNotEqual(self.cli("--preflight","0"*64).returncode,0)
        original=(self.work/API["MANIFEST"]).read_bytes()
        data=json.loads(original)
        data["files"].pop(API["SOURCES"][2])
        (self.work/API["MANIFEST"]).write_text(json.dumps(data),encoding="utf-8")
        self.assertFalse(self.call()["continue"])
        self.denied()
        self.assertNotEqual(self.cli("--check").returncode,0)
        (self.work/API["MANIFEST"]).write_bytes(original)
        self.assertEqual(self.cli("--preflight",self.pin).returncode,0)

    def test_grant_scope_and_session_continuations(self):
        self.grant()
        self.assertEqual(self.cli("--preflight",self.pin,"--scope",self.scope).returncode,0)
        self.assertNotEqual(self.cli("--check").returncode,0)
        self.assertEqual(self.call("PreToolUse"),{})
        self.denied(session_id="otra")
        self.assertFalse(self.call(session_id="otra",source="compact")["continue"])
        self.denied(agent_id="hijo")
        self.denied(agent_type="reviewer")
        self.denied(tool_input=spawn(dict(JOB,leer=["casos/otro.html"])))
        self.denied(tool_input=spawn(dict(JOB,limites="Otro encargo")))
        self.denied(tool_name=SEND,tool_input=send(target="otro"))
        self.denied(tool_name=SEND,tool_input=dict(send(),interrupt=True))
        self.denied(tool_input=dict(spawn(),fork_context=True))
        self.denied(tool_input=dict(spawn(),items=None))
        self.denied(tool_input=dict(spawn(),model="otro"))
        self.denied(permission_mode="bypassPermissions")
        self.assertEqual(self.call("PreToolUse",tool_name=SEND,tool_input=send()),{})
        # A local rewrite is not a new grant even if structurally valid.
        p=self.work/API["GRANT"]
        grant=json.loads(p.read_bytes())
        grant["session_id"]="otra"
        p.write_text(json.dumps(grant),encoding="utf-8")
        self.denied(session_id="otra")
        self.assertFalse(self.call()["continue"])

    def test_windows_and_protected_paths_rejected_before_authorization(self):
        self.grant()
        for route in (".git/fixture.txt","casos/NUL.txt","casos/COM1.txt","casos/LPT².txt",
                      "casos/CONIN$","casos/copia.html.","casos/../copia.html","casos//copia.html",
                      "casos/ copia.html","casos/.env","casos/.ssh/key","casos/archivo:ads"):
            self.denied(tool_input=spawn(dict(JOB,leer=[route])))
        for patch in (dict(red=True),dict(delegar=True),dict(publicar=True),dict(escribir=["casos/otro.html"]),
                      dict(modulos=["GOV","GOV","OPS"]),dict(modulos=["GOV"])):
            self.denied(tool_input=spawn(dict(JOB,**patch)))
        # Check the contract itself (not just inequality against the grant).
        for route in (".git/fixture.txt","casos/NUL.txt","casos/COM1.txt","casos/LPT².txt","casos/CONIN$"):
            with self.assertRaises((ValueError,OSError)):
                API["check_task"](V1,spawn(dict(JOB,leer=[route])))

    def test_extra_rules_skills_and_nested_profile(self):
        folder=self.work/".agents/skills"/"fixture-extra"
        folder.mkdir()
        (folder/"SKILL.md").write_text("Fixture",encoding="utf-8")
        self.assertFalse(self.call()["continue"])
        self.denied()
        shutil.rmtree(folder)
        p=self.work/"tools"/"AGENTS.override.md"
        p.write_text("Fixture",encoding="utf-8")
        self.assertFalse(self.call(folder=self.work/"tools")["continue"])
        p.unlink()
        self.assertEqual(self.call(folder=self.work/"tools"),{})

    def test_grant_not_enabled_by_file_presence(self):
        (self.work/API["GRANT"]).write_text('{"version":1,"session_id":"f","calls":[]}',encoding="utf-8")
        self.assertFalse(self.call()["continue"])
        self.denied()

    def test_profiles_and_budget(self):
        import tomllib
        for rel,mode in ((".codex/config.example.toml","read-only"),
                         (".codex/edicion.config.example.toml","workspace-write")):
            cfg=tomllib.loads((self.work/rel).read_text(encoding="utf-8"))
            self.assertEqual(cfg["sandbox_mode"],mode)
            self.assertEqual(cfg["approval_policy"],"never")
            self.assertEqual(cfg["web_search"],"disabled")
            self.assertIs(cfg["agents"]["enabled"],False)
            self.assertIs(cfg["features"]["multi_agent_v2"],False)
            if mode=="workspace-write":self.assertIs(cfg["sandbox_workspace_write"]["network_access"],False)
        self.assertLess((self.work/API["OVERRIDE"]).stat().st_size,15735)
        self.assertNotIn("Orchestrator",(self.work/API["OVERRIDE"]).read_text(encoding="utf-8"))


if __name__=="__main__":
    if sys.argv[1:]==["--vectors"]:
        print(json.dumps(list(samples())))
    else:
        unittest.main()
