---
titulo: "Tabla de contenido"
curso: "Automatizar el BNG: RADIUS, políticas y configuración como código"
url: https://aaramirez.github.io/automatizacion-del-bng/temario.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
---

# Tabla de contenido

*Los 16 capítulos con sus secciones y sus laboratorios.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/automatizacion-del-bng/temario.html.

## Parte 1 · El mapa

Qué cambia en un BNG y con qué frecuencia, y las piezas de software que se encargan de cada cosa.

### 01. Lo que cambia cada día y lo que cambia cada año

Por qué el BNG se gestiona distinto de la OLT: la configuración del equipo casi no se mueve, y lo que cambia por cliente vive en RADIUS y en la capa de políticas.

- El BNG en una línea: abre la sesión, pregunta a RADIUS, da la dirección y aplica la política (a fondo en «BNG: la puerta de banda ancha»)
- La analogía del hotel: el edificio se remodela una vez al año, pero las llaves de las habitaciones se programan cada día en la recepción
- Lo que cambia poco: pools, perfiles de velocidad, CGNAT, interfaces y redundancia
- Lo que cambia todos los días: altas, cortes, reconexiones, cambios de plan y portal cautivo
- El contraste con la OLT: por qué existen gestores que hablan con cada marca de OLT (en «Gestores de OLT») y en el BNG el trabajo diario está en otro lado
- Fibra Ejemplo y el barrio Las Acacias: 512 casas, dos planes y un BNG en espejo
- Lo que se construye en este curso: dos programas con ritmos distintos

**Laboratorios**

- ¿Equipo o sesión?: clasifica veinte cambios de un mes de Fibra Ejemplo (abrir un pool, cortar a un moroso, subir a 500 Mbps, activar CGNAT…) y mira qué sistema los ejecuta y cuántas veces al mes ocurre cada uno
- El reloj de cambios: mueve el número de clientes y mira cómo crecen los cambios por sesión frente a los cambios de configuración del BNG

**Lo que te llevas:** Lo que cambia por cliente no se escribe en la configuración del equipo: se decide en RADIUS y se aplica a la sesión.

### 02. El recorrido de una orden: del BSS a la sesión del cliente

La arquitectura completa: quién es dueño de cada dato, por dónde viaja una orden de corte y qué pieza de software la convierte en un cambio en la red.

- Las piezas: BSS, servicio de órdenes, base de suscriptores, servidor RADIUS, BNG y repositorio de configuración
- Quién es dueño de qué dato: el estado de la cuenta en el BSS (curso «BSS»), el inventario en el OSS (curso «OSS») y la copia operativa en RADIUS
- El camino de ida: el BNG pregunta y RADIUS responde
- El camino de vuelta: el negocio ordena y el servicio empuja un CoA
- El camino lento: un cambio de plantilla que llega al BNG por el despliegue
- Sincrónico o por eventos: cuándo esperar la respuesta y cuándo encolar
- Lo que ya existe en el mercado: servidores RADIUS y plataformas de gestión de proveedores de Internet, como ejemplos

**Laboratorios**

- Sigue la orden: lanza un corte, una reconexión y un cambio de plan, y mira cada salto entre sistemas con el mensaje que lleva
- Quita una pieza: apaga la base de suscriptores, la cola o el BNG de respaldo, y mira qué orden se pierde y cuál solo se retrasa

**Lo que te llevas:** Cada dato tiene un solo dueño; los demás sistemas guardan copias que hay que poder reconstruir.

## Parte 2 · El servidor RADIUS

El programa que responde a cada BNG: lo que pide el BNG, los atributos de cada marca, el modelo de datos del suscriptor y un servidor real por dentro.

### 03. Un servidor RADIUS para el BNG en Python

El servidor mínimo que responde a un BNG de verdad: qué pide el BNG al abrir una sesión, qué espera de vuelta y cómo se arma eso con una biblioteca pública.

- El protocolo en una línea: el paquete, los atributos y el secreto compartido están a fondo en «RADIUS y AAA»; aquí, solo lo que pide un BNG
- El Access-Request típico de una sesión PPPoE o IPoE: usuario, `NAS-Port-Id`, `Calling-Station-Id`, la línea del cliente (Option 82 y `Agent-Circuit-Id`)
- Cómo reconocer al cliente: por usuario y clave, por la línea física o por la ONT
- El Access-Accept que espera el BNG: dirección o pool, plan de velocidad, VLAN y tiempo de sesión
- Un servidor en Python con una biblioteca pública como `pyrad`, conectado a la base de suscriptores
- Varios BNG, un servidor: un cliente RADIUS y un secreto por cada BNG
- Retransmisiones del BNG y respuestas repetidas: responder igual al mismo pedido

