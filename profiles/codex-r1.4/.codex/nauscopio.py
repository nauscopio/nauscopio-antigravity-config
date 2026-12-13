"""R1.4 candidata. Python 3.10+. Hooks acotados, sin red, historial ni escritura.
La integridad se ancla a una huella revisada fuera del árbol mutable. Los hooks
son controles complementarios, no un sandbox ni una autorización de usuario.
"""
from hashlib import sha256
import json
from pathlib import Path
import re
import stat
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
GOV = ".agents/rules/nauscopio-debug-mirrors.md"
CHECK = "tools/check_config_sync.py"
SOURCES = (GOV, ".agents/rules/nauscopio-audit-code.md", ".agents/rules/nauscopio-audit-content.md",
           ".agents/rules/nauscopio-translation.md", ".agents/rules/nauscopio-agent-orchestration.md",
           "NAUSCOPIO-Directivas-IA-V11.2.3-R3.md")
OVERRIDE = "AGENTS.override.md"
CONFIG = ".codex/hooks.json"
MANIFEST = ".codex/integrity.json"
GRANT = ".codex/alcance.json"
HEADER = "# Nauscopio · Codex R1.4 · generado desde AGENTS.md y GOV"
EVENTS = {"SessionStart": 5, "SubagentStart": 5, "Stop": 12, "PreToolUse": 5}
# Include the previously observed names and ambiguous aliases so they are denied
# instead of skipped. Only explicitly namespaced v1 calls can pass the grant.
DELEGATION = r"Agent|(?:(?:multi_agent_v1|collaboration)[./]?)?spawn_agent|(?:multi_agent_v1[./]?)?send_input|(?:collaboration[./]?)?followup_task|(?:collaboration[./]?)?send_message"
# SessionStart can stop its current turn, not guarantee future turns. Check
# integrity before supported local tools with material side effects, too.
LOCAL = r"Bash|exec_command|shell_command|apply_patch|Edit|Write|mcp__.*"
MATCH = r"^(?:" + DELEGATION + "|" + LOCAL + r")$"
V1 = r"^multi_agent_v1[./]?(spawn_agent|send_input)$"
LIMIT = 2 ** 20
NOTE = ("Nauscopio R1.4. Respeta GOV-06 y el alcance explícito. "
        "Si falta GOV-01 a GOV-10, lee el módulo antes de actuar. Sin permisos nuevos.")
CHILD = (" Si eres revisor, solo lectura. No redelegues, no heredes historial, no uses red ni publiques. "
         "Si no consta el mandato completo, detente.")
COMPACT = (" Tras compactar, reconfirma destino, restricciones y pruebas pendientes. "
           "Si se perdió el alcance, detente antes de actuar.")
INTEGRITY_FILES = (*SOURCES, "AGENTS.md", OVERRIDE, ".codex/nauscopio.py", CHECK,
                   ".codex/config.example.toml", ".codex/edicion.config.example.toml",
                   "DESIGN.md", "docs/regresiones.md",
                   "tools/validate_local.py", "tools/audit_nauscopio.py", "tools/check_design_tokens.py",
                   "tools/test_validate_local.py", "tools/test_audit_nauscopio.py",
                   "tools/test_check_design_tokens.py", "tools/test_check_config_sync.py",
                   "tools/test_stop_check.py",
                   ".agents/hooks.json", ".agents/hooks/stop-check.mjs",
                   ".agents/skills/nauscopio-audit-report/SKILL.md",
                   ".agents/skills/nauscopio-editorial/SKILL.md",
                   ".agents/skills/nauscopio-editorial/correcciones-estilo.md",
                   ".agents/skills/nauscopio-frontend-design/SKILL.md",
                   ".agents/skills/nauscopio-frontend-design/references/pruebas-visuales.md",
                   ".agents/skills/nauscopio-release/SKILL.md",
                   ".agents/skills/nauscopio-translate/SKILL.md")
HEX = re.compile(r"[0-9a-f]{64}")
RESERVED = re.compile(r"(?:CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|COM[1-9¹²³]|LPT[1-9¹²³])", re.I)


