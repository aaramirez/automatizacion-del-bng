---
titulo: "Operar y elegir: telemetría de sesiones y plataformas del mercado"
curso: "Automatizar el BNG: RADIUS, políticas y configuración como código"
posicion: "Capítulo 16 de 16"
url: https://aaramirez.github.io/automatizacion-del-bng/16-operar-y-elegir.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
---

# Operar y elegir: telemetría de sesiones y plataformas del mercado

*Un sistema de políticas que funciona hoy puede estar fallando en silencio mañana: un CoA que no llega, una cola que se atrasa, un plan que nadie creó en un BNG. Este capítulo cierra el curso con los números que dicen si el sistema está sano, los registros que permiten seguir a un cliente de la orden a la sesión, la pantalla que ayuda a soporte y la decisión de construir o comprar.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/automatizacion-del-bng/16-operar-y-elegir.html.

Un martes a las once y veinte, Lucía atiende la tercera llamada parecida de la mañana. Un cliente pagó su factura atrasada hace una hora, el BSS dice que está al día y el cliente sigue viendo el portal de pago. Lucía reinicia el router a distancia, como dice su guion, y nada. A las once y media son siete llamadas. A las doce, Rodrigo, de guardia en el NOC, recibe el aviso de atención y abre el tablero del sistema de políticas: los CoA de reconexión fallan desde las once, todos con el mismo código, y la cola de contabilidad lleva una hora sin vaciarse.

El sistema que se construyó a lo largo de este curso no se cayó: el servidor RADIUS contestaba, el servicio de órdenes recibía órdenes y los BNG navegaban. Pero estaba fallando, y los primeros en enterarse fueron los clientes. Este último capítulo trata de cómo se opera algo así: qué números mirar, cómo seguir a un cliente por todos los sistemas, qué pantalla darle a soporte y, al final, la pregunta que Fibra Ejemplo tuvo que contestar antes de escribir una línea de código: ¿construir o comprar?

> **Imagínalo así.** Piensa en el tablero de un avión. El piloto no mira el motor: mira unos pocos instrumentos que le dicen, de un vistazo, si todo está bien, y una alarma que suena antes de que el problema sea grave. Cuando algo falla, la caja negra registró cada evento con la hora exacta, para reconstruir qué pasó. Y en tierra, el mecánico tiene una pantalla que muestra lado a lado lo que el avión dice de sí mismo y lo que debería decir. Un sistema de políticas necesita las tres cosas: el tablero, la caja negra y la pantalla del mecánico.

## La telemetría del software

