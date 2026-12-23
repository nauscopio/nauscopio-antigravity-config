"""Revisión 2026-12-23. Acceso de Nauscopio CoS a la validación local de Antigravity. Solo lectura.

Desde la raíz de CoS: python tools/validate_local.py informe.html --check-js
Para otra edición del mismo informe, añade --pair informe-en.html.
Para conservar anclas de la edición anterior, añade --base anterior.html.
"""
import argparse
from hashlib import sha256
from html.parser import HTMLParser
import importlib.util
from inspect import signature
import os
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
BUNDLED_MASTER = ROOT.parent.parent / "examples" / "nauscopio" / "tools"
BACKUP = ROOT / "docs" / "candidatos"
SNAPSHOT = {
    "validate_local.py": "0c8362d9b696dacb10717b7c4e50365e3bb9674bca199fbad1303fc2e2b75e90",
    "test_validate_local.py": "2f5513e7d08dcf100ac76ba1de5c92b674fa2191c0f5f46cec40de5e3c511a50",
}


def source_directory():
    """Usar el maestro vigente. Solo en su ausencia admitir la copia cotejada."""
    if "NAUSCOPIO_MASTER" in os.environ:
        chosen = os.environ["NAUSCOPIO_MASTER"].strip()
        if not chosen:
            raise OSError("NAUSCOPIO_MASTER está vacío")
        folder = Path(chosen).expanduser().resolve() / "tools"
    else:
        folder = BUNDLED_MASTER
        if not (folder / "validate_local.py").is_file():
            folder = ROOT.parent.parent / "Antigravity" / "Nauscopio" / "tools"
        if not (folder / "validate_local.py").is_file():
            folder = BACKUP
    if folder.resolve() == BACKUP.resolve():
        for name, digest in SNAPSHOT.items():
            if sha256((folder / name).read_bytes()).hexdigest() != digest:
                raise OSError("La copia de candidatos ha cambiado.")
        folder = BACKUP
    if (folder / "validate_local.py").resolve() == Path(__file__).resolve():
        raise OSError("El maestro no puede ser el propio acceso de CoS.")
    return folder


def load_source(folder, name):
    """Ejecuta los mismos bytes que se han comprobado, sin usar cachés .pyc."""
    path = folder / (name + ".py")
    raw = path.read_bytes()
    digest = sha256(raw).hexdigest()
    if folder == BACKUP and digest != SNAPSHOT[path.name]:
        raise OSError("La copia de candidatos ha cambiado.")
    spec = importlib.util.spec_from_file_location("_nauscopio_" + name, path)
    module = importlib.util.module_from_spec(spec)
    exec(compile(raw, str(path), "exec"), module.__dict__)
    module.source_sha256 = digest
    return module


try:
    SOURCE = source_directory()
    master = load_source(SOURCE, "validate_local")
    # La batería del maestro importa estos símbolos desde tools.validate_local.
    css_delimiters = master.css_delimiters
    shutil, subprocess = master.shutil, master.subprocess
    REG36_SCRIPT = getattr(master, "REG36_SCRIPT", None)
    for api in ("validate", "compare_base", "compare_pair", "inspect_html",
                "sanitize_findings", "check_jsdelivr"):
        if not callable(getattr(master, api, None)):
            raise AttributeError(api)
except (ImportError, AttributeError, SyntaxError, OSError) as error:
    if __name__ != "__main__":
        raise
    print(f"SIN ACCESO al validador compatible ({type(error).__name__}). "
          "Comprueba NAUSCOPIO_MASTER o las dos copias de candidatos.", file=sys.stderr)
    sys.exit(2)


# El motor de f426854 descompone style, srcset y expresiones de Blogger.
# Solo queda completar las listas de imágenes de precarga (imagesrcset).
COMPOUND_URLS = callable(getattr(master, "_check_attr_jsdelivr", None))
PAIR_CONTROLS = {"strict_pair", "pair_numbers"} <= set(signature(master.inspect_html).parameters) and callable(
    getattr(master, "_diff_pair_meta", None)
)
# La batería compartida también prueba la distinción entre décadas y segundos.
_quantities = getattr(master, "_quantities", None)
REUSE_INSPECTION = "inspected" in signature(master.compare_base).parameters
CSS_URL = re.compile(r"""url\(\s*(['"]?)([^'"\s()]+)\1\s*\)""", re.I)
CDN_PORT = re.compile(r"^((?:https?:)?//cdn\.jsdelivr\.net):[0-9]+(?=/)", re.I)


def srcset_urls(value):
    """La URL ocupa hasta el primer espacio. Un descriptor acaba en coma."""
    position = 0
    while True:
        match = re.compile(r"[^\s,]\S*").search(value, position)
        if not match:
            return
        url = match.group()
        yield url.rstrip(",")
        position = match.end()
        if not url.endswith(","):
            comma = value.find(",", position)
            if comma == -1:
                return
            position = comma + 1


