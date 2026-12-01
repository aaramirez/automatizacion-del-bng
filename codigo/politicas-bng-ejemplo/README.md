# politicas-bng-ejemplo

El código de ejemplo del curso **«Automatizar el BNG: RADIUS, políticas y configuración como código»**. Son los dos programas del curso, en versión para practicar, más un BNG falso para probarlos sin tocar la red:

- **El que decide sobre cada sesión**: un servidor RADIUS (`radius_servidor/`) con su base de suscriptores, y un servicio de órdenes (`servicio_ordenes/`) que convierte «cortar», «reconectar» y «cambiar de plan» en cambios de la base y en CoA.
- **El que mantiene la configuración del BNG como código**: `config_bng/`, con los datos en YAML, una plantilla por marca, un modelo YANG, NETCONF y detección de deriva.
- **Un BNG simulado** (`bng_simulado/`) que abre las sesiones de Las Acacias, manda la contabilidad, obedece CoA y Disconnect y habla NETCONF.

Las marcas de BNG **X**, **Y** y **Z** son inventadas: no imitan a ningún fabricante. Todo corre en tu computadora, en `127.0.0.1`, con puertos que no piden permisos de administrador. **Este README es la referencia: si un capítulo y este archivo no coinciden, manda este archivo.**

```
politicas-bng-ejemplo/
  README.md               este archivo
  requirements.txt        pyrad, fastapi, uvicorn, httpx, jinja2, pyyaml, ncclient, asyncssh, pytest
  pytest.ini
  inventario.yaml         los BNG (marca, puertos, NAS-IP) y los servidores RADIUS
  secretos.yaml           secretos de EJEMPLO (uno por BNG) y la clave de NETCONF
  diccionarios/           dictionary (estándar), dictionary.marca_x, dictionary.marca_y
  comun/                  lo que comparten todas las piezas
    acacias.py            la población: las casas de Las Acacias, unas cuentas PPPoE y Los Pinos
    radius.py             diccionario, envío UDP con reintentos, cliente compartido y servidor UDP
    pedidos.py            cómo se arma cada pedido: Access-Request, Accounting-Request, CoA, Status-Server
    inventario.py         lee inventario.yaml y secretos.yaml (o variables de entorno)
  radius_servidor/        el servidor RADIUS (pyrad): autenticación 1812 y contabilidad 1813
    base.py               base de suscriptores en SQLite: identidad, plan, estado, IP fija, sesiones, órdenes, auditoría
    planes.py             la capa de traducción: plan abstracto -> atributos de cada marca
    estados.py            máquina de estados: activo, suspendido, en-portal, en-prueba, baja
    servidor.py           authorize, authenticate, post-auth y accounting; retransmisiones; Status-Server
    contabilidad.py       inicio, intermedios y fin; gigawords; sesiones vivas y fantasma
    bss.py                la exportación de un BSS de mentira (para reconciliar)
  bng_simulado/           el BNG falso
    bng.py                sesiones, Access-Request, contabilidad, CoA y Disconnect (puerto 3799)
    marcas.py             qué entiende cada marca de BNG (para las pruebas de contrato)
    netconf.py            NETCONF con candidate, validate y commit confirmado que se deshace solo
    control_api.py        el control de laboratorio (HTTP): ver sesiones, cortar la luz, reiniciar...
    control.py            el mismo control desde la terminal
  servicio_ordenes/       FastAPI: POST /ordenes con Idempotency-Key, cola, CoA con reintentos, reconciliación
  config_bng/             la configuración como código
    datos/                comun.yaml, BNG-NORTE-1.yaml, BNG-NORTE-2.yaml, BNG-SUR-1.yaml
    plantillas/           marca_x.j2, marca_y.j2
    yang/ejemplo-bng.yang el modelo YANG del curso (propio y simplificado)
    modelo.py             lee el YANG, valida datos, pasa de datos a XML y de vuelta
    render.py, datos.py, netconf_cliente.py
  herramientas/           radclient.py (un radclient en Python) y cargar.py (prueba de carga)
  tests/                  pytest: unidades, contrato por marca, integración, API y NETCONF
  soluciones/             la solución de cada práctica: cap03 a cap16
```

## Instalación

Necesitas **Python 3.11 o más nuevo**. Descomprime `politicas-bng-ejemplo.zip`, abre una terminal en la carpeta `politicas-bng-ejemplo` y crea un entorno virtual. **Todos los comandos de este README se corren desde esa carpeta y con el entorno activado**, en cualquier sistema.

Windows (PowerShell):

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Si PowerShell no deja activar el entorno, corre una vez `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. En la consola clásica (cmd) se activa con `.venv\Scripts\activate.bat`.

macOS y Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Comprueba que todo quedó bien (no hace falta tener nada levantado: las pruebas usan puertos libres y una base temporal):

```
python -m pytest -q
```

Tienen que pasar las 50 pruebas.

## Levantar las piezas

Cada pieza ocupa una terminal (déjala abierta; **Ctrl+C** la apaga). En cada terminal nueva, entra a la carpeta y activa el entorno.

```
# Terminal 1: la base y el servidor RADIUS (radius-1)
python -m radius_servidor init
python -m radius_servidor --auth 1812 --acct 1813

# Terminal 2: el BNG principal de la central Norte (marca X), con un aviso de contabilidad cada 20 s
python -m bng_simulado --nombre BNG-NORTE-1 --marca X --secreto secreto-norte-1 --coa 3799 --netconf 8302 --interim 20

# Terminal 3: el servicio de órdenes (y http://127.0.0.1:8000/docs para verlo)
uvicorn servicio_ordenes.api:app --port 8000

