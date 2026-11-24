"""Páginas y visuales del informe de Power BI (PBIR), escritos por tools/build_report.py.

Estándar gerencial: el título de cada página es su conclusión (una línea), sin recuadros de texto
salvo una línea «Acción: …»; los KPI llevan dirección, color y comparación; el detalle técnico va a
tooltips y a páginas ocultas a las que se llega con botones. Recorrido principal de cuatro páginas
(Resumen, Modalidades, Territorio, Alertas); Distritos, Saltos, Calendario y «Sobre los datos»
quedan ocultas.

Lienzo de 1280 × 720 con márgenes de 24 px. Las cifras de los textos salen de
reports/analisis/cifras_clave.csv (Fase 5): el tablero no repite números escritos a mano.
"""

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEY = {r["cifra"]: r["valor"] for r in csv.DictReader(
    (ROOT / "reports" / "analisis" / "cifras_clave.csv").open(encoding="utf-8"))}

INK, MUTED, PANEL = "#1b1f24", "#4a5058", "#ffffff"
ACCENT, BAD = "#1f5f99", "#b8433a"


# ---------------------------------------------------------------------------------------------
# Formato de cifras en español del Perú
# ---------------------------------------------------------------------------------------------

def num(value, decimals: int = 0) -> str:
    """1234567.8 -> '1 234 568' ; con decimales usa coma: 2,5."""
    text = f"{float(value):,.{decimals}f}"
    return text.replace(",", " ").replace(".", ",").replace("-", "−")


def pct(value, decimals: int = 1) -> str:
    return f"{num(float(value) * 100, decimals)} %"


def k(name: str) -> str:
    return KEY[name]


def f(name: str) -> float:
    return float(k(name))


def n(name: str, decimals: int = 0) -> str:
    return num(f(name), decimals)


def p(name: str, decimals: int = 1) -> str:
    return pct(f(name), decimals)


def p_abs(name: str, decimals: int = 1) -> str:
    return pct(abs(f(name)), decimals)


# ---------------------------------------------------------------------------------------------
# Piezas PBIR
# ---------------------------------------------------------------------------------------------

def lit(value: str) -> dict:
    return {"expr": {"Literal": {"Value": value}}}


def text(value: str) -> dict:
    return lit("'" + value.replace("'", "''") + "'")


def color(hex_code: str) -> dict:
    return {"solid": {"color": lit(f"'{hex_code}'")}}


def measure_expr(name: str) -> dict:
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "_Medidas"}}, "Property": name}}


def measure_color(name: str) -> dict:
    """Color que devuelve una medida (texto '#rrggbb'): formato condicional por valor de campo."""
    return {"solid": {"color": {"expr": measure_expr(name)}}}


def measure(name: str, display: str | None = None) -> dict:
    proj = {"field": measure_expr(name), "queryRef": f"_Medidas.{name}", "nativeQueryRef": name}
    if display:
        proj["displayName"] = display
    return proj


def column(entity: str, prop: str, display: str | None = None, active: bool = False) -> dict:
    proj = {"field": {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}},
            "queryRef": f"{entity}.{prop}", "nativeQueryRef": prop}
    if display:
        proj["displayName"] = display
    if active:
        proj["active"] = True
    return proj


def sort_by(projection: dict, direction: str = "Descending") -> dict:
    return {"sort": [{"field": projection["field"], "direction": direction}]}


ALL_POINTS = {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}


def container(title: str | None = None, background: bool = True) -> dict:
    objects = {
        "background": [{"properties": {"show": lit("true" if background else "false"),
                                       **({"color": color(PANEL), "transparency": lit("0D")} if background else {})}}],
        "border": [{"properties": {"show": lit("false")}}],
        "dropShadow": [{"properties": {"show": lit("false")}}],
        "subTitle": [{"properties": {"show": lit("false")}}],
        "title": [{"properties": {"show": lit("false")}}],
    }
    if title:
        objects["title"] = [{"properties": {
            "show": lit("true"), "text": text(title), "fontSize": lit("11D"),
            "fontColor": color(INK), "bold": lit("false"), "fontFamily": text("Segoe UI Semibold")}}]
    return objects


def position(x, y, w, h) -> dict:
    return {"x": x, "y": y, "z": 0, "height": h, "width": w, "tabOrder": 0}


