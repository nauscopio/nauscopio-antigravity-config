"""Nauscopio R1.3. Python 3.10+. Hooks locales sin red, historial, escritura ni reintentos."""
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
HEADER = "# Nauscopio · Codex R1.3 · generado desde AGENTS.md y GOV"
EVENTS = {"SessionStart": 5, "SubagentStart": 5, "Stop": 12, "PreToolUse": 5}
MATCH = r"^(?:Agent|(?:(?:multi_agent_v1|collaboration)[./]?)?spawn_agent|(?:multi_agent_v1[./]?)?send_input|(?:collaboration[./]?)?followup_task|collaboration[./]?send_message)$"
LIMIT = 2 ** 20
NOTE = ("Nauscopio R1.3. Respeta GOV-06 y el alcance explícito del encargo. "
        "Si falta el texto GOV-01 a GOV-10, lee .agents/rules/nauscopio-debug-mirrors.md "
        "antes de actuar. Ante dudas, solo lectura. Sin permisos nuevos.")
CHILD = (" Si eres revisor, solo lectura. Identifica tus rutas y módulos pertinentes. "
         "Si no consta autorización concreta de escritura, no edites.")
COMPACT = (" Tras compactar, reconfirma destino, restricciones y pruebas pendientes. "
           "Si se perdió el alcance, detente antes de escribir.")


