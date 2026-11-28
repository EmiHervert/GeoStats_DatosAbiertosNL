# Datos Abiertos NL: análisis exploratorio y dashboard

Proyecto de servicio social con **GeoStats**. Extrae el catálogo del portal de [Datos Abiertos de Nuevo León](http://catalogodatos.nl.gob.mx/dataset), analiza qué tan completo, documentado y vigente está, y lo presenta en un dashboard interactivo. Además propone ideas de proyecto de GeoStats a partir de la información disponible.

![Dashboard: sección Generalidades](docs/img/dashboard_generalidades.png)

**Presentación de hallazgos al portal de Datos Abiertos:** [Radiografía del Portal de Datos Abiertos de Nuevo León](https://eda-datos-abierto-nuevo-leon-presen.vercel.app)

**Elaborado por** Emiliano Hervert De la Cruz, GeoStats, **con el apoyo del equipo de Webscraping:** Pablo Aziel Domínguez López y Mateo Rodolfo Flores Torres.

## Contenido

1. [Qué incluye](#qué-incluye)
2. [Estructura del repositorio](#estructura-del-repositorio)
3. [Requisitos](#requisitos)
4. [Inicio rápido](#inicio-rápido)
5. [Paso a paso detallado](#paso-a-paso-detallado)
6. [Cómo usar el dashboard](#cómo-usar-el-dashboard)
7. [Metodología](#metodología)
8. [Notebook de EDA](#notebook-de-eda)
9. [Ideas de proyecto para GeoStats](#ideas-de-proyecto-para-geostats)
10. [Limitaciones conocidas](#limitaciones-conocidas)
11. [Solución de problemas](#solución-de-problemas)
12. [Entregables y documentación](#entregables-y-documentación)
13. [Licencia y créditos](#licencia-y-créditos)

## Qué incluye

| Componente | Qué hace | Dónde está |
|---|---|---|
| **Scraper** | Descarga los metadatos de todas las bases del portal y el diccionario de variables de cada una. | `actualizar_datos.py` |
| **Datos de ejemplo** | Última captura incluida en el repositorio, lista para usarse. | `catalogo_datos.csv`, `tabla_variables.csv` |
| **EDA** | Análisis exploratorio de los metadatos: calidad, vigencia, completitud, variables. | `eda/EDA_DatosAbiertosNL.ipynb` |
| **Dashboard** | Página web interactiva, protegida con contraseña, con el análisis del catálogo. | `dash/` |
| **Dashboard de ejemplo** | Versión ya generada (captura del 18 de oct 2026, vigencia al 31 de oct 2026). Ábrela en el navegador, con internet; contraseña `geostats2025`. | [`docs/dashboard_ejemplo.html`](docs/dashboard_ejemplo.html) |
| **Scripts** | Ejecutan todo el flujo con un solo comando. | `actualizar_dashboard.bat`, `actualizar_dashboard.sh` |
| **Documentación** | Reporte, infografía tutorial, presentación de ideas y [presentación de hallazgos al portal](https://eda-datos-abierto-nuevo-leon-presen.vercel.app). | `docs/` |

## Estructura del repositorio

```
GeoStats_DatosAbiertosNL/
├── README.md
├── LICENSE                       # Licencia MIT (código)
├── requirements.txt              # Python: scraper y dashboard (pandas, requests)
├── requirements-eda.txt          # Python: además, lo necesario para el notebook
├── .gitignore
├── actualizar_datos.py           # Scraper (API de CKAN del portal)
├── catalogo_datos.csv            # Salida del scraper: una fila por base de datos
├── tabla_variables.csv           # Salida del scraper: una fila por variable
├── actualizar_dashboard.bat      # Flujo completo en Windows
├── actualizar_dashboard.sh       # Flujo completo en macOS / Linux
├── eda/
│   └── EDA_DatosAbiertosNL.ipynb # Análisis exploratorio
├── dash/
│   ├── index.html                # Plantilla del dashboard (estilos y estructura)
│   ├── app.js                    # Lógica y gráficas del dashboard
│   ├── generar_dashboard_data.py # CSV -> dashboard_data.json (calcula el score)
│   ├── build.js                  # Cifra los datos y arma dashboard_final.html
│   ├── package.json / package-lock.json
│   └── d3.local.js               # Copia local de D3
└── docs/
    ├── README.md                 # Índice de entregables
    ├── reporte_servicio_social.pdf / .tex   # Reporte ejecutivo
    ├── infografia_tutorial.pdf / .png       # Infografía tutorial
    ├── presentacion_ideas_geostats.pdf      # Seis ideas de proyecto
    ├── dashboard_ejemplo.html               # Dashboard ya generado (contraseña geostats2025)
    └── img/                      # Capturas usadas en este README
```

Los archivos `dash/dashboard_data.json` y `dash/dashboard_final.html` **no se suben al repositorio**: se generan con los scripts.

## Requisitos

- **Python 3** (con la opción *Add python.exe to PATH* al instalar en Windows).
- **Node.js** versión LTS.
- **Git**, solo si vas a clonar el repositorio. También puedes descargarlo como ZIP desde GitHub.
- **Conexión a internet:** para capturar datos del portal y para abrir el dashboard, que carga D3 y CryptoJS desde una red de distribución (CDN).

Verifica la instalación:

```
python --version
node --version
npm --version
git --version
```

## Inicio rápido

Los comandos son para **CMD de Windows**; las diferencias en macOS/Linux se indican abajo.

```
git clone https://github.com/EmiHervert/GeoStats_DatosAbiertosNL.git
cd GeoStats_DatosAbiertosNL
pip install -r requirements.txt
actualizar_dashboard.bat MiContraseña --solo-dashboard
```

Esto usa los CSV incluidos en el repositorio, instala las dependencias de Node la primera vez y genera `dash\dashboard_final.html`. Ábrelo con doble clic y escribe la contraseña.

Para **capturar datos nuevos** del portal, quita `--solo-dashboard`:

```
actualizar_dashboard.bat MiContraseña
```

En **macOS / Linux**:

```
chmod +x actualizar_dashboard.sh
./actualizar_dashboard.sh MiContraseña --solo-dashboard
```

Si no indicas contraseña, se usa `geostats2025`. **Cámbiala** antes de compartir el dashboard.

## Paso a paso detallado

Si prefieres correr cada etapa por separado, desde la carpeta raíz del proyecto:

### 1. Instalar dependencias (una sola vez)

```
pip install -r requirements.txt
cd dash
npm install
cd ..
```

### 2. Capturar los datos del portal

```
python actualizar_datos.py
```

Genera `catalogo_datos.csv` y `tabla_variables.csv` en la carpeta actual. La captura completa tarda un buen rato; en pantalla se ve en qué paso va. Opciones para acelerarla:

| Opción | Qué hace |
|---|---|
| `--max-archivos 10` | Revisa como máximo 10 archivos de datos por base. |
| `--listar-grupos` | Solo muestra las categorías del portal y cuántas bases tiene cada una; no genera CSV. |
| `--grupo "Salud"` | Actualiza solo una categoría y conserva el resto del catálogo. |
| `--grupos-rapidos` | No refresca los grupos de cada base. Es más rápido, pero pueden quedar categorías desactualizadas. |

Ejemplo: `python actualizar_datos.py --max-archivos 10`

### 3. Generar los datos del dashboard

```
cd dash
python generar_dashboard_data.py --catalogo ..\catalogo_datos.csv --variables ..\tabla_variables.csv
```

Calcula el score de cada base y escribe `dashboard_data.json`. Opciones útiles:

| Opción | Qué hace |
|---|---|
| `--fecha-captura AAAA-MM-DD` | Día en que se capturaron los datos. Por defecto se toma de la columna *Fecha de captura* del catálogo. |
| `--fecha-referencia AAAA-MM-DD` | Fecha contra la que se calcula vigencia. Por defecto, hoy. |

### 4. Armar el dashboard

```
node build.js MiContraseña
```

Cifra los datos con esa contraseña y genera `dash\dashboard_final.html`.

## Cómo usar el dashboard

Abre `dash/dashboard_final.html` en el navegador (con internet) y escribe la contraseña. El menú lateral tiene ocho secciones:

| Sección | Qué muestra |
|---|---|
| **00 Portada** | Resumen del catálogo, fechas de captura y de referencia, créditos. |
| **01 Generalidades** | Bases creadas en el tiempo, organizaciones, red de etiquetas, bases vencidas, sin diccionario, nuevas o actualizadas recientemente, diccionarios con formato irregular y nombres duplicados. |
| **02 Grupos** | Cómo se calcula el score; bases, score promedio y porcentaje de vencidas por grupo. |
| **03 Análisis por base de datos** | Ficha completa de metadatos de cada base y desglose de su score. |
| **04 Mapa de variables** | Red de bases que comparten variables con el mismo nombre. |
| **05 Análisis de variables** | En qué bases aparece cada variable, con su rango y porcentaje de valores faltantes. |
| **06 Buscador** | Búsqueda de bases por texto y filtros. |
| **07 GeoStats e ideas** | Prototipos ya construidos por GeoStats e ideas de proyecto sugeridas. |

![Dashboard: sección Grupos](docs/img/dashboard_grupos.png)

Las insignias de cada base indican su estado: **Vigente**, **Vencida**, y **Nueva** o **Actualizada** si el cambio fue hace menos de un mes. El botón *Modo* de la barra lateral alterna entre tema claro y oscuro.

## Metodología

**Fuente.** El portal es un catálogo CKAN. El scraper usa su API pública: `package_search` para listar las bases y `package_show` para leer los datos actuales de cada una (incluidos sus grupos, porque el índice de búsqueda puede estar desfasado y mostrar categorías que ya no existen).

**Catálogo** (`catalogo_datos.csv`). Una fila por base: nombre, organización, grupos, etiquetas, formatos, licencia, fechas de creación y última actualización, periodicidad, próxima actualización, descripción, si tiene diccionario y fecha de captura.

**Variables** (`tabla_variables.csv`). Se descarga el diccionario de variables de cada base. Como las dependencias lo capturan con formatos distintos, el scraper prueba varios encodings y tres modos de lectura (normal, encabezado en la fila 2 y posicional desde la fila 3); el dashboard señala las bases cuyo diccionario hubo que leer de forma irregular.

**Score de completitud (0 a 100).** Cada base suma 20 puntos por cada criterio que cumple:

1. Tiene diccionario de variables.
2. Tiene etiquetas.
3. Tiene grupo o categoría asignado.
4. Su descripción tiene más de 5 palabras.
5. Está vigente.

El mismo cálculo está implementado en el notebook, en `dash/generar_dashboard_data.py` y en `dash/app.js`.

**Vigencia.** Una base está *vencida* si su próxima actualización esperada, según la periodicidad que declara, ya pasó respecto a la **fecha de referencia**. Por eso el número de vencidas **cambia con la fecha en que se arma el dashboard**, aunque los datos capturados sean los mismos.

**Dos fechas distintas.** La *fecha de captura* es cuándo se extrajeron los datos del portal; la *fecha de referencia* es la que se usa para calcular vigencia (por defecto, el día en que se arma el dashboard). El dashboard muestra ambas.

**Nombres duplicados.** Se detectan ignorando mayúsculas, minúsculas y espacios repetidos.

**Variables compartidas.** Dos bases se conectan en el mapa de variables cuando tienen columnas con el mismo nombre (sin distinguir mayúsculas).

## Notebook de EDA

`eda/EDA_DatosAbiertosNL.ipynb` documenta el análisis exploratorio completo: volumen y ritmo de publicación, organizaciones, etiquetas, grupos, vigencia, valores faltantes, formatos, licencias, completitud de descripciones, score con desglose por base, y el análisis de la tabla de variables.

Para ejecutarlo:

```
pip install -r requirements-eda.txt
cd eda
jupyter notebook
```

El notebook lee los CSV de la raíz del repositorio (`../catalogo_datos.csv` y `../tabla_variables.csv`). Los resultados guardados en él corresponden a una captura anterior; si lo vuelves a ejecutar con los CSV actuales, las cifras pueden cambiar.

## Ideas de proyecto para GeoStats

A partir de los datos disponibles se propusieron seis ideas con su objetivo, entregables, bases que aportan, variables relevantes y datos externos útiles (ver `docs/presentacion_ideas_geostats.pdf`):

1. Acceso a parques y áreas verdes (requiere una capa externa de parques urbanos).
2. Salud y mujeres, por municipio.
3. Denuncias de maltrato animal: dónde y cuándo.
4. Agua y residuos sólidos.
5. Vivienda e inclusión, por municipio.
6. Salud mental: atención por sexo, edad y municipio.

Solo 9 de las 131 bases del catálogo traen coordenadas; en la mayoría el detalle máximo es el municipio. El catálogo no incluye datos de calidad del aire, por lo que esa línea requeriría fuentes externas.

## Limitaciones conocidas

- El scraper necesita acceso normal a internet para llegar al portal; puede fallar desde redes con restricciones.
- El score mide documentación y vigencia de los **metadatos**, no la calidad del contenido de cada dato.
- La tabla de variables identifica las bases solo por nombre: si dos bases tienen exactamente el mismo nombre, sus variables se mezclan.
- La columna *Fecha de captura* la escribe el scraper al correr. Si usas CSV de una versión anterior que no la trae, el dashboard toma la fecha del archivo, que en un repositorio clonado es la del clonado.
- La contraseña del dashboard cifra los datos dentro del HTML, pero la contraseña por defecto es pública en este README. Cámbiala si el dashboard no debe ser de acceso libre.
- Los datos pertenecen al Gobierno del Estado de Nuevo León; consulta los términos de uso del portal y la licencia de cada base antes de reutilizarlos.

## Solución de problemas

| Problema | Qué hacer |
|---|---|
| «python / node / npm / git no se reconoce» | Cierra y vuelve a abrir CMD. Si sigue, reinstala marcando la opción de PATH (Python). |
| «No such file or directory» | Estás en la carpeta equivocada. Usa `dir` (o `ls`) y comprueba que ves `actualizar_datos.py`. |
| «pip no se reconoce» | Usa `python -m pip install -r requirements.txt`. |
| «Cannot find module 'crypto-js'» | Corre `npm install` dentro de `dash`. |
| El scraper no se conecta | Prueba en una red sin VPN ni proxy. |
| La captura tarda demasiado | Usa `--max-archivos 10` o `--grupo`. `Ctrl + C` la detiene. |
| Olvidé la contraseña | Vuelve a correr `node build.js` con la que quieras. |
| El dashboard abre en blanco | Revisa tu conexión: D3 y CryptoJS se cargan desde internet. |

La infografía en `docs/` explica todo esto paso a paso para quien no ha usado la terminal.

## Entregables y documentación

La carpeta [`docs/`](docs/README.md) reúne el reporte, la infografía tutorial, la presentación de ideas y el enlace a la [presentación de hallazgos](https://eda-datos-abierto-nuevo-leon-presen.vercel.app) que se dio al portal de Datos Abiertos.

## Licencia y créditos

- **Código** (scraper, dashboard, scripts y notebook): [licencia MIT](LICENSE). Puedes usarlo, copiarlo, modificarlo y distribuirlo libremente, conservando el aviso de copyright: *© 2026 GeoStats*.
- **Documentación** (reporte, infografía, presentación en `docs/`): [Creative Commons Atribución 4.0 (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/deed.es). Puedes compartirla y adaptarla dando crédito a los autores.
- **Datos:** los archivos `catalogo_datos.csv` y `tabla_variables.csv` son **metadatos del portal de Datos Abiertos del Gobierno del Estado de Nuevo León**. No son propiedad de los autores de este repositorio y cada base de datos conserva la licencia con la que se publica en el portal (indicada en la columna *Licencia* del catálogo).

**Cómo citar:** GeoStats (2026). *Datos Abiertos NL: análisis exploratorio y dashboard*. GeoStats. <https://github.com/EmiHervert/GeoStats_DatosAbiertosNL>
