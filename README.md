# Plataforma de captación con agentes de IA
[![Tests](https://github.com/albarodriguez7/AgentesIA_Marketing/actions/workflows/tests.yml/badge.svg)](https://github.com/albarodriguez7/AgentesIA_Marketing/actions/workflows/tests.yml)

![Plataforma de captación con agentes de IA](docs/cabecera-plataforma.png)

## Demo

Vídeos acelerados: la espera real del análisis es de unos 20 segundos. Las direcciones de las webs están difuminadas.

**Una web con muchos fallos** (3/11 comprobaciones en verde):

![Demo con una web con fallos](docs/demo-web-con-fallos.gif)

**Una web casi perfecta** (10/11 comprobaciones en verde):

![Demo con una web casi perfecta](docs/demo-web-casi-perfecta.gif)

🇪🇸 **Español** · 🇬🇧 [English](README.en.md)

Agentes de IA para una agencia de marketing de negocios locales de Madrid, construidos con LangGraph y evaluados con LangSmith:

| Módulo | Qué hace | Estado |
|---|---|---|
| **1 · Cualificación de leads** | Investiga la web de una empresa, extrae datos verificables y decide si es un buen cliente potencial | ✅ Terminado · 99 % de acierto en 35 leads reales |
| **2 · Auditoría de captación** | Revisa la web de un negocio y escribe un informe para su dueño: qué funciona y qué mejorar primero para conseguir más clientes | ✅ Funcionando |
| **RAG legal** (dentro de la auditoría) | Cuando a una web le faltan los textos legales, busca los artículos de la ley (LSSI y RGPD) en una base de datos vectorial y el informe los **cita** | ✅ Evaluado: buscador y redactor |
| **En la nube (Azure)** | El mismo RAG funcionando en **Azure OpenAI** + **Azure AI Search**, eligiendo local o nube con un interruptor | ✅ Misma nota que en local |

**Índice:** [Cualificación de leads](#1--cualificación-de-leads) · [Auditoría de captación](#2--auditoría-de-captación) · [RAG legal](#rag-legal-citar-la-ley-en-vez-de-hablar-de-memoria) · [Azure](#del-portátil-a-la-nube-azure) · [Calidad](#calidad) · [Tecnologías](#tecnologías) · [Instalación y uso](#instalación-y-uso)

---

## 1 · Cualificación de leads

### El problema

Una agencia de marketing recibe leads a diario: alguien descarga una guía, pide una auditoría o se suscribe a la newsletter. Cualificarlos a mano significa entrar en la web de cada empresa, averiguar a qué se dedica, dónde está y cuántos centros tiene, y decidir si merece la pena contactar. Es un trabajo repetitivo que puede llevar varios minutos por lead.

Este agente lo hace de forma automática, en unos segundos y por menos de un céntimo por lead.

### Ejemplo

**Entrada:**
```
Web: https://clinicaceodent.es/. Ha descargado nuestra guía de SEO local.
```

**Lo que hace el agente:** visita la portada, decide por sí mismo qué otras páginas pueden tener la información que le falta (contacto, la clínica), y resume lo que ha encontrado copiando las pruebas literalmente de la web:

```
SECTOR: Clínica dental, odontología integral, ortodoncia, implantes...
CIUDADES CON SEDES: Madrid
NÚMERO DE SEDES SEGÚN LA WEB: no aparece
DIRECCIONES ENCONTRADAS: Av. de San Luis, 54 (Esq. Luis Buitrago) 28033 Madrid
DATOS NO CONFIRMADOS: número exacto de sedes
```

**Resultado:**
```
Datos: sector='salud' numero_sedes=1 en_madrid=True intencion='media'
Puntuación: 7 → nutrir
```

### Cómo funciona

```mermaid
flowchart TD
    START([Inicio]) --> investigar
    investigar -->|pide una web| herramientas
    herramientas --> investigar
    investigar -->|resumen con pruebas| extraer
    extraer --> puntuar
    puntuar --> END([Fin])
```

| Nodo | Qué hace | ¿Usa IA? |
|---|---|---|
| `investigar` | Decide qué página leer o escribe el resumen final con pruebas | Sí |
| `herramientas` | Descarga la página y devuelve su texto y sus enlaces | No |
| `extraer` | Convierte el resumen en datos estructurados (Pydantic) | Sí |
| `puntuar` | Aplica las reglas de negocio y decide la acción | No |

### Decisiones de diseño

**La IA extrae, el código decide.** La IA se usa solo para lo que hace mejor que el código: entender texto desordenado. La puntuación y la decisión final son reglas en Python: siempre coherentes, explicables punto por punto, gratuitas y comprobables con tests. Cambiar un criterio de negocio es cambiar un número, sin tocar el agente.

**Pruebas en vez de conclusiones.** En lugar de preguntar a la IA "¿cuántas sedes tiene?", se le pide que copie literalmente las direcciones o la frase de la web que lo indique. Si no encuentra nada, debe decir "no aparece" en lugar de deducirlo.

**Pide solo el dato que la decisión necesita.** Una regla inicial que contaba direcciones falló con una cadena de gimnasios con decenas de clubes (dijo "1 sede"). Como la decisión solo necesita saber el tramo de sedes, se amplió qué cuenta como prueba: una frase de la propia empresa vale más que contar direcciones.

**Los límites importantes van en el código.** El máximo de páginas por lead no depende de que la IA "obedezca": al llegar al límite, el código le retira la posibilidad de usar herramientas (`tool_choice="none"`).

**Cada nodo, un solo trabajo.** `extraer` solo lee el resumen final, no las páginas completas, lo que reduce mucho el número de tokens.

### Reglas de negocio (perfil de cliente ideal)

| Criterio | Puntos |
|---|---|
| **Requisito:** tener sede en Madrid | Si no → 0 puntos y descartar |
| Sector: salud, estética, hostelería o educación | +3 |
| Sede en Madrid | +2 |
| Entre 2 y 10 sedes | +2 |
| Intención alta / media / baja | +3 / +2 / +0 |

**8 o más → contactar · 5 a 7 → nutrir · menos de 5 → descartar**

El techo de 10 sedes existe porque una cadena muy grande suele tener su propio departamento de marketing y no es el cliente ideal de una agencia local.

### Evaluación

Dataset en LangSmith con **35 leads reales** de empresas españolas. La respuesta correcta de cada uno está comprobada leyendo la web de la empresa, y cada lead guarda la **cita literal y la URL** que la justifican. Cinco evaluadores comprueban cada campo por separado.

El dataset cubre todos los casos y no solo los fáciles: los 5 sectores, empresas en Madrid y fuera, de una sede a más de 10, los tres niveles de intención, acciones equilibradas (13 contactar · 10 nutrir · 12 descartar), casos en la frontera (4/5 y 7/8 puntos) y **trampas a propósito**, como un gimnasio de Barcelona llamado "DiR Av. Madrid".

| Versión | Acción correcta |
|---|---|
| Antes de las mejoras (`grafo-v3`) | 90 % |
| Versión final (`grafo-v5`), 3 ejecuciones | 34, 35 y 35 de 35 → **99 %** |

Cada lead tarda entre 5 y 20 segundos y cuesta unos **0,003 $** (0,11 $ por evaluar los 35 leads con GPT-4.1 mini).

**Del 90 % al 99 %.** Analicé uno a uno los fallos en las trazas de LangSmith y separé los errores del agente de los errores de las propias etiquetas:

| Fallo observado | Causa | Corrección |
|---|---|---|
| No veía direcciones de páginas largas | La herramienta cortaba el texto en 4.000 caracteres | Leer el principio y el final de la página, donde suele estar el pie con la dirección |
| Situaba en Madrid a un negocio cuya web no nombra ninguna ciudad | El modelo deducía la ciudad | Si la web no la nombra, escribir "no aparece" |
| Contaba 1 sede en una cadena de 21 restaurantes | Solo contaba direcciones completas | Contar también los locales que la web lista por su nombre |
| Gimnasios clasificados como salud | El campo `sector` no tenía criterio | Definir qué entra en cada sector |
| Acentos ilegibles ("Ã¡") | Webs que no declaran su codificación | Detectar la codificación |

La evaluación también sirvió para **depurar el dataset**: corregí algunas etiquetas y quité dos leads cuyo número de sedes era ambiguo incluso para una persona.

---

## 2 · Auditoría de captación

### El problema

Muchos negocios locales tienen una web que no les trae clientes, y no saben por qué. Una auditoría hecha a mano lleva tiempo: comprobar si es fácil contactar, si la web inspira confianza y si se entiende qué ofrecen, y después explicárselo al dueño sin tecnicismos.

Este agente revisa la web y escribe un **informe corto para el dueño del negocio**: qué funciona ya y las **3 mejoras más importantes**, por orden.

### Ejemplo (una web de fisioterapia a domicilio)

```
CONVERSIÓN (¿le es fácil contactar?):
- Teléfono clicable: SÍ · Enlace a WhatsApp: NO · Email clicable: SÍ · Formulario: NO

CONFIANZA (¿se fía?):
- Conexión segura (HTTPS): SÍ · Aviso legal y política de privacidad: NO · Opiniones: NO

PRIMERA IMPRESIÓN (¿lo entiende?):
- ¿Qué ofrece? PARCIALMENTE (la web dice: "Desde 2017 como fisioterapeuta a domicilio...")
- ¿Para quién es? NO · ¿Dónde está? NO · ¿Por qué elegirlo? PARCIALMENTE
```

**Informe (extracto):**
> **Lo que mejoraría primero:**
> 1. Explica claramente qué servicios ofreces…
> 2. Indica dónde estás…
> 3. Define bien para quién es tu servicio…
>
> **Aviso legal:** No hemos encontrado en la web un aviso legal ni una política de privacidad. La ley exige que informes sobre quién eres, dónde estás y cómo contactarte de forma clara y accesible **(LSSI, art. 10)**. Además, cuando recoges datos personales, debes explicar cómo los tratas y cuánto tiempo los conservas **(RGPD, art. 13)**. La normativa prevé multas según la gravedad de la infracción **(LSSI, art. 39)**.

### Cómo funciona

Tres **especialistas en paralelo**, una búsqueda en la ley y un redactor:

```mermaid
flowchart LR
    START([Inicio]) --> descargar
    descargar -->|no se pudo| END([Fin])
    descargar --> conversion[especialista_conversion]
    descargar --> confianza[especialista_confianza]
    descargar --> impresion[especialista_primera_impresion]
    conversion --> buscar_ley
    confianza --> buscar_ley
    impresion --> buscar_ley
    buscar_ley --> redactar
    redactar --> END
```

| Nodo | Qué hace | ¿Usa IA? |
|---|---|---|
| `descargar` | Descarga el HTML (respetando la codificación real de la web) | No |
| `especialista_conversion` | Teléfono y email clicables, WhatsApp, formulario | No |
| `especialista_confianza` | HTTPS, enlaces a textos legales y a opiniones | No |
| `especialista_primera_impresion` | ¿Se entiende qué ofrece, para quién, dónde y por qué elegirlo? Cada respuesta con una **cita literal** de la web | Sí |
| `buscar_ley` | Si faltan los textos legales, busca los artículos en la base vectorial (ver [RAG legal](#rag-legal-citar-la-ley-en-vez-de-hablar-de-memoria)) | Embeddings |
| `redactar` | Escribe el informe para el dueño | Sí |

### Decisiones de diseño

**Código para lo comprobable, IA para lo que hay que entender.** Si un teléfono es clicable se sabe mirando el HTML: lo hace el código, gratis y con tests. Si se entiende qué ofrece el negocio hay que leerlo: lo hace la IA, y siempre con una **prueba copiada de la web**. Un evaluador comprueba con código que cada prueba existe de verdad en la web.

**Especialistas en paralelo** (*fan-out / fan-in* de LangGraph): los tres trabajan a la vez sobre la misma web y el redactor espera a que terminen todos.

**El orden de las mejoras lo decide el código, no la IA.** Una tabla de prioridades en Python (primero la conexión segura, luego que se entienda qué ofreces, dónde estás, el teléfono…) ordena las mejoras. El redactor solo las explica. Así el informe es estable y se puede comprobar con tests.

**Un informe prudente.** El agente solo ve la portada, así que el informe dice "no hemos encontrado" en vez de "no tienes", y no menciona nada que no salga de la auditoría.

### Evaluación del especialista de primera impresión

Dataset de **35 webs reales** en LangSmith, con dos evaluadores:
- `pruebas_en_la_web` (código): ¿cada prueba aparece de verdad en la web? → **1.00**
- `pruebas_pertinentes` (**IA como juez**): ¿la prueba demuestra lo que dice? → **0.97**

El juez se examinó antes con casos de respuesta conocida, y se mejoró dándole el texto de la web para que viera el contexto de cada prueba.

---

## RAG legal: citar la ley en vez de hablar de memoria

### El problema

Al principio, cuando una web no tenía aviso legal, el informe decía de memoria *"la ley obliga a tenerlo y puede acarrear sanciones"*. No se puede comprobar, y una IA que habla de leyes de memoria puede inventarse artículos o multas.

### La solución: RAG (*Retrieval-Augmented Generation*)

1. **Indexar (una vez):** los artículos oficiales (LSSI arts. 10, 22 y 39 y RGPD art. 13, copiados del BOE y del DOUE) se trocean, se convierten en **embeddings** (`text-embedding-3-small`) y se guardan en **Chroma**, cada trozo con sus metadatos (ley, artículo, tema, URL oficial).
2. **Buscar:** si a la web le faltan los textos legales, el nodo `buscar_ley` hace 3 consultas **escritas en lenguaje legal** y con **filtro por tema** (aviso legal, privacidad, sanciones), y recupera 2 trozos por consulta.
3. **Generar:** el redactor recibe esos trozos con su etiqueta (`[LSSI, artículo 10]`) y tiene prohibido citar nada que no esté ahí. Por eso el informe dice "multas según la gravedad" en vez de inventar una cifra: el artículo que fija cada multa no está en la base.

Si la web **sí** tiene textos legales, `buscar_ley` no busca nada y no gasta nada.

### Evaluación del RAG

Las dos mitades se evalúan **por separado**, para saber de quién es la culpa si el informe falla.

**El buscador (*retrieval*):** 14 preguntas como las haría un cliente ("¿tengo que poner mi NIF en la web?", "¿puedo poner el píxel de Facebook?"), con el artículo correcto decidido a mano. Métrica: **hit@k** (¿está el artículo correcto entre los `k` primeros resultados?). Los experimentos en LangSmith sirvieron para **decidir con datos** dos parámetros que antes estaban elegidos a ojo:

| Tamaño de trozo | Trozos | hit@1 | hit@3 |
|---|---|---|---|
| 1000 caracteres (elegido a ojo) | 16 | 0.79 | 0.93 |
| **500 caracteres** | 36 | **0.86** | **1.00** |

- Con trozos más pequeños, cada trozo habla de menos cosas y su embedding representa mejor cada idea. La mejora no empeoró ninguna pregunta.
- Para que el redactor siga recibiendo suficiente texto, se recuperan **2 trozos por consulta** en vez de 1.
- Chroma pasó a medir por **coseno**: el orden de los resultados es el mismo, pero la puntuación pasa a estar entre 0 y 1 y se puede leer.
- **Lección:** los aciertos (0.29–0.60) y los fallos (0.31–0.48) tienen puntuaciones que se pisan. La puntuación mide **parecido**, no si el resultado es **correcto**, así que un umbral fijo no basta para separarlos.

**El redactor (*generation*):** el agente completo sobre 35 webs reales, con tres evaluadores:

| Evaluador | Cómo | Resultado |
|---|---|---|
| `sin_citas_inventadas` | **Código**: extrae las citas con una expresión regular y comprueba que todas están entre las fuentes recibidas | **1.00** (34 webs) |
| `cita_cuando_hay_fuentes` | **Código**: si recibió la ley, ¿la cita? | **1.00** |
| `fiel_a_la_ley` | **IA como juez**: ¿lo que dice el informe está respaldado por los artículos? | **1.00** |

- **El juez se examinó antes de usarlo** con 4 casos conocidos: un informe correcto y tres trampas (una obligación inventada, un plazo inventado y una multa exagerada). La primera versión era **demasiado dura**: suspendía el informe correcto por usar otras palabras que la ley (3/4). Se corrigió explicándole la regla general (*"la misma información con otras palabras está respaldada"*) con un ejemplo distinto al del examen, para no sobreajustarlo → **4/4**.
- El juez se añadió **sobre el experimento ya hecho**, sin volver a ejecutar el agente en las 35 webs.
- **Límite:** solo 2 de las 35 webs no tienen textos legales, así que la parte que cita la ley tiene pocos casos reales. Es buena señal, no una prueba sólida.

---

## Del portátil a la nube (Azure)

### El problema

El RAG funcionaba en local: los modelos se llamaban directamente a OpenAI y la base de leyes era una carpeta de Chroma en el portátil. En una empresa (banca, seguros, consultoría) lo habitual es que todo viva en **su nube**, con los datos en Europa y un solo sitio para permisos y facturación.

### La solución

| Pieza | En local | En Azure |
|---|---|---|
| Modelos (GPT-4.1 mini y `text-embedding-3-small`) | API de OpenAI | **Azure OpenAI** (Microsoft Foundry), región Sweden Central |
| Base vectorial | Chroma (carpeta local) | **Azure AI Search** (plan gratuito): índice `textos-legales` con 36 fragmentos |
| El agente | LangGraph | **El mismo**, sin cambios |

- **Dos interruptores en el `.env`** eligen cada pieza sin tocar el código: `PROVEEDOR_IA=openai|azure` y `BIBLIOTECA=chroma|azure`.
- **Una "centralita"** (`compartido/modelos.py`) crea los modelos según el interruptor. Azure OpenAI ofrece un endpoint compatible con OpenAI (`/openai/v1/`), así que basta con cambiar `base_url` y `api_key`.
- **El índice se define a mano** con `azure-search-documents`: campos filtrables (ley, artículo, tema), campo vectorial de 1536 dimensiones y búsqueda HNSW con coseno, igual que en Chroma.
- **Un adaptador** (`buscar_en_azure`) devuelve los resultados con la misma forma que Chroma (`[(Document, puntuación)]`), así que el nodo `buscar_ley`, el redactor y el examen no cambian.

### Evaluación: ¿empeora algo al pasar a la nube?

El mismo examen de 14 preguntas, en LangSmith, contra las dos bases:

| Base vectorial | hit@1 | hit@3 | Latencia por búsqueda (p50) |
|---|---|---|---|
| Chroma (local) | 0.86 | 1.00 | 0,43 s |
| Azure AI Search | 0.86 | 1.00 | 0,93 s |

**Misma nota, pregunta a pregunta** (ninguna mejora ni empeora). El único coste es **+0,5 s** por búsqueda, por el viaje de ida y vuelta a la nube.

**Un ejemplo de por qué un RAG usa embeddings:** en el buscador por palabras de Azure, "NIF" devuelve **0 resultados**, porque la ley dice "número de identificación fiscal". La búsqueda vectorial encuentra el art. 10 de la LSSI en primer lugar.

---

## Calidad

**137 tests** con `pytest`, que se ejecutan en menos de un segundo y sin coste:
- **Reglas de negocio de leads**, con los casos límite, y **coherencia del dataset** (recalculan la acción de cada lead con las reglas).
- **Comprobaciones de la auditoría** con HTML escrito a mano (WhatsApp, textos legales, opiniones…), la validación de las pruebas de primera impresión y el **orden de prioridad** de las mejoras.
- **Citas del redactor:** extracción con regex y detección de citas inventadas.

Las reglas y comprobaciones se desarrollaron con **TDD**: primero el test que falla y después el código.

**Evaluación en LangSmith:** 3 datasets (leads, webs y preguntas legales) con experimentos versionados y comparados entre sí: cualificación de leads, primera impresión, buscador legal y redactor. Los jueces con IA se examinan con casos conocidos antes de fiarse de sus notas.

---

## Tecnologías

Python 3.13 · LangChain · LangGraph · OpenAI (GPT-4.1 mini y `text-embedding-3-small`) · **Azure OpenAI** · **Azure AI Search** · Chroma (base de datos vectorial) · Pydantic · LangSmith (tracing y evaluación) · pytest · Requests · BeautifulSoup · Poetry

---

## Estructura del proyecto

```
├── leads/                      ← módulo 1: cualificación de leads
│   ├── agente_grafo.py         ← el agente (grafo de LangGraph)
│   ├── evaluar_lead.py         ← formulario de datos y reglas de negocio
│   └── evaluaciones/           ← dataset y evaluación en LangSmith
├── auditoria/                  ← módulo 2: auditoría de captación
│   ├── agente_auditoria.py     ← el agente (especialistas en paralelo, buscar_ley, redactor)
│   ├── comprobaciones.py       ← conversión y confianza (código)
│   ├── primera_impresion.py    ← especialista con IA y validación de pruebas
│   ├── informe.py              ← prioridad de mejoras y redactor
│   └── evaluaciones/           ← dataset de 35 webs, evaluación y juez
├── rag/                        ← RAG legal
│   ├── documentos/             ← artículos oficiales de la LSSI y el RGPD
│   ├── cargar_documentos.py    ← carga con metadatos y troceado
│   ├── base_vectorial.py       ← base Chroma (indexar)
│   ├── buscar_legal.py         ← busca en Chroma o en Azure según BIBLIOTECA
│   ├── biblioteca_azure.py     ← índice de Azure AI Search: crear, llenar y buscar
│   ├── experimento_bibliotecas.py ← examen Chroma vs Azure en LangSmith
│   ├── fuentes_legales.py      ← consultas en lenguaje legal (las usa el agente)
│   ├── evaluar_buscador.py     ← examen del buscador (hit@k)
│   ├── experimento_trozos.py   ← experimento 500 vs 1000 en LangSmith
│   ├── evaluar_redactor.py     ← citas del informe (regex)
│   ├── juez_fidelidad.py       ← IA juez de fidelidad
│   └── experimento_redactor.py ← evaluación del redactor en LangSmith
├── compartido/
│   ├── herramientas.py         ← herramienta para leer webs
│   └── modelos.py              ← crea los modelos en OpenAI o Azure según PROVEEDOR_IA
├── tests/                      ← 137 tests
└── ejemplos/                   ← scripts de aprendizaje
```

---

## Instalación y uso

**Requisitos:** Python 3.13, Poetry, una clave de API de OpenAI y, opcionalmente, una de LangSmith.

```bash
git clone https://github.com/albarodriguez7/AgentesIA_Marketing.git
cd AgentesIA_Marketing
poetry install
```

Copia `.env.example` como `.env` y rellena tus claves. Por defecto todo funciona en local (`PROVEEDOR_IA=openai`, `BIBLIOTECA=chroma`).

**Para usar Azure** (opcional): crea un recurso de Azure OpenAI con dos despliegues (`gpt-4.1-mini` y `text-embedding-3-small`) y un servicio de Azure AI Search, rellena `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_SEARCH_ENDPOINT` y `AZURE_SEARCH_KEY`, pon los dos interruptores en `azure` y crea el índice:

```bash
poetry run python -m rag.biblioteca_azure
```

**Antes de la primera auditoría**, crea la base de datos de leyes (no se sube a GitHub):

```bash
poetry run python -m rag.base_vectorial
```

| Quiero... | Orden |
|---|---|
| Cualificar un lead de ejemplo | `poetry run python -m leads.agente_grafo` |
| Auditar una web de ejemplo | `poetry run python -m auditoria.agente_auditoria` |
| Ejecutar los tests | `poetry run pytest` |
| Examinar el buscador legal (hit@1 y hit@3) | `poetry run python -m rag.evaluar_buscador` |
| Examinar al juez de fidelidad con casos conocidos | `poetry run python -m rag.probar_juez_fidelidad` |
| Evaluar el agente de leads (requiere LangSmith) | `poetry run python -m leads.evaluaciones.evaluar_agente nombre-del-experimento` |
| Evaluar el redactor de la auditoría (requiere LangSmith) | `poetry run python -m rag.experimento_redactor` |
| Comparar Chroma y Azure AI Search con el mismo examen | `poetry run python -m rag.experimento_bibliotecas` |

---

## Próximos pasos

- **Aviso legal incompleto:** la mayoría de webs sí tienen aviso legal, a veces de plantilla. El siguiente paso es entrar en esa página, extraer qué datos aparecen y decirle al dueño qué le falta según el art. 10 de la LSSI ("no aparece tu NIF"). Además daría muchos más casos para evaluar al redactor.
- **El mismo RAG en AWS** (Amazon Bedrock + una base vectorial de AWS) y comparar las tres opciones con el examen.
- **Mejorar el hit@1** con búsqueda híbrida o *reranking*.
- **Ampliar la base legal** (el art. 38 de la LSSI, con los tipos de infracción, y el art. 17 del RGPD) y el examen del buscador (de 14 a 30–50 preguntas).
- Leer webs que cargan su contenido con JavaScript (Playwright).
- Leads: reducir el coste eliminando el texto repetido que se reenvía en cada vuelta y distinguir calles con nombre de ciudad ("DiR Av. Madrid"), el único fallo que queda.

---

## Autora

Proyecto desarrollado como parte de mi formación como AI Engineer.

- LinkedIn: [mi perfil](https://www.linkedin.com/in/albarodriguezperales/)
- GitHub: [mis proyectos](https://github.com/albarodriguez7)