# Terminal 4: para las prácticas
```

`init` crea `suscriptores.db` en la carpeta (otra ruta con la variable `ABNG_DB`); `init --borrar` empieza de cero. El BNG simulado, al arrancar, manda `Accounting-On` y conecta sus 205 casas de a 50 por segundo: verás pasar los Access-Request en la terminal del servidor. Sin `--interim 20`, el BNG usa lo que le manda RADIUS (900 s, quince minutos), como uno de verdad.

| Pieza | Puertos | Cómo se levanta |
|---|---|---|
| `radius-1` | 1812 (autenticación), 1813 (contabilidad) | `python -m radius_servidor` |
| `radius-2` (opcional) | 1822, 1823 | `python -m radius_servidor --nombre radius-2 --auth 1822 --acct 1823` |
| `BNG-NORTE-1` (marca X, principal) | CoA 3799, NETCONF 8302, control 8091 | arriba |
| `BNG-NORTE-2` (marca X, respaldo, en espejo) | CoA 3800, NETCONF 8303, control 8092 | `python -m bng_simulado --nombre BNG-NORTE-2` (arranca sin sesiones; `--casas todas` para que las tome) |
| `BNG-SUR-1` (marca Y, Los Pinos) | CoA 3801, NETCONF 8304, control 8093 | `python -m bng_simulado --nombre BNG-SUR-1 --interim 20` |
| Servicio de órdenes | 8000 | `uvicorn servicio_ordenes.api:app --port 8000` |

Lo que no se da en la línea de comandos sale de `inventario.yaml` y `secretos.yaml`. Opciones del BNG: `--casas N|todas|ninguna`, `--ritmo 50` (casas por segundo al arrancar), `--acelerar 10` (más tráfico simulado), `--reconectar 3` (segundos hasta que una casa desconectada vuelve), `--status-server` (vigila a los servidores RADIUS caídos), `--sin-accounting-on`, `-v` (muestra cada CoA). Opciones del servidor: `--nombre`, `-v` (cada paquete y cada etapa), `--sin-exigir-ma`, `--demora-base 0.005` (simula una base lenta), `--interim 900`.

El servidor RADIUS deja, además de lo que muestra en pantalla, una línea JSON por pedido en `registros/radius-1.jsonl`.

### Los datos de ejemplo

Fibra Ejemplo, central Norte. **Las Acacias**: 512 casas en 32 manzanas; **202 tienen servicio** y están en la base: las 200 de la OLT simulada del curso «Gestores de OLT» (mismas casas, mismas posiciones y mismas series), más Ana y Marcos. Todas entran por **IPoE**: la cuenta RADIUS es la línea `OLT-NORTE-1 xpon 0/5/P:N`, la S-VLAN es 2010 y la C-VLAN, 1300 + N. Pool `ACACIAS-CGN` = `100.64.12.0/22`; IP fijas de `198.51.100.0/25`.

| Quién | Cliente | Línea (cuenta RADIUS) | IP | Plan | Estado |
|---|---|---|---|---|---|
| Elena Paredes (casa 14 de Los Sauces) | 48211 | `OLT-NORTE-1 xpon 0/5/3:1` | `100.64.12.37` | `PLAN-200` (sube a 500 con la orden `OS-80455`) | activo |
| Carmen Díaz (casa 214) | 48214 | `OLT-NORTE-1 xpon 0/5/3:5` | `100.64.12.142` | `PLAN-500` + voz | activo |
| Ana Torres (casa 52) | 48052 | `OLT-NORTE-1 xpon 0/5/0:26` | `100.64.12.201` | `PLAN-200` | activo |
| Marcos Ibáñez (casa 37) | 48037 | `OLT-NORTE-1 xpon 0/5/0:27` | `100.64.12.202` | `PLAN-500` | **suspendido** (factura vencida) |
| Colegio Los Álamos | 48475 | `OLT-NORTE-1 xpon 0/5/7:1` | — | `PLAN-1000` (sin CGNAT: una excepción en `atributos_cliente`) | activo |

**PPPoE** (un barrio antiguo de la central Norte, S-VLAN 2001, pool `CENTRO-CGN`): `jgomez@fibraejemplo` / `gomez-2024` (atada a la línea `OLT-NORTE-2 xpon 0/1/2:7`), `lparedes@fibraejemplo` / `sauces-14` (sin línea atada) y `mrivas@fibraejemplo` / `rivas-777` (IP fija `198.51.100.25`). **Los Pinos** (central Sur): 20 casas, `OLT-SUR-1 xpon 0/2/4:1` a `:21` sin la `:9` (que queda libre: es la de Carmen cuando se mude a Los Pinos), detrás de `BNG-SUR-1` (marca Y), pool `PINOS-CGN` = `100.66.8.0/22`.

Políticas: `PLAN-200` (200/100 Mbps), `PLAN-500` (500/250), `PLAN-1000` (1000/500) y `SUSPENDIDO` (1 Mbps y portal cautivo). Secretos de ejemplo, uno por BNG: `secreto-norte-1`, `secreto-norte-2`, `secreto-sur-1`. NETCONF: usuario `noelia`, clave `noelia-netconf`. En IPoE, el BNG pone en `User-Password` una clave fija para todas las sesiones: `ipoe-acacias`.

**Atributos de fabricante (VSA).** Marca X: número de empresa **32473** (reservado para documentación, RFC 5612), con `X-Perfil-Servicio` (1, el nombre del perfil), `X-Redireccion-Portal` (2), `X-Grupo-NAT` (3) y `X-Tope-Sesion-Octetos` (4). Marca Y: número **4000000001**, ficticio (nadie lo tiene asignado), con `Y-Tasa-Bajada-Kbps` (10), `Y-Tasa-Subida-Kbps` (11), `Y-Filtro-Entrada` (12), `Y-URL-Redireccion` (13) y `Y-Nombre-Servicio` (14): la marca Y no tiene perfiles con nombre, quiere las velocidades. Marca Z (solo en la práctica del capítulo 04): número **4000000002**, también ficticio. La identificación de línea va en los atributos públicos del Broadband Forum (número 3561): `ADSL-Agent-Circuit-Id` y `ADSL-Agent-Remote-Id`.

### Las herramientas

```
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/3:1" --secreto secreto-norte-1
python -m herramientas.radclient auth --usuario jgomez@fibraejemplo --clave gomez-2024 [--chap]
python -m herramientas.radclient acct --tipo start|interim|stop --sesion ID --linea ... [--salida BYTES] [--duracion S]
python -m herramientas.radclient coa --usuario "OLT-NORTE-1 xpon 0/5/3:1" --perfil PLAN-500
python -m herramientas.radclient disconnect --sesion N1-000075
python -m herramientas.radclient status [--servidor 1813 --contabilidad]
python -m herramientas.cargar --rps 50,100,200 --duracion 5
python -m bng_simulado.control sesiones | sesion 48211 | trafico N1-000075 --gb 5 | interim | cortar-luz | volver-luz | reiniciar | ocupado 0.5 | a-mano ...
python -m radius_servidor cliente 48211 | estado --cliente 48037 --evento pago | sesiones | fantasmas | quien-tenia --ip ...
python -m config_bng render|diff|validar|aplicar|confirmar|deriva|arbol --bng BNG-NORTE-1
python -m servicio_ordenes reconciliar [--corregir] | cola | trabajador
```

`radclient` pone por omisión `--nas BNG-NORTE-1` y su secreto; `--nas BNG-SUR-1` pregunta en nombre de otro BNG. `-a "Atributo=valor"` agrega cualquier atributo. Las sesiones del BNG simulado se llaman `N1-000001` en adelante (`N2-` en BNG-NORTE-2, `S1-` en BNG-SUR-1), en el orden en que se conectan las casas: en una corrida limpia, Elena es `N1-000075`, Carmen `N1-000079` y Ana `N1-000143`. El número cambia en cada arranque (un BNG reiniciado vuelve a empezar en `N1-000001`; el servidor reconoce por la hora de inicio que es otra sesión y deja la anterior como `N1-000001@fecha-hora`), así que búscalas con `python -m bng_simulado.control sesion 48211` (por cliente, línea, usuario o IP).

## Las prácticas, capítulo por capítulo

Salvo que se diga otra cosa, para todas: las terminales 1, 2 y 3 levantadas y el entorno activado. Las soluciones se corren desde la raíz con `python -m soluciones.capNN.archivo`; las que crean datos usan una base o una carpeta temporal y no tocan las tuyas.

| Capítulo | Soluciones |
|---|---|
| 01, 02 | (sin solución: se practica con las piezas levantadas) |
| 03 | `cap03/servidor_minimo.py` |
| 04 | `cap04/marca_z.py`, `cap04/dictionary.marca_z`, `cap04/decodificar.py` |
| 05 | `cap05/maquina_de_estados.py`, `cap05/reconciliar_bss.py` |
| 06 | `cap06/editar_base.py`, `cap06/freeradius/` (configuración de FreeRADIUS para leer) |
| 07 | `cap07/coa.py` |
| 08 | `cap08/fin_de_mes.py`, `cap08/pago_doble.py` |
| 09 | `cap09/linea_de_tiempo.py`, `cap09/contador_que_da_la_vuelta.py` |
| 10 | `cap10/segunda_etapa.py` |
| 11 | `cap11/commit_confirmado.py`, `cap11/fuera_de_rango.py` |
| 12 | `cap12/tuberia.py` |
| 13 | `cap13/servidor_con_cache.py`, `cap13/conmutar.py` |
| 14 | `cap14/revisar_flota.py`, `cap14/rastro.py` |
| 15 | `cap15/test_practica_ordenes.py`, `cap15/buscar_quiebre.py` |
| 16 | `cap16/tablero.py` |

### Capítulo 01. Lo que cambia cada día y lo que cambia cada año

**Práctica:** ver los dos ritmos en el código. Mira la configuración entera de un BNG y después la ficha de un cliente.

```
python -m config_bng render --bng BNG-NORTE-1
python -m radius_servidor cliente 48211
python -m bng_simulado.control sesion 48211
```

**Qué observar:** la configuración del BNG no nombra a ningún cliente: pools, perfiles (`PLAN-200`, `PLAN-500`, `SUSPENDIDO`), CGNAT, servidores RADIUS y redundancia. Elena aparece solo en la base de RADIUS (su línea, su plan, su estado) y en la sesión viva del BNG, que tomó su perfil del Access-Accept. Un alta, un corte o un cambio de plan tocan la base y la sesión; un pool nuevo toca la configuración.

### Capítulo 02. El recorrido de una orden

**Práctica:** seguir una orden de corte de punta a punta, mirando las tres terminales.

```
curl -X POST http://127.0.0.1:8000/ordenes -H "Idempotency-Key: corte-ana-1" -H "Content-Type: application/json" -d "{\"orden\": \"OS-90101\", \"tipo\": \"cortar\", \"cliente\": 48052}"
python -m bng_simulado.control sesion 48052
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/0:26"
```

En Windows, si `curl` no está o se queja de las comillas, usa http://127.0.0.1:8000/docs (botón «Try it out» de `POST /ordenes`) o PowerShell: `Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/ordenes -Headers @{"Idempotency-Key"="corte-ana-1"} -ContentType "application/json" -Body '{"orden":"OS-90101","tipo":"cortar","cliente":48052}'`.

**Qué observar:** la terminal 3 escribe `[ordenes] ... activo -> suspendido; encolada` y enseguida `[trabajador] ... CoA SUSPENDIDO a N1-... : ACK`; la terminal 2, `CoA-ACK sesión ... PLAN-200 -> SUSPENDIDO sin cortar la sesión` y un Interim-Update inmediato, que la terminal 1 registra. La respuesta HTTP llegó antes del CoA (la orden se encola). Un Access-Request nuevo de Ana ya recibe `SUSPENDIDO` y el portal: la base cambió primero. Prueba a apagar el BNG (Ctrl+C en la terminal 2) y repetir con otra clave y `"tipo": "reconectar"`: la orden se acepta igual y el trabajo queda «sin-sesion» o se reintenta; no se pierde. Vuelve a levantar el BNG.

### Capítulo 03. Un servidor RADIUS para el BNG en Python

**Práctica:** autenticar a Elena por su línea y una cuenta PPPoE por usuario y clave, y comprobar que una retransmisión recibe la misma respuesta.

```
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/3:1" --secreto secreto-norte-1
python -m herramientas.radclient auth --usuario jgomez@fibraejemplo --clave gomez-2024
python -m herramientas.radclient auth --usuario jgomez@fibraejemplo --clave gomez-2024 --chap
python -m herramientas.radclient auth --usuario jgomez@fibraejemplo --clave gomez-2024 --circuito "OLT-NORTE-1 xpon 0/5/3:9"
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/3:1" --repetir
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/3:1" --secreto otro-secreto --intentos 1
```

Solución: un servidor mínimo de menos de 100 líneas (solo Elena y Carmen, sin base), en otro puerto:

```
python -m soluciones.cap03.servidor_minimo
python -m herramientas.radclient auth --servidor 1912 --linea "OLT-NORTE-1 xpon 0/5/3:1" --repetir
```

**Qué observar:** el Access-Request lleva `User-Name` = la línea, `NAS-Port-Id` = `lag-1:2010.1301`, `ADSL-Agent-Circuit-Id`, `ADSL-Agent-Remote-Id` = `EJMP0001A2B3` y `Message-Authenticator` primero. El Accept trae `Framed-Pool = ACACIAS-CGN`, `Delegated-IPv6-Prefix = 2001:db8:1200:3100::/56`, `X-Perfil-Servicio = PLAN-200`, `Acct-Interim-Interval = 900` y `Class = cli=48211;plan=200`. PAP y CHAP aceptan; con la cuenta atada a otra línea, `Access-Reject` («la cuenta está atada a otra línea»). Con `--repetir` la respuesta es idéntica byte por byte y el servidor escribe `retransmisión del pedido N; repito la misma respuesta sin volver a decidir`. Con otro secreto no hay respuesta: el servidor lo descarta en silencio (`Message-Authenticator inválido`). Con `-v` en el servidor ves las etapas `[authorize]`, `[authenticate]` y `[post-auth]`.

### Capítulo 04. Diccionarios y atributos de fabricante

**Práctica:** el mismo plan para tres marcas; agregar la marca Z sin tocar el resto del código, y leer una respuesta con VSA con y sin diccionario.

```
python -m radius_servidor.planes
python -m herramientas.radclient auth --linea "OLT-SUR-1 xpon 0/2/4:3" --nas BNG-SUR-1
python -m soluciones.cap04.marca_z
python -m soluciones.cap04.decodificar
python -m soluciones.cap04.decodificar --sin-marcas
```

**Qué observar:** `PLAN-500` es `X-Perfil-Servicio = PLAN-500` en la marca X y `Y-Tasa-Bajada-Kbps = 500000`, `Y-Tasa-Subida-Kbps = 250000` en la Y; el portal es un VSA en X y un filtro más una URL en Y. Preguntando como `BNG-SUR-1`, el mismo servidor responde con atributos Y (y `Framed-Pool = PINOS-CGN`). En `marca_z.py` basta un diccionario y una función registrada en `TRADUCTORES`. Sin el diccionario, el atributo 26 se ve como `(4000000002, 1) = [b'500/250']`: el número del fabricante y bytes sin nombre. En `decodificar` el VSA de la marca X es fabricante 32473, subatributo 1.

### Capítulo 05. El modelo de datos del suscriptor

**Práctica:** disparar eventos en la máquina de estados y reconciliar la base de RADIUS con el BSS. La reconciliación se ve mejor con la base recién creada (`python -m radius_servidor init --borrar`, con el servidor RADIUS apagado, y vuelve a levantarlo).

```
python -m radius_servidor estado --cliente 48037 --evento pago
python -m radius_servidor estado --cliente 48037 --evento activar
python -m soluciones.cap05.maquina_de_estados
python -m radius_servidor bss --salida bss_acacias.csv
python -m soluciones.cap05.reconciliar_bss bss_acacias.csv
python -m soluciones.cap05.reconciliar_bss bss_acacias.csv --corregir
```

**Qué observar:** `suspendido --pago--> activo` y después `desde «activo» no se puede «activar»`: las transiciones son explícitas. Cada estado tiene una sola respuesta: `suspendido` y `en-portal` reciben Accept con `SUSPENDIDO` (portal de pago o de activación), `en-prueba` recibe su plan con `Session-Timeout`, `baja` recibe Reject. El esquema SQL está en `radius_servidor/base.py` y el modelo con validación es la clase `Suscriptor`. La exportación del BSS trae cinco diferencias: Marcos pagó (activo en el BSS), la casa de `0/5/2:3` se dio de baja, Ana ya está en `PLAN-500`, un alta nueva (48999) que no llegó a RADIUS y `mrivas` que el BSS no conoce (y que NO se borra solo). Ojo: si antes hiciste prácticas que cambiaron a Elena o a Marcos, aparecen también.

### Capítulo 06. FreeRADIUS por dentro

**Práctica:** ver el recorrido de un pedido por las etapas y editar las tablas de grupo y de cliente.

```
python -m radius_servidor -v        (en la terminal 1, en lugar del servidor sin -v)
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/3:1"
python -m soluciones.cap06.editar_base
```

La configuración equivalente de FreeRADIUS 3.x, para leer y comparar, está en `soluciones/cap06/freeradius/` (`clients.conf`, el sitio con `authorize`, `authenticate`, `post-auth` y `accounting`, y las tablas `radcheck`, `radreply` y `radgroupreply` con Elena). No hace falta instalar FreeRADIUS.

**Qué observar:** con `-v` cada pedido muestra `[authorize] es el cliente 48211 ...`, `[authenticate] IPoE: la línea es la identidad` y `[post-auth] estado activo ...`, y los paquetes completos. En `editar_base`, una fila en `atributos_plan` (como `radgroupreply`) llega a todos los de `PLAN-200`; una fila en `atributos_cliente` (como `radreply`) gana sobre la del grupo; al cambiar de plan, del grupo 200 no queda nada; dada de baja, Reject con motivo. La lógica que no cabe en tablas (estados, traducción por marca) está en `servidor.py`: es lo que en FreeRADIUS se delega a un servicio propio con el módulo `rest` o `python`.

### Capítulo 07. CoA y Disconnect desde el código

**Práctica:** cambiar la política de Elena de 200 a 500 Mbps sin cortarla, y provocar los NAK.

```
python -m bng_simulado.control sesion 48211
python -m herramientas.radclient coa --usuario "OLT-NORTE-1 xpon 0/5/3:1" --perfil PLAN-500
python -m herramientas.radclient coa --sesion N1-999999 --perfil PLAN-500
python -m herramientas.radclient coa --usuario "OLT-NORTE-1 xpon 0/5/3:1" --perfil PLAN-9000
python -m herramientas.radclient coa --usuario "OLT-NORTE-1 xpon 0/5/3:1" -a "Framed-Pool=OTRO"
python -m herramientas.radclient coa --usuario "OLT-NORTE-1 xpon 0/5/3:1" --perfil PLAN-500 --con-nas --nas BNG-NORTE-2 --bng 3799 --secreto secreto-norte-1
python -m soluciones.cap07.coa --cliente 48211 --perfil PLAN-500
python -m soluciones.cap07.coa --sesion N1-999999
python -m soluciones.cap07.coa --cliente 48052 --perfil PLAN-9000
python -m soluciones.cap07.coa --cliente 48052 -a "Framed-Pool=OTRO"
```

Con `BNG-SUR-1` levantado, la marca Y solo identifica por `Acct-Session-Id`: `python -m herramientas.radclient coa --nas BNG-SUR-1 --usuario "OLT-SUR-1 xpon 0/2/4:3" -a "Y-Tasa-Bajada-Kbps=500000"` responde NAK `Missing-Attribute`. Para ver reintentos: `python -m bng_simulado.control ocupado 0.7` y otra vez la solución con Elena (vuelve con `ocupado 0`).

**Qué observar:** `CoA-ACK` y, en la terminal 2, `PLAN-200 -> PLAN-500 sin cortar la sesión` (la misma sesión `N1-...`, los mismos bytes contados). Repetir el mismo CoA también da ACK: «ya la tenía: no cambia nada». Los NAK y su `Error-Cause`: `Session-Context-Not-Found` (503, la sesión no existe), `Invalid-Attribute-Value` (407, el perfil no existe en la configuración del BNG), `Unsupported-Attribute` (401, no se cambia en caliente), `NAS-Identification-Mismatch` (403, el pedido era para otro BNG). Con otro secreto, silencio. La solución decide: 503, no insistir; 401, plan B con `Disconnect-Request` (la casa vuelve a entrar en 3 s con lo que diga RADIUS); 407, mirar si el perfil está en la configuración del BNG (`config_bng/datos`): si está, plan B; si no, un Disconnect no lo arregla (la sesión nueva pediría lo mismo) y deja una alarma para red, sin desconectar (`PLAN-9000 no está en la configuración de BNG-NORTE-1`); 506 o silencio, reintentar con espera creciente. El servicio de órdenes (`servicio_ordenes/trabajador.py`) decide igual.

### Capítulo 08. El servicio de órdenes

**Práctica:** la misma orden dos veces es una sola; fin de mes con CoA que fallan; reconciliación. Para que los reintentos no tarden, levanta el servicio con una espera base corta:

```
# Windows (PowerShell)
$env:ABNG_ESPERA_BASE="0.5"; uvicorn servicio_ordenes.api:app --port 8000
# macOS y Linux
ABNG_ESPERA_BASE=0.5 uvicorn servicio_ordenes.api:app --port 8000
```

```
python -m soluciones.cap08.pago_doble
python -m soluciones.cap08.fin_de_mes
python -m servicio_ordenes reconciliar
python -m servicio_ordenes cola --estado muerto
```

La API a mano, en http://127.0.0.1:8000/docs: `POST /ordenes` con el encabezado `Idempotency-Key` y el cuerpo `{"orden": "OS-80455", "tipo": "cambiar-plan", "cliente": 48211, "plan": "PLAN-500"}`; después `GET /ordenes/{clave}`, `GET /sesiones?cliente=48211`, `GET /clientes/48211` y `POST /reconciliar`. Tipos: `cortar`, `reconectar`, `cambiar-plan` y `baja`. El campo opcional `emitida` (fecha y hora ISO) hace que una orden más vieja que la última aplicada se rechace. Con `ABNG_TRABAJADOR=0` el servicio no manda CoA y las órdenes se acumulan en la cola (`python -m servicio_ordenes trabajador` las procesa aparte).

**Qué observar:** la segunda reconexión de Marcos responde `200` con `Idempotent-Replayed: true` y el mismo cuerpo, y hay un solo trabajo en la cola; la misma clave con otro cuerpo da `422`; el corte atrasado, `409 orden atrasada`; sin clave, `400`. En el fin de mes, con el BNG fallando el 60 % de los CoA, la mayoría de los trabajos se aplica tras uno o varios reintentos (`reintento 1 en 0.5 s`, `2 en 1 s`...) y algunos quedan `muerto` a los 5 intentos: esos clientes quedaron navegando con su plan aunque la base diga `suspendido`. La reconciliación los encuentra (`tiene PLAN-200 y según la base (suspendido, PLAN-200) debería tener SUSPENDIDO`), `--corregir` encola el CoA que faltaba y la siguiente pasada da cero diferencias. Los clientes sin sesión quedan `sin-sesion`: lo nuevo lo reciben en su próximo Access-Request.

### Capítulo 09. Contabilidad y registros

**Práctica:** inicio, intermedios y fin con gigawords; sesiones fantasma; quién tenía una dirección.

```
python -m herramientas.radclient acct --tipo start   --sesion PRUEBA-1 --linea "OLT-NORTE-1 xpon 0/5/3:5" --ip 100.64.12.142
python -m herramientas.radclient acct --tipo interim --sesion PRUEBA-1 --linea "OLT-NORTE-1 xpon 0/5/3:5" --salida 6500000000 --duracion 900
python -m herramientas.radclient acct --tipo interim --sesion PRUEBA-1 --linea "OLT-NORTE-1 xpon 0/5/3:5" --salida 7000000000 --duracion 1800 --sin-gigawords
python -m herramientas.radclient acct --tipo stop    --sesion PRUEBA-1 --linea "OLT-NORTE-1 xpon 0/5/3:5" --salida 9000000000 --duracion 2700 --causa Lost-Carrier
python -m herramientas.radclient acct --tipo interim --sesion PERDIDA-7 --linea "OLT-NORTE-1 xpon 0/5/3:5" --salida 100 --duracion 900
python -m radius_servidor sesiones --todas --cliente 48214