def regular(rel, limit=LIMIT):
    p = ROOT / rel
    current = ROOT
    for part in p.relative_to(ROOT).parts:
        if part in ("", ".", ".."):
            raise OSError("ruta inválida")
        current /= part
        meta = current.lstat()
        if stat.S_ISLNK(meta.st_mode) or getattr(meta, "st_file_attributes", 0) & 1024:
            raise OSError("enlace no permitido")
    if not stat.S_ISREG(meta.st_mode) or meta.st_size > limit or meta.st_nlink != 1:
        raise OSError("archivo ausente, externo o excesivo")
    return p


def read(rel):
    return regular(rel).read_text(encoding="utf-8-sig")


def digest(rel):
    return sha256(regular(rel).read_bytes()).hexdigest()


def unique_pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("clave repetida")
        result[key] = value
    return result


def load_json(text):
    return json.loads(text, object_pairs_hook=unique_pairs,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError("constante JSON inválida")))


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False)


def module_body(rel):
    text = read(rel)
    if not text.startswith("---\n") or "\n---\n" not in text:
        raise ValueError("front matter ausente")
    return text.split("\n---\n", 1)[1].strip()


def check_portable():
    text = read(SOURCES[-1])
    marker = "\n\n# Gobernanza e Invariantes"
    if marker not in text or text != text.split(marker, 1)[0] + "\n\n" + "\n\n---\n\n".join(
            module_body(rel) for rel in SOURCES[:-1]) + "\n":
        raise ValueError("portable divergente")


def render():
    gov = module_body(GOV)
    if re.findall(r"^## .GOV-(\d\d). ", gov, re.M) != [f"{i:02}" for i in range(1, 11)]:
        raise ValueError("GOV incompleto")
    project = read("AGENTS.md").strip()
    if not project or gov in project:
        raise ValueError("perfil vacío o GOV duplicado")
    text = HEADER + "\n\n" + gov + "\n\n" + project + "\n"
    if len(text.encode()) > 32768:
        raise ValueError("presupuesto del proyecto excedido")
    return text


def config(pin=None, scope="-", adapter_pin=None):
    pin = pin or digest(MANIFEST)
    adapter_pin = adapter_pin or digest(".codex/nauscopio.py")
    if not HEX.fullmatch(pin) or not HEX.fullmatch(adapter_pin) or scope != "-" and not HEX.fullmatch(scope):
        raise ValueError("huella inválida")
    # Verify the exact bytes that are executed; do not import project modules.
    # An expected launcher failure returns a blocking JSON for SessionStart or
    # exit 2 for PreToolUse, not a generic nonzero exit that may fail open.
    launcher = (
        ' -I -B -c "from pathlib import Path;import hashlib,sys,json;'
        "ev=sys.argv[2];abort=lambda s: ((print(s,file=sys.stderr),sys.exit(2)) if ev=='PreToolUse' else "
        "(print(json.dumps(dict(systemMessage=s,**({'continue':False,'stopReason':s} if ev=='SessionStart' else {})))),sys.exit(0)));"
        "d=Path.cwd().resolve();r=next((x for x in (d,*d.parents) if (x/'.git').exists()),None);"
        "r or abort('Nauscopio R1.4: falta raiz Git');p=r/'.codex/nauscopio.py';"
        "safe=lambda x: not x.is_symlink() and not (getattr(x.lstat(),'st_file_attributes',0) & 1024) and x.lstat().st_nlink==1;"
        "(p.parent.exists() and not p.parent.is_symlink() and not (getattr(p.parent.lstat(),'st_file_attributes',0)&1024) and p.exists() and safe(p)) or abort('Nauscopio R1.4: ruta invalida');"
        "b=p.read_bytes() if p.resolve()==p and p.is_file() and p.stat().st_size<=1048576 else b'';"
        f"(hashlib.sha256(b).hexdigest()=='{adapter_pin}') or abort('Nauscopio R1.4: adaptador sin revisar');"
        "exec(compile(b,str(p),'exec'),dict(__name__='__main__',__file__=str(p)))\" hook "
    )
    handlers = {}
    for event, timeout in EVENTS.items():
        cmd = launcher + event + " " + pin + " " + scope
        spec = dict(type="command", command="python3" + cmd, commandWindows="python" + cmd,
                    timeout=timeout, statusMessage="Nauscopio R1.4 · " + event)
        if event in ("SessionStart", "SubagentStart"):
            spec["additionalContextLimit"] = 512
        group = {"hooks": [spec]}
        if event == "PreToolUse":
            group["matcher"] = MATCH
        handlers[event] = [group]
    return {"hooks": handlers}