**Laboratorios**

- Responde como servidor RADIUS del operador: llega el pedido de una casa de Las Acacias; reconócela por su línea, decide aceptar o rechazar y mira qué atributos le devuelves al BNG
- Arma el Access-Accept del plan de 500 Mbps y míralo llegar a la sesión: cambia el plan, la VLAN o el pool y mira qué aplica el BNG

**Lo que te llevas:** El servidor RADIUS del operador traduce «esta línea es de este cliente con este plan» en los atributos que el BNG entiende.

### 04. Diccionarios y atributos de fabricante (VSA)

Cómo se describen los atributos, por qué cada marca de BNG trae los suyos y cómo escribir el plan una sola vez para todas.

- El diccionario: nombre, número y tipo de cada atributo
- Los atributos estándar que más se usan con un BNG: `Framed-IP-Address`, `Session-Timeout`, `Acct-Interim-Interval`, `Delegated-IPv6-Prefix`
- El atributo 26 (*Vendor-Specific*): el número del fabricante y sus subatributos
- Atributos extendidos ([RFC 6929](https://www.rfc-editor.org/rfc/rfc6929)) y los del Broadband Forum para la identificación de línea ([RFC 4679](https://www.rfc-editor.org/rfc/rfc4679))
- El mismo plan, tres marcas: perfiles de servicio, nombres de política y formatos distintos
- La capa de traducción: un plan abstracto en el código y una tabla por fabricante
- Cuando el BNG ignora un atributo: probar cada versión de software

**Laboratorios**

- Traductor de planes: elige un plan (200 Mbps, 500 Mbps, portal de pago) y tres BNG de marcas ficticias, y mira los atributos que se envían a cada uno
- Lee un diccionario: carga un fragmento de diccionario de fabricante y decodifica una respuesta con VSA que antes se veía como bytes sin nombre

**Lo que te llevas:** El negocio habla de planes; una tabla por fabricante los traduce a atributos, y nadie más en el código conoce las marcas.

### 05. El modelo de datos del suscriptor: identidad, plan y estado

Qué guarda la base de suscriptores, cómo se reconoce a cada cliente y qué estados puede tener su servicio.

- La identidad: usuario y clave en PPPoE, o la línea (*Circuit-ID* y *Remote-ID*) en IPoE
- El plan como grupo: atributos comunes en un lugar y excepciones por cliente
- Los estados del servicio: activo, suspendido, en portal, en prueba y dado de baja
- La IP fija y el prefijo IPv6 como datos del cliente, no del pool
- La fuente de verdad está en el BSS: copiar, sincronizar y reconstruir la base desde cero
- Un esquema en SQL y un modelo en Python con validación

**Laboratorios**

- La máquina de estados del cliente: dispara eventos (pago, mora, baja, prueba gratis) y mira a qué estado pasa y qué respondería RADIUS en cada uno
- Reconcilia: compara la base de RADIUS con el BSS de Fibra Ejemplo, encuentra los clientes que no coinciden y decide qué se corrige en cada lado

**Lo que te llevas:** El estado del servicio es una máquina con transiciones explícitas; cada estado tiene una sola respuesta de RADIUS.

### 06. FreeRADIUS por dentro: secciones, módulos y SQL

Un servidor RADIUS de código abierto como ejemplo: cómo procesa cada pedido, cómo lee la base de suscriptores y cómo delega decisiones a tu propio servicio.

- Por qué FreeRADIUS como ejemplo: público, muy usado y bien documentado
- El recorrido de un pedido: `authorize`, `authenticate`, `post-auth` y `accounting`
- Los clientes RADIUS: qué BNG pueden preguntar y con qué secreto
- El módulo SQL: tablas de chequeo, de respuesta y de grupos
- La lógica en la configuración (`unlang`) o en tu código: el módulo REST y el módulo de Python
- Respuestas por defecto, rechazos con motivo y registros del servidor
- Servidores comerciales y en la nube: qué cambia y qué no

**Laboratorios**

- Recorre las secciones: manda un pedido y míralo pasar por cada sección y módulo, con lo que agrega o decide cada uno
- Edita la base: cambia filas de las tablas de un cliente y de su grupo, y mira cómo cambia el Access-Accept

**Lo que te llevas:** El servidor RADIUS es un enrutador de decisiones: lee la base, aplica reglas simples y delega lo complejo a un servicio propio.

## Parte 3 · Cambiar sesiones en caliente

Las órdenes del negocio llegan a una sesión abierta en segundos, y cada sesión deja registro de lo que hizo.

### 07. CoA y Disconnect desde el código

Cómo se arma, se envía y se confirma una orden de cambio o de desconexión a una sesión abierta, y qué hacer cuando el BNG dice que no.

- CoA en una línea (a fondo en «BNG», capítulo «Cambiar en caliente»); aquí, el lado de quien lo envía
- Los mensajes de [RFC 5176](https://www.rfc-editor.org/rfc/rfc5176): CoA-Request, Disconnect-Request y sus ACK y NAK
- Identificar la sesión: `Acct-Session-Id`, usuario, dirección o línea, según la marca
- Cuando el BNG responde NAK: los códigos de `Error-Cause` y qué hacer con cada uno
- Tiempos de espera, reintentos y por qué un CoA repetido no debe hacer daño
- CoA o desconexión: qué cambia para el cliente y para el código
- Enviar a través de un proxy o directo al BNG

**Laboratorios**

- Manda un CoA: elige una sesión de Las Acacias, cambia su política de 200 a 500 Mbps y mira la sesión cambiar en el BNG simulado sin cortarse
- Provoca un NAK: apunta a una sesión que ya no existe, a un BNG equivocado o con un atributo que la marca no entiende, y mira el código de error y la decisión del servicio

**Lo que te llevas:** Un CoA no se da por hecho hasta que llega el ACK, y repetirlo tiene que ser seguro.

### 08. El servicio de órdenes: del BSS a RADIUS y CoA

El programa que recibe «cortar», «reconectar» o «cambiar de plan», actualiza la base y empuja el cambio a la sesión, sin perder órdenes ni duplicarlas.

- El contrato con el BSS: órdenes, respuestas y eventos (el diseño de APIs está en «Backend y APIs»)
- El orden de los pasos: primero la base, después la sesión
- Saber dónde está la sesión: qué BNG atiende hoy a cada cliente
- Colas, idempotencia y reintentos: la misma orden dos veces es una sola orden
- Corte con portal cautivo, reconexión al pagar y cambio de plan 200 → 500 Mbps
- Prepago: tiempos, cuotas y la sesión que vence sola
- La reconciliación nocturna: comparar lo que debería ser con lo que es

**Laboratorios**

- Fin de mes en Las Acacias: corta a 40 casas en mora con y sin cola, con CoA que fallan al azar, y mira cuántas quedan mal y cómo las encuentra la reconciliación
- Pagó dos veces: el BSS manda la misma reconexión dos veces y una orden de corte atrasada; mira el resultado con y sin idempotencia

**Lo que te llevas:** Cada orden se guarda, se aplica y se verifica; lo que falle lo encuentra la reconciliación, no el cliente.

### 09. Contabilidad y registros: cada sesión, cada byte

Recibir y guardar los registros de inicio, intermedios y fin de cada sesión, mantener la lista de sesiones vivas y entregar el consumo a quien lo necesita.

- La contabilidad en una línea (en «BNG», capítulo «RADIUS a fondo»); aquí, cómo se recibe y se guarda ([RFC 2866](https://www.rfc-editor.org/rfc/rfc2866))
- Inicio, intermedios y fin, y el intervalo de avisos (`Acct-Interim-Interval`, [RFC 2869](https://www.rfc-editor.org/rfc/rfc2869))
- La tabla de sesiones vivas: de dónde sabe el servicio de órdenes en qué BNG está cada cliente
- Sesiones fantasma: el fin que nunca llegó y cómo cerrarlas
- Contadores que se desbordan: bytes, *gigawords* y la suma correcta
- Retención y consultas: quién tenía esta dirección a esta hora (los registros de CGNAT están en «BNG»)
- Entregar el consumo al BSS sin bloquear al servidor RADIUS (facturar es tarea de «BSS»)

**Laboratorios**

- Reconstruye la sesión: llega un flujo de registros con paquetes perdidos y repetidos; arma la línea de tiempo de cada cliente y detecta las sesiones fantasma
- El contador que da la vuelta: suma el consumo de un cliente de 500 Mbps con y sin *gigawords* y mira cuánto se pierde

**Lo que te llevas:** La contabilidad es un flujo de eventos que llega incompleto y desordenado: se guarda tal cual y se reconstruye con cuidado.

## Parte 4 · La configuración del BNG como código

Lo que cambia poco también se automatiza: una fuente de verdad, plantillas, protocolos con modelo y un despliegue que se puede deshacer.

### 10. Plantillas y fuente de verdad: el BNG descrito en archivos

Describir pools, perfiles, CGNAT y redundancia en datos, generar la configuración de cada marca con plantillas y guardarlo todo en un repositorio.

- Qué entra en la configuración del BNG: interfaces, pools, perfiles de velocidad, CGNAT, servidores RADIUS y redundancia (cada uno explicado en «BNG»)
- La fuente de verdad: datos en YAML o desde el inventario (en «OSS»), y la configuración como resultado
- Plantillas con Jinja2: variables, bucles y una plantilla por marca
- Ansible como ejemplo de herramienta que junta datos, plantillas y equipos
- El repositorio: cada cambio con autor, motivo y revisión
- Lo que no va en la plantilla: secretos y datos de cada cliente

**Laboratorios**

- Renderiza y mira el diff: agrega un pool para la segunda etapa de Las Acacias en el YAML, genera la configuración del BNG y mira exactamente qué líneas cambian
- Una plantilla, dos marcas: cambia el perfil de 500 Mbps en los datos y mira la configuración resultante para dos BNG de marcas ficticias

**Lo que te llevas:** La configuración no se escribe, se genera: se cambian los datos y la plantilla produce el texto de cada equipo.

### 11. Hablarle al BNG: consola, NETCONF y YANG, y gNMI

Las formas de llevar la configuración al equipo, de pegar comandos en la consola a transacciones con modelo, validación y vuelta atrás.

- La consola por programa: funciona, pero se rompe con cada versión
- NETCONF ([RFC 6241](https://www.rfc-editor.org/rfc/rfc6241)): configuración candidata, validar, confirmar y el *commit* que se deshace solo si nadie lo confirma
- YANG ([RFC 7950](https://www.rfc-editor.org/rfc/rfc7950)): el modelo que dice qué se puede configurar y con qué tipos
- Modelos del fabricante y OpenConfig: por qué lo propio del BNG casi siempre es del fabricante
- gNMI: leer y escribir con el mismo canal que la telemetría (la telemetría de red está en «NMS»)
- Python con bibliotecas públicas como `ncclient` y `pygnmi`

**Laboratorios**

- Transacción con red de seguridad: aplica un cambio con *commit* confirmado, corta la conexión antes de confirmar y mira cómo el BNG vuelve solo a la configuración anterior
- Valida contra el modelo: escribe un perfil de velocidad con un valor fuera de rango y mira qué detecta el modelo YANG antes de tocar el equipo

**Lo que te llevas:** Con un protocolo transaccional, un cambio entra entero o no entra, y lo que no se confirma se deshace solo.

### 12. Validar y desplegar sin cortar a nadie

El camino de un cambio de configuración desde la revisión hasta los BNG: pruebas, laboratorio, despliegue por etapas, verificación y deriva.

- Pruebas de las plantillas y de los datos: que un pool no pise a otro
- Un laboratorio con BNG virtuales para probar antes de producción
- La tubería de integración continua (a fondo en «DevOps»): revisar, probar, aprobar y desplegar
- Primero el BNG de respaldo, después el principal: el despliegue por etapas
- Verificar después: sesiones activas, rechazos y tráfico antes y después del cambio
- La deriva: lo que alguien cambió a mano y cómo detectarlo
- Volver atrás: la versión anterior siempre a un comando

**Laboratorios**

- La tubería: mete un error en el pool, en el perfil o en el secreto RADIUS y mira en qué etapa se detiene cada uno
- Detector de deriva: compara la configuración viva de dos BNG con la del repositorio y decide qué se corrige y qué se incorpora

**Lo que te llevas:** Ningún cambio llega a producción sin pasar por pruebas, un equipo de respaldo y una verificación con números.

## Parte 5 · Escala, seguridad y operación

El sistema aguanta la noche en que vuelve la luz, se protege como la llave de la red, se prueba sin clientes reales y se opera con datos.

### 13. Cuando vuelve la luz: escala y alta disponibilidad de RADIUS

Miles de autenticaciones por segundo, una base de datos que no da abasto y un servidor que se cae: cómo se dimensiona y se duplica el lado del software.

- La tormenta de sesiones en una línea (en «BNG»); aquí, qué le pasa al servidor RADIUS
- Dimensionar: autenticaciones por segundo, contabilidad por segundo y consultas a la base
- El cuello de botella es la base: conexiones reutilizadas, réplicas de lectura y caché
- Reintentos del BNG que empeoran la tormenta, y los límites que la frenan
- Varios servidores: balanceo, proxy y la verificación de vida con `Status-Server` ([RFC 5997](https://www.rfc-editor.org/rfc/rfc5997))
- Si todo falla: rechazar a todos o dejar entrar con una regla de respaldo
- La contabilidad en cola, para que no compita con las autenticaciones

**Laboratorios**

- La avalancha: vuelve la luz en 20 000 casas; mira autenticaciones por segundo, latencia y rechazos con y sin caché, límite de tasa y retraso aleatorio
- Se cae un servidor: apaga uno de los dos servidores RADIUS con y sin `Status-Server`, y mira cuántos pedidos se pierden antes de que el BNG cambie de servidor

**Lo que te llevas:** El servidor RADIUS se dimensiona para el minuto en que vuelve la luz, y la base de datos es lo primero que se protege.

### 14. Seguridad: secretos, red de gestión y auditoría

Quien controla RADIUS decide quién navega: secretos por BNG, quién puede mandar un CoA, el transporte entre la central y el servidor, y el registro de cada orden.

- Las debilidades del protocolo, Blast-RADIUS y RadSec están a fondo en «RADIUS y AAA»; aquí, cómo se aplican entre los BNG y el servidor del operador
- Exigir `Message-Authenticator` en cada BNG: la configuración y cómo comprobar que todos lo cumplen
- Cuándo vale la pena RadSec entre las centrales y el servidor, y cuándo basta la red de gestión
- Secretos fuera del código: bóvedas, rotación y uno distinto por BNG
- Redes de gestión y quién puede mandar un CoA
- Auditoría: quién cortó, reconectó o cambió qué, cuándo y por qué orden
- Datos personales en la base de suscriptores y en los registros (la seguridad en general está en «Seguridad informática»)

**Laboratorios**

- Revisa la flota: diez BNG con distinta configuración; marca cuáles no exigen firma, cuáles comparten secreto y cuáles aceptan CoA desde cualquier red
- Sigue el rastro: un cliente dice que lo cortaron sin deber nada; busca en la auditoría quién mandó la orden y desde qué sistema

**Lo que te llevas:** RADIUS es la llave de la red: una firma exigida en cada BNG, secretos rotados, CoA solo desde el sistema de órdenes y un registro de cada orden.

### 15. Probar sin clientes reales: radclient, simuladores y carga

Cómo se prueba cada pieza sin tocar la red: pedidos simulados, un BNG de mentira que responde CoA, pruebas por fabricante y pruebas de carga.

- Pedidos a mano con `radclient` y `radtest`, las herramientas de FreeRADIUS
- Pruebas automáticas en Python con `pytest` y un cliente RADIUS simulado
- Un BNG simulado: abre sesiones, manda contabilidad y responde CoA
- Pruebas de contrato por fabricante: los atributos que cada marca acepta
- Pruebas de carga y de tormenta antes de que pasen de verdad
- Datos de prueba: las 512 casas de Las Acacias como población simulada

**Laboratorios**

- Escribe la prueba: arma casos para corte, reconexión y cambio de plan, córrelos contra el servidor de la página y mira cuál falla y por qué
- Prueba de carga: sube los pedidos por segundo del simulador hasta encontrar el punto en que el servidor empieza a rechazar o a tardar

**Lo que te llevas:** Todo lo que hace el sistema se puede ensayar con clientes y BNG simulados; la red de verdad es el último lugar donde se prueba.

### 16. Operar y elegir: telemetría de sesiones y plataformas del mercado

Los números que dicen si el sistema está sano, cómo ayudar a soporte con «conecta pero no navega» y cuándo construir o comprar.

- La telemetría del software: autenticaciones, rechazos por motivo, latencia, CoA fallidos y sesiones vivas (el monitoreo de la red es de «NMS»)
- Registros estructurados: seguir a un cliente desde la orden hasta la sesión
- La pantalla de soporte: estado en el BSS, respuesta de RADIUS y sesión en el BNG, lado a lado
- Construir o comprar: FreeRADIUS con servicio propio, interfaces como daloRADIUS y plataformas comerciales de gestión de proveedores de Internet, como ejemplos
- Cómo encaja con los vecinos: el gestor de OLT (en «Gestores de OLT»), el ACS (en «Gestión remota de equipos») y el OSS
- El plan de trabajo para Fibra Ejemplo: qué construir primero

**Laboratorios**

- Tablero de un día: mira una jornada de autenticaciones, rechazos y CoA en Las Acacias y encuentra la hora en que algo empezó a fallar y por qué
- Construir o comprar: mueve el número de clientes, de marcas de BNG y de desarrolladores, y mira qué opción conviene y qué riesgos trae cada una

**Lo que te llevas:** Un sistema de políticas se opera con sus propios números; si no se ve, el primero en enterarse es el cliente.
