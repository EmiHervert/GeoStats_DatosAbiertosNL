"""
Genera dashboard_data.json a partir de catalogo_datos.csv y tabla_variables.csv
================================================================================
Este es el paso que faltaba entre `actualizar_datos.py` (que vuelve a extraer
los CSV del portal) y el dashboard: toma esos dos CSV y arma el único archivo
JSON que el dashboard necesita (catálogo con score calculado, diccionario de
variables, red de etiquetas, red de variables compartidas entre bases).

Uso:
    pip install pandas
    python generar_dashboard_data.py
    # lee catalogo_datos.csv y tabla_variables.csv de la carpeta actual
    # (o de --catalogo/--variables si están en otro lado)
    # escribe dashboard_data.json en la carpeta actual

Dos fechas distintas (no confundir):
  - FECHA DE REFERENCIA: contra la que se calcula "Vigente/Vencida" y
    "Nueva/Actualizada recientemente". Por defecto es el día en que se corre
    este script (es decir, cuándo se armó el dashboard); se cambia con
    --fecha-referencia AAAA-MM-DD.
  - FECHA DE CAPTURA: cuándo se extrajeron los datos del portal con
    actualizar_datos.py. Se toma de la columna "Fecha de captura" del
    catálogo (la más reciente); si el CSV no la trae (versiones viejas del
    scraper), se usa la fecha de modificación de catalogo_datos.csv; y se
    puede forzar con --fecha-captura AAAA-MM-DD.

Es el mismo cálculo de score que el notebook de análisis (score_completitud,
0-100, 5 criterios de 20 puntos cada uno: diccionario, etiquetas, grupo,
descripción >5 palabras, vigente).
"""

import argparse
import json
import os
import re
import unicodedata
from datetime import datetime
from itertools import combinations

import pandas as pd


def normaliza(txt):
    if txt is None or (isinstance(txt, float) and pd.isna(txt)):
        return ""
    txt = unicodedata.normalize("NFKD", str(txt)).encode("ascii", "ignore").decode("ascii")
    return txt.lower().strip()


def clave_var(nombre):
    """Normaliza un nombre de variable para agrupar/comparar entre bases:
    solo minúsculas y espacios recortados (SIN quitar acentos, para no
    fusionar por accidente variables distintas, ej. 'numero' vs 'número')."""
    return str(nombre).strip().lower()


def txt(valor):
    """None si es NaN; si no, el string recortado de espacios/saltos de
    línea sobrantes (varios campos libres del portal traen \\r\\n o espacios
    finales por cómo cada dependencia los captura)."""
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return None
    s = str(valor).strip()
    return s if s else None


def lista_desde_csv(valor):
    """'Educación; Salud' -> ['Educación', 'Salud']; NaN/None -> []"""
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return []
    partes = [p.strip() for p in str(valor).split(";")]
    return [p for p in partes if p]


# ---------------- 1) SCORE DE COMPLETITUD (igual que el notebook) ----------------

PERIODO_A_OFFSET = {
    "cuatrimestral": pd.DateOffset(months=4),
    "mensual": pd.DateOffset(months=1),
    "semanal": pd.Timedelta(weeks=1),
    "anual": pd.DateOffset(years=1),
    "semestral": pd.DateOffset(months=6),
    "trimestral": pd.DateOffset(months=3),
    "bimestral": pd.DateOffset(months=2),
}


def calcular_proxima_actualizacion(ultima_actualizacion, periodo):
    if pd.isna(ultima_actualizacion) or not periodo:
        return pd.NaT
    periodo = str(periodo).strip().lower()
    if periodo == "documento único" or periodo not in PERIODO_A_OFFSET:
        return pd.NaT
    return ultima_actualizacion + PERIODO_A_OFFSET[periodo]