def check_path(path):
    if not isinstance(path, str) or not path or re.search(r'[\\:*?"<>|\x00-\x1f]', path):
        raise ValueError("ruta inválida")
    for p in path.split("/"):
        if (p in ("", ".", "..") or p.endswith((" ", ".")) or p != p.strip()
                or p.casefold() in {".git", ".ssh", ".env", "auth.json", "credentials", "alcance.json"}
                or p.casefold().startswith(".env.") or RESERVED.fullmatch(p.split(".", 1)[0].rstrip())):
            raise ValueError("ruta prohibida")
    # Only existing regular files in the scoped, sanitized copy. This does not
    # enforce reads by Codex. The independent sandbox remains essential.
    regular(path, limit=64 * LIMIT)


def check_task(tool, args):
    kind = re.fullmatch(V1, tool)
    if not kind or not isinstance(args, dict):
        raise ValueError("ruta de delegación no acreditada")
    if kind[1] == "spawn_agent":
        # v1 does not need inherited history or model/agent overrides.
        if set(args) != {"message", "fork_context"} or args["fork_context"] is not False:
            raise ValueError("creación ambigua o con historial")
    elif set(args) not in ({"message", "target"}, {"message", "target", "interrupt"}) or (
            not isinstance(args["target"], str) or not args["target"].strip() or
            args.get("interrupt", False) is not False):
        raise ValueError("continuación ambigua")
    message = args.get("message")
    if not isinstance(message, str) or not message.strip():
        raise ValueError("mensaje no textual")
    job = load_json(message)
    expected = {"objetivo", "modo", "leer", "escribir", "limites", "modulos", "pruebas", "red", "publicar", "delegar"}
    if not isinstance(job, dict) or set(job) != expected:
        raise ValueError("contrato incompleto")
    if any(not isinstance(job[k], str) or not job[k].strip() for k in ("objetivo", "limites")):
        raise ValueError("contrato incompleto")
    for k in ("leer", "modulos", "pruebas"):
        if (not isinstance(job[k], list) or not job[k] or
                not all(isinstance(s, str) and s.strip() for s in job[k]) or len(set(job[k])) != len(job[k])):
            raise ValueError("lista inválida")
    if not {"GOV", "OPS"} <= set(job["modulos"]) <= {"GOV", "COD", "CNT", "TRA", "OPS"}:
        raise ValueError("módulos insuficientes")
    if (job["modo"] != "revision" or job["escribir"] != [] or
            any(job[k] is not False for k in ("red", "publicar", "delegar"))):
        raise ValueError("delegación fuera de revisión restringida")
    if len({s.casefold() for s in job["leer"]}) != len(job["leer"]):
        raise ValueError("rutas duplicadas")
    for path in job["leer"]:
        check_path(path)
    return job


def load_grant(pin):
    if pin == "-":
        if (ROOT / GRANT).exists() or (ROOT / GRANT).is_symlink():
            raise ValueError("alcance presente pero no fijado")
        return None
    raw = regular(GRANT).read_bytes()
    if not HEX.fullmatch(pin) or sha256(raw).hexdigest() != pin:
        raise ValueError("alcance no autorizado")
    grant = load_json(raw.decode("utf-8-sig"))
    if (not isinstance(grant, dict) or set(grant) != {"version", "session_id", "calls"} or
            type(grant["version"]) is not int or grant["version"] != 1 or
            not isinstance(grant["session_id"], str) or not grant["session_id"].strip() or
            not isinstance(grant["calls"], list) or not 1 <= len(grant["calls"]) <= 16):
        raise ValueError("alcance inválido")
    seen = set()
    for call in grant["calls"]:
        if not isinstance(call, dict) or set(call) != {"tool", "input"}:
            raise ValueError("alcance inválido")
        check_task(call["tool"], call["input"])
        key = canonical(call)
        if key in seen:
            raise ValueError("llamada duplicada")
        seen.add(key)
    return grant


