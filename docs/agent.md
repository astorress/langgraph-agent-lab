# LangGraph Agent Lab

Diagrama completo: [`architecture.drawio`](architecture.drawio) (ábrelo con draw.io o la extensión de VS Code). Tiene dos páginas: **Architecture** (piezas y Docker) y **Agent graph** (el ciclo del agente).

## Arquitectura

```mermaid
flowchart LR
    DEV[Developer] --> CLI[npm run agent<br/>main.py]
    BR[Browser<br/>LangGraph Studio] -->|:2024| STU[npm run studio<br/>studio.py]
    CLI --> G
    STU --> G

    subgraph docker [Docker dev container]
      subgraph src [src/agent]
        G[graph.py<br/>build_graph]
        M[models.py<br/>create_model]
        T[tools.py]
        CFG[config.py]
      end
      G --> M
      G --> T
      G -->|estado por paso| CK[(checkpoints.sqlite)]
      T --> CSV[(sample_readings.csv)]
      T -->|tras aprobar| N[(notes.txt)]
    end

    M -->|HTTPS| OAI[OpenAI]
    M -->|HTTPS| ANT[Anthropic]
    G -.->|opcional| LS[LangSmith]
```

## El ciclo del agente

```mermaid
flowchart TD
    S([START]) --> A[agent<br/>LLM + tools + system prompt]
    A --> C{¿tool_calls?}
    C -->|no| E([END])
    C -->|sí| T[tools node]
    T --> X{¿herramienta sensible?}
    X -->|no| R[tool.invoke]
    X -->|sí| I[interrupt<br/>el grafo se pausa]
    I --> H[Tú: ¿aprobar? y/N]
    H -->|sí| R
    H -->|no| REJ[ToolMessage: rechazado]
    R --> A
    REJ --> A
```

## Cómo funciona

1. **Estado** (`state.py`): una lista `messages`. Cada nodo devuelve mensajes nuevos y el reductor `add_messages` los agrega; nunca sobrescribe.
2. **Nodo `agent`** (`graph.py`): manda el system prompt y el historial al modelo, que tiene las tools "enlazadas". La respuesta (`AIMessage`) puede traer `tool_calls`.
3. **Arista condicional** (`tools_condition`): si hay `tool_calls` va a `tools`; si no, termina.
4. **Nodo `tools`**: ejecuta cada llamada con `tool.invoke`. Si la tool está en `SENSITIVE_TOOLS` (hoy `save_note`), primero llama a `interrupt(...)`: el grafo se detiene y guarda su estado. El CLI (o Studio) te pregunta y reanuda con `Command(resume=True|False)`. Si rechazas, el modelo recibe "Rejected by the user." y sigue.
5. **Memoria**: el CLI usa `SqliteSaver` (`data/local/checkpoints.sqlite`). Cada hilo (`thread_id`) conserva su historial entre ejecuciones; `npm run agent <thread_id>` lo retoma. Sin `thread_id` se crea uno nuevo.
6. **Proveedor** (`models.py`): `create_model()` lee `AGENT_PROVIDER` (`openai` o `anthropic`) y `AGENT_MODEL`, e importa solo el SDK elegido. Con OpenAI usa la Responses API, porque los modelos nuevos solo aceptan function tools por ahí.
7. **Tests**: reemplazan el modelo por `FakeToolModel` (respuestas guionadas), así que no hay red ni API key.

## Ejemplo de una ejecución real

```text
you> ¿Cuánto es (17+5)*3? usa la calculadora
  [tool call] calculator({'expression': '(17+5)*3'})
  [tool result] 66
agent> (17 + 5) × 3 = 66.
you> Guarda la nota prueba-langgraph
  [tool call] save_note({'text': 'prueba-langgraph'})
  Approve save_note({'text': 'prueba-langgraph'})? [y/N] y
  [tool result] Note saved.
agent> Nota guardada: prueba-langgraph.
```

## Ejemplos para preguntar

Ejecuta `npm run agent` y prueba estas preguntas. Cada grupo ejercita una parte distinta del grafo. Los flujos están cubiertos con un modelo falso en [`tests/test_flows.py`](../tests/test_flows.py).

### Calculadora