def calcular_scores(catalogo, fecha_referencia):
    """Agrega a `catalogo` las columnas score_completitud, vencida y
    expected_next_update, con la misma lógica de 5 criterios x 20 puntos que
    usa el notebook de análisis."""
    df = catalogo.copy()
    df["_ultima_actualizacion_dt"] = pd.to_datetime(df["Ultima actualizacion"], errors="coerce")
    df["_periodo_lower"] = df["Periodo de actualizacion"].astype(str).str.strip().str.lower()

    df["expected_next_update"] = df.apply(
        lambda r: calcular_proxima_actualizacion(r["_ultima_actualizacion_dt"], r["_periodo_lower"]), axis=1
    )
    df["vencida"] = (df["expected_next_update"].notna()) & (df["expected_next_update"] < fecha_referencia)

    tiene_diccionario = (df["Diccionario (Si/No)"] == "Si").astype(int)
    tiene_etiquetas = df["Etiquetas"].notna().astype(int)
    tiene_grupo = df["Grupos"].notna().astype(int)
    desc_words = df["Descripcion de la base de datos"].fillna("").astype(str).str.split().str.len()
    descripcion_decente = (desc_words > 5).astype(int)
    vigente = (~df["vencida"]).astype(int)

    df["score_completitud"] = (
        tiene_diccionario + tiene_etiquetas + tiene_grupo + descripcion_decente + vigente
    ) * 20
    return df



# ---------------- 1b) DETALLES EXTRA: reciente, duplicados, lectura del diccionario ----------------

MODO_NORMAL = "normal"


def clasifica_reciente(fecha_creacion, ultima_actualizacion, fecha_referencia):
    """'nueva' si la base se creó hace menos de 1 mes (respecto a la fecha de
    referencia), 'actualizada' si no es nueva pero su última actualización fue
    hace menos de 1 mes; None en cualquier otro caso. Fechas posteriores a la
    referencia no cuentan (solo aplica hacia atrás)."""
    limite = fecha_referencia - pd.DateOffset(months=1)

    def dentro(f):
        f = pd.to_datetime(f, errors="coerce")
        return pd.notna(f) and limite <= f <= fecha_referencia

    if dentro(fecha_creacion):
        return "nueva"
    if dentro(ultima_actualizacion):
        return "actualizada"
    return None


def clave_nombre(nombre):
    """Llave para detectar nombres de base duplicados: sin importar
    mayúsculas/minúsculas ni espacios repetidos o sobrantes (los acentos SÍ
    cuentan, igual que con las variables)."""
    return re.sub(r"\s+", " ", str(nombre)).strip().lower()


def detectar_duplicados(databases):
    """Agrupa las bases cuyo nombre es igual ignorando mayúsculas/minúsculas.
    Regresa [{"nombre": <nombre más frecuente>, "ids": [...], "variantes":
    [...]}], de más a menos repetido; solo grupos con 2 o más bases."""
    grupos = {}
    for db in databases:
        if db["nombre"]:
            grupos.setdefault(clave_nombre(db["nombre"]), []).append(db)
    salida = []
    for dbs in grupos.values():
        if len(dbs) < 2:
            continue
        nombres = [d["nombre"] for d in dbs]
        salida.append({
            "nombre": max(set(nombres), key=nombres.count),
            "ids": [d["id"] for d in dbs],
            # solo si difieren en mayúsculas/espacios, para poder mostrarlo
            "variantes": sorted(set(nombres)) if len(set(nombres)) > 1 else [],
        })
    return sorted(salida, key=lambda g: (-len(g["ids"]), g["nombre"].lower()))

# ---------------- 2) ARMAR databases / variables / tag_graph / edges ----------------