def inventory_check():
    # Reject unexpected runtime rule/skill files and links; bounded tree.
    expected = {p for p in INTEGRITY_FILES if p.startswith((".agents/rules/", ".agents/skills/"))}
    found = set()
    dirs = [ROOT / ".agents/rules", ROOT / ".agents/skills"]
    # Do not follow symlinks or reparse points (including directory junctions).
    for parent in (ROOT / ".agents", *dirs):
        meta = parent.lstat()
        if not stat.S_ISDIR(meta.st_mode) or getattr(meta, "st_file_attributes", 0) & 1024:
            raise OSError("raíz de reglas/habilidades inválida")
    count = 0
    while dirs:
        folder = dirs.pop()
        for p in folder.iterdir():
            count += 1
            if count > 128:
                raise ValueError("inventario de reglas/habilidades excesivo")
            meta = p.lstat()
            if stat.S_ISLNK(meta.st_mode) or getattr(meta, "st_file_attributes", 0) & 1024:
                raise OSError("enlace en reglas/habilidades")
            if stat.S_ISDIR(meta.st_mode):
                dirs.append(p)
            elif stat.S_ISREG(meta.st_mode):
                found.add(p.relative_to(ROOT).as_posix())
            else:
                raise OSError("entrada no regular")
    if found != expected:
        raise ValueError("inventario de reglas/habilidades distinto")


def preflight(pin, scope="-"):
    raw = regular(MANIFEST).read_bytes()
    if not isinstance(pin, str) or not HEX.fullmatch(pin) or sha256(raw).hexdigest() != pin:
        raise ValueError("manifiesto sin anclaje válido")
    data = load_json(raw.decode("utf-8-sig"))
    if (not isinstance(data, dict) or set(data) != {"version", "files"} or data["version"] != "R1.4" or
            not isinstance(data["files"], dict) or set(data["files"]) != set(INTEGRITY_FILES)):
        raise ValueError("manifiesto incompleto")
    for rel, expected in data["files"].items():
        if not isinstance(expected, str) or not HEX.fullmatch(expected) or digest(rel) != expected:
            raise ValueError("integridad de configuración fallida")
    inventory_check()
    if read(OVERRIDE) != render():
        raise ValueError("perfil divergente")
    check_portable()
    if canonical(load_json(read(CONFIG))) != canonical(config(pin, scope, data["files"][".codex/nauscopio.py"])):
        raise ValueError("definición de hooks distinta")
    return data, load_grant(scope)


def generate(scope="-"):
    targets = (OVERRIDE, MANIFEST, CONFIG)
    for rel in targets:
        p = ROOT / rel
        if p.exists() or p.is_symlink():
            raise FileExistsError("Destino ocupado. Genera en una copia limpia.")
    # No automatic re-approval. Only an explicit generation in a new copy.
    check_portable()
    inventory_check()
    load_grant(scope)
    profile = render()
    files = {rel: (sha256(profile.encode()).hexdigest() if rel == OVERRIDE else digest(rel))
             for rel in INTEGRITY_FILES}
    manifest = json.dumps({"version": "R1.4", "files": files}, sort_keys=True, indent=2, ensure_ascii=True) + "\n"
    pin = sha256(manifest.encode()).hexdigest()
    hooks = json.dumps(config(pin, scope), indent=2, ensure_ascii=False) + "\n"
    for rel, value in zip(targets, (profile, manifest, hooks)):
        with (ROOT / rel).open("x", encoding="utf-8", newline="\n") as f:
            f.write(value)


