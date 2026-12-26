"""REG-32–34. Contrasta empleo y horas de la CRE antes de usar la serie.

Solo lectura, sin red. Entradas oficiales del INE 82000 y 82002 (CSV español).
Opcionalmente compara el CSV regional exportado con las dos tablas originales.
"""
import argparse
import calendar
import csv
from decimal import Decimal
from pathlib import Path
import re
import sys
import unicodedata


EMP = "Empleo total (miles de personas)"
HRS = "Horas totales (miles de horas)"
AREA = "Comunidades y Ciudades Autónomas"
EXPORT = ("Territorio", "Año", "Ocupación miles de personas", "Horas en miles")

# El nombre abreviado se permite solo en el fichero de salida del informe.
PROFILE = {
    "Total Nacional": "España",
    "09 Cataluña": "Cataluña",
    "10 Comunitat Valenciana": "C. Valenciana",
    "13 Madrid, Comunidad de": "Madrid",
    "16 País Vasco": "País Vasco",
}
PARTS = {
    "09 Cataluña": ("08 Barcelona", "17 Girona", "25 Lleida", "43 Tarragona"),
    "10 Comunitat Valenciana": ("03 Alicante/Alacant", "12 Castellón/Castelló",
                                "46 Valencia/València"),
    "16 País Vasco": ("01 Araba/Álava", "48 Bizkaia", "20 Gipuzkoa"),
}


class Invalid(ValueError):
    """Defecto observado, salida 1."""


class Incomplete(ValueError):
    """Falta información para comprobar todo el alcance, salida 2."""


def key(text):
    """Conservar el código, los ceros iniciales, los acentos y el nombre completo."""
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


REPORT_NAMES = {key(short): key(full) for full, short in PROFILE.items()}


def valid_label(text):
    label = key(text)
    return label in {"total nacional", "extra-regio"} or bool(re.fullmatch(r"[0-9]{2} [^0-9].*", label))


def number(text, location):
    s = text.strip()
    if s in {"", ".", "..", "..."}:
        raise Incomplete(f"{location}: cifra ausente")
    if not re.fullmatch(r"-?(?:[0-9]+|[0-9]{1,3}(?:\.[0-9]{3})+)(?:,[0-9]+)?", s):
        raise Invalid(f"REG-34 {location}: formato numérico español inválido")
    return Decimal(s.replace(".", "").replace(",", "."))


def read_series(path, variable=None):
    """Una tabla INE por magnitud, o las dos magnitudes del CSV exportado."""
    result = {}
    seen = {}
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.reader(file, delimiter=";", strict=True)
        header = next(reader, [])
        if not header:
            raise Incomplete(f"{path.name}: archivo vacío")
        if len(set(header)) != len(header):
            raise Invalid(f"REG-33 {path.name}: encabezado duplicado")
        if variable is None:
            required = EXPORT
        else:
            geography = AREA + " y Provincias" if variable == EMP else AREA
            required = (geography, "Magnitud", "Periodo", "Total")
            if set(header) != set(required):
                raise Invalid(f"REG-32 {path.name}: esquema INE inesperado para {variable}")
        if not set(required).issubset(header):
            raise Invalid(f"{path.name}: faltan columnas de la serie regional")
        indices = [header.index(col) for col in required]
        previous_name = None
        for row in reader:
            if not row:
                continue
            loc = f"{path.name}, línea {reader.line_num}"
            if len(row) != len(header):
                raise Invalid(f"{loc}: columnas desiguales")
            name, second, third, value = (row[i].strip() for i in indices)
            if variable is not None and second != variable:
                raise Invalid(f"REG-34 {loc}: se esperaba {variable}")
            period = third if variable is not None else second
            # Reutilizar solo el rótulo idéntico de la fila anterior.
            if name != previous_name:
                territory = key(name)
                if variable is None:
                    territory = REPORT_NAMES.get(territory, territory)
                if not valid_label(territory):
                    raise Invalid(f"REG-32 {loc}: se necesita el código y la denominación completa")
                previous_name = name
            if not name or not re.fullmatch("[0-9]{4}", period):
                raise Invalid(f"REG-32 {loc}: territorio o año inválido")
            # Las magnitudes están fijadas por el esquema. Comprobar antes de asignar.
            ident = (territory, int(period))
            if ident in seen:
                raise Invalid(f"REG-33 {loc}: clave repetida de la línea {seen[ident]} "
                              f"({name}, {period}, {variable or 'serie exportada'})")
            seen[ident] = reader.line_num
            result[ident] = (number(value, loc) if variable is not None else
                             (number(third, loc), number(value, loc)))
    return result