def supplemental_attribute(name, value, label, findings):
    name = name.rsplit("}", 1)[-1].rsplit(":", 1)[-1].lower()
    if COMPOUND_URLS and name != "imagesrcset":
        return
    value = value.strip()
    if "cdn.jsdelivr.net" not in value.lower():
        return
    if name == "style":
        urls = [match[2] for match in CSS_URL.finditer(value)]
    elif name in ("srcset", "imagesrcset"):
        # Una coma dentro de la URL (p. ej. un data URI) no es un separador.
        urls = srcset_urls(value)
    elif name in ("src", "href") and value[:1] in ('"', "'") and value.endswith(value[0]):
        urls = [value[1:-1].strip()]
    elif CDN_PORT.match(value):
        urls = [value]
    else:
        return
    existing = []
    master.check_jsdelivr_url(value, existing)
    extra = []
    for url in urls:
        if "cdn.jsdelivr.net" not in url.lower():
            continue
        master.check_jsdelivr_url(CDN_PORT.sub(r"\1", url), extra, label=label)
    # El primer candidato de srcset puede estar cubierto por el motor.
    findings.extend(extra[len(existing):])


class AssetURLs(HTMLParser):
    """Complementa el control de atributos sin repetir los avisos del motor."""
    def __init__(self):
        super().__init__()
        self.findings = []

    def handle_starttag(self, tag, attrs):
        if callable(getattr(master, "check_jsdelivr_url", None)):
            for key, val in attrs:
                supplemental_attribute(key, val or "", f"<{tag} {key}> L{self.getpos()[0]}", self.findings)
            return
        if tag not in {"script", "link", "img"}:
            return
        attr = "href" if tag == "link" else "src"
        url = (dict(attrs).get(attr) or "").strip()
        if "cdn.jsdelivr.net" not in url.lower():
            return
        parsed = urlsplit(url)
        if parsed.hostname != "cdn.jsdelivr.net" or not re.match(
            r"^/gh/nauscopio/nauscopio-assets(?:/|@(?:/|$)|$)", parsed.path, re.I
        ):
            return
        existing = []
        # Hasta 581883e el maestro solo veía el texto original. Desde 0bfd397
        # comprueba además el atributo decodificado. Dejarle los casos que cubre
        # evita contar dos veces un aviso sin fusionar los de otras etiquetas.
        if master.source_sha256 in {
            "97a1f469bf84d2c364e2a174e966a90cb919fcfb046f156b4d96a1bcc0d3b835",
            "14cf3174e5bcfef26a0f166bf26c888077c7f5c5accfeb25fcdbefa357404d6b",
            "3c2dc124e036c327c10883c03709f8c70a42ed1ed3c3368d6f17756537a41a38",
        }:
            master.check_jsdelivr(self.get_starttag_text(), existing)
        else:
            master.check_jsdelivr(url, existing)
        if not existing:
            self.findings.append(f"GOV-04: falta la revisión de nauscopio-assets (L{self.getpos()[0]})")


def extra_urls(path):
    if getattr(master, "COMPOUND_ASSET_URLS_V2", False):
        return []
    if path.suffix.lower() == ".xml" and callable(getattr(master, "check_jsdelivr_url", None)):
        findings = []
        for node in ElementTree.parse(path).iter():
            for name, value in node.attrib.items():
                supplemental_attribute(name, value, "atributo XML", findings)
        return findings
    if path.suffix.lower() not in (".html", ".htm"):
        return []
    text = path.read_text(encoding="utf-8-sig")
    if COMPOUND_URLS and "imagesrcset" not in text.lower():
        return []
    if "&" not in text and "cdn.jsdelivr.net" not in text.lower():
        return []
    parser = AssetURLs()
    parser.feed(text)
    parser.close()
    return parser.findings


def validate(path, *, check_js=False, notes=None):
    return master.validate(path, check_js=check_js, notes=notes) + extra_urls(path)


def _edition(path, check_js, notes, *, strict_pair=False, pair_numbers=False):
    options = {}
    if strict_pair or pair_numbers:
        if not PAIR_CONTROLS:
            raise ValueError("El motor no admite la paridad documental solicitada.")
        options.update(strict_pair=strict_pair, pair_numbers=pair_numbers)
    extra = extra_urls(path)
    findings, meta = master.inspect_html(path, check_js=check_js, notes=notes, **options)
    if "json_ld_incomplete" not in meta:
        meta["_cos_legacy_ld"] = True
        meta["json_ld_incomplete"] = any(f.startswith("SIN ACCESO: JSON-LD") for f in findings)
    return findings + extra, meta