def visual(name: str, pos: dict, body: dict, filters: list | None = None) -> dict:
    out = {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.12.0/schema.json",
        "name": name, "position": pos, "visual": body,
    }
    if filters:
        out["filterConfig"] = {"filters": filters}
    return out


# ---------------------------------------------------------------------------------------------
# Filtros fijos de un visual
# ---------------------------------------------------------------------------------------------

def in_filter(name: str, entity: str, prop: str, values: list) -> dict:
    """Filtro de categorías: entity[prop] en values (números como 2025L, textos entre comillas)."""
    literal = [[{"Literal": {"Value": f"{v}L" if isinstance(v, int) else "'" + v + "'"}}] for v in values]
    return {
        "name": name,
        "field": {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}},
        "type": "Categorical",
        "filter": {"Version": 2, "From": [{"Name": "t", "Entity": entity, "Type": 0}],
                   "Where": [{"Condition": {"In": {
                       "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": prop}}],
                       "Values": literal}}}]},
    }


def top_filter(name: str, entity: str, prop: str, measure_name: str, top: int = 10) -> dict:
    """Filtro N superior: solo las top categorías de entity[prop] según la medida."""
    col = lambda src: {"Column": {"Expression": {"SourceRef": {"Source": src}}, "Property": prop}}
    return {
        "name": name,
        "field": {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}},
        "type": "TopN",
        "filter": {"Version": 2, "From": [
            {"Name": "subquery", "Expression": {"Subquery": {"Query": {
                "Version": 2,
                "From": [{"Name": "d", "Entity": entity, "Type": 0}, {"Name": "m", "Entity": "_Medidas", "Type": 0}],
                "Select": [{**col("d"), "Name": "field"}],
                "OrderBy": [{"Direction": 2, "Expression": {"Measure": {
                    "Expression": {"SourceRef": {"Source": "m"}}, "Property": measure_name}}}],
                "Top": top}}}, "Type": 2},
            {"Name": "d", "Entity": entity, "Type": 0}],
            "Where": [{"Condition": {"In": {"Expressions": [col("d")], "Table": {"SourceRef": {"Source": "subquery"}}}}}]},
    }


FULL_YEARS = list(range(2018, 2026))                 # años completos: 2026 llega a julio
FULL_YEARS_FILTER = in_filter("anios_completos", "dim_fecha", "anio", FULL_YEARS)


# ---------------------------------------------------------------------------------------------
# Visuales
# ---------------------------------------------------------------------------------------------

def textbox(name, x, y, w, h, paragraphs, background=False) -> dict:
    """paragraphs: lista de párrafos; cada uno es una tupla (texto, pt, color, negrita) o una lista de ellas."""
    paras = []
    for para in paragraphs:
        runs = para if isinstance(para, list) else [para]
        paras.append({"textRuns": [{"value": content, "textStyle": {
            "fontFamily": "Segoe UI Semibold" if bold else "Segoe UI", "fontSize": f"{size}pt", "color": hex_code}}
            for content, size, hex_code, bold in runs]})
    return visual(name, position(x, y, w, h), {
        "visualType": "textbox",
        "objects": {"general": [{"properties": {"paragraphs": paras}}]},
        "visualContainerObjects": container(background=background),
    })


def title(conclusion: str, width: int = 1060) -> dict:
    """El título es la conclusión de la página, en una línea y sin subtítulo."""
    return textbox("titulo", 24, 14, width, 44, [(conclusion, 20, INK, True)])


def action(content: str, width: int = 1232) -> dict:
    return textbox("accion", 24, 650, width, 32, [[("Acción: ", 11, ACCENT, True), (content, 11, INK, False)]])


def footer() -> dict:
    return textbox("fuente", 24, 690, 1232, 24, [(
        "Fuente: Ministerio del Interior, denuncias policiales del SIDPOL (datosabiertos.gob.pe), enero 2018 – julio 2026. "
        "Una denuncia no es un delito. Elaboración propia.", 8, MUTED, False)])