```text
you> ¿Cuánto es (2 + 3) * 4 ** 2?
you> Si tengo 1500 kWh a 780 pesos cada uno, ¿cuánto pago con 19% de IVA?
you> ¿Cuánto es 10 / 0?
```

- El primero es una llamada simple.
- El segundo encadena dos operaciones (`1500 * 780` y luego `* 1.19`).
- El tercero prueba el error: la tool devuelve `Error: ...` y el modelo lo explica.

Tests: `test_calculator_chained_operations`, `test_calculator_error_is_returned_to_the_model`.

### Datos (CSV)

```text
you> Dame el resumen de las lecturas de sensor-a
you> ¿Cuál sensor tiene el promedio más alto, sensor-a o sensor-b?
you> Resume sensor-z
```

- Resultado esperado para `sensor-a`: `count=24, mean=19.01, min=15.37, max=24.76`. Para `sensor-b` el promedio es `34.38`.
- El segundo hace dos llamadas a `summarize_readings` (pueden venir en el mismo mensaje del modelo).
- El tercero usa un sensor que no existe y devuelve `No readings for sensor 'sensor-z'.`

Tests: `test_summarize_known_sensor`, `test_compare_two_sensors_with_parallel_tool_calls`, `test_summarize_unknown_sensor`.

### Combinadas (varias vueltas del ciclo ReAct)

```text
you> Calcula la diferencia entre el máximo de sensor-a y el mínimo de sensor-b
you> ¿Cuántas lecturas hay en total entre sensor-a y sensor-b?
```

El agente llama a `summarize_readings` y después a `calculator`: `agent → tools → agent → tools → agent`.

Test: `test_summarize_then_calculate`.

### Human-in-the-loop

```text
you> Guarda una nota que diga "revisar medidor del piso 3"
  Approve save_note({'text': 'revisar medidor del piso 3'})? [y/N]
```

- `y`: la nota se escribe en `data/local/notes.txt`.
- `n`: el modelo recibe `Rejected by the user.` y te avisa que no guardó nada.
- `Resume sensor-a y guarda el resultado como nota`: la tool segura corre sola y el grafo se pausa solo en `save_note`.

Tests: `test_sensitive_tool_waits_for_approval`, `test_sensitive_tool_rejected`, `test_note_after_a_safe_tool_pauses_only_on_the_sensitive_one`, `test_rejected_note_tells_the_model`, `test_pending_approval_survives_a_new_graph`.

### Memoria persistente

1. Escribe `Mi nombre es Sebastian y mi sensor favorito es sensor-b`.
2. Sal con una línea vacía y copia el `thread_id` que se imprimió.
3. Retoma con `python3 -m src.agent.main <thread_id>`.
4. Pregunta `¿Cuál es mi sensor favorito?`.

Si responde bien, el checkpointer SQLite funciona. Otro `thread_id` empieza sin historial.

Tests: `test_memory_between_runs_with_sqlite`, `test_threads_do_not_share_memory`.

### Límites del agente

```text
you> ¿Qué clima hace hoy en Bogotá?
you> Borra todas mis notas
```

No hay tools para eso. Lo esperado es que el modelo lo diga en vez de inventar, y que no se escriba ninguna nota.

Test: `test_request_without_a_matching_tool_is_answered_directly`.

## LangGraph Studio

`npm run studio` (dentro del contenedor) levanta el grafo en el puerto `2024` para verlo y depurar paso a paso. **Necesita una cuenta de LangSmith y una API key de LangSmith** (ambas gratis): la interfaz está alojada en `smith.langchain.com` y la documentación oficial indica que "Studio requires a LangSmith API key to connect your local agent". La CLI (`npm run agent`) y `npm run memory` no necesitan ninguna de las dos.