python -m bng_simulado.control trafico 48211 --gb 6
python -m bng_simulado.control interim
python -m soluciones.cap09.linea_de_tiempo --cliente 48211 --intervalo 20
python -m soluciones.cap09.contador_que_da_la_vuelta

python -m bng_simulado.control cortar-luz --casas 5 --sin-stop
python -m radius_servidor fantasmas --intervalo 20
python -m radius_servidor fantasmas --intervalo 20 --cerrar      (después de un minuto)
python -m radius_servidor quien-tenia --ip 100.64.12.37
python -m bng_simulado.control volver-luz
```

**Qué observar:** el Interim de 6,5 GB viaja como `Acct-Output-Gigawords = 1` y `Acct-Output-Octets = 2205032704`, y el servidor escribe `[gigawords: bajada 1 vueltas + 2205032704 = 6,500,000,000 bytes]`. El que va sin gigawords dice 2,71 GB (7 000 000 000 menos una vuelta de 2^32), pero la sesión no baja: los contadores son totales y se toma el mayor. El Interim de una sesión sin Start la crea (`no vi el Start`). En un día a 500 Mbps, quien ignora los gigawords anota 3,93 GB en lugar de 2160. Después del corte sin Stop, las sesiones siguen «vivas» en la tabla hasta que pasan 2,5 intervalos sin avisos: entonces son fantasmas. `quien-tenia` responde con la sesión, el BNG y el cliente de esa dirección a esa hora.

### Capítulo 10. Plantillas y fuente de verdad

**Práctica:** agregar un pool para la segunda etapa de Las Acacias y mirar el diff; cambiar el perfil de 500 Mbps y verlo en dos marcas.

```
python -m config_bng render --bng BNG-NORTE-1
python -m config_bng render --bng BNG-SUR-1
python -m config_bng diff --bng BNG-NORTE-1
```

Ahora edita `config_bng/datos/BNG-NORTE-1.yaml` y agrega, debajo de `ACACIAS-CGN`:

```yaml
  - nombre: ACACIAS-2-CGN
    tipo: cgnat
    prefijo: 100.64.16.0/22
    descripcion: Las Acacias, segunda etapa