def annual_hours(employment, hours, year, low, high):
    if employment <= 0 or hours <= 0:
        return "empleo u horas no positivos"
    ratio = hours / employment
    limit = 24 * (365 + calendar.isleap(year))
    if ratio > limit:
        return f"{ratio:.2f} h/ocupado supera las {limit} horas del año"
    if not low <= ratio <= high:
        return f"{ratio:.2f} h/ocupado fuera del intervalo de revisión [{low}, {high}]"
    return None


def audit(args):
    emp = read_series(args.empleo, EMP)
    hrs = read_series(args.horas, HRS)
    series = read_series(args.serie) if args.serie else None
    catalog = {key(n): n for n in PROFILE}
    names = [catalog.get(key(n), n) for n in (args.territorio or PROFILE)]
    if any(not valid_label(n) for n in names):
        raise Invalid("REG-32 indique el código y la denominación completa del INE")
    if len(set(map(key, names))) != len(names):
        raise Invalid("REG-33 territorio solicitado más de una vez")
    errors, missing = [], []
    checked = sums = 0
    for name in names:
        alias = PROFILE.get(name, name)
        components = PARTS.get(name, ())
        for year in range(args.desde, args.hasta + 1):
            ident = (key(name), year)
            tag = f"{name}, {year}"
            pairs = []
            if ident in emp and ident in hrs:
                pairs.append(("INE", emp[ident], hrs[ident]))
                checked += 1
            else:
                for table, records in (("82000", emp), ("82002", hrs)):
                    if ident not in records:
                        missing.append(f"REG-32 {tag}: falta el nombre completo en {table}")
            if series is not None:
                candidate = series.get(ident)
                if candidate is None:
                    missing.append(f"REG-32 {tag}: falta {alias} en el CSV del informe")
                else:
                    if ident in emp and candidate[0] != emp[ident]:
                        errors.append(f"REG-34 {tag}: empleo {candidate[0]} frente a {emp[ident]} de 82000")
                    if ident in hrs and candidate[1] != hrs[ident]:
                        errors.append(f"REG-34 {tag}: horas {candidate[1]} frente a {hrs[ident]} de 82002")
                    pairs.append(("informe", *candidate))
            for source, e, h in pairs:
                reason = annual_hours(e, h, year, args.min_horas, args.max_horas)
                if reason:
                    errors.append(f"REG-34 {tag} ({source}): {reason}")
            if components and ident in emp:
                parts = [emp.get((key(p), year)) for p in components]
                if None in parts:
                    missing.append(f"REG-34 {tag}: faltan provincias en 82000")
                elif any(value <= 0 for value in parts):
                    errors.append(f"REG-34 {tag}: empleo provincial no positivo")
                else:
                    sums += 1
                    # Cifras INE a la décima de millar, incluidos los totales.
                    tolerance = Decimal("0.05") * (len(parts) + 1)
                    if abs(sum(parts) - emp[ident]) > tolerance:
                        errors.append(f"REG-34 {tag}: suma provincial {sum(parts)} "
                                      f"frente a {emp[ident]} (tolerancia {tolerance} miles)")
    for message in errors + missing:
        print(message, file=sys.stderr)
    print(f"Pares INE: {checked}. Sumas provinciales: {sums}. "
          f"Incidencias: {len(errors)}. Comprobaciones incompletas: {len(missing)}. "
          f"CSV del informe: {'incluido' if series is not None else 'no solicitado'}.")
    return 1 if errors else 2 if missing else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--empleo", required=True, type=Path, help="CSV 82000")
    parser.add_argument("--horas", required=True, type=Path, help="CSV 82002")
    parser.add_argument("--serie", type=Path, help="Contabilidad-regional-2000-2025.csv")
    parser.add_argument("--desde", type=int, default=2000)
    parser.add_argument("--hasta", type=int, default=2025)
    parser.add_argument("--territorio", action="append", help="Rótulo INE completo, repetible")
    parser.add_argument("--min-horas", type=int, default=500)
    parser.add_argument("--max-horas", type=int, default=3000)
    args = parser.parse_args(argv)
    if not 1 <= args.desde <= args.hasta <= 9999 or not 0 <= args.min_horas < args.max_horas:
        parser.error("intervalo de años u horas inválido")
    try:
        return audit(args)
    except (Invalid, UnicodeError, csv.Error) as exc:
        print(f"Datos inválidos. {exc}", file=sys.stderr)
        return 1
    except (Incomplete, OSError) as exc:
        print(f"Comprobación incompleta. {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