def envelope(obj, name):
    if not isinstance(obj, dict) or obj.get("hook_event_name") != name or name not in EVENTS:
        raise ValueError()
    fields = ["session_id", "cwd", "model"]
    optional_text = ["transcript_path"]
    if name != "SessionStart":
        fields.append("turn_id")
    if name == "SessionStart" and obj.get("source") not in ("startup", "resume", "fork", "clear", "compact"):
        raise ValueError()
    if name == "SubagentStart":
        fields.extend(["agent_id", "agent_type"])
    if name == "Stop":
        optional_text.append("last_assistant_message")
        if type(obj.get("stop_hook_active")) is not bool:
            raise ValueError()
    allowed = set(fields + optional_text + ["hook_event_name", "permission_mode"])
    if name == "SessionStart":
        allowed.add("source")
    if name == "Stop":
        allowed.add("stop_hook_active")
    if name == "PreToolUse":
        fields.extend(["tool_name", "tool_use_id"])
        allowed.update(["tool_name", "tool_use_id", "tool_input"])
        for k in ("agent_id", "agent_type"):
            if k in obj:
                allowed.add(k)
                fields.append(k)
    if set(obj) != allowed or any(not isinstance(obj[k], str) or not obj[k] for k in fields):
        raise ValueError()
    if any(k not in obj or not isinstance(obj[k], (str, type(None))) for k in optional_text):
        raise ValueError()
    # Native 0.172.0 can report bypassPermissions for readOnly+never.
    # This wire field is not an attestation of the effective OS sandbox.
    if obj.get("permission_mode") not in ("default", "acceptEdits", "plan", "dontAsk", "bypassPermissions"):
        raise ValueError()
    cwd = Path(obj["cwd"])
    actual = Path.cwd().resolve(strict=True)
    if not cwd.is_absolute() or cwd != actual or not actual.is_relative_to(ROOT):
        raise ValueError()
    # Do not claim that a nested overriding instruction was the reviewed one.
    for directory in (actual, *actual.parents):
        if directory == ROOT:
            break
        if any((directory / f).exists() or (directory / f).is_symlink()
               for f in ("AGENTS.md", "AGENTS.override.md")):
            raise ValueError("instrucciones anidadas no revisadas")


def warn(name, message):
    if name == "PreToolUse":
        return {"hookSpecificOutput": {"hookEventName": name, "permissionDecision": "deny",
            "permissionDecisionReason": "Nauscopio R1.4 · delegación no autorizada o integridad no acreditada. No reintentar ni usar otro canal."}}
    out = {"systemMessage": "Nauscopio R1.4 · " + message}
    if name == "SessionStart":
        out.update({"continue": False, "stopReason": "Revisar GOV y la integridad antes de continuar."})
    elif name == "SubagentStart":
        out["hookSpecificOutput"] = {"hookEventName": name, "additionalContext":
            "Entrada o perfil sin verificar. No actúes ni escribas. Comunica el bloqueo al coordinador."}
    return out