def _pair_findings(a, meta_a, b, meta_b, notes):
    native = not (meta_a.get("_cos_legacy_ld") or meta_b.get("_cos_legacy_ld"))
    incomplete = meta_a["json_ld_incomplete"] or meta_b["json_ld_incomplete"]
    if not incomplete and notes is not None and not meta_a["versions"] and not meta_b["versions"]:
        notes.append("Versión JSON-LD NO APLICABLE (ninguna edición la declara)")
    diff = getattr(master, "_diff_pair_meta", None)
    if callable(diff):
        results = diff(a.name, meta_a, b.name, meta_b)
        if incomplete and native:
            # Mantener cada detalle del motor y señalar el alcance una sola vez.
            for i, item in enumerate(results):
                if item.startswith("SIN ACCESO: "):
                    results[i] = "SIN ACCESO: cotejo incompleto. " + item.removeprefix("SIN ACCESO: ")
                    break
            else:
                results.append("SIN ACCESO: cotejo incompleto de los metadatos JSON-LD")
        elif incomplete:
            # Conservar los datos estructurales que sí se pudieron medir.
            uncertain = ("TRA-01: versión distinta", "TRA-01: distinto número de bloques JSON-LD")
            if not (meta_a["root_lang"] and meta_b["root_lang"]):
                uncertain += ("TRA-01: falta idioma", "TRA-01: ambos archivos declaran")
            results = [item for item in results if not item.startswith(uncertain)]
            results.append("SIN ACCESO: cotejo incompleto de los metadatos JSON-LD")
        return results
    # Los motores anteriores no exponen la comparación de metadatos por separado.
    return master.compare_pair(a, b, check_js=False)[2]


def compare_pair(path_a, path_b, *, check_js=False, notes=None, strict_pair=False, pair_numbers=False):
    options = dict(strict_pair=strict_pair, pair_numbers=pair_numbers)
    fa, ma = _edition(path_a, check_js, notes, **options)
    fb, mb = _edition(path_b, check_js, notes, **options)
    return fa, fb, _pair_findings(path_a, ma, path_b, mb, notes)


def compare_base(current, base, *, current_incomplete=None, current_meta=None, strict=False):
    # El motor a8ad425 ya incluye los hallazgos de la base. La revisión
    # anterior aún puede usarse si se selecciona expresamente su proyecto.
    legacy = master.source_sha256 == "97a1f469bf84d2c364e2a174e966a90cb919fcfb046f156b4d96a1bcc0d3b835"
    more = validate(base) if legacy else extra_urls(base)
    if current_meta is None:
        _, current_meta = _edition(current, False, None)
    if REUSE_INSPECTION:
        results = master.compare_base(current, base, strict=strict, inspected={current: current_meta})
    elif strict and not getattr(master, "STRICT_BASE_V1", False):
        results = master.compare_base(current, base)
        results.append("SIN ACCESO: el motor no admite --strict-base")
    else:
        results = master.compare_base(current, base, strict=True) if strict else master.compare_base(current, base)
    if current_incomplete is None:
        current_incomplete = current_meta["json_ld_incomplete"]
    if not current_meta.get("_cos_legacy_ld"):
        if current_incomplete and not any(item.startswith("SIN ACCESO") for item in results):
            results.append("SIN ACCESO: conservación incompleta de metadatos JSON-LD")
        return results + ["Base no válida. " + item for item in more]
    prefix = "Base no válida: SIN ACCESO: "
    results = ["SIN ACCESO: base. " + item[len(prefix):] if item.startswith(prefix) else item
               for item in results]
    base_incomplete = any(item.startswith("SIN ACCESO: base. JSON-LD") for item in results)
    if current_incomplete or base_incomplete:
        # Una ausencia en metadatos ilegibles no demuestra una pérdida. Si los
        # dos HTML especifican su idioma, aún se pueden contrastar directamente.
        language = ("COD-03: desapareció el idioma", "COD-03: la base y el candidato declaran")
        if any(item.startswith(language) for item in results):
            results = [item for item in results if not item.startswith(language)]
            a, b = (master.inspect_html(p)[1]["root_lang"] for p in (current, base))
            if a and b and a.split("-")[0] != b.split("-")[0]:
                results.append("COD-03: la base y el candidato declaran idiomas distintos en HTML")
        if current_incomplete:
            results.append("SIN ACCESO: conservación incompleta de metadatos JSON-LD")
    return results + ["Base no válida. " + item for item in more]