def button(name, x, y, w, h, label, page: str | None = None, primary: bool = False) -> dict:
    """Botón de navegación a una página (page) o de vuelta a la anterior (page=None)."""
    fg, bg = ("#ffffff", ACCENT) if primary else (ACCENT, "#ffffff")
    link = {"show": lit("true"), "type": text("PageNavigation" if page else "Back")}
    if page:
        link["navigationSection"] = text(page)
    return visual(name, position(x, y, w, h), {
        "visualType": "actionButton",
        "objects": {
            "icon": [{"properties": {"shapeType": text("blank")}, "selector": {"id": "default"}}],
            "text": [{"properties": {"show": lit("true")}},
                     {"properties": {"text": text(label), "fontColor": color(fg), "fontSize": lit("10D"),
                                     "fontFamily": text("Segoe UI Semibold")}, "selector": {"id": "default"}}],
            "fill": [{"properties": {"show": lit("true")}},
                     {"properties": {"fillColor": color(bg), "transparency": lit("0D")}, "selector": {"id": "default"}}],
            "outline": [{"properties": {"show": lit("true")}},
                        {"properties": {"lineColor": color(ACCENT), "weight": lit("1D")}, "selector": {"id": "default"}}],
        },
        "visualContainerObjects": {"visualLink": [{"properties": link}]},
        "drillFilterOtherVisuals": True,
    })


def info_button() -> dict:
    return button("boton_sobre_datos", 1096, 18, 160, 32, "ⓘ  Sobre los datos", "p7_notas")


def back_button() -> dict:
    return button("boton_volver", 1136, 18, 120, 32, "←  Volver")


def card(name, x, y, w, h, measure_name, label, value_size=22, value_color: str | None = None,
         color_measure: str | None = None, show_title=True, filters=None) -> dict:
    labels = {"fontSize": lit(f"{value_size}D"), "fontFamily": text("Segoe UI Semibold"), "labelDisplayUnits": lit("1D"),
              "color": measure_color(color_measure) if color_measure else color(value_color or INK)}
    title_props = ({"show": lit("true"), "text": text(label), "fontSize": lit("10D"), "fontColor": color(MUTED),
                    "bold": lit("false"), "fontFamily": text("Segoe UI")} if show_title else {"show": lit("false")})
    return visual(name, position(x, y, w, h), {
        "visualType": "card",
        "query": {"queryState": {"Values": {"projections": [measure(measure_name)]}}},
        "objects": {"labels": [{"properties": labels}], "categoryLabels": [{"properties": {"show": lit("false")}}]},
        "visualContainerObjects": {**container(), "title": [{"properties": title_props}]},
    }, filters)


def kpi(name, x, y, w, value_measure, label, comparison_measure, color_measure=None, value_size=24) -> list:
    """Tarjeta de KPI: valor arriba y, debajo, la comparación con flecha y color (verde mejora, rojo empeora)."""
    return [
        card(f"{name}", x, y, w, 92, value_measure, label, value_size),
        card(f"{name}_comparacion", x, y + 92, w, 44, comparison_measure, "", 11,
             value_color=MUTED, color_measure=color_measure, show_title=False),
    ]


def axis_objects(categorical=False, labels=False, legend=False, compact=False, value_axis=True) -> dict:
    objects = {
        "categoryAxis": [{"properties": {"showAxisTitle": lit("false"), "gridlineShow": lit("false"),
                                         "labelColor": color(MUTED), "fontSize": lit("8D" if compact else "9D"),
                                         **({"axisType": text("Categorical")} if categorical else {}),
                                         **({"innerPadding": lit("4D")} if compact else {})}}],
        # labelDisplayUnits 1 = sin abreviar: "895 260" y no "895 mil"
        "valueAxis": [{"properties": {"showAxisTitle": lit("false"), "gridlineColor": color("#e9ecef"),
                                      "labelColor": color(MUTED), "fontSize": lit("9D"),
                                      "labelDisplayUnits": lit("1D"),
                                      **({"show": lit("false")} if compact or not value_axis else {})}}],
        "legend": [{"properties": {"show": lit("true" if legend else "false"), "position": text("Top"),
                                   "fontSize": lit("9D"), "labelColor": color(MUTED)}}],
    }
    if labels:
        objects["labels"] = [{"properties": {"show": lit("true"), "fontSize": lit("9D"), "color": color(INK),
                                             "labelDisplayUnits": lit("1D")}}]
    return objects


def reference_line(axis: str, value, label: str, measure_name: str | None = None) -> dict:
    """Línea constante con su etiqueta dentro del gráfico (la anotación). axis: 'y1' o 'x'."""
    return {f"{axis}AxisReferenceLine": [{"properties": {
        "show": lit("true"),
        "displayName": text(label),
        "value": {"expr": measure_expr(measure_name)} if measure_name else lit(f"{value}D"),
        "lineColor": color(MUTED), "transparency": lit("0D"), "style": text("dashed"), "width": lit("2D"),
        "position": text("front"),
        "dataLabelShow": lit("true"), "dataLabelColor": color(INK), "dataLabelText": text("NameAndValue"),
        "dataLabelHorizontalPosition": text("right"), "dataLabelVerticalPosition": text("above"),
        "dataLabelDisplayUnits": lit("1D"),
    }, "selector": {"id": "1"}}]}