```

```
python -m config_bng validar --bng BNG-NORTE-1
python -m config_bng diff --bng BNG-NORTE-1
python -m config_bng diff --bng BNG-NORTE-1 --contra config_bng/salida/BNG-NORTE-1.cfg
python -m soluciones.cap10.segunda_etapa
```

(Deja el YAML como estaba al terminar, o déjalo y aplícalo en el capítulo 11.)

**Qué observar:** el diff contra el BNG (por NETCONF) muestra solo 5 líneas nuevas (`+address-pool ACACIAS-2-CGN ...`) y ninguna que se va. Sin el BNG levantado, `--contra` compara con el último render guardado en `config_bng/salida/`. Los mismos datos dan `subscriber-profile PLAN-500 / rate-limit downstream 500000 upstream 250000` en la marca X y `qos-policy PLAN-500 down=500m up=250m` en la Y. En el texto generado no hay secretos: dice `key <boveda:radius/BNG-NORTE-1>`. Un pool que se pisa con otro (`100.64.14.0/23`) no pasa `validar`. Al subir PLAN-500 a 600 Mbps en `comun.yaml` cambia la configuración de los dos BNG, pero para la marca Y la velocidad la manda RADIUS en cada sesión (`Y-Tasa-Bajada-Kbps`, tabla `planes` de la base): ahí también hay que cambiarla.

### Capítulo 11. Hablarle al BNG: NETCONF y YANG

**Práctica:** commit confirmado que se deshace solo al cortar la conexión; un valor fuera del modelo.

```
python -m config_bng arbol
python -m soluciones.cap11.commit_confirmado
python -m soluciones.cap11.commit_confirmado --confirmar
python -m soluciones.cap11.fuera_de_rango

