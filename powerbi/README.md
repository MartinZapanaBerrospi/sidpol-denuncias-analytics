# Tablero de Power BI (PBIP)

> Fase 6 · Estado: **cerrada** (2026-10-13; rediseño gerencial el 2026-11-24). **[Ver el tablero publicado](https://app.powerbi.com/view?r=eyJrIjoiODYyYzdjYTItOTc2My00Zjg5LTlhYTUtYzM3OGViZjQ0Mzk1IiwidCI6IjFlYmE0NDNmLTIzZTUtNDUzNC05MGQxLTA5NzZhYWJlODZhYyIsImMiOjR9&pageName=p1_resumen)**

El informe se guarda como **Power BI Project**: el modelo en TMDL y el informe en PBIR (JSON),
todo en texto, revisable en GitHub sin abrir Power BI. **Ninguno de los dos se armó a mano.** Los
generan dos scripts, así que cada visual, medida y relación está en el historial de cambios:

```bash
python tools/build_model.py    # modelo: 8 tablas, 10 relaciones y 59 medidas DAX
python tools/build_report.py   # informe: 8 páginas (4 ocultas), 72 visuales, tema propio
```

## Cómo abrirlo

1. Clona el repositorio. Los datos que lee el tablero (`data/curated/*.csv`) vienen incluidos: no
   hace falta ejecutar el pipeline.
2. Abre `sidpol.pbip` con **Power BI Desktop** (se construyó con la versión 2.157; necesita
   soporte para el formato de informe PBIR).
3. Si clonaste en otra carpeta: *Inicio → Transformar datos → Editar parámetros* y cambia
   **`RutaDatos`** por la ruta de tu copia de `data/curated/`, con la barra final.
4. *Inicio → Actualizar*. El repositorio no guarda la caché de datos (`.pbi/cache.abf`), así que
   el primer refresco es obligatorio. Carga 369 099 filas de denuncias en segundos.

## Páginas

El informe está hecho para presentarlo **en voz alta a gerencia**: la pantalla muestra la conclusión
y el gráfico, y la explicación la da quien presenta. Estándar de cada página:

- **título = la conclusión**, en una línea y con su cifra; sin subtítulo;
- **sin recuadros de texto**: a lo sumo una línea «Acción: …»;
- **KPI con dirección, color y comparación** (▼ verde si baja, ▲ rojo si sube);
- **detalle técnico en tooltips y en páginas ocultas**, a las que se llega con botones;
- **botón ⓘ «Sobre los datos»** arriba a la derecha (fuente, fecha de corte y tres advertencias);
- **pie:** la fuente.

Los textos toman sus cifras de [`reports/analisis/cifras_clave.csv`](../reports/analisis/cifras_clave.csv).
Ninguna cifra se escribió a mano, así que el tablero no puede contradecir al análisis.

**Recorrido (visibles)**

| Página | Título (la conclusión) | Qué tiene |
|---|---|---|
| ![](../docs/img/01_resumen.png) **1. Resumen** | Las denuncias bajan desde 2023, pero la extorsión se multiplicó por 8,7 | 4 KPI con comparación, denuncias por año (2023 resaltado) y extorsión por año; botón a Alertas |
| ![](../docs/img/02_modalidades.png) **2. Modalidades** (P1, P2) | Extorsión y estafa crecen; el robo cae 60 % desde 2023 | Mapa de calor modalidad × año, cambio 2023–2025 por modalidad y serie mensual de la modalidad elegida; botón a Saltos |
| ![](../docs/img/03_territorio.png) **3. Territorio** (P3) | Lambayeque tiene 1,7 veces la tasa nacional de denuncias | Tasa por 100 mil de los 26 departamentos (azul: sobre la nacional, línea de la tasa nacional), KPI y tasa por año; botón a Distritos |
| ![](../docs/img/04_alertas.png) **4. Alertas** (P4) | 5 distritos encendieron la alerta: su denuncia se duplicó o más | Los 5 casos en alerta con antes, ahora, cambio y **nivel de alerta**; al elegir uno se ve su serie mensual |

**Ocultas (detalle)**

| Página | Se llega desde | Qué tiene |
|---|---|---|
| ![](../docs/img/05_distritos.png) **Distritos** (P3) | Territorio | Los 10 distritos con más denuncias y los 10 con mayor tasa (5 mil habitantes o más) |
| ![](../docs/img/06_saltos.png) **Saltos de registro** | Modalidades | Los 19 meses en que una modalidad cambió más de 20 % |
| ![](../docs/img/07_calendario.png) **Calendario** (P5) | — (no se proyecta: no hay estacionalidad) | Parte del año por mes y la pandemia |
| ![](../docs/img/08_sobre_los_datos.png) **Sobre los datos** | Botón ⓘ de cada página | Fuente, fecha de corte, tres advertencias y qué es el nivel de alerta |

En Power BI Desktop las páginas ocultas se ven en las pestañas con un ícono; en el servicio solo se
abren con los botones. Las validaciones y el método van en el [README](../README.md) y en `docs/`.

**Segmentadores.** Modalidad y año en Territorio (abre en **2025**, el último año completo) y en
Distritos (más departamento); modalidad en Calendario. El Resumen, Modalidades y Alertas no tienen
segmentador: sus cifras son fijas para presentarlas.

## Decisiones de diseño

- **El gráfico según el mensaje.** «Bajan desde 2023» es una columna por año con el máximo
  resaltado; «crecen y caen» es un mapa de calor coloreado por fila (cada modalidad contra su propio
  año más alto, así se ven juntas la extorsión y «Otros» aunque difieran 100 veces) y un ranking del
  cambio; las alertas son una tabla de 5 filas con el nivel en degradado rojo.
- **Comparaciones justas con 2026.** Como 2026 llega hasta julio, los gráficos por año usan los años
  completos (2018–2025), la tarjeta del año en curso compara enero–julio con enero–julio y la tasa se
  **anualiza** (habitantes-año, ver [Fase 4](../docs/04_modelado.md)).
- **Medidas solo para el tablero** (carpeta `8. Tablero`): los KPI fijos, el texto de comparación
  («▼ 14,3 % vs 2023, el máximo») y los colores del formato condicional. Los números de esos textos
  se escriben con coma decimal sin depender de la configuración regional del equipo.
- **«Puntaje z» pasó a llamarse «Nivel de alerta»**; su definición está en «Sobre los datos».
- **Líneas rectas.** El tema base de Desktop suaviza las líneas; el tema propio las fija rectas.
- **Territorio abre en 2025.** El segmentador de año no filtra la serie anual de la derecha
  (`visualInteractions` en `page.json`).
- **Filtrar con un clic.** En *Modalidades* y *Alertas*, elegir una fila cambia la serie mensual.
- **Números sin abreviar** en etiquetas, ejes y tarjetas.
- **Tema propio** ([`Sidpol.json`](sidpol.Report/StaticResources/RegisteredResources/Sidpol.json)):
  un color de acento, fondo gris claro y tarjetas blancas, sin sombras ni bordes.

## Cómo se verificó

1. **Pruebas automáticas** ([`tests/test_powerbi.py`](../tests/test_powerbi.py)), en GitHub
   Actions:
   - ningún visual se sale del lienzo de 1280 × 720 ni se encima con otro;
   - cada medida y columna que usa un visual existe en el modelo;
   - cada página tiene título y pie;
   - los archivos versionados son exactamente los que producen los generadores.
2. **Medidas contra Python.** 1 530 comparaciones en Power BI Desktop, cero diferencias (ver la
   [Fase 4](../docs/04_modelado.md)).
3. **Revisión de cada captura a ojo** antes de cerrar la fase. Detectó cosas que las pruebas no ven:
   valores de tarjeta cortados por una etiqueta de dos líneas, un segmentador que no abría con el
   año elegido (el estado se guarda en `objects.general.filter` y no en `filterConfig`), y una
   tarjeta de variación en blanco cuando no hay un año elegido (se cambió por una medida que no
   depende del segmentador).

## Regenerar las capturas

```bash
powershell -ExecutionPolicy Bypass -File tools/capturas.ps1 -Salida <carpeta>
python tools/recortar_capturas.py <carpeta>
```

`capturas.ps1` cambia de página y captura la ventana de Power BI Desktop sin mover el mouse ni
tomar el foco. Si hay varias ventanas de Desktop abiertas, usa la del informe `sidpol`.