def chart(name, kind, x, y, w, h, chart_title, category, values, series=None, sort=None, categorical=False,
          labels=False, legend=False, compact=False, value_axis=True, fill: str | None = None,
          fill_measure: str | None = None, tooltips=None, extra=None, filters=None) -> dict:
    state = {"Category": {"projections": [category]}, "Y": {"projections": values}}
    if series:
        state["Series"] = {"projections": [series]}
    if tooltips:
        state["Tooltips"] = {"projections": tooltips}
    query = {"queryState": state}
    if sort:
        query["sortDefinition"] = sort
    objects = axis_objects(categorical, labels, legend, compact, value_axis)
    if kind == "lineChart":                               # líneas rectas: el tema base las suaviza
        objects["lineStyles"] = [{"properties": {"lineChartType": text("linear"), "strokeWidth": lit("2D")}}]
    if fill:
        objects["dataPoint"] = [{"properties": {"fill": color(fill)}}]
    if fill_measure:
        objects["dataPoint"] = [{"properties": {"fill": measure_color(fill_measure)}, "selector": ALL_POINTS}]
    objects.update(extra or {})
    return visual(name, position(x, y, w, h), {
        "visualType": kind, "query": query, "objects": objects,
        "visualContainerObjects": container(chart_title),
    }, filters)


def gradient(input_measure: str, low: str, high: str, low_value=None, high_value=None) -> dict:
    """Color de fondo en degradado según una medida (formato condicional)."""
    end = lambda c, v: {"color": {"Literal": {"Value": f"'{c}'"}},
                        **({"value": {"Literal": {"Value": f"{v}D"}}} if v is not None else {})}
    return {"solid": {"color": {"expr": {"FillRule": {
        "Input": measure_expr(input_measure),
        "FillRule": {"linearGradient2": {"min": end(low, low_value), "max": end(high, high_value),
                                         "nullColoringStrategy": {"strategy": {"Literal": {"Value": "'asZero'"}}}}}}}}}}


def table(name, x, y, w, h, table_title, projections, sort=None, widths=None, cell_formats=None, filters=None,
          font_size=10) -> dict:
    """widths: ancho en píxeles de cada columna. cell_formats: {queryRef: propiedades de 'values'}."""
    query = {"queryState": {"Values": {"projections": projections}}}
    if sort:
        query["sortDefinition"] = sort
    objects = {
        "columnHeaders": [{"properties": {"fontSize": lit(f"{font_size}D"), "fontColor": color(INK),
                                          "wordWrap": lit("true")}}],
        "values": [{"properties": {"fontSize": lit(f"{font_size}D"), "wordWrap": lit("false")}}],
        "grid": [{"properties": {"rowPadding": lit("6D")}}],
        "total": [{"properties": {"totals": lit("false")}}],
    }
    for ref, props in (cell_formats or {}).items():
        objects["values"].append({"properties": props, "selector": {**ALL_POINTS, "metadata": ref}})
    if widths:
        assert len(widths) == len(projections) and sum(widths) <= w - 40, name
        objects["columnWidth"] = [{"properties": {"value": lit(f"{width}D")}, "selector": {"metadata": proj["queryRef"]}}
                                  for proj, width in zip(projections, widths)]
    return visual(name, position(x, y, w, h), {
        "visualType": "tableEx", "query": query, "objects": objects,
        "visualContainerObjects": container(table_title),
    }, filters)


