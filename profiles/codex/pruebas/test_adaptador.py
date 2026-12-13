"""Pruebas offline en árboles desechables. No se llama al cliente ni se otorga confianza."""
import json
from hashlib import sha256
from pathlib import Path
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
           limites="Solo esta copia. No cambiar ni publicar.", modulos=["GOV","COD","CNT"],
           pruebas=["Comprobar el ancla"], red=False, publicar=False)


def fixture(name, cwd=ROOT, **patch):
    x = dict(hook_event_name=name, session_id="f", cwd=str(cwd), model="fixture",
             permission_mode="default", transcript_path=None)
    if name == "SessionStart":
        x.update(source="startup")
    elif name == "PreToolUse":
        x.update(turn_id="t", tool_use_id="c", tool_name="spawn_agent",
                 tool_input=dict(message=json.dumps(JOB),fork_turns="none"))
    elif name == "Stop":
        x.update(turn_id="t", stop_hook_active=False, last_assistant_message=None)
    else:
        x.update(turn_id="t", agent_id="a", agent_type="reviewer")
    return dict(x, **patch)


def invoke(name, data, cwd, windows=False, limit=15):
    spec = HOOKS[name][0]["hooks"][0]
    command = spec["commandWindows" if sys.platform=="win32" else "command"]
    argv = shlex.split(command)
    if windows:
        argv = ["pwsh", "-NoProfile", "-NonInteractive", "-Command", spec["commandWindows"]]
    return sp.run(argv, cwd=cwd, input=data if isinstance(data,bytes) else json.dumps(data).encode(),
                  capture_output=True, timeout=limit)


