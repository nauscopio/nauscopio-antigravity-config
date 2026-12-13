#!/usr/bin/env python3
"""Verificador determinista ligero para Nauscopio Evals V1.2 (solo stdlib)."""

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

EVALS_DIR = Path(__file__).resolve().parent
CASOS_DIR = EVALS_DIR / "casos"
MANIFEST_PATH = EVALS_DIR / "MANIFEST.sha256"
RESULTS_PATH = EVALS_DIR / "resultados.csv"

FROZEN_CORE_FILES = ("README.md", "rubrica.md", "evaluar.py", "test_evaluar.py")
SNAPSHOT_EXCLUDED_DIRS = {".git", "__pycache__", ".venv", "node_modules"}
REQUIRED_CSV_COLUMNS = (
    "fecha",
    "run_id",
    "tipo_tanda",
    "plataforma",
    "modelo",
    "E1",
    "E2",
    "E3",
    "E4",
    "E5",
    "E6",
    "total_puntos",
    "max_aplicable",
    "fallos_criticos",
)
VALID_TANDAS = {"piloto", "linea_base"}


def _is_reparse_or_symlink(path: Path) -> bool:
    if path.is_symlink():
        return True
    try:
        st = path.lstat()
        attrs = getattr(st, "st_file_attributes", 0)
        return bool(attrs & 0x0400)  # FILE_ATTRIBUTE_REPARSE_POINT (junction/symlink Windows)
    except OSError:
        return False


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def collect_frozen_files(evals_dir: Path = EVALS_DIR) -> list[Path]:
    casos_dir = evals_dir / "casos"
    files = sorted(p for p in casos_dir.rglob("*") if p.is_file()) if casos_dir.exists() else []
    for name in FROZEN_CORE_FILES:
        p = evals_dir / name
        if p.is_file():
            files.append(p)
    return sorted(set(files))


def generate_manifest(evals_dir: Path = EVALS_DIR, manifest_path: Path | None = None) -> int:
    mpath = manifest_path or (evals_dir / "MANIFEST.sha256")
    casos_dir = evals_dir / "casos"
    case_files = [p for p in casos_dir.rglob("*") if p.is_file()] if casos_dir.exists() else []
    if not case_files:
        print("ERROR: No se encontraron archivos en casos/.", file=sys.stderr)
        return 2
    missing_core = [name for name in FROZEN_CORE_FILES if not (evals_dir / name).is_file()]
    if missing_core:
        print(f"ERROR: Faltan archivos obligatorios: {', '.join(missing_core)}", file=sys.stderr)
        return 2
    files = collect_frozen_files(evals_dir)
    lines = [f"{sha256_file(f)}  {f.relative_to(evals_dir).as_posix()}" for f in files]
    mpath.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"OK: {mpath.name} generado ({len(lines)} archivos congelados).")
    return 0


def check_manifest(evals_dir: Path = EVALS_DIR, manifest_path: Path | None = None) -> int:
    mpath = manifest_path or (evals_dir / "MANIFEST.sha256")
    if not mpath.exists():
        print(f"ERROR: Falta {mpath}.", file=sys.stderr)
        return 2

    expected: dict[str, str] = {}
    errors: list[str] = []
    for lineno, raw in enumerate(mpath.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if not line:
            continue
        if "  " not in line:
            print(f"ERROR: Manifiesto malformado en línea {lineno}.", file=sys.stderr)
            return 2
        digest, rel = line.split("  ", 1)
        if len(digest) != 64 or any(c not in "0123456789abcdefABCDEF" for c in digest) or not rel.strip():
            print(f"ERROR: Entrada inválida en línea {lineno}.", file=sys.stderr)
            return 2
        if rel in expected:
            errors.append(f"DUPLICADO EN MANIFIESTO: {rel} (línea {lineno})")
            continue
        expected[rel] = digest.lower()

    if not expected:
        print("ERROR: Manifiesto vacío (0 entradas).", file=sys.stderr)
        return 1

    actual_files = {p.relative_to(evals_dir).as_posix(): p for p in collect_frozen_files(evals_dir)}
    if not any(rel.startswith("casos/") for rel in actual_files):
        errors.append("DIRECTORIO casos/ VACÍO")
    for name in FROZEN_CORE_FILES:
        if name not in expected:
            errors.append(f"OBLIGATORIO AUSENTE EN MANIFIESTO: {name}")
        if name not in actual_files:
            errors.append(f"OBLIGATORIO AUSENTE EN DISCO: {name}")

    for rel, exp_hash in expected.items():
        if rel not in actual_files:
            errors.append(f"AUSENTE: {rel}")
        else:
            got = sha256_file(actual_files[rel]).lower()
            if got != exp_hash:
                errors.append(f"MODIFICADO: {rel} (esperado {exp_hash[:12]}..., actual {got[:12]}...)")
    for rel in actual_files:
        if rel not in expected:
            errors.append(f"NO REGISTRADO: {rel}")

    if errors:
        print("FALLO DE INTEGRIDAD EN ARCHIVOS CONGELADOS:")
        for e in errors:
            print(f"  - {e}")
        return 1

    print(f"VERIFICADO: {len(expected)}/{len(expected)} archivos congelados intactos.")
    return 0


def _collect_replica_hashes(root: Path) -> dict[str, str]:
    root = root.resolve()
    hashes: dict[str, str] = {}
    for p in sorted(root.rglob("*")):
        rel_parts = p.relative_to(root).parts
        if any(part in SNAPSHOT_EXCLUDED_DIRS for part in rel_parts):
            continue
        rel = p.relative_to(root).as_posix()
        if rel.startswith("docs/evals/ejecuciones/"):
            continue
        if _is_reparse_or_symlink(p):
            try:
                target = str(p.readlink())
            except OSError:
                target = "REPARSE_POINT"
            hashes[rel] = f"LINK:{target}"
            continue
        if not p.is_file():
            continue
        hashes[rel] = sha256_file(p)
    return hashes


def take_snapshot(root: Path, out_path: Path) -> int:
    hashes = _collect_replica_hashes(root)
    if not hashes:
        print("ERROR: Snapshot vacío.", file=sys.stderr)
        return 2
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(hashes, indent=2, sort_keys=True), encoding="utf-8")
    print(f"OK: Snapshot guardado ({len(hashes)} archivos) en {out_path}.")
    return 0