def heatmap(name, x, y, w, h, matrix_title, rows, columns, value, color_measure, filters=None) -> dict:
    """Matriz filas × columnas con el fondo de cada celda coloreado según color_measure (mapa de calor)."""
    return visual(name, position(x, y, w, h), {
        "visualType": "pivotTable",
        "query": {"queryState": {"Rows": {"projections": rows}, "Columns": {"projections": columns},
                                 "Values": {"projections": [value]}},
                  "sortDefinition": sort_by(value)},
        "objects": {
            "columnHeaders": [{"properties": {"fontSize": lit("10D"), "fontColor": color(INK)}}],
            "rowHeaders": [{"properties": {"fontSize": lit("10D"), "fontColor": color(INK)}}],
            "values": [{"properties": {"fontSize": lit("10D")}},
                       {"properties": {"backColor": gradient(color_measure, "#f4f7fb", "#6f9fd8", 0, 1)},
                        "selector": {**ALL_POINTS, "metadata": value["queryRef"]}}],
            "grid": [{"properties": {"rowPadding": lit("5D"), "gridVertical": lit("true"),
                                     "gridVerticalColor": color("#ffffff"), "gridHorizontal": lit("true"),
                                     "gridHorizontalColor": color("#ffffff")}}],
            "subTotals": [{"properties": {"rowSubtotals": lit("false"), "columnSubtotals": lit("false")}}],
        },
        "visualContainerObjects": container(matrix_title),
    }, filters)


def slicer(name, x, y, w, h, entity, prop, header, order_prop=None, selected=None) -> dict:
    """selected: valor numérico que el segmentador trae elegido al abrir el informe (se guarda como filtro)."""
    query = {"queryState": {"Values": {"projections": [column(entity, prop, active=True)]}}}
    if order_prop:
        query["sortDefinition"] = sort_by(column(entity, order_prop), "Ascending")
    out = visual(name, position(x, y, w, h), {
        "visualType": "slicer", "query": query,
        "objects": {
            "data": [{"properties": {"mode": text("Dropdown")}}],
            "selection": [{"properties": {"strictSingleSelect": lit("false"), "singleSelect": lit("false")}}],
            "header": [{"properties": {"show": lit("true"), "text": text(header)}}],
        },
        "visualContainerObjects": container(background=False),
    })
    if selected is not None:
        # El segmentador guarda lo que trae elegido en objects.general[].properties.filter.
        out["visual"]["objects"]["general"] = [{"properties": {"filter": {"filter": {
            "Version": 2,
            "From": [{"Name": "t", "Entity": entity, "Type": 0}],
            "Where": [{"Condition": {"In": {
                "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": prop}}],
                "Values": [[{"Literal": {"Value": f"{selected}L"}}]]}}}],
        }}}}]
    return out


def year_slicer(x, selected: int | None = None) -> dict:
    return slicer("segmentador_anio", x, 6, 150, 58, "dim_fecha", "anio", "Año", selected=selected)


def modality_slicer(x) -> dict:
    return slicer("segmentador_modalidad", x, 6, 170, 58, "dim_modalidad", "modalidad", "Modalidad")


# ---------------------------------------------------------------------------------------------
# Páginas
# ---------------------------------------------------------------------------------------------

YEAR = 2025                                   # año de referencia de las páginas de territorio
DEN = measure("Denuncias")
TASA = measure("Tasa por 100 mil (anual)", "Tasa por 100 mil")
YEAR_COL = column("dim_fecha", "anio", "Año", active=True)
MONTH_COL = column("dim_fecha", "mes_inicio", "Mes", active=True)


p1 = {"name": "p1_resumen", "displayName": "1. Resumen", "visuals": [
    title(f"Las denuncias bajan desde 2023, pero la extorsión se multiplicó por {n('extorsion_veces', 1)}"),
    info_button(),
    *kpi("kpi_denuncias", 24, 72, 296, "Denuncias último año completo", "Denuncias en 2025",
         "Comparación con el año pico", "Color comparación con el año pico"),
    *kpi("kpi_extorsion", 336, 72, 296, "Extorsión último año completo", "Denuncias de extorsión en 2025",
         "Comparación de la extorsión", "Color comparación de la extorsión"),
    *kpi("kpi_periodo", 648, 72, 296, "Denuncias del último periodo", "Denuncias de enero a julio de 2026",
         "Comparación del último periodo", "Color comparación del último periodo"),
    card("kpi_alertas", 960, 72, 296, 92, "Distritos en alerta", "Distritos en alerta", 24, value_color=BAD),
    card("kpi_alertas_comparacion", 960, 164, 176, 44, "Comparación de las alertas", "", 9, value_color=MUTED,
         show_title=False),
    button("boton_alertas", 1140, 172, 116, 28, "Ver alertas  →", "p5_alertas", primary=True),
    chart("columnas_anio", "clusteredColumnChart", 24, 224, 744, 416, "Denuncias por año: el máximo fue 2023",
          YEAR_COL, [DEN], categorical=True, labels=True, value_axis=False, fill_measure="Color del año pico",
          tooltips=[measure("Var. interanual", "Frente al año anterior")], filters=[FULL_YEARS_FILTER]),
    chart("columnas_extorsion", "clusteredColumnChart", 784, 224, 472, 416, "Extorsión: denuncias por año",
          YEAR_COL, [DEN], categorical=True, labels=True, value_axis=False, fill=BAD,
          tooltips=[measure("Var. interanual", "Frente al año anterior")],
          filters=[FULL_YEARS_FILTER, in_filter("solo_extorsion", "dim_modalidad", "modalidad", ["Extorsión"])]),
    action("seguir a cada modalidad y no al total: la extorsión y la estafa crecen mientras el total baja."),
    footer(),
]}