def construir_databases(catalogo_scored, variables_por_base, fecha_referencia):
    bases = []
    for _, fila in catalogo_scored.iterrows():
        nombre = fila["Nombre de la base de datos"]
        # Se busca por nombre recortado de espacios: el catálogo y el
        # diccionario de variables vienen de descargas separadas y alguno de
        # los dos puede traer espacios/saltos de línea sobrantes al final.
        vars_de_esta_base = variables_por_base.get(txt(nombre), pd.DataFrame())
        cuenta_variables = len(vars_de_esta_base)
        # 0 variables encontradas se deja como None (no aplica/no se pudo
        # leer su diccionario), no como "0" — que daría a entender que la
        # base no tiene ninguna variable cuando en realidad es que no se
        # pudo emparejar.
        num_variables = cuenta_variables or None
        avg_pct_nulls = (
            round(float(vars_de_esta_base["% Valores faltantes (N/A)"].mean()), 2)
            if cuenta_variables and "% Valores faltantes (N/A)" in vars_de_esta_base
            and vars_de_esta_base["% Valores faltantes (N/A)"].notna().any()
            else None
        )
        prox = fila["expected_next_update"]
        periodo = txt(fila["Periodo de actualizacion"])
        bases.append({
            "id": fila["_id_ckan"],
            "nombre": txt(nombre),
            "diccionario": txt(fila["Diccionario (Si/No)"]),
            "fuente": txt(fila["Fuente"]),
            "autor": txt(fila["Autor"]),
            "mantenedor": txt(fila["Mantenedor"]),
            "ultima_actualizacion": txt(fila["Ultima actualizacion"]),
            "fecha_creacion": txt(fila["Fecha de creacion"]),
            "periodo_actualizacion": periodo.lower() if periodo else None,
            "proxima_actualizacion": txt(fila["Proxima actualizacion"]),
            "etiquetas": lista_desde_csv(fila["Etiquetas"]),
            "organizacion": txt(fila["Organizacion de origen"]),
            "grupos": lista_desde_csv(fila["Grupos"]),
            "formatos": txt(fila["Formatos"]),
            "licencia": txt(fila["Licencia"]),
            "descripcion": txt(fila["Descripcion de la base de datos"]),
            "num_variables": num_variables,
            "avg_pct_nulls": avg_pct_nulls,
            "score_completitud": int(fila["score_completitud"]),
            "vencida": bool(fila["vencida"]),
            "expected_next_update": prox.strftime("%Y-%m-%d") if pd.notna(prox) else None,
            "reciente": clasifica_reciente(
                fila["Fecha de creacion"], fila["Ultima actualizacion"], fecha_referencia),
            # None = el catálogo no trae esta columna (scraper viejo) o la
            # base no tiene diccionario
            "lectura_diccionario": txt(fila["Lectura del diccionario"]) if "Lectura del diccionario" in fila.index else None,
            "fecha_captura": txt(fila["Fecha de captura"]) if "Fecha de captura" in fila.index else None,
        })
    return bases


def construir_variables(tabla_variables):
    variables = []
    for i, fila in tabla_variables.reset_index(drop=True).iterrows():
        pct = fila.get("% Valores faltantes (N/A)")
        variables.append({
            "id": f"var_{i}",
            "nombre": txt(fila["Nombre variable"]),
            "tipo": txt(fila.get("Tipo de variable")),
            "base_datos": txt(fila["Base de datos de origen"]),
            "descripcion": txt(fila.get("Descripcion")),
            "rango": txt(fila.get("Rango o valores unicos")),
            "pct_faltante": float(pct) if pd.notna(pct) else None,
        })
    return variables


def construir_tag_graph(databases):
    # Las etiquetas se normalizan a minúsculas al agrupar (cada dependencia
    # las captura con su propia capitalización — "Salud" y "salud" son la
    # misma etiqueta).
    tags = {}
    for db in databases:
        for tag in db["etiquetas"]:
            clave = tag.strip().lower()
            tags.setdefault(clave, []).append(db["id"])
    return [{"tag": t, "dbs": dbs, "count": len(dbs)} for t, dbs in tags.items()]


def construir_shared_var_edges(databases, variables):
    nombre_a_id = {db["nombre"]: db["id"] for db in databases}
    vars_por_base = {}  # id de base -> lista ORDENADA de nombres de variable normalizados (sin duplicar)
    for v in variables:
        if not v["nombre"]:
            continue
        db_id = nombre_a_id.get(v["base_datos"])
        if db_id is None:
            continue
        clave = clave_var(v["nombre"])
        vistos = vars_por_base.setdefault(db_id, {"orden": [], "set": set()})
        if clave not in vistos["set"]:
            vistos["set"].add(clave)
            vistos["orden"].append(clave)

    ids = sorted(vars_por_base.keys())
    edges = []
    for a, b in combinations(ids, 2):
        compartidas = vars_por_base[a]["set"] & vars_por_base[b]["set"]
        if not compartidas:
            continue
        # se listan en el orden en que aparecen en la base 'a', para que la
        # lista sea estable y no dependa del orden de un set
        vars_ordenadas = [v for v in vars_por_base[a]["orden"] if v in compartidas]
        edges.append({"source": a, "target": b, "weight": len(compartidas), "vars": vars_ordenadas})
    return edges


def construir_var_freq(variables):
    freq = {}
    vistos_por_base = {}  # (base, nombre_normalizado) -> True, para no contar 2 veces la misma base
    for v in variables:
        if not v["nombre"]:
            continue
        clave = clave_var(v["nombre"])
        par = (v["base_datos"], clave)
        if par in vistos_por_base:
            continue
        vistos_por_base[par] = True
        freq[clave] = freq.get(clave, 0) + 1
    return freq


# ---------------- MAIN ----------------