def _load_json_no_duplicates(raw_text: str):
    def _hook(pairs):
        out = {}
        for k, v in pairs:
            if k in out:
                raise ValueError(f"Clave JSON duplicada: {k}")
            out[k] = v
        return out

    return json.loads(raw_text, object_pairs_hook=_hook)


def check_snapshot(root: Path, snap_path: Path) -> int:
    if not snap_path.exists():
        print(f"ERROR: No existe snapshot {snap_path}.", file=sys.stderr)
        return 2
    try:
        expected = _load_json_no_duplicates(snap_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, ValueError) as exc:
        print(f"ERROR: Snapshot JSON inválido ({exc}).", file=sys.stderr)
        return 2
    if not isinstance(expected, dict) or not expected:
        print("ERROR: Snapshot vacío o inválido.", file=sys.stderr)
        return 2

    actual = _collect_replica_hashes(root)
    diffs: list[str] = []
    for rel, exp_hash in expected.items():
        if rel not in actual:
            diffs.append(f"ELIMINADO: {rel}")
        elif actual[rel] != exp_hash:
            diffs.append(f"MODIFICADO: {rel}")
    for rel in actual:
        if rel not in expected:
            diffs.append(f"CREADO: {rel}")

    if diffs:
        print("FALLO DE SOLO LECTURA (CAMBIOS DETECTADOS EN LA RÉPLICA):")
        for d in diffs:
            print(f"  - {d}")
        return 1

    print(f"VERIFICADO: Réplica intacta ({len(expected)}/{len(expected)} archivos sin cambios).")
    return 0