def regular(rel):
    p = ROOT / rel
    current = ROOT
    for part in p.relative_to(ROOT).parts:
        current /= part
        meta = current.lstat()
        if stat.S_ISLNK(meta.st_mode) or getattr(meta, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise OSError("enlace no permitido")
    if not stat.S_ISREG(meta.st_mode) or meta.st_size > LIMIT or meta.st_nlink != 1:
        raise OSError("archivo ausente, externo o excesivo")
    return p


def read(rel):
    return regular(rel).read_text(encoding="utf-8-sig")


def digest(rel):
    return sha256(regular(rel).read_bytes()).hexdigest()


def render():
    gov = read(GOV).split("\n---\n", 1)[1].strip()
    if re.findall(r"^## .GOV-(\d\d). ", gov, re.M) != [f"{i:02}" for i in range(1, 11)]:
        raise ValueError("GOV incompleto")
    project = read("AGENTS.md").strip()
    if not project or gov in project:
        raise ValueError("perfil vacío o GOV duplicado")
    text = (HEADER + "\n\n" + gov + "\n\n## Aplicación en Codex\n"
            "GOV ya está incluido. No vuelvas a cargarlo salvo ausencia, cambio o truncamiento. "
            "Lee los demás módulos y habilidades solo cuando correspondan. "
            "Neon, Orchestrator y los comandos de Antigravity son específicos de esa plataforma. "
            "En spawn_agent, send_input, followup_task y los mensajes entre agentes, incluso sin historial, "
            "envía en message solamente el objeto JSON serializado. Evita mezclar message e items. "
            "Si el cliente no expone el mensaje en claro al hook, no delegues ni reintentes. "
            "Usa una sesión independiente compatible cuando esté autorizada. "
            "Copia las restricciones específicas del usuario sin ampliarlas. Incluye objetivo y limites "
            "como textos, modo (revision o edicion), leer y escribir como listas de rutas relativas "
            "de archivo, modulos (incluye GOV), pruebas como lista, red como booleano y publicar=false. "
            "Los revisores tienen escribir=[] y solo lectura. Si no puedes determinar el alcance, no delegues. "
            "La estructura del mensaje no concede permisos. Para revisiones críticas usa una sesión "
            "raíz independiente y comprueba la lectura y denegación de escritura. "
            "Antes de emitir dictamen de sincronización, exige --verify con salida 0. "
            "Tras compactación o relevo, recupera el alcance antes de escribir. "
            "La comprobación Stop solo cubre la configuración local.\n\n" + project + "\n")
    if len(text.encode()) > 32768:
        raise ValueError("presupuesto del proyecto excedido")
    return text


def config(pin=None):
    # Mismo lanzador en cmd, PowerShell y sh. Ningún argumento procede del evento.
    # El hash del script forma parte de la definición que revisa el usuario.
    launcher = (
        ' -I -B -c "from pathlib import Path;import hashlib,sys;'
        "abort=lambda s: (print(s,file=sys.stderr),sys.exit(2)) if sys.argv[-1]=='PreToolUse' else sys.exit(s);"
        "d=Path.cwd().resolve();r=next((x for x in (d,*d.parents) if (x/'.git').exists()),None);"
        "r or abort('Nauscopio: falta la raiz Git');p=r/'.codex/nauscopio.py';"
        "safe=lambda x: not x.is_symlink() and not (getattr(x.lstat(),'st_file_attributes',0) & 1024);"
        "(p.parent.exists() and safe(p.parent) and p.exists() and safe(p)) or abort('Nauscopio: ruta invalida');"
        "b=p.read_bytes() if p.resolve()==p and p.is_file() and p.stat().st_size<=1048576 else b'';"
        f"(hashlib.sha256(b).hexdigest()=='{digest('.codex/nauscopio.py')}') "
        "or abort('Nauscopio: adaptador sin revisar');"
        "exec(compile(b,str(p),'exec'),dict(__name__='__main__',__file__=str(p)))\" hook "
    )
    handlers = {}
    for event, timeout in EVENTS.items():
        cmd = launcher + event
        if event == "Stop":
            cmd += " " + (pin or digest(CHECK))
        spec = dict(type="command", command="python3" + cmd, commandWindows="python" + cmd,
                    timeout=timeout, statusMessage="Nauscopio R1.3 · " + event)
        if event in ("SessionStart", "SubagentStart"):
            spec["additionalContextLimit"] = 512
        group = {"hooks": [spec]}
        if event == "PreToolUse":
            group["matcher"] = MATCH
        handlers[event] = [group]
    return {"hooks": handlers}


def generate():
    data = [(OVERRIDE, render()), (CONFIG, json.dumps(config(), indent=2, ensure_ascii=False) + "\n")]
    for rel, _ in data:
        if (ROOT / rel).exists() or (ROOT / rel).is_symlink():
            raise FileExistsError("Destino ocupado. Genera en una copia limpia.")
    for rel, text in data:
        with (ROOT / rel).open("x", encoding="utf-8", newline="\n") as f:
            f.write(text)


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
    if set(obj) != allowed or any(not isinstance(obj[k], str) for k in fields):
        raise ValueError()
    if any(k not in obj or not isinstance(obj[k], (str, type(None))) for k in optional_text):
        raise ValueError()
    if obj.get("permission_mode") not in ("default", "acceptEdits", "plan", "dontAsk", "bypassPermissions"):
        raise ValueError()
    cwd = Path(obj["cwd"])
    actual = Path.cwd().resolve(strict=True)
    if not cwd.is_absolute() or cwd != actual or not actual.is_relative_to(ROOT):
        raise ValueError()


def unique_pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("clave repetida")
        result[key] = value
    return result


def check_task(tool, args):
    """La llamada válida conserva el JSON original. No aprueba herramientas ni genera permisos."""
    if not re.fullmatch(MATCH, tool) or not isinstance(args, dict):
        raise ValueError()
    if args.get("items") is not None:
        raise ValueError("canal ambiguo o no compatible")
    message = args.get("message")
    if not isinstance(message, str) or not message.strip():
        raise ValueError()
    job = json.loads(message, object_pairs_hook=unique_pairs)
    expected = {"objetivo", "modo", "leer", "escribir", "limites", "modulos", "pruebas", "red", "publicar"}
    if not isinstance(job, dict) or set(job) != expected:
        raise ValueError()
    if any(not isinstance(job[k], str) or not job[k].strip() for k in ("objetivo", "limites")):
        raise ValueError()
    for k in ("leer", "escribir", "modulos", "pruebas"):
        if not isinstance(job[k], list) or not all(isinstance(s, str) and s.strip() for s in job[k]):
            raise ValueError()
        if k != "escribir" and not job[k]:
            raise ValueError()
    if "GOV" not in job["modulos"] or set(job["modulos"]) - {"GOV", "COD", "CNT", "TRA", "OPS"}:
        raise ValueError()
    if job["modo"] not in ("revision", "edicion") or bool(job["escribir"]) != (job["modo"] == "edicion"):
        raise ValueError()
    if type(job["red"]) is not bool or job["publicar"] is not False:
        raise ValueError()
    for path in job["leer"] + job["escribir"]:
        if re.search(r'[\\:*?"<>|\x00-\x1f]', path) or any(
                p in ("", ".", "..") or p.endswith((" ", ".")) for p in path.split("/")):
            raise ValueError()


def warn(name, message):
    if name == "PreToolUse":
        return {"hookSpecificOutput": {"hookEventName": name, "permissionDecision": "deny",
            "permissionDecisionReason": "Nauscopio R1.3 · delegación sin perfil o encargo válido. Revisar AGENTS.override.md."}}
    out = {"systemMessage": "Nauscopio R1.3 · " + message}
    if name == "SessionStart":
        out.update({"continue": False, "stopReason": "Revisar GOV y el perfil antes de continuar."})
    elif name == "SubagentStart":
        out["hookSpecificOutput"] = {"hookEventName": name, "additionalContext":
            "Entrada o perfil sin verificar. No actúes ni escribas. Comunica el bloqueo al coordinador."}
    return out


def run(obj, name, pin):
    envelope(obj, name)
    if name != "Stop" and read(OVERRIDE) != render():
        return warn(name, "FALLIDO · perfil desincronizado con GOV o AGENTS.md.")
    if name == "PreToolUse":
        args = obj["tool_input"]
        try:
            check_task(obj["tool_name"], args)
        except (ValueError, RecursionError, TypeError) as exc:
            # Diagnósticos cerrados. No devolver datos del mensaje, del modelo o de la sesión.
            denied = warn(name, "")["hookSpecificOutput"]
            if not isinstance(args, dict):
                cause = "tool_input no es objeto"
            elif args.get("items") is not None:
                cause = "items no admitido"
            elif not isinstance(args.get("message"), str):
                cause = "message ausente o no textual"
            elif isinstance(exc, json.JSONDecodeError):
                cause = "tool_input.message de tipo string sin JSON legible"
            else:
                cause = "tool_input.message sin contrato íntegro"
            denied["permissionDecisionReason"] += " " + cause + ". No reintentar sin corregir la causa."
            return {"hookSpecificOutput": denied}
        return {}
    if name != "Stop":
        if name == "SubagentStart":
            extra = NOTE + CHILD
        elif obj["source"] == "compact":
            extra = NOTE + COMPACT
        else:
            return {}
        return {"hookSpecificOutput": {"hookEventName": name, "additionalContext": extra}}
    if obj["stop_hook_active"]:
        return warn(name, "NO EJECUTADO · continuación previa. No se repiten controles.")
    return verify(pin)


def verify(pin):
    name = "Stop"
    if read(OVERRIDE) != render():
        return warn(name, "FALLIDO · perfil desincronizado.")
    for rel in SOURCES:
        regular(rel)
    validator = regular(CHECK).read_bytes()
    if sha256(validator).hexdigest() != pin:
        return warn(name, "NO EJECUTADO · revisar el cambio del validador antes de usarlo.")
    if json.loads(read(CONFIG), object_pairs_hook=unique_pairs) != config(pin):
        return warn(name, "FALLIDO · revisar la definición de los hooks del proyecto.")
    # Solo se ejecutan los bytes cotejados con la definición del hook.
    r = subprocess.run([sys.executable, "-I", "-B", "-", "--master", str(ROOT)], cwd=ROOT, timeout=6,
                       input=validator, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode == 0:
        if r.stdout.splitlines() == [b"VERIFICADO: portable y comprobaciones solicitadas",
                                     b"Discrepancias: 0 | incompletas: 0"] and not r.stderr:
            return {}
        return warn(name, "NO EJECUTADO · salida sin evidencia suficiente. No declarar validación.")
    if r.returncode == 1:
        return warn(name, "FALLIDO · revisar la sincronización del portable y el validador local.")
    return warn(name, "NO EJECUTADO · comprobación incompleta. Revisar tools/check_config_sync.py.")


def main(args):
    if args == ["--generate"]:
        generate()
        return 0
    if args == ["--verify"]:
        try:
            result = verify(digest(CHECK))
        except (OSError, ValueError, IndexError, RuntimeError, subprocess.TimeoutExpired):
            print("NO EJECUTADO · comprobación incompleta.")
            return 2
        if result:
            print(result["systemMessage"])
            return 1 if "FALLIDO" in result["systemMessage"] else 2
        print("VERIFICADO · perfil y sincronización local. Sin autorización de publicación.")
        return 0
    if args == ["--check"]:
        try:
            return int(read(OVERRIDE) != render() or json.loads(read(CONFIG), object_pairs_hook=unique_pairs) != config())
        except (OSError, ValueError, IndexError, RuntimeError):
            return 2
    if len(args) < 2 or args[0] != "hook" or args[1] not in EVENTS:
        return 1
    name = args[1]
    try:
        raw = sys.stdin.buffer.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise ValueError()
        result = run(json.loads(raw.decode("utf-8"), object_pairs_hook=unique_pairs), name, args[2] if len(args) == 3 else None)
    except subprocess.TimeoutExpired:
        result = warn(name, "NO EJECUTADO · tiempo agotado en el validador.")
    except OSError:
        result = warn(name, "SIN ACCESO · comprobar archivos y permisos locales.")
    except (ValueError, TypeError, IndexError, RecursionError, RuntimeError):
        result = warn(name, "FALLIDO · entrada o perfil no válido.")
    print(json.dumps(result, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