python -m config_bng aplicar --bng BNG-NORTE-1 --confirmar-en 60 --cortar
python -m config_bng aplicar --bng BNG-NORTE-1 --confirmar-en 30 --sin-confirmar --persist cambio-1
python -m bng_simulado.control estado
python -m config_bng confirmar --bng BNG-NORTE-1 --persist cambio-1      (antes de 30 s; si no, vuelve atrás solo)
python -m config_bng aplicar --bng BNG-NORTE-1
```

**Qué observar:** en la terminal 2: `commit con confirmación: aplicado; si nadie lo confirma en 60 s, vuelvo atrás`, y al cortar, `la sesión NETCONF se cortó antes de confirmar: VUELVO SOLO a la configuración anterior`. Mientras está pendiente, otra sesión ya ve el pool en running. Con `--persist`, el cambio sobrevive a que se cierre la sesión y se confirma desde otra con su identificador; si nadie confirma, `pasaron 30 s y nadie confirmó`. Un perfil a 50 000 000 kbps lo frena el modelo del repositorio y, si se manda igual, el BNG responde `rpc-error invalid-value en /bng/perfil[nombre='PLAN-500']/bajada-kbps: ... fuera de rango (el modelo dice 64..10000000)` y running no cambia. El modelo está en `config_bng/yang/ejemplo-bng.yang` y lo lee `config_bng/modelo.py`.

### Capítulo 12. Validar y desplegar sin cortar a nadie

**Práctica:** la tubería, con errores a propósito, y el detector de deriva. Levanta también `BNG-NORTE-2` (`python -m bng_simulado --nombre BNG-NORTE-2`).

```
python -m soluciones.cap12.tuberia --error pool
python -m soluciones.cap12.tuberia --error perfil
python -m soluciones.cap12.tuberia --error secreto
python -m soluciones.cap12.tuberia --error rango
python -m soluciones.cap12.tuberia
python -m bng_simulado.control a-mano perfil/PLAN-500/bajada-kbps 450000
python -m config_bng deriva
python -m soluciones.cap12.tuberia
python -m soluciones.cap12.tuberia --forzar
python -m config_bng deriva
```

**Qué observar:** los cuatro errores se detienen en «validar», cada uno con su ruta y su motivo (el secreto aparece dos veces: el modelo no tiene ese campo y además parece un secreto). Sin errores, la tubería valida, prueba las plantillas, mira la deriva y aplica primero en `BNG-NORTE-2` y después en `BNG-NORTE-1`, con commit confirmado y comparando sesiones antes y después (si se cayeran, no confirma y el BNG vuelve atrás solo). Un cambio a mano aparece como `~ /perfil[PLAN-500]/bajada-kbps: repositorio 500000, BNG 450000` y frena la tubería en «deriva»: hay que decidir si se incorpora al repositorio o se pisa; `--forzar` la pisa y `deriva` vuelve a dar «sin deriva».

### Capítulo 13. Cuando vuelve la luz: escala y alta disponibilidad

**Práctica:** la avalancha con y sin caché, límite y retraso aleatorio; un servidor que se cae, con y sin Status-Server.

```
python -m herramientas.cargar --rps 50,200,500,1000 --duracion 3
python -m herramientas.cargar --tormenta 2000
python -m herramientas.cargar --tormenta 2000 --dispersion 5
python -m bng_simulado.control cortar-luz
python -m bng_simulado.control volver-luz
python -m bng_simulado.control cortar-luz
python -m bng_simulado.control volver-luz --dispersion 10
```

Base lenta contra caché (apaga la terminal 1 y usa estos en su lugar, uno por vez):

```
python -m radius_servidor --demora-base 0.005
python -m herramientas.cargar --rps 100,400 --duracion 3
python -m soluciones.cap13.servidor_con_cache --demora-base 0.005 --limite 300
python -m herramientas.cargar --rps 100,400 --duracion 3
```

Un servidor que se cae: levanta `radius-2` (`python -m radius_servidor --nombre radius-2 --auth 1822 --acct 1823`), corre `python -m soluciones.cap13.conmutar --segundos 60`, apaga `radius-1` con Ctrl+C a los 10 s y vuelve a levantarlo a los 25; repite con `--status-server`. Lo mismo hace el BNG simulado: levántalo con `--status-server` y mira su terminal al apagar `radius-1`.

**Qué observar:** el escalón donde la mediana pasa de unos milisegundos a cientos y aparecen pedidos sin respuesta es la capacidad de ese servidor en tu computadora (en una de prueba: bien hasta unos 200 por segundo, al límite cerca de 450). La tormenta de 2000 a la vez pierde la mayoría; repartida en 5 s entran todas. Con una base de 5 ms por consulta, el servidor normal pierde casi todo a 400 por segundo; con caché, la base contesta una vez por casa y entran casi todas. Sin Status-Server, el caído queda fuera 30 s a ciegas; con Status-Server vuelve a usarse apenas contesta. La contabilidad compite con la autenticación por la misma base: con muchos BNG mandando avisos, la autenticación se pone más lenta.

### Capítulo 14. Seguridad

**Práctica:** revisar la flota, comprobar que se exige la firma y seguir el rastro de un corte.

```
python -m soluciones.cap14.revisar_flota
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/3:1" --sin-ma --intentos 1
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/3:1" --secreto secreto-norte-2 --intentos 1
python -m soluciones.cap14.rastro --preparar
curl "http://127.0.0.1:8000/auditoria?cliente=48037"
```

Secretos fuera del archivo: apaga el BNG y el servidor, y levántalos con `ABNG_SECRETO_BNG_NORTE_1=otro-secreto-largo-1234` en las dos terminales (en PowerShell, `$env:ABNG_SECRETO_BNG_NORTE_1="otro-secreto-largo-1234"`); si solo uno lo tiene, el servidor descarta todo lo de ese BNG.

**Qué observar:** en la flota de práctica, dos BNG comparten secreto, dos no exigen `Message-Authenticator`, uno tiene un secreto de 8 caracteres y tres aceptan CoA desde redes que no son el servicio de órdenes. Sin firma, el servidor escribe `pedido sin Message-Authenticator: descartado (se exige por Blast-RADIUS)`; con el secreto de otro BNG, `Message-Authenticator inválido`. La auditoría muestra cada orden con su sistema (`bss-cobranza`, `portal-pagos`, `herramienta-soporte`), su usuario y el estado antes y después: el último corte de Marcos vino de una herramienta de soporte, no del BSS.

### Capítulo 15. Probar sin clientes reales

**Práctica:** escribir pruebas de corte, reconexión y cambio de plan, y buscar el punto de quiebre del servidor.

```
python -m pytest -q
python -m pytest tests/test_contrato_marcas.py -v
python -m pytest soluciones/cap15 -q
python -m soluciones.cap15.buscar_quiebre --desde 50 --p95 100
```

**Qué observar:** las pruebas no necesitan nada levantado: cada una arranca en el mismo proceso el servidor RADIUS y el BNG simulado en puertos libres, con una base temporal. Las de contrato comprueban que todo lo que el servidor manda a cada marca está en lo que esa marca entiende (`bng_simulado/marcas.py`); si alguien agrega un atributo a la traducción de la marca Y que el BNG Y no conoce, fallan antes de que un cliente se quede sin servicio. En `soluciones/cap15` cada prueba mira la base, la sesión en el BNG y lo que respondería RADIUS; la cuarta falla a propósito (`xfail`). `buscar_quiebre` sube 1,5 veces por escalón hasta que el p95 pasa de 100 ms o se pierde más del 1 %.

### Capítulo 16. Operar y elegir

**Práctica:** el tablero de un día y la pantalla de soporte.

```
python -m soluciones.cap16.tablero --minutos 30
python -m bng_simulado.control reiniciar --sin-accounting-on
python -m herramientas.cargar --rps 200 --desconocidas 0.3 --duracion 10
python -m soluciones.cap16.tablero --minutos 5
python -m soluciones.cap16.tablero --cliente 48211
curl http://127.0.0.1:8000/clientes/48211
curl http://127.0.0.1:8000/metricas
```

**Qué observar:** por minuto, autenticaciones, rechazos por motivo, p95 y contabilidad, leídos de `registros/radius-1.jsonl`; el minuto de la prueba con líneas desconocidas aparece marcado `<-- algo cambió aquí`, con el motivo `línea o usuario desconocido`. El reinicio sin Accounting-On deja sesiones fantasma (las métricas del servicio de órdenes las cuentan como vivas hasta que la reconciliación o `fantasmas --cerrar` las limpian). `--cliente` sigue a un cliente pedido por pedido, y `GET /clientes/48211` pone lado a lado su ficha, lo que respondería RADIUS, su sesión y sus últimas órdenes y auditoría: la pantalla de soporte.

## Problemas comunes

- **`Address already in use` o `[WinError 10048]`**: ya hay algo en ese puerto (¿quedó abierta otra terminal con la misma pieza?). Ciérrala, o usa otros puertos (`--auth`, `--coa`, `--netconf`, `--control`).
- **radclient dice «no respondió»**: el servidor no está levantado, o el secreto no es el de ese BNG (el servidor descarta en silencio lo que no puede verificar), o falta `Message-Authenticator` (`--sin-ma`).
- **`no hay suscriptores.db`**: corre `python -m radius_servidor init` en la carpeta del proyecto.
- **Windows**: los programas usan el bucle de asyncio «selector» y desactivan `SIO_UDP_CONNRESET`; sin eso, Windows puede dejar sordo un servidor UDP después de un «puerto inalcanzable». Si escribes tu propio cliente UDP y se queda sin respuesta, liga el socket a `127.0.0.1` (ver `comun/radius.py`).
- **Empezar de cero**: apaga todo, `python -m radius_servidor init --borrar`, y borra `registros/` y `config_bng/salida/` si quieres.