def samples():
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
        for rel in (*API["SOURCES"], "AGENTS.md", SCRIPT, API["CHECK"]):
            target=self.work/rel
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/rel,target)
        (self.work/".git").mkdir()
        self.assertEqual(self.cli("--generate").returncode,0)

    def cli(self,arg):
        return sp.run([sys.executable,"-I","-B",SCRIPT,arg],cwd=self.work,capture_output=True,timeout=10)

    def call(self,name="SessionStart",raw=None,folder=None,**patch):
        folder=folder or self.work
        data=fixture(name,folder)
        data.update(patch)
        r=invoke(name,raw if raw is not None else data,folder)
        self.assertEqual((r.returncode,r.stderr),(0,b""))
        got=json.loads(r.stdout)
        self.assertNotIn("decision",got)
        self.assertNotIn("reason",got)
        self.assertNotIn("DATO_PRIVADO",str(got))
        return got

    def test_build_reproducible_no_overwrite(self):
        self.assertEqual(self.cli("--check").returncode,0)
        self.assertNotEqual(self.cli("--generate").returncode,0)
        for rel in ("AGENTS.override.md",".codex/hooks.json"):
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

    def test_subagent_has_no_authorization(self):
        ctx=self.call("SubagentStart",agent_type="DATO_PRIVADO")["hookSpecificOutput"]
        self.assertEqual(ctx["hookEventName"],"SubagentStart")
        self.assertIn("solo lectura",ctx["additionalContext"])
        self.assertLess(len(ctx["additionalContext"].encode()),512)
        self.assertIn("systemMessage",self.call("SubagentStart",agent_id=None))

    def test_stop_real_checker_and_continuation(self):
        self.assertEqual(self.call("Stop",last_assistant_message="DATO_PRIVADO"),{})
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
        for bad in (b"{",b"",b"null",b"[]",b"\xff",b"x"*(API["LIMIT"]+1)):
            self.assertFalse(self.call(raw=bad)["continue"])
        for patch in (dict(source="unknown"),dict(cwd=str(self.work.parent)),dict(permission_mode="unknown"),
                      dict(hook_event_name="Stop"),dict(extra=True),dict(model=None),dict(transcript_path=4)):
            self.assertFalse(self.call(**patch)["continue"])

    def test_checker_pin_missing_and_untrusted(self):
        path=self.work/API["CHECK"]
        path.write_text("open('prohibido','w')",encoding="utf-8")
        self.assertIn("NO EJECUTADO",self.call("Stop")["systemMessage"])
        self.assertFalse((self.work/"prohibido").exists())
        path.unlink()
        self.assertIn("SIN ACCESO",self.call("Stop")["systemMessage"])

    def test_git_marker_file_nested_missing(self):
        (self.work/".git").rmdir()
        if not any((p/".git").exists() for p in self.work.parents):
            r=invoke("SessionStart",fixture("SessionStart",self.work),self.work)
            self.assertEqual(r.returncode,1)
            self.assertIn(b"raiz Git",r.stderr)
        (self.work/".git").write_text("gitdir: prueba",encoding="utf-8")
        self.assertEqual(self.call(folder=self.work/"tools"),{})
        nested=self.work/"tools"
        (nested/".git").mkdir()
        r=invoke("Stop",fixture("Stop",nested),nested)
        self.assertEqual(r.returncode,1)
        self.assertIn(b"ruta invalida",r.stderr)

    def test_multiple_links(self):
        path=self.work/API["SOURCES"][2]
        (self.work/"segundo").hardlink_to(path)
        self.assertIn("SIN ACCESO",self.call("Stop")["systemMessage"])

    def test_changed_hooks(self):
        (self.work/API["CONFIG"]).write_text("{}",encoding="utf-8")
        self.assertIn("FALLIDO",self.call("Stop")["systemMessage"])

    def test_duplicate_key_cannot_verify(self):
        path=self.work/API["CONFIG"]
        data=path.read_text(encoding="utf-8")
        path.write_text('{"hooks":{},'+data[1:],encoding="utf-8")
        self.assertIn("FALLIDO",self.call("Stop")["systemMessage"])
        self.assertNotEqual(self.cli("--verify").returncode,0)
        self.assertNotEqual(self.cli("--check").returncode,0)

    def test_adapter_pin(self):
        (self.work/SCRIPT).write_text("open('prohibido','w')",encoding="utf-8")
        r=invoke("Stop",fixture("Stop",self.work),self.work)
        self.assertEqual(r.returncode,1)
        self.assertFalse((self.work/"prohibido").exists())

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
        self.assertEqual(self.call("PreToolUse")["hookSpecificOutput"]["permissionDecision"],"deny")
        (self.work/API["GOV"]).write_bytes(original)
        self.assertEqual(self.cli("--verify").returncode,0)

    def test_v2_flat_names(self):
        import re
        match=HOOKS["PreToolUse"][0]["matcher"]
        no_limits={k:v for k,v in JOB.items() if k!="limites"}
        for name in ("collaborationspawn_agent","collaborationfollowup_task",
                     "collaboration.spawn_agent","collaboration/followup_task","Agent","spawn_agent","followup_task"):
            self.assertIsNotNone(re.fullmatch(match,name))
            self.assertEqual(self.call("PreToolUse",tool_name=name),{})
            blocked=self.call("PreToolUse",tool_name=name,tool_input={"message":json.dumps(no_limits)})
            self.assertEqual(blocked["hookSpecificOutput"]["permissionDecision"],"deny")
        for other in ("collaborationwait_agent","collaborationlist_agents","exec_command",
                      "mcp__test__spawn_agent","collaborationXspawn_agent","spawn_agent_extra"):
            self.assertIsNone(re.fullmatch(match,other))

    def test_p1_channels(self):
        import re
        matcher=HOOKS["PreToolUse"][0]["matcher"]
        for name in ("multi_agent_v1send_input","multi_agent_v1.spawn_agent","send_input",
                     "collaborationsend_message","collaboration.followup_task"):
            self.assertIsNotNone(re.fullmatch(matcher,name))
            self.assertEqual(self.call("PreToolUse",tool_name=name),{})
            partial={k:v for k,v in JOB.items() if k!="limites"}
            for args in ({"message":json.dumps(partial)},{"message":"DATO_PRIVADO"},
                         {"items":[{"type":"text","text":json.dumps(JOB)}]},
                         {"message":json.dumps(JOB),"items":[]},{"message":JOB}):
                answer=self.call("PreToolUse",tool_name=name,tool_input=args)
                self.assertEqual(answer["hookSpecificOutput"]["permissionDecision"],"deny")
                self.assertNotIn("DATO_PRIVADO",str(answer))
        for tool in ("send_message","multi_agent_v1wait_agent","mcp__test__send_input",
                     "collaborationinterrupt_agent","multi_agent_v1send_input_more"):
            self.assertIsNone(re.fullmatch(matcher,tool))

    def test_pin_denies_pretooluse(self):
        (self.work/SCRIPT).write_text("open('prohibido','w')",encoding="utf-8")
        r=invoke("PreToolUse",fixture("PreToolUse",self.work),self.work)
        self.assertEqual(r.returncode,2)
        self.assertIn(b"adaptador sin revisar",r.stderr)
        self.assertFalse((self.work/"prohibido").exists())

    def test_delegation_content(self):
        for tool in ("spawn_agent","followup_task","collaboration.spawn_agent","Agent"):
            self.assertEqual(self.call("PreToolUse",tool_name=tool),{})
        editing=dict(JOB,modo="edicion",escribir=["casos/copia.html"])
        self.assertEqual(self.call("PreToolUse",tool_input={"message":json.dumps(editing)}),{})
        for prop in JOB:
            data={k:v for k,v in JOB.items() if k!=prop}
            decision=self.call("PreToolUse",tool_input={"message":json.dumps(data)})
            self.assertEqual(decision["hookSpecificOutput"]["permissionDecision"],"deny")
        for change in (dict(escribir=["p.html"]),dict(lectura=[]),dict(leer=[]),dict(leer=["../origen.html"]),
                       dict(leer=["C:/privado"]),dict(modulos=[]),dict(limites=" "),dict(publicar=True)):
            data=json.dumps(dict(JOB,**change))
            decision=self.call("PreToolUse",tool_input={"message":data})
            self.assertEqual(decision["hookSpecificOutput"]["permissionDecision"],"deny")
        for bad in (b"{}",b"{",b"[]"):
            self.assertEqual(self.call("PreToolUse",raw=bad)["hookSpecificOutput"]["permissionDecision"],"deny")

    def test_stop_no_evidence_no_credit(self):
        path=self.work/API["CHECK"]
        for code in (b"pass",b"print('VERIFICADO')",b"print('DATO_PRIVADO')"):
            path.write_bytes(code)
            pin=sha256(code).hexdigest()
            (self.work/API["CONFIG"]).write_text(json.dumps(API["config"](pin)),encoding="utf-8")
            self.assertIn("NO EJECUTADO",self.cli("--verify").stdout.decode(errors="ignore"))
            r=sp.run([sys.executable,"-I","-B",SCRIPT,"hook","Stop",pin],
                     input=json.dumps(fixture("Stop",self.work)).encode(),cwd=self.work,
                     capture_output=True,timeout=10)
            self.assertEqual(r.returncode,0)
            out=json.loads(r.stdout)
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
        self.assertIn("NO EJECUTADO",self.call("Stop",stop_hook_active=True)["systemMessage"])
        path.write_bytes(previous)
        self.assertEqual(self.call("Stop"),{})
        self.assertEqual(self.cli("--verify").returncode,0)

    def test_timeout_and_incomplete(self):
        for script in (b"raise SystemExit(2)",b"import time; time.sleep(20)"):
            (self.work/API["CHECK"]).write_bytes(script)
            pin=sha256(script).hexdigest()
            (self.work/API["CONFIG"]).write_text(json.dumps(API["config"](pin)),encoding="utf-8")
            r=sp.run([sys.executable,"-I","-B",SCRIPT,"hook","Stop",pin],
                     input=json.dumps(fixture("Stop",self.work)).encode(),cwd=self.work,
                     capture_output=True,timeout=11)
            self.assertEqual(r.returncode,0)
            msg=json.loads(r.stdout)["systemMessage"]
            self.assertIn("NO EJECUTADO",msg)
            if b"sleep" in script:self.assertIn("tiempo agotado",msg)

    @unittest.skipUnless(sys.platform=="win32" and shutil.which("pwsh"),"requiere PowerShell en Windows")
    def test_windows_powershell(self):
        for name in HOOKS:
            r=invoke(name,fixture(name,self.work),self.work,windows=True)
            self.assertEqual(r.returncode,0)
            self.assertNotIn("systemMessage",json.loads(r.stdout))
            if name=="PreToolUse":
                self.assertEqual(json.loads(r.stdout),{})


if __name__=="__main__":
    if sys.argv[1:]==["--vectors"]:
        print(json.dumps(list(samples())))
    else:
        unittest.main()