p2 = {"name": "p2_modalidades", "displayName": "2. Modalidades", "visuals": [
    title(f"Extorsión y estafa crecen; el robo cae {p_abs('var_robo_2023_2025', 0)} desde 2023"),
    info_button(),
    heatmap("mapa_calor_modalidad", 24, 72, 820, 350,
            "Denuncias por modalidad y año (más oscuro = su año más alto). Elija una fila",
            [column("dim_modalidad", "modalidad", "Modalidad", active=True)], [YEAR_COL], DEN,
            "Intensidad de la modalidad", filters=[FULL_YEARS_FILTER]),
    chart("barras_cambio", "clusteredBarChart", 860, 72, 396, 350, "Cambio de 2023 a 2025",
          column("dim_modalidad", "modalidad", "Modalidad", active=True), [measure("Cambio desde el año pico", "Cambio")],
          sort=sort_by(measure("Cambio desde el año pico")), labels=True, value_axis=False,
          fill_measure="Color del cambio desde el año pico",
          tooltips=[measure("Denuncias último año completo", "Denuncias 2025")]),
    chart("linea_modalidad", "lineChart", 24, 438, 1232, 202,
          "Denuncias por mes de la modalidad elegida (sin elegir: todas)", MONTH_COL, [DEN], value_axis=True),
    action(f"antes de anunciar una baja, confirmar que no es un cambio de registro ({n('saltos_total')} saltos).",
           width=960),
    button("boton_saltos", 1016, 650, 240, 30, "Ver los saltos de registro  →", "p2_saltos"),
    footer(),
]}

p3 = {"name": "p3_territorio", "displayName": "3. Territorio",
      "interactions": [{"source": "segmentador_anio", "target": "linea_tasa_anio", "type": "NoFilter"}], "visuals": [
    title(f"{k('dep_mayor_tasa')} tiene {n('dep_mayor_tasa_veces', 1)} veces la tasa nacional de denuncias", width=720),
    modality_slicer(760),
    year_slicer(940, selected=YEAR),
    info_button(),
    # Sin título propio: Power BI pide ~20 px por categoría y con título los 26 departamentos no entran
    # (aparece una barra de desplazamiento que esconde los últimos). La tarjeta de la derecha explica el azul.
    chart("barras_departamento", "clusteredBarChart", 24, 64, 600, 580, None,
          column("dim_distrito", "departamento", "Departamento", active=True), [TASA], sort=sort_by(TASA),
          labels=True, compact=True, fill_measure="Color tasa frente a la nacional",
          tooltips=[DEN, measure("Población (último año)", "Población"), measure("Veces la tasa nacional")],
          extra=reference_line("y1", None, "Tasa nacional", "Tasa nacional")),
    *kpi("kpi_tasa_nacional", 640, 72, 300, "Tasa nacional", "Tasa nacional por 100 mil", "Comparación de la tasa",
         "Color comparación de la tasa"),
    *kpi("kpi_departamentos", 956, 72, 300, "Departamentos sobre la tasa nacional", "Sobre la tasa nacional (en azul)",
         "Comparación de departamentos"),
    chart("linea_tasa_anio", "lineChart", 640, 224, 616, 416, "Tasa por 100 mil por año (elija un departamento)",
          YEAR_COL, [TASA], categorical=True, labels=True, value_axis=False,
          tooltips=[DEN, measure("Var. tasa vs año anterior", "Frente al año anterior")]),
    action("comparar territorios por tasa y no por conteo: Lima Metropolitana pesa por su población.", width=1000),
    button("boton_distritos", 1096, 650, 160, 30, "Ver distritos  →", "p4_distritos"),
    footer(),
]}