def verify(pin, scope="-", checked=None):
    data, _ = checked if checked is not None else preflight(pin, scope)
    validator = regular(CHECK).read_bytes()
    if sha256(validator).hexdigest() != data["files"][CHECK]:
        raise ValueError("validador divergente")
    r = subprocess.run([sys.executable, "-I", "-B", "-", "--master", str(ROOT)], cwd=ROOT, timeout=6,
                       input=validator, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode == 0:
        if r.stdout.splitlines() == [b"VERIFICADO: portable y comprobaciones solicitadas",
                                     b"Discrepancias: 0 | incompletas: 0"] and not r.stderr:
            return None
        return warn("Stop", "NO EJECUTADO · salida sin evidencia suficiente. No declarar validación.")
    if r.returncode == 1:
        return warn("Stop", "FALLIDO · revisar la sincronización del portable y el validador local.")
    return warn("Stop", "NO EJECUTADO · comprobación incompleta. Revisar tools/check_config_sync.py.")


def run(obj, name, pin, scope="-"):
    envelope(obj, name)
    checked = preflight(pin, scope)
    _, grant = checked
    if name == "PreToolUse":
        if re.fullmatch(LOCAL, obj["tool_name"]):
            # Native sandbox/approval is still authoritative. Never return allow.
            return {}
        if (grant is None or obj["session_id"] != grant["session_id"] or "agent_id" in obj or
                "agent_type" in obj or obj["permission_mode"] == "bypassPermissions"):
            return warn(name, "")
        try:
            check_task(obj["tool_name"], obj["tool_input"])
            wanted = canonical({"tool": obj["tool_name"], "input": obj["tool_input"]})
            if wanted not in {canonical(x) for x in grant["calls"]}:
                raise ValueError("llamada distinta del mandato fijado")
        except (ValueError, RecursionError, TypeError, OSError):
            return warn(name, "")
        return {}
    if name == "SubagentStart":
        if grant is None or obj["session_id"] != grant["session_id"]:
            return warn(name, "FALLIDO · subagente sin mandato de sesión acreditado.")
        return {"hookSpecificOutput": {"hookEventName": name, "additionalContext": NOTE + CHILD}}
    if name == "SessionStart":
        if grant is not None and obj["session_id"] != grant["session_id"]:
            return warn(name, "FALLIDO · alcance fijado para otra sesión.")
        if obj["source"] == "compact":
            return {"hookSpecificOutput": {"hookEventName": name, "additionalContext": NOTE + COMPACT}}
        return {}
    if obj["stop_hook_active"]:
        return warn(name, "NO EJECUTADO · continuación previa. No se repiten controles de aceptación.")
    result = verify(pin, scope, checked)
    return result or {"systemMessage": "Nauscopio R1.4 · VERIFICADO: configuración y portable. NO EJECUTADO por Stop: aceptación del encargo; ejecutar solo las pruebas pertinentes."}


def main(args):
    if args and args[0] in ("--generate", "--check", "--verify", "--preflight"):
        try:
            op = args[0]
            tail = args[1:]
            scope = "-"
            if len(tail) >= 2 and tail[-2] == "--scope":
                scope, tail = tail[-1], tail[:-2]
            if op == "--generate" and not tail:
                generate(scope)
                return 0
            if op == "--preflight":
                if len(tail) != 1 or not HEX.fullmatch(tail[0]):
                    raise ValueError("se requiere SHA-256 externo")
                pin = tail[0]
            elif not tail and op in ("--check", "--verify"):
                pin = digest(MANIFEST)
            else:
                raise ValueError("invocación inválida")
            if op == "--verify":
                result = verify(pin, scope)
                if result:
                    print(result["systemMessage"])
                    return 1 if "FALLIDO" in result["systemMessage"] else 2
            else:
                preflight(pin, scope)
            print("VERIFICADO · configuración local; " + ("huella esperada cotejada." if op == "--preflight" else
                  "autoconsistencia, no autenticidad ni autorización de publicación."))
            return 0
        except (OSError, subprocess.TimeoutExpired):
            print("NO EJECUTADO · comprobación incompleta.")
            return 2
        except (ValueError, TypeError, IndexError, RecursionError, RuntimeError):
            print("FALLIDO · integridad, alcance o invocación.")
            return 1
    if len(args) != 4 or args[0] != "hook" or args[1] not in EVENTS:
        return 2 if len(args) >= 2 and args[1] == "PreToolUse" else 1
    name = args[1]
    try:
        raw = sys.stdin.buffer.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise ValueError()
        result = run(load_json(raw.decode("utf-8")), name, args[2], args[3])
    except subprocess.TimeoutExpired:
        result = warn(name, "NO EJECUTADO · tiempo agotado en el validador.")
    except OSError:
        result = warn(name, "SIN ACCESO · comprobar archivos y permisos locales.")
    except (ValueError, TypeError, IndexError, RecursionError, RuntimeError):
        result = warn(name, "FALLIDO · entrada, integridad o alcance no válido.")
    print(json.dumps(result, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