def generar(catalogo_path, variables_path, salida_path, fecha_referencia=None, fecha_captura=None):
    try:
        catalogo = pd.read_csv(catalogo_path, encoding="utf-8-sig")
    except UnicodeDecodeError:
        catalogo = pd.read_csv(catalogo_path, encoding="latin-1")
    try:
        tabla_variables = pd.read_csv(variables_path, encoding="utf-8-sig")
    except UnicodeDecodeError:
        tabla_variables = pd.read_csv(variables_path, encoding="latin-1")

    fecha_referencia = pd.Timestamp(fecha_referencia) if fecha_referencia else pd.Timestamp(datetime.now().date())

    catalogo_scored = calcular_scores(catalogo, fecha_referencia)
    tabla_variables = tabla_variables.copy()
    tabla_variables["Base de datos de origen"] = tabla_variables["Base de datos de origen"].map(txt)
    variables_por_base = {
        nombre: grupo for nombre, grupo in tabla_variables.groupby("Base de datos de origen")
    }

    databases = construir_databases(catalogo_scored, variables_por_base, fecha_referencia)
    variables = construir_variables(tabla_variables)
    tag_graph = construir_tag_graph(databases)
    shared_var_edges = construir_shared_var_edges(databases, variables)
    var_freq = construir_var_freq(variables)

    # Fecha de captura de los datos (≠ fecha de referencia de la vigencia)
    capturas = pd.to_datetime(pd.Series([d["fecha_captura"] for d in databases]), errors="coerce").dropna()
    if fecha_captura:
        cap_max = cap_min = pd.Timestamp(fecha_captura)
        origen_captura = "manual"
    elif len(capturas):
        cap_max, cap_min = capturas.max(), capturas.min()
        origen_captura = "catalogo"
    else:
        cap_max = cap_min = pd.Timestamp(datetime.fromtimestamp(os.path.getmtime(catalogo_path)).date())
        origen_captura = "archivo"

    duplicados = detectar_duplicados(databases)
    con_info_dicc = any(d["lectura_diccionario"] for d in databases)
    irregulares = [d for d in databases if d["lectura_diccionario"] and d["lectura_diccionario"] != MODO_NORMAL]

    data = {
        "meta": {
            "fecha_referencia": fecha_referencia.strftime("%Y-%m-%d"),
            "fecha_captura": cap_max.strftime("%Y-%m-%d"),
            # solo si distintas bases se capturaron en fechas distintas
            # (p. ej. actualizaciones parciales con --grupo)
            "fecha_captura_min": cap_min.strftime("%Y-%m-%d") if cap_min != cap_max else None,
            "fecha_captura_origen": origen_captura,
            "recientes_nuevas": sum(1 for d in databases if d["reciente"] == "nueva"),
            "recientes_actualizadas": sum(1 for d in databases if d["reciente"] == "actualizada"),
            "info_lectura_diccionario": con_info_dicc,
            "diccionarios_irregulares": len(irregulares),
            "nombres_duplicados": duplicados,
            "total_bases": len(databases),
            "total_variables": len(variables),
            "total_organizaciones": len({d["organizacion"] for d in databases if d["organizacion"]}),
            "total_grupos": len({g for d in databases for g in d["grupos"]}),
            "total_etiquetas": len(tag_graph),
            "sin_diccionario": sum(1 for d in databases if d["diccionario"] != "Si"),
            "vencidas": sum(1 for d in databases if d["vencida"]),
        },
        "databases": databases,
        "variables": variables,
        "tag_graph": tag_graph,
        "shared_var_edges": shared_var_edges,
        "var_freq": var_freq,
    }

    with open(salida_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    print(f"{salida_path} generado: {len(databases)} bases, {len(variables)} variables, "
          f"{len(tag_graph)} etiquetas, {len(shared_var_edges)} conexiones entre bases.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--catalogo", default="catalogo_datos.csv")
    ap.add_argument("--variables", default="tabla_variables.csv")
    ap.add_argument("--salida", default="dashboard_data.json")
    ap.add_argument("--fecha-referencia", default=None,
                    help="AAAA-MM-DD; fecha contra la que se calcula la vigencia; por defecto, hoy")
    ap.add_argument("--fecha-captura", default=None,
                    help="AAAA-MM-DD; cuándo se extrajeron los datos del portal; por defecto, "
                         "la columna 'Fecha de captura' del catálogo o la fecha del archivo")
    args = ap.parse_args()
    generar(args.catalogo, args.variables, args.salida, args.fecha_referencia, args.fecha_captura)