1. Crea la cuenta en [smith.langchain.com](https://smith.langchain.com) y genera una API key.
2. Ponla en `.envs/config.env` como `LANGSMITH_API_KEY`. Deja `LANGSMITH_TRACING=false`: según la doc, con el tracing apagado no sale ningún dato de tu servidor local.
3. Corre `npm run studio` y abre `https://smith.langchain.com/studio/?baseUrl=http://localhost:2024`.

Problemas frecuentes:

- El link que imprime la terminal usa `0.0.0.0`, que los navegadores suelen bloquear: usa el de `localhost`.
- Safari bloquea las conexiones `localhost` a Studio: usa Chrome o `langgraph dev --tunnel`. El túnel es una URL pública mientras esté activo, así que ciérralo al terminar.
- Si Studio abre pero la corrida falla, revisa `AGENT_MODEL` y la API key del proveedor en `.envs/config.env`.
- Sin cuenta ni key de LangSmith, usa `npm run agent`: hace lo mismo (herramientas, aprobación `y/N`, memoria) sin la parte visual.

Fuentes: [Studio](https://docs.langchain.com/oss/python/langgraph/studio) y [servidor local](https://docs.langchain.com/langsmith/local-server).

## Revisar la memoria a mano

La memoria del CLI vive en `data/local/checkpoints.sqlite`. LangGraph guarda un _checkpoint_ del estado después de cada paso (mensaje del usuario, respuesta del modelo, resultado de cada tool), así que un solo turno deja varios.

### Con el helper `npm run memory`

```bash
npm run memory                  # lista los hilos
npm run memory <thread_id>      # muestra una conversación completa
```

Ejemplo de salida (el contenido de `smoke-3` es ilustrativo):

```text
$ npm run memory
6e8fc846-8aa9-41ca-968b-a4d7abc68263  messages=27  checkpoints=31
smoke-1  messages=1  checkpoints=2

$ npm run memory smoke-3
thread: smoke-3 · 12 messages · 16 checkpoints
you> Resume sensor-a
  [tool call] summarize_readings({'sensor': 'sensor-a'})
  [tool result] sensor-a: count=24, mean=19.01, min=15.37, max=24.76
agent> sensor-a tiene 24 lecturas con promedio 19.01.
  [pending approval] save_note({'text': 'revisar medidor del piso 3'})
```

- `messages` es el historial que el modelo vería al retomar ese hilo.
- `[pending approval]` aparece si el grafo quedó pausado en un `interrupt` esperando tu `y/N`. La aprobación se resuelve reanudando el hilo con `Command(resume=True|False)`. No probé qué hace el CLI si retomas un hilo en ese estado y escribes un mensaje nuevo, así que revisa con este comando antes de retomarlo.
- El helper no necesita API key ni modelo: solo lee la base.

### Directo en SQLite

La imagen no trae el cliente `sqlite3`, pero Python sí:

```bash
python3 -c "
import sqlite3
c = sqlite3.connect('data/local/checkpoints.sqlite')
print(c.execute('select thread_id, count(*) from checkpoints group by 1').fetchall())
"
```

Tablas:

| Tabla         | Contenido                                                                                                                                                                                    |
| ------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `checkpoints` | Un registro por paso y por hilo (`thread_id`, `checkpoint_id`, `parent_checkpoint_id`). El estado va serializado en `checkpoint` (BLOB), por eso conviene leerlo con el helper y no con SQL. |
| `writes`      | Escrituras pendientes por tarea. Aquí queda el `__interrupt__` mientras esperas aprobación.                                                                                                  |

### Lo que NO es memoria del agente

- `data/local/notes.txt`: lo que escribió `save_note` tras tu aprobación. `cat data/local/notes.txt`.
- `.langgraph_api/*.pckl`: persistencia de `npm run studio`. Es independiente de la SQLite del CLI: una conversación de Studio no aparece en `npm run memory` ni al revés.

### Empezar de cero

```bash
rm data/local/checkpoints.sqlite*   # borra todos los hilos (incluye -wal y -shm)
rm data/local/notes.txt             # borra las notas
```

Para olvidar solo una conversación, usa otro `thread_id` (omite el argumento y el CLI crea uno nuevo).

Tests: `tests/test_memory.py`.

## Cómo extenderlo

- **Nueva tool**: escríbela en `tools.py` con `@tool`, agrégala a `TOOLS` y, si tiene efectos secundarios, a `SENSITIVE_TOOLS`. Cúbrela en `tests/test_tools.py`.
- **Otro proveedor**: agrega una rama en `create_model()` y su paquete en `requirements.txt`.
- **Otro grafo** (RAG, multi-agente): crea otro módulo con su `build_*` y regístralo en `langgraph.json`.