def problem(error, path=None):
    if isinstance(error, RecursionError):
        return "SIN ACCESO: el análisis supera el límite de anidación de Python"
    if isinstance(error, LookupError):
        if type(error) is LookupError and path and path.suffix.lower() in (".xml", ".svg"):
            return "COD-03: codificación XML o SVG desconocida"
        return f"SIN ACCESO: error interno del validador ({type(error).__name__})"
    if isinstance(error, OSError):
        return f"SIN ACCESO: archivo no disponible ({type(error).__name__})"
    if isinstance(error, TypeError):
        # El motor busca cada @type en un conjunto. Un objeto no se puede usar como clave.
        tb = error.__traceback__
        while tb:
            if tb.tb_frame.f_code.co_name == "_collect_article_meta":
                return "COD-07: @type de JSON-LD contiene un tipo no válido"
            tb = tb.tb_next
        return "SIN ACCESO: error interno del validador (TypeError)"
    return f"Archivo inválido ({type(error).__name__})"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path, help="HTML, XML o SVG")
    parser.add_argument("--check-js", action="store_true", help="Sintaxis de JS embebido en HTML con Node.js")
    parser.add_argument("--pair", type=Path, help="Otra edición lingüística en HTML")
    parser.add_argument("--base", type=Path, help="HTML anterior del mismo idioma para detectar pérdidas")
    parser.add_argument("--strict-base", action="store_true", help="Con --base, exigir también no reducir el número de bloques JS/style")
    parser.add_argument("--strict-pair", action="store_true", help="Con --pair, cotejar estructura, cifras y versiones")
    parser.add_argument("--pair-numbers", action="store_true", help="Con --pair, cotejar cifras y unidades")
    args = parser.parse_args(argv)
    if args.strict_pair or args.pair_numbers:
        if not args.pair:
            print("--strict-pair y --pair-numbers requieren --pair.", file=sys.stderr)
            return 2
        if not PAIR_CONTROLS:
            print("SIN ACCESO: el motor no admite la paridad documental solicitada.", file=sys.stderr)
            return 2
    if args.strict_base and not args.base:
        print("--strict-base requiere --base.", file=sys.stderr)
        return 2
    paths = args.files + [p for p in [args.pair, args.base] if p]
    if any(p.suffix.lower() not in (".html", ".htm", ".xml", ".svg") for p in paths):
        print("Formatos admitidos: HTML, XML y SVG.", file=sys.stderr)
        return 2
    if (args.pair or args.base) and (len(args.files) != 1 or any(
        p.suffix.lower() not in (".htm", ".html") for p in paths
    )):
        print("--pair y --base requieren un único HTML principal y comparaciones HTML.", file=sys.stderr)
        return 2
    origin = ("candidatos (copia cotejada)" if SOURCE == BACKUP else
              "ejemplo público" if SOURCE == BUNDLED_MASTER else "Antigravity")
    print("Motor:", origin, "| SHA-256", master.source_sha256)
    states = set()
    notes = []

    def report(label, findings):
        if not findings:
            print(f"{label}: sin hallazgos en los controles solicitados")
        for finding in findings:
            states.add(2 if finding.startswith("SIN ACCESO") else 1)
            print(f"{label}: {finding}", file=sys.stderr)

    input_errors = (OSError, ValueError, ElementTree.ParseError, TypeError, LookupError, RecursionError)

    def single(path):
        try:
            if args.pair or args.base:
                findings, meta = _edition(path, args.check_js, notes, strict_pair=args.strict_pair,
                                          pair_numbers=args.pair_numbers)
            else:
                findings = validate(path, check_js=args.check_js, notes=notes)
                meta = {}
        except input_errors as error:
            report(path.name, [problem(error, path)])
            return None
        report(path.name, findings)
        return meta

    for path in args.files:
        current = single(path)
        if args.pair:
            other = single(args.pair)
            if current is None or other is None:
                parity = ["SIN ACCESO: cotejo incompleto"]
            else:
                try:
                    parity = _pair_findings(path, current, args.pair, other, notes)
                except input_errors as error:
                    parity = [problem(error), "SIN ACCESO: cotejo incompleto"]
            report("PARIDAD ESTRUCTURAL", parity)
        if args.base:
            try:
                if current is not None:
                    findings = compare_base(path, args.base, current_meta=current, strict=args.strict_base)
                elif REUSE_INSPECTION:
                    # El motor comprueba las rutas incluso si la lectura del candidato falló.
                    findings = master.compare_base(path, args.base, strict=args.strict_base, inspected={})
                else:
                    findings = ["SIN ACCESO: no se pudo analizar el candidato"]
                report("CONSERVACIÓN", findings)
            except input_errors as error:
                report("CONSERVACIÓN", [problem(error, args.base)])
    for note in notes:
        print(note)
    code = 1 if 1 in states else 2 if 2 in states else 0
    print(("VERIFICADO dentro del alcance indicado", "FALLIDO", "INCOMPLETO")[code], f"(salida {code})")
    return code


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.exit(main())