ALERT_ONLY = in_filter("solo_en_alerta", "fact_alerta_distrito", "en_alerta", [1])
p5 = {"name": "p5_alertas", "displayName": "4. Alertas", "visuals": [
    title(f"{n('alertas')} distritos encendieron la alerta: su denuncia se duplicó o más"),
    info_button(),
    card("kpi_alertas", 24, 72, 296, 92, "Distritos en alerta", "Distritos en alerta", 24, value_color=BAD),
    card("kpi_alertas_comparacion", 24, 164, 296, 44, "Comparación de las alertas", "", 11, value_color=MUTED,
         show_title=False),
    table("tabla_alertas", 336, 72, 920, 266, "Los 5 casos en alerta: elija uno para ver su serie", [
        column("dim_distrito", "distrito_unico", "Distrito"),
        column("dim_modalidad", "modalidad", "Modalidad"),
        measure("Denuncias 12 m previos", "Antes (12 meses)"),
        measure("Denuncias últimos 12 m", "Ahora (12 meses)"),
        measure("Cambio 12 meses", "Cambio"),
        measure("Nivel de alerta", "Nivel de alerta"),
    ], sort=sort_by(measure("Nivel de alerta")), widths=[170, 270, 120, 120, 90, 110], filters=[ALERT_ONLY],
          cell_formats={"_Medidas.Nivel de alerta": {"backColor": gradient("Nivel de alerta", "#f6d5d1", "#d9776c"),
                                                      "fontColor": color(INK)},
                        "_Medidas.Cambio 12 meses": {"fontColor": color(BAD)}}),
    chart("linea_seleccion", "lineChart", 24, 354, 1232, 286,
          "Denuncias por mes del caso elegido (sin elegir: todo el país)", MONTH_COL, [DEN]),
    action("llevar estos 5 casos a la comisaría: puede ser un cambio de registro o un aumento real."),
    footer(),
]}

# --- Páginas ocultas: se llega con botones ---------------------------------------------------

p4 = {"name": "p4_distritos", "displayName": "5. Distritos (detalle)", "hidden": True, "visuals": [
    title(f"{n('distritos_para_50pct_2025')} distritos concentran la mitad de las denuncias", width=600),
    slicer("segmentador_departamento", 640, 6, 150, 58, "dim_distrito", "departamento", "Departamento"),
    modality_slicer(800),
    year_slicer(980, selected=YEAR),
    back_button(),
    card("kpi_top10", 24, 72, 296, 92, "Participación top 10 distritos", "Parte en los 10 distritos con más"),
    card("kpi_para_50", 336, 72, 296, 92, "Distritos para el 50 %", "Distritos que suman la mitad"),
    chart("barras_top_denuncias", "clusteredBarChart", 24, 180, 608, 460, "Los 10 distritos con más denuncias",
          column("dim_distrito", "distrito_unico", "Distrito", active=True), [DEN], sort=sort_by(DEN), labels=True,
          value_axis=False, fill=ACCENT, tooltips=[measure("Población (último año)", "Población")],
          filters=[top_filter("top10_denuncias", "dim_distrito", "distrito_unico", "Denuncias")]),
    chart("barras_top_tasa", "clusteredBarChart", 648, 180, 608, 460,
          "Las 10 tasas más altas por 100 mil (distritos de 5 mil habitantes o más)",
          column("dim_distrito", "distrito_unico", "Distrito", active=True),
          [measure("Tasa (distritos de 5 mil hab. o más)", "Tasa por 100 mil")],
          sort=sort_by(measure("Tasa (distritos de 5 mil hab. o más)")), labels=True, value_axis=False, fill="#6c757d",
          tooltips=[DEN, measure("Población (último año)", "Población")],
          filters=[top_filter("top10_tasa", "dim_distrito", "distrito_unico", "Tasa (distritos de 5 mil hab. o más)")]),
    action("leer las tasas altas con cuidado: la denuncia se registra donde se presenta, no donde vive la persona."),
    footer(),
]}