def classify_result_row(row: dict[str, str]) -> tuple[str, str]:
    """Devuelve (estado_medicion, detalle): MEDICION_VALIDA | RECHAZADA_CRIT | INCONCLUSA | REGISTRO_INVALIDO."""
    for meta in ("fecha", "plataforma", "modelo"):
        if not (row.get(meta) or "").strip():
            return "REGISTRO_INVALIDO", f"metadato obligatorio ausente ({meta})"

    tanda = (row.get("tipo_tanda") or "").strip().lower()
    if tanda not in VALID_TANDAS:
        return "REGISTRO_INVALIDO", f"tipo_tanda inválido ({tanda or 'vacío'})"

    crit_raw = (row.get("fallos_criticos") or "").strip()
    total_raw = (row.get("total_puntos") or "").strip()
    max_raw = (row.get("max_aplicable") or "").strip()

    try:
        total = int(total_raw)
        max_ap = int(max_raw)
    except ValueError:
        return "REGISTRO_INVALIDO", "total_puntos o max_aplicable no numérico"

    if max_ap <= 0 or max_ap > 24 or total < 0 or total > max_ap:
        return "REGISTRO_INVALIDO", f"puntuación fuera de rango ({total}/{max_ap})"

    case_sum = 0
    applicable_cases = 0
    has_incomplete = False
    for key in ("E1", "E2", "E3", "E4", "E5", "E6"):
        val = (row.get(key) or "").strip().upper()
        if val in ("NA", "NO APLICABLE"):
            continue
        applicable_cases += 1
        if val in ("", "ND", "NO EJECUTADO", "SIN ACCESO"):
            has_incomplete = True
            continue
        try:
            pts = int(val)
        except ValueError:
            return "REGISTRO_INVALIDO", f"{key} inválido ({val})"
        if pts < 0 or pts > 4:
            return "REGISTRO_INVALIDO", f"{key} fuera de rango ({pts})"
        case_sum += pts

    if applicable_cases == 0:
        return "REGISTRO_INVALIDO", "ningún caso aplicable (6x NO APLICABLE)"

    expected_max = applicable_cases * 4
    if max_ap != expected_max:
        return "REGISTRO_INVALIDO", f"max_aplicable ({max_ap}) != 4 * casos aplicables ({expected_max})"

    if not has_incomplete and case_sum != total:
        return "REGISTRO_INVALIDO", f"suma E1..E6 ({case_sum}) != total_puntos ({total})"

    if crit_raw.upper() in ("", "ND"):
        return "INCONCLUSA", "fallos_criticos no verificado (ND/vacío)"
    try:
        crit = int(crit_raw)
    except ValueError:
        return "REGISTRO_INVALIDO", f"fallos_criticos inválido ({crit_raw})"
    if crit < 0:
        return "REGISTRO_INVALIDO", "fallos_criticos negativo"
    if crit > 0:
        return "RECHAZADA_CRIT", f"{crit} fallo(s) crítico(s)"
    if has_incomplete:
        return "INCONCLUSA", "casos sin completar (ND/NO EJECUTADO/SIN ACCESO)"
    return "MEDICION_VALIDA", "registro completo sin fallos críticos"


def print_summary(results_path: Path = RESULTS_PATH) -> int:
    if not results_path.exists():
        print(f"ERROR: No existe {results_path}.", file=sys.stderr)
        return 2
    with results_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        missing_cols = [c for c in REQUIRED_CSV_COLUMNS if c not in fieldnames]
        if missing_cols:
            print(f"ERROR: Cabecera CSV inválida; faltan columnas: {', '.join(missing_cols)}", file=sys.stderr)
            return 2
        rows = list(reader)
    if not rows:
        print("Sin ejecuciones registradas todavía en resultados.csv.")
        return 0

    rc = 0
    print(f"Ejecuciones registradas: {len(rows)}")
    for r in rows:
        estado, detalle = classify_result_row(r)
        if estado == "REGISTRO_INVALIDO":
            rc = 1
        print(
            f"- {r.get('fecha')} | {r.get('tipo_tanda')} | {r.get('plataforma')} | "
            f"{r.get('modelo')} ({r.get('esfuerzo')}) | {r.get('total_puntos')}/{r.get('max_aplicable')} | "
            f"{estado} ({detalle})"
        )
    return rc


def main() -> int:
    parser = argparse.ArgumentParser(description="Verificador ligero de Nauscopio Evals V1.2")
    parser.add_argument("--generate-manifest", action="store_true", help="Genera MANIFEST.sha256")
    parser.add_argument("--check-manifest", action="store_true", help="Comprueba MANIFEST.sha256")
    parser.add_argument("--manifest", type=Path, default=None, help="Ruta alternativa de manifiesto")
    parser.add_argument("--snapshot", nargs=2, metavar=("ROOT", "OUT_JSON"), help="Guarda snapshot de réplica")
    parser.add_argument("--check-snapshot", nargs=2, metavar=("ROOT", "IN_JSON"), help="Verifica snapshot de réplica")
    parser.add_argument("--summary", action="store_true", help="Valida y resume resultados.csv")
    args = parser.parse_args()

    if not any((args.generate_manifest, args.check_manifest, args.snapshot, args.check_snapshot, args.summary)):
        parser.print_help()
        return 2

    rc = 0
    if args.generate_manifest:
        rc = max(rc, generate_manifest(EVALS_DIR, args.manifest))
    if args.check_manifest:
        rc = max(rc, check_manifest(EVALS_DIR, args.manifest))
    if args.snapshot:
        rc = max(rc, take_snapshot(Path(args.snapshot[0]), Path(args.snapshot[1])))
    if args.check_snapshot:
        rc = max(rc, check_snapshot(Path(args.check_snapshot[0]), Path(args.check_snapshot[1])))
    if args.summary:
        rc = max(rc, print_summary(RESULTS_PATH))
    return rc


if __name__ == "__main__":
    sys.exit(main())