La **telemetría** (*telemetry*) es la medición automática y continua de un sistema, enviada a un lugar donde se guarda y se mira. El curso «NMS» se ocupa de la telemetría de la red, la de los equipos y los enlaces, y el curso «BNG» presenta en [Operar el BNG](https://aaramirez.github.io/bng/11-operar-el-bng.html) los indicadores del propio BNG, como las sesiones activas o el uso de los pools. Aquí se mide otra cosa: el software que construyó Fibra Ejemplo, el servidor RADIUS y el servicio de órdenes. Ningún equipo de red sabe si un CoA salió de la cola o si la base de suscriptores tarda; eso solo lo puede contar el propio programa.

### Las señales doradas, en RADIUS

Una guía muy usada para elegir qué medir son las **cuatro señales doradas** (*four golden signals*) que propone el libro de **SRE** (*Site Reliability Engineering*, ingeniería de confiabilidad de sitios) de Google: latencia, tráfico, errores y saturación. En el sistema de políticas se traducen así:

| Señal | En el servidor RADIUS | En el servicio de órdenes |
|---|---|---|
| **Tráfico** | Autenticaciones y registros de contabilidad por segundo, por BNG | Órdenes por minuto, por tipo (cortar, reconectar, cambiar de plan) y por origen |
| **Errores** | Rechazos por motivo (línea desconocida, cliente dado de baja, plan inexistente) y pedidos descartados (sin firma, secreto equivocado, demasiado viejos) | CoA fallidos por `Error-Cause` (sesión no encontrada, atributo no soportado, sin respuesta) y órdenes que quedaron para la reconciliación |
| **Latencia** | p50, p95 y p99 del tiempo de respuesta, y de las consultas a la base | Tiempo desde que llega la orden hasta el CoA-ACK |
| **Saturación** | Pedidos en la fila, conexiones del grupo en uso, registros esperando en la cola de contabilidad | Órdenes en la cola, reintentos pendientes |

A esas cuatro se suman dos números propios de este sistema. Las **sesiones vivas**, la tabla que el capítulo [Contabilidad y registros](https://aaramirez.github.io/automatizacion-del-bng/09-contabilidad-y-registros.html) arma con los registros de contabilidad, comparadas con las sesiones que cuenta el propio BNG: si se separan, la tabla miente y los CoA van a apuntar mal. Y los **pedidos sin firma por BNG**, el contador del capítulo [Seguridad](https://aaramirez.github.io/automatizacion-del-bng/14-seguridad.html), que debe valer cero.

### Cómo se miden

Cada número es una **métrica** (*metric*): un nombre, unas etiquetas y un valor que cambia con el tiempo. El programa mantiene contadores en memoria (por ejemplo, `radius_rechazos_total` con las etiquetas `bng="BNG-NORTE-1"` y `motivo="linea_desconocida"`) y los expone en una dirección web que un sistema de monitoreo lee cada pocos segundos. **Prometheus** es el ejemplo del mercado más usado para eso, y **Grafana**, para dibujar los tableros; los dos son de código abierto. Las etiquetas tienen una regla de oro: se etiqueta por BNG, por motivo o por tipo de orden, nunca por cliente. Cien mil clientes serían cien mil series, y el sistema de monitoreo se ahoga.

*Diagrama: **De dónde sale la telemetría del software.** A la izquierda, los programas del curso: `radius-1`, `radius-2` y el servicio de órdenes; cada uno expone sus métricas y escribe sus registros estructurados. En el medio, dos caminos: las métricas, que el sistema de monitoreo lee cada 15 segundos, y los registros, que viajan a un sistema de registros donde se buscan por campo. A la derecha, lo que sale de ahí: el tablero del sistema de políticas, las alarmas que llegan a la guardia y la pantalla de soporte. Abajo, en un recuadro punteado, lo que es del curso «NMS»: la telemetría de los BNG, las OLT y los enlaces, que llega por su propio camino y se junta con esta en el NOC.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/16-operar-y-elegir.html#16-diagrama-1))

Las métricas no sirven si nadie las mira, y nadie mira un tablero toda la noche. Por eso algunas se convierten en **alarmas** (*alerts*) con un umbral: la latencia p95 de RADIUS por encima de 100 milisegundos durante cinco minutos, más del 2 % de CoA fallidos en diez minutos, la cola de contabilidad con más de diez minutos de atraso, o cualquier pedido sin firma. Cuántas alarmas, con qué umbrales y a quién se le avisa es trabajo compartido con el NOC; juntar las alarmas del software con las de la red para encontrar una sola causa es del curso «NMS».

Mira un día entero de Las Acacias y encuentra la hora en que algo empezó a fallar.

> **Laboratorio interactivo: Tablero de un día**
>
> Un día de Fibra Ejemplo en ocho gráficas: autenticaciones, rechazos por motivo, latencia de RADIUS, órdenes, CoA fallidos, sesiones vivas frente a las del BNG, atraso de la cola de contabilidad y pedidos sin firma. Mueve el cursor por las horas, mira los valores de cada momento y encuentra cuándo empezó el problema de la mañana y cuál fue la primera señal. Después elige la causa.
>
> Un día de ejemplo, en pasos de diez minutos. Las líneas punteadas rojas son los umbrales de alarma.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/16-operar-y-elegir.html#16-lab-1

## Registros estructurados: seguir a un cliente desde la orden hasta la sesión

Las métricas dicen que algo anda mal; los registros dicen qué y a quién. Un **registro** (*log*) es una línea que el programa escribe cada vez que pasa algo. Escrito como texto libre («Se mandó el CoA al BNG para el cliente»), sirve a una persona que lo lee de a uno y no sirve para buscar entre millones. Por eso se escriben **registros estructurados** (*structured logs*): cada línea es un objeto con campos fijos, casi siempre en **JSON** (*JavaScript Object Notation*, notación de objetos de JavaScript), que un sistema de registros puede indexar y filtrar.

Así se vería, en el servicio de órdenes, la línea que registra el CoA del cambio de plan de Ana Torres, la vecina de Elena en la casa 52, cuya orden siguió el capítulo [CoA y Disconnect desde el código](https://aaramirez.github.io/automatizacion-del-bng/07-coa-desde-el-codigo.html):

```
{"hora": "2026-11-27T20:41:12.318-04:00", "servicio": "ordenes", "evento": "coa_ack",
 "orden": "OS-80460", "correlacion": "c-2e81f4", "linea": "OLT-NORTE-1 xpon 0/5/0:26",
 "bng": "BNG-NORTE-1", "acct_session_id": "N1-000143", "politica": "PLAN-500",
 "intentos": 1, "ms": 38}
```

Los campos que importan son los que se repiten en todos los sistemas: la **orden** (`OS-80460`, la del cambio de plan de Ana), el **identificador de correlación** del capítulo [Seguridad](https://aaramirez.github.io/automatizacion-del-bng/14-seguridad.html), la **línea** del cliente y el **`Acct-Session-Id`** de su sesión. Con esos cuatro, una sola búsqueda junta lo que pasó en el BSS, en el servicio de órdenes, en el servidor RADIUS y en el BNG. Esa búsqueda es lo que hace soporte cuando un cliente dice «pedí 500 megas y sigo con 200».

*Diagrama: **Seguir la orden `OS-80460` por todos los sistemas.** Cinco participantes: el BSS, el servicio de órdenes, el servidor RADIUS, `BNG-NORTE-1` y el sistema de registros a la derecha; el tiempo corre hacia abajo. ① El BSS manda el cambio de plan de Ana y registra `orden=OS-80460`. ② El servicio de órdenes actualiza la base y registra la misma orden con la línea `0/5/0:26`. ③ Manda el CoA con `PLAN-500` y ④ registra el CoA-ACK con el `Acct-Session-Id` `N1-000143`. ⑤ El siguiente aviso intermedio de contabilidad llega al servidor RADIUS con ese mismo `Acct-Session-Id` y la nota `Class` con el plan nuevo. Cada registro viaja al sistema de registros, donde una búsqueda por `OS-80460` o por la línea los muestra todos en orden.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/16-operar-y-elegir.html#16-diagrama-2))

Tres cuidados hacen que los registros sirvan. Todos los sistemas escriben la **hora con zona horaria** y sincronizada, o el orden de los eventos miente. Ningún registro lleva la clave PPPoE ni un secreto, como pide el capítulo [Seguridad](https://aaramirez.github.io/automatizacion-del-bng/14-seguridad.html). Y se registra cada decisión con su motivo: un rechazo dice por qué se rechazó, un CoA dice cuántos intentos hizo, una orden descartada dice por qué se descartó. Un registro que solo dice «error» obliga a adivinar.

Para seguir un pedido a través de varios servicios con más detalle, como cuánto tardó cada paso, existen las **trazas distribuidas** (*distributed traces*). **OpenTelemetry** es el estándar abierto que junta métricas, registros y trazas, y es una buena base si el sistema crece.

### Práctica (en la terminal): Sigue una orden por la auditoría, la pantalla de soporte y las métricas del proyecto

Vas a levantar el servidor RADIUS, el BNG simulado y el servicio de órdenes del código de ejemplo, mandar el cambio de plan de Elena (cliente 48211) y seguirlo por las consultas que trae el servicio: la orden, la auditoría, la pantalla de soporte y las métricas. Todo corre en `127.0.0.1`. Necesitas el proyecto instalado con su entorno virtual; usa una terminal para cada programa que queda corriendo y una cuarta para los comandos.

```
# Windows (PowerShell)
python -m radius_servidor --auth 1812 --acct 1813
python -m bng_simulado --nombre BNG-NORTE-1 --marca X --secreto secreto-norte-1 --coa 3799 --netconf 8302
uvicorn servicio_ordenes.api:app --port 8000
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/ordenes -Headers @{"Idempotency-Key"="bss-OS-80455"} -ContentType "application/json" -Body '{"orden": "OS-80455", "tipo": "cambiar-plan", "cliente": 48211, "plan": "PLAN-500"}'
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/ordenes -Headers @{"Idempotency-Key"="bss-OS-80455"} -ContentType "application/json" -Body '{"orden": "OS-80455", "tipo": "cambiar-plan", "cliente": 48211, "plan": "PLAN-500"}'
Invoke-RestMethod http://127.0.0.1:8000/ordenes/bss-OS-80455 | ConvertTo-Json -Depth 5
Invoke-RestMethod "http://127.0.0.1:8000/auditoria?orden=OS-80455" | ConvertTo-Json -Depth 5
Invoke-RestMethod http://127.0.0.1:8000/clientes/48211 | ConvertTo-Json -Depth 5
Invoke-RestMethod http://127.0.0.1:8000/metricas | ConvertTo-Json -Depth 5
python -m soluciones.cap16.tablero --minutos 30
python -m soluciones.cap16.tablero --cliente 48211

# macOS y Linux
python -m radius_servidor --auth 1812 --acct 1813
python -m bng_simulado --nombre BNG-NORTE-1 --marca X --secreto secreto-norte-1 --coa 3799 --netconf 8302
uvicorn servicio_ordenes.api:app --port 8000
curl -s -X POST http://127.0.0.1:8000/ordenes -H "Idempotency-Key: bss-OS-80455" -H "Content-Type: application/json" -d '{"orden": "OS-80455", "tipo": "cambiar-plan", "cliente": 48211, "plan": "PLAN-500"}'
curl -s -i -X POST http://127.0.0.1:8000/ordenes -H "Idempotency-Key: bss-OS-80455" -H "Content-Type: application/json" -d '{"orden": "OS-80455", "tipo": "cambiar-plan", "cliente": 48211, "plan": "PLAN-500"}'
curl -s http://127.0.0.1:8000/ordenes/bss-OS-80455
curl -s "http://127.0.0.1:8000/auditoria?orden=OS-80455"
curl -s http://127.0.0.1:8000/clientes/48211
curl -s http://127.0.0.1:8000/metricas
python -m soluciones.cap16.tablero --minutos 30
python -m soluciones.cap16.tablero --cliente 48211
```

1. Levanta los tres programas, en ese orden, cada uno en su terminal. El BNG simulado abre las sesiones de Las Acacias contra el servidor RADIUS al arrancar.
2. Manda la orden de cambio de plan de Elena y mira la respuesta del servicio. Mándala otra vez con la misma clave de idempotencia y compara (en macOS y Linux, `-i` muestra los encabezados de la respuesta).
3. Consulta la orden por su clave de idempotencia (`bss-OS-80455`) y su auditoría por el número de orden: quién la pidió, qué cambió en la base y en qué terminó el CoA. Busca también `OS-80455` en la terminal del servicio y, en la del BNG simulado, la sesión de Elena (`N1-…`) que nombra la línea `[trabajador]`.
4. Abre la pantalla de soporte de Elena (`/clientes/48211`): la ficha de la base, lo que respondería RADIUS, sus sesiones vivas y sus órdenes, lado a lado. Mira también `/metricas`.
5. Corre el tablero del proyecto: lee los registros estructurados del servidor RADIUS, que están en `registros/radius-1.jsonl` (una línea JSON por pedido), y muestra minuto a minuto autenticaciones, rechazos por motivo y latencia p95. Con `--cliente 48211` sigue a Elena pedido por pedido.

**Qué observar:** que la misma orden aparece en la auditoría y en la terminal del servicio, y que la sesión de Elena es el hilo que une la orden con el BNG: el servicio escribe `CoA PLAN-500 a N1-…` y el BNG, `CoA-ACK sesión N1-… (Elena Paredes): PLAN-200 -> PLAN-500 sin cortar la sesión`. El BNG nunca ve el número de orden; solo la sesión. La segunda vez, el servicio reconoce la clave, devuelve la misma respuesta y no manda otro CoA: es la idempotencia del capítulo [El servicio de órdenes](https://aaramirez.github.io/automatizacion-del-bng/08-el-servicio-de-ordenes.html), vista desde afuera. La pantalla de soporte del proyecto es un JSON, no una pantalla bonita, pero tiene las mismas tres partes que la de esta sección. Las métricas cuentan por estado y por BNG, nunca por cliente; lo de cada cliente está en los registros, que es justo lo que lee el tablero con `--cliente`.

## La pantalla de soporte: BSS, RADIUS y BNG lado a lado

El caso más difícil para atención es el que el curso «BNG» llama **«conecta pero no navega»**: el router muestra que está conectado y el cliente no puede usar Internet. Muchas veces la causa no está en la red sino en una diferencia entre sistemas: el BSS dice una cosa, la base de RADIUS otra y la sesión en el BNG una tercera. El cliente que pagó y sigue en el portal es el ejemplo de siempre.

La herramienta que resuelve eso es una **pantalla de soporte** que muestra, para una línea, tres columnas lado a lado:

- **Lo que dice el BSS:** el estado de la cuenta, el plan contratado y la última orden enviada, con su hora.
- **Lo que respondería RADIUS ahora:** el estado y el plan en la base de suscriptores y el Access-Accept que el servidor armaría si el BNG preguntara en este momento. El servidor puede calcularlo sin mandar nada, con un modo de «simular respuesta».
- **Lo que hay en el BNG:** si hay una sesión, en qué BNG, con qué dirección, qué política tiene aplicada y desde cuándo, tal como lo cuenta la tabla de sesiones vivas, y si hace falta, consultado al BNG en el momento.

Debajo, la pantalla marca en color cada diferencia y propone la acción: «el BSS dice al día, RADIUS dice suspendido: falta aplicar la reconexión `OS-…`, reintentar»; «RADIUS dice `PLAN-500`, el BNG tiene `PLAN-200`: el CoA no llegó, reenviar»; «no hay sesión: el problema está antes, en la OLT o en el equipo de la casa». Los botones de acción no mandan un CoA desde la pantalla: crean una orden en el servicio de órdenes, con el usuario de quien la pidió, y queda en la auditoría.

*Diagrama: **La pantalla de soporte para la línea `0/5/2:7`, la de Raquel Montes (capítulo «Seguridad»).** Tres columnas: BSS (cuenta al día desde las 7:40, «Hogar 200», última orden `OS-81944` de corte a las 8:02), RADIUS (suspendido, política `SUSPENDIDO`, el Access-Accept del portal que armaría) y BNG (`BNG-NORTE-1`, `100.64.12.57`, política `SUSPENDIDO`, sesión abierta hace dos días). La fila del estado está marcada: el BSS y RADIUS no coinciden. Debajo, el diagnóstico («la cuenta está al día pero no hay una orden de reconexión: el corte `OS-81944` salió de un lote armado antes del pago») y dos botones que crean órdenes: «Reconectar» y «Ver la auditoría de la línea».* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/16-operar-y-elegir.html#16-diagrama-3))

Esa pantalla no reemplaza al diagnóstico de la red ni al del equipo de la casa: si las tres columnas coinciden y el cliente igual no navega, el problema está en otro lado, y el curso «BNG» sigue el árbol desde ahí. Lo que hace es contestar en diez segundos la pregunta que antes llevaba una escalada al NOC: ¿los sistemas están de acuerdo sobre este cliente?

## Construir o comprar

Todo este curso supuso que Fibra Ejemplo construye su propio sistema de políticas. No es la única opción, y no siempre es la mejor. Antes de empezar, el equipo comparó tres caminos.

**FreeRADIUS con un servicio propio.** El servidor RADIUS es FreeRADIUS, el de código abierto que el capítulo [FreeRADIUS por dentro](https://aaramirez.github.io/automatizacion-del-bng/06-freeradius-por-dentro.html) usa como ejemplo, y lo que es propio del operador (la traducción a cada marca, la máquina de estados, el servicio de órdenes, la reconciliación) es código propio, conectado por SQL, por su módulo REST o por su módulo de Python. Se paga en personas, no en licencias. Da control total y obliga a tener un equipo que lo mantenga.

**FreeRADIUS con una interfaz como daloRADIUS.** **daloRADIUS** es una aplicación web de código abierto, escrita en PHP, que administra los usuarios, los grupos, la contabilidad y algunos reportes de FreeRADIUS directamente sobre su base de datos. Es un ejemplo público de lo que se puede tener rápido y sin programar: altas y bajas a mano, planes como grupos y consultas de consumo. Le falta lo que hace grande el problema de un operador: la integración con el BSS, el CoA automático con reintentos, la idempotencia, las varias marcas de BNG y la operación a escala.

**Una plataforma comercial.** Hay servidores RADIUS comerciales, como Radiator, y **plataformas de gestión de proveedores de Internet** que traen RADIUS, facturación, portal de clientes, inventario y conexión con los equipos de red, como Splynx entre muchas otras, además de las plataformas de gestión de suscriptores que venden los grandes fabricantes de redes. Se paga en licencias, por cliente o por año, y se gana tiempo. El costo escondido es la integración: cada plataforma trae su modelo de datos y su manera de hacer las cosas, y el operador se adapta a ella o paga por adaptarla.

No hay una respuesta única, pero sí preguntas que ordenan la decisión:

- **¿Cuántos clientes y cuántas marcas de BNG?** Con pocos clientes y una sola marca, una plataforma o FreeRADIUS con una interfaz alcanzan de sobra. Con cien mil clientes y dos o tres marcas, la capa de traducción y la operación a escala son trabajo propio en cualquier caso.
- **¿Hay un BSS que ya existe?** Si el operador ya tiene su facturación, una plataforma que trae la suya duplica funciones y datos. Si no la tiene, una plataforma completa puede ser justo lo que falta.
- **¿Hay un equipo para mantenerlo?** Un sistema propio sin al menos dos personas que lo conozcan es un riesgo: la noche en que vuelve la luz, alguien tiene que entenderlo.
- **¿Qué pasa el día que hay que salir?** Con código propio y FreeRADIUS, los datos y la lógica son del operador. Con una plataforma, conviene saber antes cómo se exportan los clientes, los planes y la historia.

> **Laboratorio interactivo: Construir o comprar**
>
> Mueve el número de clientes, de marcas de BNG y de desarrolladores disponibles, y marca si el operador ya tiene un BSS. Mira cómo cambia, para cada camino (FreeRADIUS con servicio propio, FreeRADIUS con daloRADIUS y una plataforma comercial), qué tan bien cubre lo que hace falta, el esfuerzo que pide y los riesgos que trae.
>
> Un modelo de juguete para ordenar la discusión, no para decidir: los puntajes salen de reglas simples (cuánto cubre cada camino lo que el operador necesita y cuánto esfuerzo pide con el equipo que tiene). Las plataformas comerciales varían mucho entre sí.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/16-operar-y-elegir.html#16-lab-2

### Práctica (en la terminal): Mira las tablas que comparten FreeRADIUS y daloRADIUS

Vas a leer el esquema SQL público de FreeRADIUS, el que usan tanto su módulo SQL como daloRADIUS, y la lista de funciones de daloRADIUS en su repositorio. Solo descargas a tu pantalla dos archivos públicos.

```
# Windows (PowerShell)
curl.exe -s https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/raddb/mods-config/sql/main/mysql/schema.sql -o schema.sql
Select-String -Path schema.sql -Pattern "CREATE TABLE"
Select-String -Path schema.sql -Pattern "acctsessionid|nasportid|framedipaddress|acctinputoctets|acctterminatecause"
curl.exe -s https://raw.githubusercontent.com/lirantal/daloradius/master/README.md -o daloradius.md
Select-String -Path daloradius.md -Pattern "^#+ " | Select-Object -First 30

# macOS y Linux
curl -s https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/raddb/mods-config/sql/main/mysql/schema.sql -o schema.sql
grep -n "CREATE TABLE" schema.sql
grep -n -E "acctsessionid|nasportid|framedipaddress|acctinputoctets|acctterminatecause" schema.sql
curl -s https://raw.githubusercontent.com/lirantal/daloradius/master/README.md -o daloradius.md
grep -n -E "^#+ " daloradius.md | head -30
```

1. Mira la lista de tablas: `radcheck` y `radreply` (por usuario), `radgroupcheck`, `radgroupreply` y `radusergroup` (los grupos, que es donde viven los planes), `radacct` (la contabilidad), `radpostauth` (el resultado de cada autenticación) y `nas` (los BNG y sus secretos).
2. En `radacct`, ubica las columnas que guardan el identificador de la sesión, la línea del cliente, la dirección IP, los bytes recibidos y el motivo de cierre.
3. En el README de daloRADIUS, recorre los títulos de la lista de funciones: gestión de usuarios, planes, contabilidad, reportes y facturación.
4. Compara esa lista con lo que hace el servicio de órdenes del curso y anota lo que falta.

**Qué observar:** que la tabla `nas` guarda el secreto de cada BNG en la misma base que los clientes, lo que el capítulo [Seguridad](https://aaramirez.github.io/automatizacion-del-bng/14-seguridad.html) pide evitar con una bóveda. Que `radacct` tiene casi lo mismo que la tabla de sesiones vivas del curso, y que la línea del cliente cabe en `nasportid`. Y que daloRADIUS administra bien usuarios, grupos y consumo, pero no aparece nada sobre recibir órdenes de un BSS, mandar CoA con reintentos o traducir planes a varias marcas de BNG: esa es la parte que, en cualquier camino, un operador termina construyendo o pagando.

## Cómo encaja con los vecinos

El sistema de políticas no está solo. En Fibra Ejemplo, un alta toca cuatro sistemas, y el orden lo fija el OSS, como cuenta el curso [OSS](https://aaramirez.github.io/oss/temario.html): **primero la OLT; después, a la vez, el RADIUS y el ACS; al final, la verificación.**

- **El gestor de OLT** autoriza la ONT en su puerto y le aplica el perfil de la OLT; es el tema del curso [Gestores de OLT](https://aaramirez.github.io/gestores-de-olt/temario.html), que en su capítulo [ACS, RADIUS y BNG](https://aaramirez.github.io/gestores-de-olt/13-acs-radius-y-bng.html) cuenta esta misma coordinación desde su lado. Cuando el gestor reemplaza una ONT, la línea del cliente puede cambiar, y el servicio de órdenes tiene que enterarse para que RADIUS reconozca la línea nueva.
- **El ACS** configura el equipo de la casa: el Wi-Fi, la telefonía, el firmware. Es del curso [Gestión remota de equipos](https://aaramirez.github.io/gestion-remota-de-equipos/temario.html). Para el servidor RADIUS, el equipo de la casa es una línea; para el ACS, es un número de serie. El OSS sabe que son el mismo cliente.
- **El OSS** es dueño del inventario: qué línea es de qué cliente, en qué puerto y con qué ONT. La base de RADIUS es una copia operativa de esa relación, que se reconstruye desde el OSS y el BSS, como en el capítulo [El modelo de datos del suscriptor](https://aaramirez.github.io/automatizacion-del-bng/05-el-modelo-del-suscriptor.html).
- **El BSS** es dueño del estado de la cuenta y de las órdenes del negocio; facturar es del curso [BSS](https://aaramirez.github.io/bss/temario.html). El servicio de órdenes es su brazo en la red.
- **El NMS** vigila los equipos y los enlaces, y recibe las alarmas de este sistema para juntarlas con las de la red: es del curso [NMS](https://aaramirez.github.io/nms/temario.html).

*Diagrama: **El sistema de políticas y sus vecinos.** En el centro, el servicio de órdenes, la base de suscriptores y los servidores RADIUS, con el repositorio de configuración de los BNG al lado. Arriba, el BSS (estado de la cuenta y órdenes) y el OSS (inventario y orquestación del alta). A los costados, el gestor de OLT y el ACS, que reciben su parte del alta desde el OSS. Abajo, los BNG, la OLT y la casa. A la derecha, el NMS, que recibe las alarmas de todos. Las flechas numeradas muestran el alta de una casa: ① el OSS pide la ONT al gestor de OLT; ② a la vez, la línea y el plan al servicio de órdenes y la configuración del equipo al ACS; ③ la verificación: la sesión aparece en la tabla de sesiones vivas.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/16-operar-y-elegir.html#16-diagrama-4))

## El plan de trabajo para Fibra Ejemplo

Con todo el curso a la vista, ¿qué se construye primero? Ramiro y Noelia lo ordenaron por una regla simple: **primero lo que toca a los clientes todos los días, después lo que cambia pocas veces, y la operación desde el primer día.**

| Etapa | Qué se construye | Por qué en este orden |
|---|---|---|
| 1 | Servidor RADIUS con la base de suscriptores como copia del BSS, la traducción a la marca X y la reconciliación nocturna | Sin esto no entra nadie; la reconciliación protege desde el primer día contra las diferencias con el BSS |
| 2 | Servicio de órdenes: corte, reconexión y cambio de plan con CoA, idempotencia, reintentos y auditoría | Es lo que hoy se hace a mano cientos de veces por mes, y donde más se equivoca la gente |
| 3 | Contabilidad en cola, tabla de sesiones vivas y entrega del consumo al BSS | El servicio de órdenes necesita saber dónde está cada sesión; finanzas, cuánto se consumió |
| 4 | Telemetría, registros estructurados, alarmas y la pantalla de soporte | En realidad empieza en la etapa 1; aquí se completa para que soporte y el NOC lo usen solos |
| 5 | La configuración de los BNG como código: plantillas, diff y revisión; después, NETCONF con commit confirmado | La configuración cambia pocas veces al año: puede esperar a que lo diario esté sano |
| 6 | La marca Y, pruebas de carga periódicas, rotación automática de secretos y RadSec donde haga falta | Cuando la base está firme, se suman marcas y se endurece |

Las pruebas no son una etapa: cada etapa se entrega con las suyas, y la población de Las Acacias del capítulo [Probar sin clientes reales](https://aaramirez.github.io/automatizacion-del-bng/15-probar-sin-clientes.html) existe desde la primera semana.

> **Un caso real.** Un operador FTTH de la región compró una plataforma de gestión de proveedores de Internet con RADIUS, facturación y portal incluidos, y en seis meses tenía a todos sus clientes adentro. A los dos años, con el triple de clientes y una segunda marca de BNG, la plataforma se había convertido en el cuello de botella: los cambios de plan masivos tardaban horas, el CoA de la marca nueva no estaba soportado y la facturación había quedado duplicada con un BSS que el operador había comprado después. La salida no fue tirar todo. Mantuvo la plataforma para el portal y la facturación de un segmento, pasó la autenticación a FreeRADIUS con un servicio propio de órdenes y una capa de traducción por marca, y conectó los dos mundos por una API. La lección que sacó: la pregunta de construir o comprar no se contesta una vez, se vuelve a hacer cada vez que el operador crece.

Volvamos al martes de Lucía. El tablero mostró que a las diez y cuarenta, el proceso que vacía la cola de contabilidad se detuvo después de un despliegue. Desde entonces, la tabla de sesiones vivas no se actualizó: los clientes que habían vuelto a conectarse en la mañana tenían sesiones nuevas que el servicio de órdenes no conocía, y sus CoA de reconexión apuntaban a sesiones viejas y volvían con NAK, sesión no encontrada. Rodrigo reinició el proceso, la cola se vació en cuatro minutos, la reconciliación reenvió las reconexiones pendientes y a las doce y diez los siete clientes navegaban. Esa tarde se agregó una alarma más: atraso de la cola de contabilidad mayor a cinco minutos.

La regla con la que cierra este capítulo, y el curso: **un sistema de políticas se opera con sus propios números; si no se ve, el primero en enterarse es el cliente.**

### Pruébate

- **¿Cuáles son las cuatro señales doradas y cómo se ve la de errores en el servicio de órdenes?**
  Respuesta: Tráfico, errores, latencia y saturación. En el servicio de órdenes, los errores son los CoA fallidos separados por `Error-Cause` y las órdenes que quedaron para la reconciliación.
- **¿Por qué las métricas se etiquetan por BNG o por motivo y nunca por cliente?**
  Respuesta: Porque cada combinación de etiquetas es una serie distinta: etiquetar por cliente crearía cien mil series y ahogaría al sistema de monitoreo. Lo de cada cliente va en los registros.
- **¿Qué cuatro campos de un registro estructurado permiten seguir a un cliente por todos los sistemas?**
  Respuesta: El número de orden, el identificador de correlación, la línea del cliente y el `Acct-Session-Id` de su sesión.
- **¿Qué tres columnas muestra la pantalla de soporte y para qué?**
  Respuesta: Lo que dice el BSS, lo que respondería RADIUS ahora y lo que hay en el BNG, para ver de un vistazo si los sistemas están de acuerdo sobre un cliente y qué orden falta.
- **¿Qué le falta a una interfaz como daloRADIUS para el problema de un operador grande?**
  Respuesta: La integración con el BSS, el CoA automático con reintentos e idempotencia, la traducción a varias marcas de BNG y la operación a escala.
- **En el alta de una casa, ¿en qué orden actúan la OLT, RADIUS y el ACS?**
  Respuesta: Primero la OLT; después, a la vez, RADIUS y el ACS; al final, la verificación.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué son los SLO y los presupuestos de error, y cómo ayudan a decidir cuándo frenar los cambios en un sistema?
   Pista: busca «SLO error budget».
2. ¿Qué es un histograma en un sistema de métricas como Prometheus y cómo se calcula un percentil p95 a partir de él?
   Pista: busca «Prometheus histogram_quantile».
3. ¿Qué es el costo total de propiedad (TCO) y qué costos escondidos suele omitir una comparación entre construir y comprar software?
   Pista: busca «build vs buy total cost of ownership software».
4. ¿Qué es un manual de respuesta (*runbook*) y qué debería decir el de una alarma de CoA fallidos?
   Pista: busca «runbook alert example».
5. ¿Qué es una postmortem sin culpables y por qué muchos equipos escriben una después de cada incidente?
   Pista: busca «blameless postmortem».

### Para saber más

- [Monitoring Distributed Systems, del libro de SRE de Google (inglés)](https://sre.google/sre-book/monitoring-distributed-systems/) · lectura (las cuatro señales doradas)
- [Prometheus: buenas prácticas para nombrar métricas y etiquetas (inglés)](https://prometheus.io/docs/practices/naming/) · referencia
- [OpenTelemetry: métricas, registros y trazas (inglés)](https://opentelemetry.io/docs/concepts/signals/) · referencia
- [daloRADIUS en GitHub (inglés)](https://github.com/lirantal/daloradius) · herramienta
- [Operar el BNG, del curso BNG](https://aaramirez.github.io/bng/11-operar-el-bng.html) · lectura («conecta pero no navega» y los indicadores del BNG)