p2_saltos = {"name": "p2_saltos", "displayName": "6. Saltos (detalle)", "hidden": True, "visuals": [
    title(f"{n('saltos_total')} saltos de registro en cuatro modalidades: el robo cae con {n('saltos_robo')}"),
    back_button(),
    chart("barras_saltos", "clusteredBarChart", 24, 72, 480, 568, "Saltos de más de 20 % de un mes a otro, por modalidad",
          column("dim_modalidad", "modalidad", "Modalidad", active=True), [measure("Saltos de serie", "Saltos")],
          sort=sort_by(measure("Saltos de serie")), labels=True, value_axis=False, fill=ACCENT),
    table("tabla_saltos", 520, 72, 736, 568, "Cada salto (elija una modalidad a la izquierda)", [
        column("dim_fecha", "mes_inicio", "Mes"),
        column("dim_modalidad", "modalidad", "Modalidad"),
        measure("Variación del salto", "Cambio frente al mes anterior"),
        measure("Denuncias en el mes del salto", "Denuncias del mes"),
    ], sort=sort_by(column("dim_fecha", "mes_inicio"), "Ascending"), widths=[130, 220, 170, 150],
          cell_formats={"_Medidas.Variación del salto": {"fontColor": color(BAD)}}),
    action("no citar un alza o una baja de estas modalidades sin revisar si cae en un mes con salto."),
    footer(),
]}

p6 = {"name": "p6_calendario", "displayName": "7. Calendario (detalle)", "hidden": True, "visuals": [
    title(f"No hay estacionalidad: cada mes tiene entre {p('estacional_min')} y {p('estacional_max')} del año",
          width=900),
    modality_slicer(940),
    back_button(),
    chart("columnas_indice", "clusteredColumnChart", 24, 72, 608, 568,
          "Parte del año que cae en cada mes (promedio 2018–2025, sin 2020)",
          column("dim_fecha", "mes_nombre", "Mes", active=True), [measure("Índice estacional", "% del año")],
          labels=True, value_axis=False, fill=ACCENT,
          extra=reference_line("y1", f("estacional_parejo"), "Año parejo")),
    chart("lineas_denuncias", "lineChart", 648, 72, 608, 568, "Denuncias por mes, cada año: la caída es abril de 2020",
          column("dim_fecha", "mes_nombre", "Mes", active=True), [DEN], series=column("dim_fecha", "anio", "Año"),
          legend=True),
    action("planificar sin temporada alta; la pandemia fue la única ruptura y en 2022 ya se había recuperado."),
    footer(),
]}

p7 = {"name": "p7_notas", "displayName": "8. Sobre los datos", "hidden": True, "visuals": [
    title("Sobre los datos"),
    back_button(),
    textbox("sobre_los_datos", 24, 72, 820, 568, [
        ("Fuente", 12, INK, True),
        ("Ministerio del Interior, en datosabiertos.gob.pe: denuncias policiales del SIDPOL, violencia contra la mujer e "
         "indicadores de seguridad ciudadana (de ahí sale la población).", 11, INK, False),
        ("", 6, INK, False),
        ("Fecha de corte", 12, INK, True),
        (f"Denuncias registradas de enero de 2018 a julio de 2026 ({num(f('denuncias_total'))}). 2026 está incompleto: "
         "se compara enero–julio con enero–julio y su tasa se anualiza.", 11, INK, False),
        ("", 6, INK, False),
        ("Tres advertencias", 12, INK, True),
        ("1. Una denuncia no es un delito: mezcla cuánto delito hay, cuánto se denuncia y qué tan fácil es denunciar.",
         11, INK, False),
        (f"2. «Otros» es el {p('pct_otros', 0)} de las denuncias y la fuente no lo desglosa; hay {n('saltos_total')} "
         "saltos de registro, así que las alzas y bajas grandes pueden ser cambios de registro.", 11, INK, False),
        ("3. Las tasas usan la población residente y la denuncia se registra donde se presenta: los distritos "
         "comerciales o de paso tienen tasas altas sin ser más peligrosos.", 11, INK, False),
        ("", 6, INK, False),
        ("Nivel de alerta", 12, INK, True),
        ("Compara los últimos 12 meses con los 12 anteriores de cada distrito y modalidad, descuenta lo que cambió el país "
         "y mide cuántas desviaciones se aparta del resto. 3 o más es alerta.", 11, INK, False),
        ("", 6, INK, False),
        ("Validaciones, método y código: github.com/MartinZapanaBerrospi/sidpol-denuncias-analytics", 11, ACCENT, False),
    ], background=True),
    footer(),
]}

PAGES = [p1, p2, p3, p5, p4, p2_saltos, p6, p7]
