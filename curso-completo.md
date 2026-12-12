# Automatizar el BNG: RADIUS, políticas y configuración como código

> Cómo se construye el software que gestiona los BNG de un operador: el servidor RADIUS y su base de suscriptores, los atributos de cada fabricante, el servicio que convierte las órdenes del negocio en RADIUS y CoA, la contabilidad, la configuración del BNG como código con plantillas, NETCONF y gNMI, y la escala, la seguridad, las pruebas y la operación de todo eso.

Autor: Alexander A. Ramírez M.. Licencia: CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es). Sitio: https://aaramirez.github.io/automatizacion-del-bng/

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

---

# Lo que cambia cada día y lo que cambia cada año

*En la OLT, dar de alta a un cliente es cambiar la configuración del equipo. En el BNG, no: su configuración se toca unas pocas veces al año, mientras que los cortes, las reconexiones y los cambios de plan pasan cientos de veces al día en otro lugar. Este capítulo separa esos dos ritmos y presenta el software que se encarga de cada uno.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/automatizacion-del-bng/01-lo-que-cambia-y-lo-que-no.html.

Primer lunes de diciembre en Fibra Ejemplo. Noelia, la ingeniera de red que es dueña de la configuración de los BNG, abre el historial de `BNG-NORTE-1` para preparar el informe del año. Lo cuenta dos veces porque no lo cree: en doce meses, la configuración del equipo cambió once veces. Un pool nuevo, dos ajustes de los perfiles de velocidad, la renovación de un secreto, una versión de software y poco más.

En la mesa de al lado, Ramiro, el desarrollador que lleva el servicio de órdenes y el servidor RADIUS, mira sus propios registros del mismo año y se ríe. Solo en la región Norte, su servidor contestó millones de pedidos de sesión y su servicio mandó decenas de miles de órdenes a sesiones abiertas: suspensiones por falta de pago, reconexiones, subidas de plan. «Tú tocas el edificio», le dice a Noelia, «yo programo las llaves».

Los dos trabajan sobre el mismo equipo, pero a ritmos que no se parecen en nada. Este curso trata de los dos programas que hacen ese trabajo: el que decide sobre cada sesión, cientos de veces al día, y el que guarda la configuración del BNG como código y la cambia, con mucho cuidado, unas pocas veces al año. Antes de construir nada, este primer capítulo separa con precisión qué cambia en cada ritmo.

*Diagrama: **Dónde estamos.** Tres franjas. A la izquierda, los sistemas del negocio: el BSS, que vende, factura y cobra, y el OSS, que lleva el inventario. En el centro, resaltado, el software de este curso, en dos bloques: arriba, el de las sesiones (servicio de órdenes, base de suscriptores y servidores RADIUS), que se mueve todos los días; abajo, el de la configuración (repositorio, plantillas y despliegue), que se mueve pocas veces al año. A la derecha, la red: `BNG-NORTE-1` y `BNG-NORTE-2`, en espejo. En gris, lo que es de otros cursos: la OLT con su gestor y el ACS que configura el equipo de la casa.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/01-lo-que-cambia-y-lo-que-no.html#01-diagrama-1))

## El BNG en una línea

El **BNG** (*Broadband Network Gateway*, pasarela de red de banda ancha) es el equipo por el que cada casa entra a Internet. Cuando una casa se conecta, el BNG hace cuatro cosas, siempre en el mismo orden: **abre la sesión**, ya sea **PPPoE** (*Point-to-Point Protocol over Ethernet*, protocolo punto a punto sobre Ethernet), con usuario y clave, o **IPoE** (*IP over Ethernet*, IP sobre Ethernet), sin clave y reconociendo la línea; **pregunta a RADIUS** (*Remote Authentication Dial-In User Service*, servicio de autenticación remota de usuarios) si esa casa es clienta y qué compró; **da la dirección**, sacada de un **pool** (conjunto de direcciones) o fija; y **aplica la política**, el perfil de velocidad del plan.

Todo eso está explicado a fondo, para cualquier lector, en el curso [BNG: la puerta de banda ancha](https://aaramirez.github.io/bng/temario.html). Aquí se da por sabido y se mira desde otro lado: el del software que alimenta esas cuatro decisiones.

*Diagrama: **Una sesión IPoE que abre, en cuatro pasos.** Cuatro participantes: la casa 14 (con la OLT en el medio, que agrega la identificación de la línea), `BNG-NORTE-1`, `radius-1` y la base de suscriptores; el tiempo corre hacia abajo. ① La casa pide dirección (DHCP Discover). ② El BNG retiene el pedido y pregunta a RADIUS con un Access-Request que lleva la línea `OLT-NORTE-1 xpon 0/5/3:1`. ③ RADIUS busca la línea en la base. ④ RADIUS contesta Access-Accept con el pool y el perfil `PLAN-200`. ⑤ El BNG ofrece la dirección `100.64.12.37` y aplica la política. A la derecha, en dos colores, qué parte del recorrido depende de la configuración del BNG (el pool y el perfil ya existen en el equipo) y qué parte depende de los datos (qué perfil le toca a esta casa).* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/01-lo-que-cambia-y-lo-que-no.html#01-diagrama-2))

Fíjate en el paso ④ del diagrama. RADIUS no le manda al BNG «200 Mbps de bajada y 100 de subida»: le manda el **nombre** de un perfil, `PLAN-200`, que el BNG ya tiene definido en su configuración. Tampoco le manda una dirección: le dice de qué pool sacarla. Esa división del trabajo es la idea de todo el capítulo. El equipo sabe **cómo** se hace cada cosa; RADIUS le dice **a quién** le toca cada una.

## La analogía del hotel

> **Imagínalo así.** Piensa en un hotel grande. Una vez al año, en temporada baja, los arquitectos remodelan: abren un ala nueva, cambian las cerraduras de un piso, agregan un ascensor. Son obras planificadas, con planos, permisos y un ingeniero que firma, porque un error deja sin agua a cuatrocientas habitaciones. Pero cada día, en la recepción, alguien programa llaves: la tarjeta del huésped que llega, la que se anula al que se fue sin pagar, la que se cambia al que pasó a una suite. Nadie llama a un arquitecto para programar una llave, y nadie remodela el ala oeste porque llegó un huésped.

En la red, el edificio es la **configuración del BNG**: sus interfaces, sus pools, sus perfiles de velocidad, el **CGNAT** (*Carrier-Grade NAT*, traducción de direcciones a escala de operador) y la redundancia con su gemelo. La recepción es **RADIUS con su base de suscriptores**, y cada llave es la respuesta que recibe una sesión: este cliente, este perfil, este pool. La tarjeta que se anula sin echar al huésped del hotel es el perfil `SUSPENDIDO`: el cliente que no pagó sigue adentro, pero su llave solo abre la puerta del portal de pago.

*Diagrama: **El edificio y la recepción.** A la izquierda, el hotel: el edificio con sus alas y cerraduras, que se remodela una vez al año, y la recepción, donde se programan llaves todos los días. A la derecha, el BNG con las mismas dos partes: abajo, la configuración (interfaces, pools, perfiles, CGNAT, redundancia), que cambia pocas veces y con revisión; arriba, las sesiones, que reciben su «llave» de RADIUS cada vez que abren o cuando llega una orden. Entre las dos columnas, flechas que unen cada pieza del hotel con su par en la red: la llave del huésped con la respuesta de RADIUS, la tarjeta anulada con el perfil `SUSPENDIDO`, el ala nueva con el pool nuevo.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/01-lo-que-cambia-y-lo-que-no.html#01-diagrama-3))

La analogía tiene un límite que conviene ver ya. En un hotel, la llave del huésped se programa una vez, cuando llega. En el BNG, la «llave» también se puede cambiar con el huésped adentro: una orden llamada **CoA** (*Change of Authorization*, cambio de autorización) cambia el perfil de una sesión abierta sin cortarla. Eso es lo que permite suspender a un moroso, reconectarlo cuando paga o subirle el plan en segundos. El capítulo [CoA y Disconnect desde el código](https://aaramirez.github.io/automatizacion-del-bng/07-coa-desde-el-codigo.html) lo construye.

## Lo que cambia poco

La configuración del BNG describe la capacidad que el equipo ofrece a todos los clientes. Son seis familias de cosas, y cada una está explicada en el curso [BNG](https://aaramirez.github.io/bng/temario.html):

| Qué | Ejemplo en `BNG-NORTE-1` | Cuándo cambia |
|---|---|---|
| **Interfaces** (*interfaces*) y VLAN de acceso | La S-VLAN 2010, «todo Las Acacias», que llega desde la `OLT-NORTE-1` | Cuando se conecta un barrio nuevo o una OLT nueva |
| **Pools** de direcciones | `100.64.12.0/22` para Las Acacias, con CGNAT, y `198.51.100.0/25` para las IP fijas | Cuando un barrio crece y el pool se queda chico |
| **Perfiles de velocidad** (*rate profiles*) | `PLAN-200` (200/100 Mbps), `PLAN-500` (500/250 Mbps) y `SUSPENDIDO` (1 Mbps y portal cautivo) | Cuando el área de producto lanza un plan o ajusta uno |
| **CGNAT** | Cuántos puertos públicos le tocan a cada casa y dónde se guardan los registros | Pocas veces: es delicado y tiene obligaciones legales |
| **Servidores RADIUS** y secretos | `radius-1` y `radius-2`, con el secreto propio de este BNG | Al rotar secretos o al mover los servidores |
| **Redundancia** (*redundancy*) | El espejo de sesiones con `BNG-NORTE-2` | Casi nunca, salvo al cambiar el diseño |

Hay tres cosas que estas filas tienen en común. **Afectan a muchos clientes a la vez**: un error en el perfil `PLAN-500` deja mal a todas las casas de 500 Mbps de la región. **Las decide un ingeniero de red**, en Fibra Ejemplo Noelia, con un motivo escrito y una revisión. Y **se aplican con calma**, en una ventana de mantenimiento, primero en el BNG de respaldo y después en el principal.

Por eso el programa que maneja esta configuración no tiene que ser rápido: tiene que ser **seguro**. Lo que importa es saber exactamente qué va a cambiar antes de cambiarlo, poder deshacerlo y detectar si alguien tocó algo a mano. La parte 4 del curso, desde [Plantillas y fuente de verdad](https://aaramirez.github.io/automatizacion-del-bng/10-plantillas-y-fuente-de-verdad.html), construye ese programa.

## Lo que cambia todos los días

Del otro lado están los cambios que tocan a **un** cliente:

- **Altas** (*activations*): una casa nueva de Las Acacias empieza a navegar.
- **Cortes** por falta de pago: el cliente pasa al perfil `SUSPENDIDO`, que lo deja entrar solo al **portal cautivo** (*captive portal*), la página donde puede ver su deuda y pagar.
- **Reconexiones** (*reconnections*): el cliente pagó y vuelve a su plan.
- **Cambios de plan**: Elena sube de 200 a 500 Mbps.
- **Bajas** (*terminations*): la línea deja de pertenecer a alguien.
- **Prepago** (*prepaid*): la sesión vence sola a una hora fija y se renueva con cada recarga.

Ninguno de estos cambios toca la configuración del BNG. El perfil `PLAN-500` ya existe; lo único que cambia es **a quién** se le aplica. Y eso se escribe en una fila de una base de datos, no en el equipo:

```
# Configuración del BNG (cambia pocas veces al año): el perfil existe una vez
perfil PLAN-500   bajada 500M   subida 250M

# Base de suscriptores (cambia cientos de veces al día): una fila por línea
OLT-NORTE-1 xpon 0/5/3:1    Elena Paredes   PLAN-200   activo
OLT-NORTE-1 xpon 0/5/3:5    Carmen Díaz     PLAN-500   activo
OLT-NORTE-1 xpon 0/5/0:27   Marcos Ibáñez   PLAN-500   suspendido
```

Cuando una de esas filas cambia, el cambio llega a la sesión por uno de dos caminos. Si la casa todavía no tiene sesión, la recibe la próxima vez que se conecta, en la respuesta de RADIUS. Si ya está conectada, un CoA le cambia el perfil en caliente. En los dos casos, el equipo sigue con la misma configuración que tenía por la mañana.

Estos cambios tienen las características opuestas a los anteriores. **Afectan a un solo cliente**, así que un error molesta a una casa y no a una región. **Los decide el negocio**, no la red: el sistema de cobranza decide suspender, el cliente decide subir de plan. Y **tienen que llegar en segundos**: quien paga a medianoche quiere navegar a medianoche. El programa que los maneja tiene que ser rápido, aguantar muchos pedidos a la vez y no perder ni duplicar ninguna orden.

Pon a prueba la diferencia con un mes real.

> **Laboratorio interactivo: ¿Equipo o sesión?**
>
> Llegan veinte cambios de un mes de Fibra Ejemplo, de abrir un pool a cortar a un moroso. Decide para cada uno si se hace en la configuración del BNG o en RADIUS y la sesión. Después aprieta «Revisar» y mira qué sistema lo ejecuta en verdad y cuántas veces al mes ocurre cada cambio.
>
> Las frecuencias son de ejemplo para toda la red de Fibra Ejemplo, con unos cien mil clientes y ocho pares de BNG.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/01-lo-que-cambia-y-lo-que-no.html#01-lab-1

### Práctica (en la terminal): Mira dónde guarda un servidor RADIUS los datos de cada cliente

FreeRADIUS, el servidor RADIUS de código abierto más usado, publica el esquema de su base de datos en GitHub. Vas a descargarlo y listar sus tablas. Solo lees un archivo público: no te conectas a ningún equipo.

```
# Windows (PowerShell)
curl.exe -s https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/raddb/mods-config/sql/main/sqlite/schema.sql | Select-String 'CREATE TABLE'
curl.exe -s https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/raddb/mods-config/sql/main/sqlite/schema.sql | Select-String -Context 0,6 'EXISTS radreply'

# macOS y Linux
curl -s https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/raddb/mods-config/sql/main/sqlite/schema.sql | grep 'CREATE TABLE'
curl -s https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/raddb/mods-config/sql/main/sqlite/schema.sql | grep -A 6 'EXISTS radreply'
```

1. En la primera salida, anota el nombre de cada tabla.
2. En la segunda, mira las columnas de `radreply`: `username`, `attribute`, `op` y `value`.

**Qué observar:** casi todas las tablas guardan cosas de clientes o de sesiones: `radcheck` y `radreply` (qué se comprueba y qué se responde a cada usuario), `radgroupcheck`, `radgroupreply` y `radusergroup` (los planes como grupos), `radacct` (la contabilidad de cada sesión) y `radpostauth` (cada respuesta dada). Solo dos hablan de equipos: `nas`, la lista de BNG que pueden preguntar, y `nasreload`, que anota cuándo se reinició cada uno. Las filas de clientes cambian todo el día; la tabla `nas` cambia cuando se agrega un BNG o se rota su secreto. Es la misma división de este capítulo, escrita en tablas. El capítulo [FreeRADIUS por dentro](https://aaramirez.github.io/automatizacion-del-bng/06-freeradius-por-dentro.html) las usa una por una.

## El contraste con la OLT

Para quien viene del lado de la fibra, esto es raro. En la **OLT** (*Optical Line Terminal*, terminal de línea óptica), el equipo de la central que atiende las fibras del barrio, dar de alta a un cliente **es** cambiar la configuración: hay que escribirle al equipo que la ONT con tal número de serie, en tal puerto, existe y tiene tal perfil. Cada alta, cada baja y cada cambio de equipo es un comando en la consola de la OLT, y cada marca de OLT tiene sus propios comandos. Por eso existen los gestores de OLT, programas que hablan con cada marca y llevan el inventario de lo que debería estar configurado en cada equipo; el curso [Gestores de OLT](https://aaramirez.github.io/gestores-de-olt/temario.html) construye uno.

En el BNG, el trabajo diario está en otro lado. El equipo no necesita saber quién es Elena antes de que Elena se conecte: lo pregunta en ese momento. No hay una «lista de clientes» en la configuración del BNG que haya que mantener al día, y por eso no hace falta un programa que le escriba al equipo cada vez que alguien paga.

*Diagrama: **Dónde cae el cambio diario: OLT contra BNG.** Dos columnas, cada una con el mismo cambio de arriba abajo: el alta de una casa. A la izquierda, la OLT: el alta baja desde el OSS al gestor de OLT, que escribe un comando en la configuración del equipo; la configuración crece una línea por cliente. A la derecha, el BNG: el alta baja desde el servicio de órdenes a una fila de la base de suscriptores; la configuración del BNG no cambia, y la sesión recibe su perfil de RADIUS cuando la casa se conecta. Debajo, una barra por columna con cuántas veces al año se escribe en el equipo: una por cada alta, baja o cambio en la OLT; un puñado por año en el BNG.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/01-lo-que-cambia-y-lo-que-no.html#01-diagrama-4))

Hay un caso en que el mismo cambio toca los dos equipos, y conviene tenerlo claro desde ya: el cambio de plan. Cuando Elena sube a 500 Mbps, el servicio de órdenes cambia su fila en la base y manda un CoA al BNG, que aplica la velocidad nueva. Pero también le pide al gestor de OLT que cambie el perfil de la línea, de `LINEA-200` a `LINEA-500`, para que el techo de la casa en la fibra compartida sea un poco más alto que su plan. Son dos órdenes a dos sistemas distintos, con dos ritmos y dos dueños. El capítulo [El servicio de órdenes](https://aaramirez.github.io/automatizacion-del-bng/08-el-servicio-de-ordenes.html) las coordina.

## Fibra Ejemplo y el barrio Las Acacias

El ejemplo del curso es el mismo de los cursos de BNG, OLT y ONT. **Fibra Ejemplo** es un operador ficticio con unos cien mil clientes de fibra en tres ciudades, con ocho centrales. La central Norte atiende, entre otros, al barrio **Las Acacias**: 512 casas en 32 manzanas de 16 casas. El primer año se conecta el 40 %, unas 205 casas, y al tercero se espera llegar al 60 %, unas 307.

Lo que necesitas saber del barrio para este curso es poco y está siempre en el mismo lugar:

- **La línea de cada casa.** Las casas llegan por la `OLT-NORTE-1`, tarjeta 5, y hablan **IPoE**. No tienen usuario ni clave: el BNG las reconoce por la línea, y en RADIUS la cuenta de cada casa es su identificador de línea, `OLT-NORTE-1 xpon 0/5/3:N`, donde `0/5/3` es el puerto y `N` el número de la ONT. Hacia el BNG, todo el barrio viaja en la S-VLAN 2010 y cada casa en su C-VLAN, 1300 más el número de su ONT.
- **Dos BNG en espejo.** `BNG-NORTE-1` es el principal y `BNG-NORTE-2` el respaldo; el segundo tiene copiadas las sesiones del primero y las toma si el primero cae.
- **Dos servidores RADIUS.** `radius-1` y `radius-2`, con la misma base de suscriptores. Cada BNG tiene su propio secreto compartido con ellos, nunca el mismo.
- **Las direcciones.** Las casas reciben una dirección del pool `100.64.12.0/22`, que es privada y sale a Internet por CGNAT; las que contratan IP fija la reciben de `198.51.100.0/25`.
- **Dos planes.** El catálogo de Fibra Ejemplo tiene Hogar 200, Hogar 500 y Hogar 1000, pero en Las Acacias se venden los dos primeros, con los perfiles `PLAN-200` y `PLAN-500`. El tercer perfil del BNG es `SUSPENDIDO`.

Y cuatro clientes que vas a ver una y otra vez:

| Cliente | Casa y línea | Qué le pasa en el curso |
|---|---|---|
| Elena Paredes | Casa 14, `OLT-NORTE-1 xpon 0/5/3:1`, dirección `100.64.12.37` | Sube de 200 a 500 Mbps con un CoA (orden `OS-80455`) |
| Carmen Díaz | Casa 214, `OLT-NORTE-1 xpon 0/5/3:5`, dirección `100.64.12.142` | Tiene Hogar 500 + Voz: el ejemplo de cliente al día |
| Ana Torres | Casa 52, vecina de Elena | También sube de plan con un CoA |
| Marcos Ibáñez | Casa 37, `OLT-NORTE-1 xpon 0/5/0:27` | Queda suspendido por una factura vencida y vuelve al pagar |

El equipo que construye el software también es pequeño. **Ramiro** es el desarrollador líder del servicio de órdenes y del servidor RADIUS. **Noelia** es la ingeniera de red dueña de la configuración de los BNG. A veces aparecen **Valentina**, la líder técnica del gestor de OLT, cuando una orden necesita a los dos sistemas, e **Irene**, de seguridad, que pregunta quién puede mandar un CoA. Y **Rodrigo**, el ingeniero de guardia del NOC, es el que recibe la llamada cuando algo de esto falla de madrugada.

Ahora mira qué pasa con los dos ritmos cuando el operador crece.

> **Laboratorio interactivo: El reloj de cambios**
>
> Mueve el número de clientes, de las 205 casas de Las Acacias a los cien mil de Fibra Ejemplo, y el porcentaje que cae en mora cada mes. Mira cómo crecen los cambios por sesión frente a los cambios de configuración del BNG, por mes y por día.
>
> Modelo de ejemplo: altas 1,2 %, bajas 0,8 % y cambios de plan 1,5 % de los clientes por mes; vuelve a pagar el 92 % de los que caen en mora. La configuración suma unos 12 cambios al año por cada par de BNG (uno cada 25 000 clientes) y uno por cada 5 000 clientes nuevos (pools y barrios).
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/01-lo-que-cambia-y-lo-que-no.html#01-lab-2

Lo que muestra el reloj es la razón de ser del curso. Los cambios de configuración crecen **por escalones**: un barrio nuevo, un pool nuevo, un BNG nuevo. Los cambios por sesión crecen **en línea recta con los clientes**. Con 205 casas, alguien podría cortar y reconectar a mano. Con cien mil, son miles de órdenes al mes, y a mano no hay forma.

## Lo que se construye en este curso: dos programas con ritmos distintos

El curso construye, en Python, dos programas que comparten poco más que el equipo al que le hablan.

**El programa de las sesiones** decide, cada vez que una casa se conecta, qué le toca, y empuja cada orden del negocio a la sesión abierta. Tiene tres piezas: el **servidor RADIUS** con su base de suscriptores, que contesta a los BNG; la **capa de traducción**, que convierte un plan abstracto («Hogar 500») en los atributos que entiende cada marca de BNG; y el **servicio de órdenes**, que recibe «cortar», «reconectar» o «cambiar de plan» del BSS, actualiza la base y manda el CoA. Es rápido, siempre está encendido y su peor día es la noche en que vuelve la luz y todas las casas se conectan a la vez. Lo construyen las partes 2 y 3 del curso.

**El programa de la configuración** describe cada BNG en archivos de datos, genera su configuración con plantillas, muestra qué va a cambiar antes de cambiarlo, la lleva al equipo con un protocolo que se puede deshacer y avisa si alguien cambió algo a mano. Es lento a propósito, se usa unas pocas veces al año y su peor día es el de un cambio mal revisado. Lo construye la parte 4.

|  | Programa de las sesiones | Programa de la configuración |
|---|---|---|
| Qué cambia | A quién se le aplica cada perfil | Qué perfiles, pools e interfaces existen |
| Cuántas veces | Cientos por día | Unas pocas por año |
| Quién decide | El negocio: cobranza, ventas, el cliente | La red: Noelia, con revisión |
| Qué tiene que ser | Rápido, disponible, sin perder ni duplicar órdenes | Seguro, revisado, reversible |
| Cómo llega al BNG | RADIUS al abrir la sesión y CoA con la sesión abierta | Un despliegue por etapas con NETCONF |
| En el código de ejemplo | `radius_servidor/`, `servicio_ordenes/` | `config_bng/` |

*Diagrama: **Dos ritmos en un mismo año.** Dos líneas de tiempo, de enero a diciembre, una encima de la otra. Arriba, la configuración de `BNG-NORTE-1`: once marcas sueltas, cada una con su etiqueta (pool nuevo, ajuste de perfil, rotación de secreto, versión de software). Abajo, las órdenes a sesiones de la región Norte, como una curva de órdenes por día que nunca baja a cero y sube en un pico al principio de cada mes, cuando vencen las facturas y llegan los cortes y las reconexiones. A la derecha de cada línea, el total del año y quién lo decide.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/01-lo-que-cambia-y-lo-que-no.html#01-diagrama-5))

Los dos programas se prueban sin tocar la red. El proyecto de ejemplo del curso trae un **BNG simulado** que abre las sesiones de las 205 casas con servicio de la central Norte (las de Las Acacias y unas cuentas PPPoE), pregunta a RADIUS, manda contabilidad, escucha CoA y acepta configuración por NETCONF. Todo corre en tu computadora, en `127.0.0.1`.

### Práctica (en la terminal): Descarga el proyecto de ejemplo y reconoce sus dos programas

Vas a bajar el proyecto que acompaña al curso y mirar sus carpetas. No hace falta instalar nada todavía: solo descomprimir y listar.

```
# Windows (PowerShell)
Invoke-WebRequest https://aaramirez.github.io/automatizacion-del-bng/politicas-bng-ejemplo.zip -OutFile politicas-bng-ejemplo.zip
Expand-Archive politicas-bng-ejemplo.zip -DestinationPath .
Get-ChildItem politicas-bng-ejemplo
Get-ChildItem politicas-bng-ejemplo\radius_servidor, politicas-bng-ejemplo\config_bng

# macOS y Linux
curl -LO https://aaramirez.github.io/automatizacion-del-bng/politicas-bng-ejemplo.zip
unzip politicas-bng-ejemplo.zip
ls politicas-bng-ejemplo
ls politicas-bng-ejemplo/radius_servidor politicas-bng-ejemplo/config_bng
```

1. En la lista de carpetas, separa las que pertenecen al programa de las sesiones (`radius_servidor`, `servicio_ordenes`) de las del programa de la configuración (`config_bng`).
2. Ubica las piezas de apoyo, que no son ninguno de los dos programas: `bng_simulado`, `herramientas`, `diccionarios` y `tests`.
3. Abre el `README.md`: tiene una sección por capítulo con su práctica.

**Qué observar:** en `radius_servidor` hay archivos como `base.py`, `planes.py` y `estados.py`, que hablan de clientes, planes y estados del servicio; en `config_bng` hay datos en YAML y plantillas por marca, que hablan del equipo. Ningún archivo de un lado necesita al otro: comparten el BNG simulado al que le hablan, nada más. Si el enlace no responde, el proyecto todavía se está publicando; vuelve a intentarlo más adelante.

> **Un caso real.** Un operador FTTH de la región, que había crecido rápido, manejaba los cortes por falta de pago con una lista de comandos que alguien del NOC pegaba en la consola de cada BNG al principio de cada mes: una línea por cliente, que lo cambiaba a un perfil restringido. Funcionaba con unos pocos miles de clientes. Con más, el trabajo tomaba días, la configuración de los equipos crecía con cada moroso, nadie se acordaba de sacar a los que ya habían pagado y una tarde, un comando pegado en el equipo equivocado dejó con el perfil restringido a un barrio entero que estaba al día. La salida fue mover la decisión a RADIUS: el estado de cada cliente pasó a una base de datos y los cambios a CoA, y la configuración de los BNG volvió a describir solo perfiles y pools. La lección: si la configuración de un equipo crece con la cantidad de clientes, algo que debería vivir en datos está viviendo en el equipo.

> **En la práctica.** Una pregunta ordena cualquier pedido nuevo que llegue al equipo de red o de sistemas: **¿esto cambia para un cliente o para todos?** Si es para uno, como «a este cliente súbanle el plan» o «este pagó, reconéctenlo», no se toca el BNG: se cambia su fila en la base y, si está conectado, se le manda un CoA. Si es para todos, como «el plan de 500 ahora tiene más ráfaga» o «hace falta un pool más grande en Las Acacias», es un cambio de configuración, con revisión y ventana. Mezclar las dos cosas, por ejemplo crear un perfil especial para un cliente en el equipo, es el primer paso hacia una configuración que nadie entiende.

La idea que se llevan Noelia y Ramiro de su conversación del lunes es la que ordena el resto del curso: **lo que cambia por cliente no se escribe en la configuración del equipo: se decide en RADIUS y se aplica a la sesión.**

### Pruébate

- **¿Por qué RADIUS le manda al BNG el nombre del perfil (`PLAN-200`) y no las velocidades?**
  Respuesta: Porque el perfil ya está definido en la configuración del BNG: si el producto cambia, se cambia una vez en el equipo y no en la ficha de cada cliente. RADIUS solo dice qué perfil le toca a cada sesión.
- **De estos cambios, ¿cuáles tocan la configuración del BNG: cortar a un moroso, agregar un pool para Las Acacias, subir a Elena a 500 Mbps, rotar el secreto RADIUS?**
  Respuesta: Agregar el pool y rotar el secreto. Cortar al moroso y subir a Elena cambian su fila en la base y su sesión, con un CoA si está conectada, sin tocar la configuración.
- **¿Por qué el programa de la configuración puede ser lento y el de las sesiones no?**
  Respuesta: Porque la configuración cambia pocas veces al año, afecta a muchos clientes y se aplica en una ventana, así que importa más que sea segura y reversible que rápida. Las órdenes a sesiones son cientos por día, de un cliente cada una, y tienen que llegar en segundos.
- **En la OLT, cada alta es un comando en el equipo; en el BNG, no. ¿Por qué?**
  Respuesta: Porque la OLT necesita tener configurada cada ONT para dejarla pasar, mientras que el BNG pregunta a RADIUS quién es cada casa en el momento en que se conecta. La lista de clientes vive en la base de suscriptores, no en el BNG.
- **Un cliente de Las Acacias se conecta por IPoE. ¿Qué usa RADIUS como su cuenta?**
  Respuesta: Su identificador de línea, del tipo `OLT-NORTE-1 xpon 0/5/3:N`, que la OLT agrega al pedido de la casa. No hay usuario ni clave.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es el espejo de sesiones entre dos BNG y qué información tiene que copiar uno al otro para que el cliente no note la falla?
   Pista: busca «BNG session redundancy stateful failover».
2. ¿Por qué el pool de Las Acacias usa direcciones de `100.64.0.0/10` y qué dice la norma que reservó ese bloque?
   Pista: busca «[RFC 6598](https://www.rfc-editor.org/rfc/rfc6598) shared address space».
3. ¿Qué es una ventana de mantenimiento y cómo deciden los operadores en qué horario hacerla?
   Pista: busca «maintenance window telecom change management».
4. ¿Qué diferencia hay entre «infraestructura como código» y «configuración como código», y de dónde vienen esas ideas?
   Pista: busca «infrastructure as code network automation».
5. ¿Qué obligaciones legales tiene un operador sobre los registros de CGNAT en tu país?
   Pista: busca «retención de datos CGNAT» y el nombre de tu regulador.

### Para saber más

- [BNG: la puerta de banda ancha, el curso que explica el equipo](https://aaramirez.github.io/bng/temario.html) · curso
- [Qué es un BNG, capítulo 1 del curso BNG](https://aaramirez.github.io/bng/01-que-es-un-bng.html) · lectura
- [Gestores de OLT: el software del otro lado de la fibra](https://aaramirez.github.io/gestores-de-olt/temario.html) · curso
- [AAA y RADIUS, capítulo 20 de Cómo funciona un telco](https://aaramirez.github.io/telco/20-aaa-y-radius.html) · lectura
- [RFC 2865: Remote Authentication Dial In User Service (inglés)](https://www.rfc-editor.org/rfc/rfc2865) · norma

---

# El recorrido de una orden: del BSS a la sesión del cliente

*Una factura vence a medianoche y, unos segundos después, la sesión de una casa de Las Acacias solo deja entrar al portal de pago. Entre esos dos hechos hay seis piezas de software y tres caminos distintos. Este capítulo dibuja el mapa completo: quién es dueño de cada dato, por dónde viaja cada orden y qué pasa cuando una pieza se cae.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/automatizacion-del-bng/02-el-recorrido-de-una-orden.html.

Día 3 del mes, 00:05. En el sistema de facturación de Fibra Ejemplo vence el plazo de gracia de la factura de Marcos Ibáñez, de la casa 37 de Las Acacias. Un proceso nocturno marca su cuenta, la 48037, como «en mora». Marcos está viendo una serie en su televisor. A las 00:05:04, la serie se detiene, y si abre el navegador ve una página con su deuda y un botón de pago.

A las 10:12 de esa misma mañana, Marcos llama al centro de atención y paga por teléfono con su tarjeta. Lucía, la agente que lo atiende, le dice que el servicio vuelve «en unos segundos». Y vuelve: a las 10:12:09 la serie sigue donde quedó.

Nadie tocó el BNG. Nadie reinició la ONT. Ramiro, que mira los registros del servicio de órdenes esa mañana, puede seguir cada paso: qué sistema decidió, cuál escribió, cuál le avisó a la red y cuál confirmó. Este capítulo recorre ese camino y los otros dos que tiene el sistema, y deja dibujado el mapa que el resto del curso construye pieza por pieza.

> **Imagínalo así.** Vuelve al hotel del capítulo anterior. La **administración** decide quién es huésped y si pagó; tiene los contratos y las facturas. La **gerencia de turno** recibe las decisiones de la administración («el de la 37 no pagó») y se encarga de que se cumplan. El **libro de la recepción** dice, habitación por habitación, qué llave le corresponde a cada huésped. El **recepcionista** programa las llaves mirando ese libro, sin llamar a la administración cada vez. Las **puertas** obedecen a la llave. Y en otra oficina, los **arquitectos** guardan los planos del edificio, que cambian una vez al año. Si la administración cierra a la noche, el recepcionista sigue programando llaves con el libro; si el libro se pierde, se puede rehacer con los contratos.

## Las piezas

En el sistema de Fibra Ejemplo hay seis piezas, y cada una hace un solo trabajo:

| Pieza | En el hotel | Qué hace | En el curso |
|---|---|---|---|
| **BSS** (*Business Support Systems*, sistemas de soporte al negocio) | La administración | Vende, factura y cobra: decide que Marcos está en mora o que Elena compró 500 Mbps | Curso [BSS](https://aaramirez.github.io/bss/temario.html) |
| **Servicio de órdenes** (*order service*) | La gerencia de turno | Recibe «cortar», «reconectar» o «cambiar de plan», actualiza la base y avisa a la sesión | Capítulo [El servicio de órdenes](https://aaramirez.github.io/automatizacion-del-bng/08-el-servicio-de-ordenes.html) |
| **Base de suscriptores** (*subscriber database*) | El libro de la recepción | Guarda, línea por línea, quién es cada cliente, qué plan tiene y en qué estado está su servicio | Capítulo [El modelo del suscriptor](https://aaramirez.github.io/automatizacion-del-bng/05-el-modelo-del-suscriptor.html) |
| **Servidor RADIUS** | El recepcionista | Contesta a cada BNG qué le toca a cada sesión, leyendo solo la base | Capítulos [3](https://aaramirez.github.io/automatizacion-del-bng/03-radius-en-bytes.html) a [6](https://aaramirez.github.io/automatizacion-del-bng/06-freeradius-por-dentro.html) |
| **BNG** | Las puertas | Abre las sesiones, pregunta a RADIUS, aplica el perfil y acepta órdenes en caliente | Curso [BNG](https://aaramirez.github.io/bng/temario.html) |
| **Repositorio de configuración** (*configuration repository*) | Los planos | Guarda la configuración de cada BNG como datos y plantillas, con su historia | Capítulos [10](https://aaramirez.github.io/automatizacion-del-bng/10-plantillas-y-fuente-de-verdad.html) a [12](https://aaramirez.github.io/automatizacion-del-bng/12-desplegar-sin-cortar.html) |

Las cuatro del medio son las que construye este curso, y dos de ellas tienen dueño con nombre en Fibra Ejemplo: Ramiro lleva el servicio de órdenes y el servidor RADIUS; Noelia, el repositorio de configuración. El BSS es de otro equipo, que le habla al servicio de órdenes a través de una **API** (*Application Programming Interface*, interfaz de programación de aplicaciones): un contrato de mensajes fijos entre dos programas.

*Diagrama: **Las seis piezas y sus dueños.** Cuatro franjas de izquierda a derecha: negocio (BSS y OSS), servicio de órdenes, AAA (base de suscriptores, `radius-1` y `radius-2`) y red (`BNG-NORTE-1` y `BNG-NORTE-2`). Abajo, aparte, el repositorio de configuración de Noelia, con una flecha lenta hacia los dos BNG. Cada pieza lleva una etiqueta con el dato del que es dueña: el estado de la cuenta y el plan comercial en el BSS, la línea de cada casa en el OSS, la copia operativa en la base, las sesiones vivas en el BNG y la configuración en el repositorio. Las flechas de color son órdenes; las grises, copias de datos que se pueden reconstruir.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/02-el-recorrido-de-una-orden.html#02-diagrama-1))

## Quién es dueño de qué dato

La pregunta que ordena toda la arquitectura no es «qué hace cada pieza» sino **quién manda sobre cada dato**. Cuando dos sistemas dicen cosas distintas sobre un cliente, alguien tiene que tener la razón, y conviene decidirlo antes de que pase.

| Dato | Dueño | Quién guarda una copia y para qué |
|---|---|---|
| Si la cuenta está al día o en mora | BSS | La base de suscriptores, como estado del servicio (`activo`, `suspendido`) |
| Qué plan compró el cliente | BSS (el catálogo y el contrato) | La base, como nombre de política (`PLAN-200`, `PLAN-500`) |
| Qué línea, qué ONT y qué casa | **OSS** (*Operations Support Systems*, sistemas de soporte a la operación), el inventario | La base, como identidad de red: `OLT-NORTE-1 xpon 0/5/0:27` es Marcos |
| Qué sesión está abierta, en qué BNG y con qué dirección | El BNG | La tabla de sesiones vivas, armada con la contabilidad (capítulo [9](https://aaramirez.github.io/automatizacion-del-bng/09-contabilidad-y-registros.html)) |
| Cómo está configurado cada BNG | El repositorio de configuración | El propio BNG, que corre una copia; si alguien la cambia a mano, hay **deriva** (*drift*) |

La tercera columna es la importante. **La base de suscriptores no es dueña de casi nada**: es una copia operativa, armada con datos del BSS y del OSS y puesta en la forma exacta que RADIUS necesita para contestar rápido. Eso tiene tres consecuencias que vas a ver en todo el curso.

**RADIUS nunca le pregunta al BSS.** Si cada Access-Request tuviera que consultar al sistema de facturación, una lentitud de facturación dejaría sin Internet a quien se conecta en ese momento, y la noche en que vuelve la luz el BSS recibiría cientos de consultas por segundo que no está hecho para aguantar. El curso [BNG](https://aaramirez.github.io/bng/05-radius.html) lo explica desde el lado de la red; aquí es una regla de diseño.

**La copia se puede reconstruir.** Si la base se corrompe, se arma de nuevo desde el BSS y el OSS. Si no se puede, la base se convirtió, sin que nadie lo decidiera, en dueña de algo, y ese algo se pierde con ella.

**Cuando la copia y el dueño no coinciden, gana el dueño.** Si el BSS dice que Marcos pagó y la base dice `suspendido`, la base está mal. Encontrar esas diferencias todas las noches es la **reconciliación** (*reconciliation*), que el capítulo [El modelo del suscriptor](https://aaramirez.github.io/automatizacion-del-bng/05-el-modelo-del-suscriptor.html) construye.

## El camino de ida: el BNG pregunta y RADIUS responde

El primer camino lo empieza la red. Cada vez que una casa abre una sesión, el BNG pregunta y RADIUS responde. Es el camino más frecuente y el más sensible al tiempo, porque mientras dura, la casa espera.

*Diagrama: **El camino de ida: una sesión que abre.** Cinco participantes: la casa 37, `BNG-NORTE-1`, `radius-1`, `radius-2` y la base de suscriptores; el tiempo corre hacia abajo. ① La casa pide dirección y la OLT agrega la línea. ② El BNG manda un Access-Request a `radius-1`. ③ `radius-1` busca la línea en la base y encuentra a Marcos en estado `suspendido`. ④ Contesta Access-Accept con el perfil `SUSPENDIDO` y la dirección del portal. ⑤ El BNG abre la sesión y la casa solo llega al portal. En gris, el camino alternativo: si `radius-1` no contesta, el BNG repite y después pregunta a `radius-2`, que lee la misma base. A la derecha, el tiempo de cada tramo: milisegundos con los dos servidores bien, segundos si hay que esperar al segundo.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/02-el-recorrido-de-una-orden.html#02-diagrama-2))

Fíjate en lo que **no** aparece en el diagrama: ni el BSS ni el servicio de órdenes. El camino de ida solo lee la base. Por eso, aunque el BSS esté en mantenimiento toda la noche, las casas siguen conectándose con el estado que tenían a la última actualización.

Hay otro detalle: el camino de ida **aplica el estado de la base aunque nadie haya mandado una orden a la sesión**. Si el servicio de órdenes escribe `suspendido` en la fila de Marcos pero el aviso a su sesión falla, la próxima vez que su ONT se reinicie, el camino de ida le dará el perfil correcto. Por eso, como se verá en la sección siguiente, el orden de los pasos siempre es «primero la base, después la sesión».

### Práctica (en la terminal): Recorre el camino de ida con el proyecto de ejemplo

Vas a instalar el proyecto del curso, crear la base con las casas de Las Acacias, levantar el servidor RADIUS y preguntarle por la casa de Marcos como lo haría `BNG-NORTE-1`. Después cambias su estado en la base, como si hubiera pagado, y vuelves a preguntar. Todo corre en tu computadora, en `127.0.0.1`. Necesitas Python 3.11 o más nuevo y el proyecto descomprimido (práctica del capítulo 1).

```
# Windows (PowerShell)
cd politicas-bng-ejemplo
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m radius_servidor init
python -m radius_servidor --auth 1812 --acct 1813

# macOS y Linux
cd politicas-bng-ejemplo
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m radius_servidor init
python -m radius_servidor --auth 1812 --acct 1813
```

Si PowerShell no deja activar el entorno, corre una vez `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. El servidor queda corriendo en esa terminal. Abre otra, entra a la carpeta, activa el mismo entorno (`.venv\Scripts\Activate.ps1` en Windows, `source .venv/bin/activate` en macOS y Linux) y corre:

```
python -m radius_servidor cliente 48037
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/0:27"
python -m radius_servidor estado --cliente 48037 --evento pago
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/0:27"
```

1. La primera línea muestra la ficha de Marcos en la base: su línea, su plan, su estado y lo que RADIUS respondería.
2. La segunda manda el Access-Request que mandaría el BNG. Mira la respuesta y, en la primera terminal, la línea que escribió el servidor.
3. La tercera cambia su estado en la base, como lo haría el servicio de órdenes al recibir el pago.
4. La cuarta repite la pregunta.

**Qué observar:** la primera respuesta es un Access-Accept, no un Reject, con el perfil `SUSPENDIDO` en el atributo `X-Perfil-Servicio` y la dirección del portal; la segunda, un Access-Accept con `PLAN-500`. El servidor no consultó a ningún BSS: solo leyó la fila. Fíjate también en el aviso del paso 3: cambiar la base no cambia una sesión abierta; para eso hace falta el camino de vuelta. Deja el servidor corriendo para el capítulo 3, o detenlo con Ctrl+C.

## El camino de vuelta: el negocio ordena y el servicio empuja un CoA

El segundo camino lo empieza el negocio, y va en sentido contrario. Es el de las 00:05 de Marcos:

1. **El BSS decide.** El proceso de cobranza marca la cuenta 48037 en mora y le manda al servicio de órdenes una orden: «cortar la cuenta 48037», con un número de orden y una **clave de idempotencia** (*idempotency key*), un identificador único que permite reconocer la misma orden si llega dos veces.
2. **El servicio de órdenes la guarda** antes de hacer nada, y le contesta al BSS «recibida». Desde ese momento la orden no se pierde aunque se caiga algo.
3. **Escribe la base**: la fila de Marcos pasa a `suspendido`.
4. **Busca la sesión**: en la tabla de sesiones vivas encuentra que Marcos está conectado a `BNG-NORTE-1`, con su identificador de sesión.
5. **Manda el CoA** al puerto 3799 de `BNG-NORTE-1`: «a esta sesión, perfil `SUSPENDIDO` y portal de pago».
6. **El BNG contesta CoA-ACK**: «hecho». La sesión de Marcos cambió sin cortarse.
7. **El servicio marca la orden cumplida** y le avisa al BSS.

A las 10:12, el pago de Marcos recorre el mismo camino con la orden contraria, «reconectar», y el CoA devuelve el perfil `PLAN-500`. Entre que Lucía registra el pago y la sesión vuelve a `PLAN-500` pasan nueve segundos: casi todo es el tiempo que tarda el pago en llegar al BSS.

*Diagrama: **El camino de vuelta: el corte de Marcos.** Cinco participantes: BSS, servicio de órdenes, base de suscriptores, `BNG-NORTE-1` y la casa 37; el tiempo corre hacia abajo. ① El BSS manda «cortar la cuenta 48037» con su clave de idempotencia. ② El servicio la guarda y contesta «recibida» enseguida. ③ Escribe `suspendido` en la base. ④ Lee en la tabla de sesiones vivas dónde está la sesión. ⑤ Manda un CoA-Request con `X-Perfil-Servicio = SUSPENDIDO`. ⑥ El BNG cambia la sesión sin cortarla y contesta CoA-ACK. ⑦ El servicio marca la orden cumplida y avisa al BSS. A la derecha, dos tiempos: lo que espera el BSS (milisegundos, hasta el paso ②) y lo que tarda la orden completa (segundos).* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/02-el-recorrido-de-una-orden.html#02-diagrama-3))

Dos decisiones de este camino se repiten en todo el curso.

**Primero la base, después la sesión.** Si el servicio mandara el CoA antes de escribir la base y la sesión de Marcos se cayera justo en el medio, el Access-Accept de la sesión nueva saldría de la fila vieja y Marcos volvería a navegar sin haber pagado. Escribiendo primero la base, cualquier sesión que abra después ya recibe el estado nuevo.

**Un CoA no está hecho hasta que llega el ACK.** El BNG puede contestar que no (un **NAK**, *negative acknowledgement*, rechazo) o no contestar nada. El servicio de órdenes guarda cada respuesta y reintenta lo que se puede reintentar. El capítulo [CoA y Disconnect desde el código](https://aaramirez.github.io/automatizacion-del-bng/07-coa-desde-el-codigo.html) trata cada caso.

El cambio de plan de Elena (`OS-80455`) sigue exactamente este camino, con un paso más: además del CoA al BNG, el servicio le pide al gestor de OLT que cambie el perfil de la línea en la OLT. Son dos sistemas, y la orden solo está cumplida cuando los dos confirman.

Recórrelo tú, salto por salto.

> **Laboratorio interactivo: Sigue la orden**
>
> Elige una orden (el corte de Marcos, su reconexión o el cambio de plan de Elena) y avánzala paso a paso. En cada salto se enciende el sistema que actúa y aparece el mensaje que lleva, con sus campos. Compara cuántos saltos tiene cada orden y cuáles se repiten.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/02-el-recorrido-de-una-orden.html#02-lab-1

## El camino lento: un cambio de plantilla que llega al BNG por el despliegue

El tercer camino no empieza ni en una casa ni en el negocio, sino en una decisión de diseño. A principios de año, la urbanizadora anunció la segunda etapa de Las Acacias, unas manzanas nuevas junto al barrio, y el área de planificación decidió darle su propio pool, separado del `100.64.12.0/22` de la primera. Noelia tiene que agregarlo en los dos BNG.

Ella no entra a la consola de `BNG-NORTE-1`. Cambia un archivo de datos en el repositorio, genera la configuración nueva con las plantillas, mira la diferencia línea por línea, la manda a revisión, la prueba en un laboratorio con BNG virtuales y la despliega primero en `BNG-NORTE-2`, el respaldo, con un protocolo que la deshace solo si algo sale mal. Verifica que las sesiones siguen sanas y recién entonces la aplica en `BNG-NORTE-1`.

*Diagrama: **El camino lento: un pool nuevo para Las Acacias.** Seis participantes: Noelia, el repositorio, la revisión de un compañero, la tubería con el despliegue, `BNG-NORTE-2` y `BNG-NORTE-1`; el tiempo corre hacia abajo y la escala es de horas y días. ① Noelia cambia el archivo de datos. ② El repositorio genera la configuración y muestra la diferencia. ③ La tubería prueba que el pool nuevo no se pise con otro. ④ La tubería pide la revisión de un compañero, que aprueba. ⑤ El despliegue aplica el cambio en `BNG-NORTE-2` con un *commit* que se deshace solo si nadie lo confirma. ⑥ Se verifican sesiones y rechazos. ⑦ El mismo cambio en `BNG-NORTE-1`. A la izquierda, la duración típica de cada paso: minutos para generar y probar, horas para revisar, una ventana de mantenimiento para aplicar.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/02-el-recorrido-de-una-orden.html#02-diagrama-4))

El camino lento casi nunca tiene prisa, pero tiene una relación delicada con los otros dos: **abre las puertas que los caminos rápidos usan**. Si el área de producto lanza Hogar 1000, el perfil `PLAN-1000` tiene que existir en todos los BNG **antes** de que el servicio de órdenes escriba la primera fila con ese plan. Si el orden se invierte, el camino de ida le manda al BNG el nombre de un perfil que no conoce, y la sesión no abre o abre con un perfil por defecto. Por eso, en Fibra Ejemplo, el catálogo del BSS no habilita un plan nuevo hasta que Noelia confirma que el perfil está desplegado en toda la red.

## Sincrónico o por eventos: cuándo esperar la respuesta y cuándo encolar

Cada salto de los tres caminos se puede hacer de dos maneras. En una llamada **sincrónica** (*synchronous*), quien pregunta espera la respuesta antes de seguir, como en una llamada telefónica. En una comunicación **por eventos** (*event-driven*), deja el mensaje en una **cola** (*queue*), una lista de espera ordenada, y sigue con lo suyo; otro programa lo toma cuando puede, como un buzón de mensajes.

La regla para elegir es preguntarse **quién está esperando y cuánto puede esperar**:

| Salto | Cómo | Por qué |
|---|---|---|
| BNG → RADIUS (Access-Request) | Sincrónico, en milisegundos | La casa está esperando su dirección; no hay nada que encolar |
| BSS → servicio de órdenes | Se guarda y se encola; se contesta «recibida» enseguida | El BSS no debe esperar a la red, y la orden no se puede perder si la red tarda |
| Servicio de órdenes → BNG (CoA) | Sincrónico dentro del servicio: espera el ACK, con reintentos | El servicio necesita saber si la sesión cambió para marcar la orden |
| Servicio de órdenes → BSS (orden cumplida) | Por eventos | Al BSS le basta enterarse; nadie está esperando ese aviso |
| BNG → RADIUS (contabilidad) | Sincrónico, pero solo guarda y contesta; con mucho tráfico conviene encolarla | La contabilidad no debe frenar a las autenticaciones |
| Repositorio → BNG (configuración) | Sincrónico y vigilado por una persona | Es lento, raro y tiene que poder deshacerse |

*Diagrama: **Esperar o encolar.** Dos columnas con el mismo corte de Marcos. A la izquierda, todo sincrónico: el BSS llama al servicio, que escribe la base, manda el CoA y espera el ACK antes de contestar; si el BNG tarda, el BSS espera, y si algo se cae a la mitad, la orden se pierde y el BSS no sabe si se cumplió. A la derecha, con cola: el servicio guarda la orden y contesta al instante; un trabajador la toma de la cola, la aplica y la reintenta si falla. Debajo de cada columna, qué ve el BSS cuando el BNG no contesta: un error a los 30 segundos a la izquierda; «recibida» y, minutos después, «cumplida», a la derecha.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/02-el-recorrido-de-una-orden.html#02-diagrama-5))

La cola tiene un costo: el sistema queda **eventualmente consistente** (*eventually consistent*). Durante unos segundos, el BSS sabe que Marcos debe estar suspendido y su sesión todavía no lo está. Ese intervalo es el precio de no perder órdenes, y la reconciliación nocturna es la red de seguridad para los casos en que el intervalo no se cierra solo.

Ahora rompe el sistema a propósito.

> **Laboratorio interactivo: Quita una pieza**
>
> Apaga la base de suscriptores, la cola del servicio de órdenes o el BNG de respaldo, y lanza el mismo lote: un corte, una reconexión, un cambio de plan y una casa que se reconecta después de un corte de luz. Activa también la caída del BNG principal. Mira qué orden se pierde, cuál solo se retrasa y cuál ni se entera.
>
> Aprieta una pieza para apagarla (otra vez para encenderla). Los cambios se aplican al lote al instante.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/02-el-recorrido-de-una-orden.html#02-lab-2

## Lo que ya existe en el mercado

Nada de esto obliga a escribir todo desde cero. El servidor RADIUS, en particular, casi nunca se escribe: se usa uno existente y se le agrega la lógica propia. Algunos ejemplos públicos del mercado:

- **Servidores RADIUS.** **FreeRADIUS**, de código abierto y el más usado, con módulos para leer bases SQL y para delegar decisiones a un servicio propio (capítulo [6](https://aaramirez.github.io/automatizacion-del-bng/06-freeradius-por-dentro.html)); **Radiator**, comercial y muy configurable; y los servidores de políticas que venden los grandes fabricantes de redes.
- **Interfaces sobre FreeRADIUS.** **daloRADIUS** y **OpenWISP RADIUS** agregan pantallas web y una API para cargar clientes, planes y grupos.
- **Plataformas de gestión de proveedores de Internet** (*ISP management platforms*), como **Splynx**, **UISP** o **Sonar**, que juntan en un solo producto la facturación, el portal del cliente, la base de suscriptores y el envío de CoA. Son comunes en operadores pequeños y medianos.

La diferencia entre construir y comprar se discute con números en el capítulo [Operar y elegir](https://aaramirez.github.io/automatizacion-del-bng/16-operar-y-elegir.html). Lo que sirve desde ya es reconocer que todas esas opciones tienen las mismas seis piezas de este capítulo, aunque algunas vengan juntas en un mismo producto. Una plataforma que hace de BSS y de servicio de órdenes a la vez sigue teniendo que decidir quién es dueño de cada dato.

> **Un caso real.** Un operador FTTH de la región tenía el servidor RADIUS conectado directo a la base de datos de su sistema de facturación: para cada Access-Request, consultaba la tabla de clientes del BSS. Funcionó durante años, con pocos miles de clientes. Una madrugada, una tarea pesada de cierre de mes bloqueó esa tabla durante cuarenta minutos, justo cuando un corte de energía en una zona hizo que unas tres mil casas se reconectaran a la vez. Ninguna consiguió sesión hasta que terminó el cierre. La corrección fue separar las dos cosas: una base de suscriptores propia de RADIUS, alimentada por un servicio que recibe los cambios del BSS, y una reconciliación nocturna que compara las dos. La lección: el dueño del dato no tiene por qué ser quien lo sirve en tiempo real.

> **En la práctica.** Ante un «pagué y sigo cortado», el mapa de este capítulo da el orden de las preguntas, de izquierda a derecha. ¿El pago llegó al BSS? ¿El BSS mandó la orden de reconexión y el servicio de órdenes la recibió? ¿La fila de la base ya dice `activo`? ¿El CoA volvió con ACK? ¿Qué perfil tiene la sesión en el BNG? La primera respuesta que sea «no» dice dónde está el problema. La pantalla de soporte del capítulo [Operar y elegir](https://aaramirez.github.io/automatizacion-del-bng/16-operar-y-elegir.html) pone todas esas respuestas lado a lado.

Lo que se lleva Ramiro de seguir la orden de Marcos es una regla de arquitectura: **cada dato tiene un solo dueño; los demás sistemas guardan copias que hay que poder reconstruir.**

### Pruébate

- **¿Por qué el servidor RADIUS no consulta al BSS en cada Access-Request?**
  Respuesta: Porque una lentitud o una caída del BSS dejaría sin Internet a quien se conecta en ese momento, y porque el BSS no está hecho para aguantar cientos de consultas por segundo la noche en que vuelve la luz. RADIUS lee una copia propia, la base de suscriptores.
- **El servicio de órdenes recibe un corte. ¿Por qué escribe primero la base y después manda el CoA?**
  Respuesta: Para que cualquier sesión que se abra después, por ejemplo si la del cliente se cae en el medio, reciba ya el estado nuevo en su Access-Accept. Al revés, podría volver con el estado viejo.
- **Si el BSS dice que Marcos pagó y la base de suscriptores dice `suspendido`, ¿quién tiene razón y qué se hace?**
  Respuesta: El BSS, que es el dueño del estado de la cuenta. Se corrige la base y se manda el CoA de reconexión; la reconciliación nocturna existe para encontrar estas diferencias.
- **¿Por qué el perfil `PLAN-1000` tiene que estar desplegado en los BNG antes de que se venda el primer Hogar 1000?**
  Respuesta: Porque el camino de ida le va a mandar ese nombre al BNG en el Access-Accept, y si el BNG no lo conoce, la sesión no abre o abre con un perfil por defecto. El camino lento tiene que abrir la puerta antes de que el rápido la use.
- **¿Qué gana el sistema al encolar las órdenes del BSS en lugar de procesarlas mientras el BSS espera?**
  Respuesta: Que el BSS recibe «recibida» al instante aunque la red tarde, y que la orden no se pierde si algo se cae a la mitad: queda guardada y se reintenta. A cambio, durante unos segundos el estado deseado y el real no coinciden.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué significa que una operación sea idempotente, y por qué los métodos PUT y DELETE de HTTP se definen así y POST no?
   Pista: busca «idempotent HTTP methods [RFC 9110](https://www.rfc-editor.org/rfc/rfc9110)».
2. ¿Qué es el teorema CAP y qué tiene que ver con la «consistencia eventual»?
   Pista: busca «CAP theorem eventual consistency».
3. ¿Qué es el patrón «outbox transaccional» y qué problema resuelve cuando un servicio tiene que escribir en su base y además publicar un evento?
   Pista: busca «transactional outbox pattern».
4. ¿Qué productos se usan como colas de mensajes en los operadores, y en qué se diferencian una cola de tareas y un registro de eventos?
   Pista: busca «RabbitMQ vs Kafka».
5. ¿Qué norma o marco describe la separación entre BSS y OSS que usan los operadores, y quién la publica?
   Pista: busca «TM Forum eTOM Open Digital Architecture».

### Para saber más

- [BNG, capítulo «Cambiar en caliente»: el corte y la reconexión desde la red](https://aaramirez.github.io/bng/06-cambiar-en-caliente.html) · lectura
- [Arquitectura de los sistemas de un telco: el mapa de BSS, OSS y red](https://aaramirez.github.io/arquitectura-de-sistemas-telco/temario.html) · curso
- [Corte y reconexión, capítulo 44 de Cómo funciona un telco](https://aaramirez.github.io/telco/44-corte-y-reconexion.html) · lectura
- [RFC 5176: autorización dinámica en RADIUS, CoA y Disconnect (inglés)](https://www.rfc-editor.org/rfc/rfc5176) · norma
- [OpenWISP RADIUS: documentación de una interfaz de código abierto sobre FreeRADIUS (inglés)](https://openwisp-radius.readthedocs.io/) · referencia

---

# Un servidor RADIUS para el BNG en Python

*Cada vez que una casa de Las Acacias se conecta, BNG-NORTE-1 manda unos cien bytes por UDP y espera otros cien de vuelta. Este capítulo abre esos bytes: qué pregunta el BNG, cómo se reconoce a la casa, qué hay que contestarle y cómo se escribe, con una biblioteca pública de Python, el servidor que lo hace para varios BNG a la vez.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/automatizacion-del-bng/03-radius-en-bytes.html.

Ramiro tiene en la pantalla una captura de tráfico de `BNG-NORTE-1` de las 7:58 de un lunes, el minuto en que volvió la luz en Las Acacias. Cada línea es un paquete de unos cien bytes que va del BNG a `radius-1`, y otro parecido que vuelve. En un minuto hay más de doscientos pares. Si uno solo de esos pedidos se contesta mal, una casa se queda sin Internet; si se contesta tarde, el BNG lo repite, y el servidor recibe más trabajo justo cuando menos lo necesita.

Por eso Ramiro le pide a cada persona nueva del equipo lo mismo: antes de tocar el servidor, aprender a leer esos cien bytes. No el protocolo entero, que tiene su propio curso, sino lo que **un BNG** pregunta y lo que **un BNG** espera de vuelta. Con eso, el servidor que hay que escribir es sorprendentemente pequeño.

> **Imagínalo así.** Piensa en un formulario de papel con casillas numeradas que una oficina le manda a otra, siempre por correo y siempre con un número de trámite. La casilla 1 es el nombre, la 4 es quién lo manda, la 87 es por qué ventanilla entró. Quien contesta usa el mismo número de trámite, llena otras casillas («casilla 88: sala ACACIAS-CGN») y firma con un sello que solo conocen las dos oficinas. Si el correo se pierde, la primera oficina manda el mismo formulario otra vez, con el mismo número de trámite; la segunda, si ya lo había contestado, manda la misma respuesta, sin volver a estudiar el caso.

## El protocolo en una línea

**RADIUS** (*Remote Authentication Dial-In User Service*, servicio de autenticación remota de usuarios) es el protocolo con que el BNG pregunta, y está definido en la **[RFC 2865](https://www.rfc-editor.org/rfc/rfc2865)**. Viaja en **UDP** (*User Datagram Protocol*, protocolo de datagramas de usuario), el transporte sin conexión ni saludo previo, al puerto 1812 para la autenticación y al 1813 para la contabilidad. El BNG es el **cliente RADIUS**, que la norma llama **NAS** (*Network Access Server*, servidor de acceso a la red); el programa de este capítulo es el **servidor RADIUS**.

Cada paquete tiene una cabecera fija de 20 bytes y después una lista de **atributos** (*attributes*), las casillas del formulario:

- **Código** (1 byte): qué clase de mensaje es. `1` Access-Request, `2` Access-Accept, `3` Access-Reject, `4` Accounting-Request, `5` Accounting-Response.
- **Identificador** (1 byte): el número de trámite. Sirve para emparejar cada respuesta con su pregunta y para reconocer las repeticiones.
- **Largo** (2 bytes): cuántos bytes mide el paquete entero.
- **Autenticador** (*Authenticator*, 16 bytes): en la pregunta, un número al azar; en la respuesta, una firma calculada con el **secreto compartido** (*shared secret*), una clave que solo conocen ese BNG y el servidor.
- **Atributos**: cada uno con un byte de **tipo** (el número de la casilla), un byte de **largo** (que incluye esos dos bytes) y el **valor**, de hasta 253 bytes.

Esa forma de escribir los atributos se conoce como **TLV** (*Type-Length-Value*, tipo, largo y valor), y es lo único que hay que entender para leer cualquier paquete RADIUS. El BNG no ve la palabra `Framed-Pool`: ve un byte `88` (en hexadecimal, `58`), un largo y unas letras.

*Diagrama: **Un Access-Accept para Elena, byte por byte (reducido a cuatro atributos, como el del servidor mínimo de más abajo).** Arriba, la cabecera de 20 bytes en cuatro cajas: código `02` (Access-Accept), identificador `25` (el mismo del pedido), largo `00 49` (73 bytes) y los 16 bytes del autenticador, la firma con el secreto. Debajo, cuatro atributos, cada uno con su tipo, su largo y su valor en un color: `50 12` y 16 bytes de firma (`Message-Authenticator`); `58 0d` y las letras de `ACACIAS-CGN` (`Framed-Pool`); `55 06` y `00 00 03 84`, que es 900 (`Acct-Interim-Interval`); y `1a 10` con el número de fabricante `00 00 7e d9` (32473) y adentro `01 0a` y las letras de `PLAN-200` (el perfil de la marca X). A la derecha, la suma: 20 + 18 + 13 + 6 + 16 = 73 bytes.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/03-radius-en-bytes.html#03-diagrama-2))

El secreto compartido protege dos cosas: la clave del usuario, que viaja ocultada con él, y la respuesta, que el BNG verifica antes de obedecerla. Cómo se calculan esas firmas, por qué el esquema original es débil y qué es Blast-RADIUS están a fondo en el curso [RADIUS y AAA](https://aaramirez.github.io/radius-y-aaa/temario.html). Aquí alcanza con una consecuencia práctica: **con el secreto equivocado, no hay conversación**. El servidor descarta el pedido sin contestar, y el BNG cree que el servidor está caído.

## El Access-Request típico de una sesión PPPoE o IPoE

Esto es lo que manda `BNG-NORTE-1` cuando la casa de Elena abre su sesión **IPoE** (*IP over Ethernet*, IP sobre Ethernet). Es la salida real del BNG simulado del proyecto del curso:

```
Access-Request (id 37)   BNG-NORTE-1 -> radius-1:1812
  Message-Authenticator = (firma de 16 bytes)
  User-Name             = "OLT-NORTE-1 xpon 0/5/3:1"
  User-Password         = (oculta: la clave fija de las sesiones IPoE)
  NAS-Identifier        = "BNG-NORTE-1"
  NAS-IP-Address        = 192.0.2.11
  NAS-Port-Type         = Ethernet
  NAS-Port-Id           = "lag-1:2010.1301"
  Service-Type          = Framed-User
  ADSL-Agent-Circuit-Id = "OLT-NORTE-1 xpon 0/5/3:1"
  ADSL-Agent-Remote-Id  = "EJMP0001A2B3"
  Calling-Station-Id    = "00:00:5e:00:53:4b"
```

Cada atributo responde una de tres preguntas que el servidor necesita.

**¿Quién pregunta?** `NAS-Identifier` y `NAS-IP-Address` dicen qué BNG es. El servidor los usa para elegir el secreto, la marca y el pool que corresponden a ese equipo.

**¿Por dónde entró?** `NAS-Port-Id` es el puerto del BNG, escrito a la manera de cada marca: aquí, el enlace `lag-1` con la S-VLAN 2010 (todo Las Acacias) y la C-VLAN 1301 (la ONT 1). `NAS-Port-Type = Ethernet` dice que es una conexión Ethernet.

**¿Quién dice ser?** Aquí está la parte importante. En IPoE no hay usuario ni clave: la casa pidió su dirección con **DHCP** (*Dynamic Host Configuration Protocol*, protocolo de configuración dinámica de equipos) y nadie escribió nada. Lo que identifica a la casa lo agregó la OLT en el camino. Cuando el pedido DHCP de la ONT pasa por la `OLT-NORTE-1`, la OLT le pega la **opción 82** (*Relay Agent Information*, información del agente de retransmisión, [RFC 3046](https://www.rfc-editor.org/rfc/rfc3046)), con dos datos: el **identificador de circuito** (*Circuit-ID*), que dice por qué puerto y qué ONT entró, y el **identificador remoto** (*Remote-ID*), que en Fibra Ejemplo es el número de serie de la ONT. El BNG copia esos dos datos al Access-Request en `ADSL-Agent-Circuit-Id` y `ADSL-Agent-Remote-Id`, y como no hay usuario, usa también el circuito como `User-Name`. La clave es una fija, igual para todas las sesiones IPoE: no prueba nada, solo llena la casilla.

`Calling-Station-Id` es la dirección física (**MAC**, *Media Access Control*) del equipo de la casa. Sirve para el registro y para diagnosticar, pero casi nunca para identificar: cambia cada vez que se cambia el equipo.

*Diagrama: **De dónde sale la identidad de una casa IPoE.** Cuatro participantes: la ONT de la casa 14, la `OLT-NORTE-1`, `BNG-NORTE-1` y `radius-1`; el tiempo corre hacia abajo. ① La ONT manda un DHCP Discover sin ninguna identificación propia. ② La OLT le agrega la opción 82, con el circuito `OLT-NORTE-1 xpon 0/5/3:1` y el identificador remoto `EJMP0001A2B3`, y lo pasa al BNG por la S-VLAN 2010 y la C-VLAN 1301. ③ El BNG retiene el Discover y arma el Access-Request: copia el circuito en `User-Name` y en `ADSL-Agent-Circuit-Id`, el identificador remoto en `ADSL-Agent-Remote-Id` y las VLAN en `NAS-Port-Id`. ④ RADIUS contesta. ⑤ El BNG ofrece la dirección a la ONT, después de quitar la opción 82. A la derecha, quién escribe cada dato: la OLT la identidad, el BNG el puerto.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/03-radius-en-bytes.html#03-diagrama-3))

Con **PPPoE** (*Point-to-Point Protocol over Ethernet*, protocolo punto a punto sobre Ethernet), el pedido cambia en una cosa: el router de la casa sí manda usuario y clave, y el BNG los pone en `User-Name` y en `User-Password` o `CHAP-Password`, según el método que negociaron. La OLT agrega igual la identificación de la línea, porque también intercepta los mensajes de descubrimiento de PPPoE, y el BNG la copia a los mismos atributos `ADSL-Agent-*`. El proyecto del curso tiene unas cuentas PPPoE de un barrio antiguo de la central Norte, como `jgomez@fibraejemplo`, para probar ese caso.

Los atributos `ADSL-Agent-Circuit-Id` y `ADSL-Agent-Remote-Id` llevan «ADSL» en el nombre aunque la línea sea de fibra: los registró el DSL Forum, hoy Broadband Forum, en la época del cobre, y los publicó la **[RFC 4679](https://www.rfc-editor.org/rfc/rfc4679)**. El capítulo [Diccionarios y VSA](https://aaramirez.github.io/automatizacion-del-bng/04-diccionarios-y-vsa.html) los abre por dentro.

## Cómo reconocer al cliente: por usuario y clave, por la línea o por la ONT

Con lo que trae el pedido, el servidor puede reconocer a una casa de tres maneras. Cada operador elige una, o una combinación, y la elección tiene consecuencias que se pagan años después.

| Cómo | Qué mira | A favor | En contra |
|---|---|---|---|
| **Usuario y clave** (PPPoE) | `User-Name` y la clave | La cuenta sigue al cliente: si se muda de casa, el router se lleva la cuenta | Hay que cargar la clave en el router, y una clave copiada funciona en otra casa |
| **La línea** (IPoE) | `ADSL-Agent-Circuit-Id` | No hay nada que configurar en la casa; la identidad la pone la red | Si se mueve la fibra a otro puerto o cambia el número de ONT, la identidad cambia |
| **La ONT** | `ADSL-Agent-Remote-Id`, el número de serie | Si se mueve la fibra, la ONT sigue siendo la misma | Si se reemplaza la ONT, la identidad cambia |

En Las Acacias, Fibra Ejemplo reconoce por la línea, y por eso la cuenta RADIUS de cada casa es `OLT-NORTE-1 xpon 0/5/3:N`. En los barrios antiguos con PPPoE, reconoce por usuario y clave, **y además** ata cada cuenta a su línea cuando la conoce: si la cuenta `jgomez@fibraejemplo` aparece desde otro circuito, el servidor la rechaza, porque una clave copiada en otra casa no debería servir.

Ninguna opción es gratis. El caso que más se repite es el de un cambio en campo que no llega a la base: un técnico reemplaza una ONT o la mueve a otra posición del puerto, el gestor de OLT lo registra, pero nadie actualiza la fila en la base de suscriptores. La siguiente vez que la casa se conecta, el circuito o el número de serie ya no son los que la base conoce, y el servidor contesta **Access-Reject** (acceso rechazado) a una casa que está al día. El curso [Gestores de OLT](https://aaramirez.github.io/gestores-de-olt/temario.html) cuenta uno de esos casos, el de la casa 196 de Las Acacias, desde el lado de la OLT.

Fíjate también en lo que el servidor **no** decide aquí. Si la línea es de Marcos y Marcos está en mora, la casa está bien reconocida: no se la rechaza, se la acepta con el perfil `SUSPENDIDO`, para que pueda llegar al portal de pago. El Access-Reject es para lo que no se reconoce o no debe entrar: una línea que no es de nadie, una clave equivocada, una cuenta dada de baja.

Ahora contesta tú.

> **Laboratorio interactivo: Responde como servidor RADIUS del operador**
>
> Llegan, uno por uno, los pedidos de seis casas de Las Acacias. Mira qué trae cada Access-Request, búscalo en la base por su línea y decide: rechazar, o aceptar con `PLAN-200`, `PLAN-500` o `SUSPENDIDO`. Mira los atributos que le devuelves al BNG, qué vive la casa y si contestaste como un servidor bien configurado.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/03-radius-en-bytes.html#03-lab-1

## El Access-Accept que espera el BNG

Si la casa es clienta, el servidor contesta **Access-Accept** (acceso aceptado) con los atributos que el BNG necesita para armar la sesión. Esta es la respuesta real del servidor del proyecto para Elena:

```
Access-Accept (id 37)   radius-1 -> BNG-NORTE-1
  Message-Authenticator = (firma de 16 bytes)
  Framed-Pool           = "ACACIAS-CGN"
  Delegated-IPv6-Prefix = 2001:db8:1200:3100::/56
  Framed-IPv6-Pool      = "NORTE1-WAN6"
  X-Perfil-Servicio     = "PLAN-200"
  Acct-Interim-Interval = 900
  Class                 = "cli=48211;plan=200"
  X-Grupo-NAT           = "CGNAT-RESIDENCIAL"
```

Lo que el BNG espera se agrupa en cuatro familias:

**La dirección.** O un pool, o una dirección exacta. `Framed-Pool` le dice de qué pool propio sacarla: el nombre tiene que existir en la configuración del BNG. `Framed-IP-Address` le da una dirección fija, como las de `198.51.100.0/25`, y solo va para quien la contrató; es un dato del cliente, no del pool. Para IPv6, `Delegated-IPv6-Prefix` le entrega a la casa un bloque propio y `Framed-IPv6-Pool` dice de dónde sacar la dirección del enlace.

**El plan.** El perfil de velocidad, por nombre. Aquí aparece la marca: `BNG-NORTE-1` es de la marca X, que lo recibe en su atributo propio `X-Perfil-Servicio`. Otra marca lo pediría de otra forma, y de eso trata el capítulo siguiente. Lo mismo vale para el grupo de CGNAT, `X-Grupo-NAT`.

**La VLAN.** En una sesión residencial, la VLAN **no viene en la respuesta**: la sesión ya llegó por la S-VLAN 2010 y la C-VLAN 1301, y eso es parte de su identidad. Hay casos en que RADIUS sí decide algo de ese estilo, por ejemplo poner a una empresa en un contexto de enrutamiento propio (una **VRF**, *Virtual Routing and Forwarding*, tabla de enrutamiento virtual), pero se hace con atributos de fabricante y es raro en una red de hogares. Si el servidor manda una VLAN que no corresponde, el BNG la ignora o rechaza la sesión, según la marca.

**Los tiempos.** `Acct-Interim-Interval = 900` pide un aviso de contabilidad cada quince minutos ([RFC 2869](https://www.rfc-editor.org/rfc/rfc2869)). `Session-Timeout`, si viene, es la duración máxima de la sesión en segundos: no se manda a Elena, pero sí a un cliente de prepago o en prueba, para que la sesión venza sola. `Idle-Timeout` cerraría la sesión tras un rato sin tráfico; en fibra casi nunca se usa.

Y una nota para después: `Class` es un texto que el BNG no interpreta y devuelve tal cual en cada registro de contabilidad. El servidor pone ahí el número de cliente y el plan, para que quien procese la contabilidad sepa de quién es sin volver a buscar.

> **Laboratorio interactivo: Arma el Access-Accept del plan de 500 Mbps**
>
> Elige el plan, la dirección, la VLAN y los tiempos de la respuesta para la casa de Carmen. Mira los bytes que salen hacia el BNG, atributo por atributo, y lo que el BNG aplica a la sesión: velocidad, dirección, VLAN y cuánto dura. Prueba con un perfil o un pool que el BNG no tiene configurado.
>
> La cabecera y las dos firmas se muestran como «··» porque dependen del secreto y del pedido. El resto son los bytes exactos de cada atributo, los mismos que arma pyrad.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/03-radius-en-bytes.html#03-lab-2

## Un servidor en Python con una biblioteca pública

Nada de esto hay que programarlo byte por byte. **pyrad** es una biblioteca pública de Python que arma y lee paquetes RADIUS a partir de un **diccionario** (*dictionary*), un archivo de texto que dice qué número y qué tipo tiene cada atributo. Con ella, un servidor que reconoce casas por su línea y contesta con su perfil cabe en una pantalla:

```
import asyncio
from pyrad import dictionary, packet
from pyrad.server import RemoteHost
from pyrad.server_async import ServerAsync

# La base de suscriptores, reducida a un diccionario de Python
SUSCRIPTORES = {
    "OLT-NORTE-1 xpon 0/5/3:1": {"plan": "PLAN-200", "estado": "activo"},
    "OLT-NORTE-1 xpon 0/5/0:27": {"plan": "PLAN-500", "estado": "suspendido"},
}

class ServidorMinimo(ServerAsync):
    def handle_auth_packet(self, protocol, pkt, addr):
        linea = pkt["User-Name"][0]
        cliente = SUSCRIPTORES.get(linea)
        if cliente is None:
            respuesta = self.CreateReplyPacket(pkt, **{"Reply-Message": "línea desconocida"})
            respuesta.code = packet.AccessReject
        else:
            perfil = "SUSPENDIDO" if cliente["estado"] == "suspendido" else cliente["plan"]
            respuesta = self.CreateReplyPacket(pkt, **{
                "Framed-Pool": "ACACIAS-CGN",
                "X-Perfil-Servicio": perfil,
                "Acct-Interim-Interval": 900,
            })
            respuesta.code = packet.AccessAccept
        protocol.send_response(respuesta, addr)

    def handle_acct_packet(self, protocol, pkt, addr):
        protocol.send_response(self.CreateReplyPacket(pkt), addr)

    def handle_coa_packet(self, protocol, pkt, addr):
        pass  # este servidor no recibe CoA: los recibe el BNG

    def handle_disconnect_packet(self, protocol, pkt, addr):
        pass

async def main():
    servidor = ServidorMinimo(
        auth_port=18120, acct_port=18130,
        dictionary=dictionary.Dictionary("diccionarios/dictionary", "diccionarios/dictionary.marca_x"),
        hosts={"127.0.0.1": RemoteHost("127.0.0.1", b"secreto-norte-1", "BNG-NORTE-1")},
    )
    await servidor.initialize_transports(enable_auth=True, enable_acct=True, addresses=["127.0.0.1"])
    print("escuchando en 127.0.0.1:18120 y 18130")
    await asyncio.Event().wait()

asyncio.run(main())
```

Tres cosas para leer en ese código. **`hosts`** es la lista de clientes: solo los BNG que están ahí, con su secreto, reciben respuesta. **`CreateReplyPacket`** arma la respuesta con el mismo identificador del pedido y la firma correcta; la biblioteca, además, le agrega un `Message-Authenticator`. Y **la decisión cabe en tres líneas**: buscar la línea, elegir el perfil según el estado y contestar. El resto es transporte.

Una advertencia práctica: pyrad tiene dos servidores. El clásico, `pyrad.server.Server`, usa una función del sistema (`select.poll`) que no existe en Windows; el de este ejemplo, `ServerAsync`, usa **asyncio**, el motor de tareas concurrentes de Python, y funciona en Windows, macOS y Linux. El proyecto del curso usa pyrad solo para armar y leer paquetes, con su propio bucle de asyncio. Si quieres correr un servidor así de chico, el proyecto trae uno en `soluciones/cap03/servidor_minimo.py`, que además repite la misma respuesta ante una retransmisión: se levanta con `python -m soluciones.cap03.servidor_minimo` y escucha en el puerto 1912.

El servidor de verdad, `radius_servidor/servidor.py` en el proyecto, hace lo mismo con más cuidado, en cuatro etapas con los nombres que usa FreeRADIUS, para poder compararlos en el capítulo [FreeRADIUS por dentro](https://aaramirez.github.io/automatizacion-del-bng/06-freeradius-por-dentro.html): **authorize** (busca al suscriptor en la base SQLite por la línea o por el usuario), **authenticate** (comprueba la clave PAP o CHAP, o en IPoE la clave fija y la línea), **post-auth** (según el estado y el plan arma el Access-Accept o el Reject, traduciendo el plan a la marca del BNG) y, por el otro puerto, **accounting**. Cada pedido deja una línea en pantalla y otra en un registro JSON.

*Diagrama: **Lo que pasa dentro del servidor con cada pedido.** De izquierda a derecha, una cadena de cajas: el socket UDP del puerto 1812; la lista de clientes, que reconoce al BNG y elige su secreto (si no lo conoce, el paquete se descarta en silencio); la caché de respuestas recientes, que detecta las retransmisiones y devuelve la misma respuesta; la verificación de la firma; las tres etapas (authorize, que consulta la base de suscriptores; authenticate; post-auth, que consulta la tabla de traducción de la marca); y el armado de la respuesta, que vuelve por el mismo socket y se guarda en la caché. Debajo, el registro JSON que deja cada pedido. Las cajas que descartan sin contestar están marcadas en naranja.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/03-radius-en-bytes.html#03-diagrama-4))

### Práctica (en la terminal): Pregúntale al servidor del curso como lo haría un BNG

Vas a levantar el servidor RADIUS del proyecto con todo el detalle a la vista y mandarle cinco pedidos: la casa de Elena, una línea que no es de nadie, una cuenta PPPoE desde una línea que no es la suya, un pedido firmado con el secreto de otro BNG y una retransmisión. Necesitas el proyecto instalado (práctica del capítulo 2). En una terminal, con el entorno activado:

```
python -m radius_servidor init --borrar
python -m radius_servidor -v --auth 1812 --acct 1813
```

En otra terminal, en la misma carpeta y con el entorno activado:

```
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/3:1"
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/3:63"
python -m herramientas.radclient auth --usuario jgomez@fibraejemplo --clave gomez-2024 --chap --circuito "OLT-NORTE-1 xpon 0/5/3:2"
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/3:1" --secreto secreto-norte-2
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/3:1" --repetir
```

1. Con el primero, compara el pedido y la respuesta con los de este capítulo, y lee en la primera terminal las tres etapas que recorrió.
2. Con el segundo y el tercero, mira el motivo de cada Access-Reject en `Reply-Message` y en la etapa donde se decidió.
3. Con el cuarto, mira qué escribe cada terminal.
4. Con el quinto, mira la última línea de la salida.

**Qué observar:** Elena recibe su Access-Accept con `PLAN-200`, y la línea `0/5/3:63` un Reject en la etapa `authorize`, porque no está en la base. La cuenta `jgomez@fibraejemplo` tiene la clave correcta, pero el servidor la rechaza en `authenticate` porque está atada a la línea `OLT-NORTE-2 xpon 0/1/2:7`. Con el secreto de `BNG-NORTE-2`, el servidor descarta el pedido sin contestar y el cliente lo intenta tres veces, con los mismos bytes, antes de rendirse: desde el lado del BNG, un secreto equivocado se ve igual que un servidor caído. La retransmisión recibe la misma respuesta, byte por byte, y el servidor avisa que no volvió a decidir.

## Varios BNG, un servidor: un cliente RADIUS y un secreto por cada BNG

`radius-1` no atiende a un BNG sino a varios: `BNG-NORTE-1`, `BNG-NORTE-2` y, en el proyecto, `BNG-SUR-1`, de otra marca. Para el servidor, cada uno es un **cliente RADIUS** distinto, con tres datos propios: su dirección, su secreto y su marca.

**Un secreto por BNG, nunca el mismo.** En el proyecto, `BNG-NORTE-1` usa `secreto-norte-1` y `BNG-NORTE-2`, `secreto-norte-2`. Si todos compartieran uno, robar la configuración de un equipo daría la llave de todos, y rotarlo obligaría a cambiar todos los BNG en la misma noche. Con uno por equipo, se rota de a uno. Dónde se guardan y cómo se rotan es tema del capítulo [Seguridad](https://aaramirez.github.io/automatizacion-del-bng/14-seguridad.html); aquí basta con que el código nunca los tenga escritos: en el proyecto viven en un archivo aparte, `secretos.yaml`, y se pueden reemplazar con variables de entorno.

**Cómo se reconoce al cliente.** La norma reconoce al cliente por la dirección de origen del paquete, y así debe hacerse en producción: un `NAS-Identifier` lo puede escribir cualquiera. En tu computadora, en cambio, todos los BNG simulados salen de `127.0.0.1`, así que el servidor del proyecto los distingue por su `NAS-Identifier` y verifica la firma con el secreto de ese BNG. Es un atajo de laboratorio, y el código lo dice.

**La marca viaja con el cliente.** El servidor sabe que `BNG-NORTE-1` es de la marca X y `BNG-SUR-1` de la marca Y porque lo dice su inventario, `inventario.yaml`. Con eso elige cómo traducir el plan, y por eso la misma casa recibe atributos distintos según qué BNG pregunte.

**La firma, exigida.** Además del secreto, el servidor del proyecto exige el atributo `Message-Authenticator` ([RFC 2869](https://www.rfc-editor.org/rfc/rfc2869)) en cada Access-Request y descarta los que no lo traen. Es la defensa recomendada contra Blast-RADIUS, el ataque publicado en 2024 que permite falsificar respuestas cuando ese atributo falta. El ataque y sus detalles están en [RADIUS y AAA](https://aaramirez.github.io/radius-y-aaa/temario.html); cómo comprobar que cada BNG de la flota lo manda, en el capítulo [Seguridad](https://aaramirez.github.io/automatizacion-del-bng/14-seguridad.html).

## Retransmisiones del BNG y respuestas repetidas: responder igual al mismo pedido

UDP no garantiza la entrega. Si el BNG no recibe respuesta en unos segundos, **retransmite** (*retransmits*): manda el mismo pedido otra vez, con el mismo identificador y el mismo autenticador. Después de unos intentos, prueba con el otro servidor.

Eso le plantea al servidor un problema sutil. Una retransmisión puede llegar porque se perdió el pedido, y entonces es la primera vez que el servidor lo ve; o porque se perdió la **respuesta**, y entonces el servidor ya decidió y contestó. En el segundo caso, el servidor **no debe volver a decidir**. Si entre la primera respuesta y la retransmisión la base cambió, por ejemplo porque el servicio de órdenes suspendió al cliente en ese segundo, el servidor contestaría dos cosas distintas al mismo pedido, y el BNG podría quedarse con cualquiera de las dos. Peor, en la contabilidad, un registro repetido tratado como nuevo se guardaría dos veces.

La regla, recomendada en la **[RFC 5080](https://www.rfc-editor.org/rfc/rfc5080)**, es simple: **el mismo pedido recibe la misma respuesta**. El servidor reconoce un pedido repetido por tres datos (de dónde vino, su identificador y su autenticador), guarda cada respuesta unos segundos y, si llega el mismo pedido, devuelve los mismos bytes sin pasar por la base. El servidor del proyecto las guarda 30 segundos, más de lo que cualquier BNG insiste.

*Diagrama: **Una respuesta perdida y su retransmisión.** Tres participantes: `BNG-NORTE-1`, `radius-1` con su caché de respuestas, y la base de suscriptores; el tiempo corre hacia abajo. ① El BNG manda el Access-Request de la casa 14 con identificador 37. ② El servidor busca la línea en la base y ③ contesta Access-Accept, que se pierde en la red; a la vez guarda la respuesta en la caché. ④ A los tres segundos, el BNG retransmite el mismo pedido, con el mismo identificador y el mismo autenticador. ⑤ El servidor lo encuentra en la caché y devuelve los mismos bytes sin consultar la base. A la derecha, el caso que se evita: si el servidor volviera a decidir y la base hubiera cambiado en el medio, el mismo pedido tendría dos respuestas distintas.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/03-radius-en-bytes.html#03-diagrama-1))

La caché tiene un costo, y conviene saberlo: si en esos 30 segundos el estado del cliente cambia, la retransmisión recibe la respuesta vieja. No es un problema, porque es la misma respuesta que el BNG debería haber recibido la primera vez; el cambio llegará por un CoA o en la próxima sesión.

### Práctica (en la terminal): Encuentra una retransmisión en una captura pública

El wiki de Wireshark, el analizador de tráfico gratuito, publica capturas de ejemplo. Vas a descargar una con tráfico RADIUS y buscar en ella respuestas, rechazos y un pedido repetido. Necesitas **Wireshark** instalado (es gratuito, para Windows, macOS y Linux); no capturas nada de tu red, solo abres un archivo.

```
# Windows (PowerShell)
curl.exe -L -o radius_localhost.pcapng https://wiki.wireshark.org/uploads/__moin_import__/attachments/SampleCaptures/radius_localhost.pcapng

# macOS y Linux
curl -L -o radius_localhost.pcapng https://wiki.wireshark.org/uploads/__moin_import__/attachments/SampleCaptures/radius_localhost.pcapng
```

1. Abre el archivo en Wireshark y escribe el filtro `radius`. Son 19 paquetes entre un cliente y un servidor en la misma máquina.
2. Filtra `radius.code == 2` para ver los Access-Accept y abre uno: busca `Framed-IP-Address`, `Service-Type` y `Framed-Protocol`.
3. Filtra `radius.code == 3` para ver los Access-Reject y fíjate en el largo de cada uno.
4. Filtra `radius.id == 184` y compara los paquetes que aparecen: el identificador, el autenticador y la hora.

**Qué observar:** los Accept traen la dirección y el tipo de servicio, como los de un BNG; uno de los Reject mide 20 bytes, solo la cabecera, sin ningún atributo que explique el motivo. Con el identificador 184 aparecen tres pedidos idénticos, con el mismo autenticador, separados por unos segundos y sin ninguna respuesta: es un cliente que retransmite porque el servidor no contesta. Un servidor que hubiera contestado al tercero tendría que haber contestado lo mismo que al primero. La captura usa un usuario y una clave, como una sesión PPPoE, no una línea.

> **Un caso real.** Un operador FTTH de la región migró sus sesiones de PPPoE a IPoE barrio por barrio. En el primer barrio, el servidor RADIUS reconocía a las casas por el identificador de circuito, tal como lo mandaba la OLT de una marca. Al pasar al segundo barrio, con OLT de otra marca, la mitad de las casas no conectaba: esa OLT escribía el circuito con otro formato, con barras donde la primera usaba dos puntos, y ninguna línea coincidía con la base. Lo resolvieron con una función de normalización en el servidor, que convierte cualquier formato de circuito a uno solo antes de buscar, y con una prueba por marca de OLT en la tubería. La lección: el identificador de la línea es un texto que escribe un equipo de un fabricante; el servidor no debe asumir su forma, sino normalizarla y probarla.

> **En la práctica.** Cuando una casa «tiene luz pero no navega», los registros del servidor RADIUS dicen mucho en una línea. Si no hay ningún pedido de esa línea, el problema está antes: la OLT, la ONT o el BNG. Si hay pedidos y ninguna respuesta, el BNG probablemente tiene un secreto equivocado o el servidor lo está descartando. Si hay un Access-Reject, el motivo dice qué buscar: una línea desconocida suele ser un cambio en campo que no llegó a la base. Y si hay un Access-Accept, el servidor hizo su trabajo y hay que mirar la sesión en el BNG.

La frase que Ramiro escribe en el README del servidor resume el capítulo: **el servidor RADIUS del operador traduce «esta línea es de este cliente con este plan» en los atributos que el BNG entiende.**

### Pruébate

- **En una sesión IPoE de Las Acacias no hay usuario ni clave. ¿De dónde sale la identidad que llega al servidor?**
  Respuesta: De la opción 82 que la OLT agrega al pedido DHCP de la ONT: el identificador de circuito (la línea) y el identificador remoto (el número de serie de la ONT). El BNG los copia a `ADSL-Agent-Circuit-Id` y `ADSL-Agent-Remote-Id`, y usa el circuito también como `User-Name`.
- **¿Qué tres datos del paquete usa el servidor para reconocer una retransmisión, y qué hace cuando la reconoce?**
  Respuesta: La dirección de origen, el identificador y el autenticador del pedido. Devuelve la misma respuesta que guardó, byte por byte, sin volver a consultar la base ni decidir de nuevo.
- **Un BNG nuevo se configuró con un secreto equivocado. ¿Qué ve el BNG y qué ve el servidor?**
  Respuesta: El servidor descarta los pedidos sin contestar, porque la firma no coincide. El BNG no recibe respuesta, reintenta y termina creyendo que el servidor está caído.
- **¿Por qué el Access-Accept de una casa residencial no lleva la VLAN?**
  Respuesta: Porque la sesión ya llegó por su S-VLAN y su C-VLAN, que son parte de su identidad. RADIUS decide el plan, la dirección y los tiempos, no la VLAN por la que entra la casa.
- **¿Qué gana un operador al atar cada cuenta PPPoE a su línea, y qué pierde?**
  Respuesta: Gana que una clave copiada no funcione en otra casa. Pierde comodidad: si el cliente se muda o la fibra cambia de puerto, hay que actualizar la línea en la base o la cuenta deja de funcionar.
- **En el Access-Accept de Elena, `Framed-Pool` mide 13 bytes. ¿De dónde sale ese número?**
  Respuesta: Dos bytes de cabecera (tipo 88 y largo) más las 11 letras de `ACACIAS-CGN`.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Cómo oculta RADIUS la clave del usuario en `User-Password` y por qué ese método se considera débil hoy?
   Pista: busca «RADIUS User-Password MD5 hiding [RFC 2865](https://www.rfc-editor.org/rfc/rfc2865) section 5.2».
2. ¿Qué es el agente intermedio de PPPoE (*PPPoE Intermediate Agent*) y cómo agrega la OLT la identificación de la línea a una sesión PPPoE?
   Pista: busca «PPPoE intermediate agent TR-101 vendor-specific tag».
3. ¿Qué es HMAC-MD5, la función que firma el `Message-Authenticator`, y en qué se diferencia de un MD5 simple?
   Pista: busca «HMAC [RFC 2104](https://www.rfc-editor.org/rfc/rfc2104)».
4. ¿Qué es asyncio en Python y en qué se diferencia de usar un hilo por pedido?
   Pista: busca «Python asyncio event loop vs threads».
5. ¿Por qué las direcciones MAC de los ejemplos empiezan con `00:00:5e:00:53` y quién reservó ese bloque?
   Pista: busca «[RFC 7042](https://www.rfc-editor.org/rfc/rfc7042) documentation MAC addresses».

### Para saber más

- [RADIUS y AAA: el protocolo a fondo, del paquete a RadSec](https://aaramirez.github.io/radius-y-aaa/temario.html) · curso
- [RFC 2865: Remote Authentication Dial In User Service (inglés)](https://www.rfc-editor.org/rfc/rfc2865) · norma
- [RFC 5080: problemas comunes de las implementaciones de RADIUS, con la detección de duplicados (inglés)](https://www.rfc-editor.org/rfc/rfc5080) · norma
- [RFC 3046: la opción 82 de DHCP, información del agente de retransmisión (inglés)](https://www.rfc-editor.org/rfc/rfc3046) · norma
- [pyrad: biblioteca RADIUS para Python, en GitHub (inglés)](https://github.com/pyradius/pyrad) · herramienta
- [BNG, capítulo «RADIUS a fondo»: la misma conversación vista desde el BNG](https://aaramirez.github.io/bng/05-radius.html) · lectura

---

# Diccionarios y atributos de fabricante (VSA)

*El día que llega un BNG de otra marca, el plan de 500 Mbps que RADIUS mandaba en una línea ya no sirve: la marca nueva no tiene perfiles con nombre y quiere las velocidades escritas. Este capítulo explica cómo se describen los atributos, por qué cada fabricante trae los suyos y cómo se escribe el plan una sola vez para todas las marcas.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/automatizacion-del-bng/04-diccionarios-y-vsa.html.

Un martes por la mañana, Noelia entra a la reunión con una noticia: para la central Sur, que atiende al barrio Los Pinos, Fibra Ejemplo compró un BNG de otra marca. Se llamará `BNG-SUR-1`, es de la marca Y, y llega en tres semanas. Ramiro abre el manual del equipo y busca cómo se le pide el plan. No encuentra ningún atributo para nombrar un perfil. La marca Y quiere las velocidades escritas en kilobits por segundo, en dos atributos propios, y el portal de pago se arma con un filtro y una dirección de redirección.

El servidor RADIUS de Fibra Ejemplo, hasta ese día, mandaba `X-Perfil-Servicio = "PLAN-500"` a todo el mundo. Si lo sigue haciendo, las casas de Los Pinos se conectarán con lo que la marca Y haga por defecto con un atributo que no entiende. Ramiro tiene tres semanas para que el mismo plan llegue bien escrito a las dos marcas, y para que la próxima marca, si llega, sea un archivo nuevo y no una reescritura.

> **Imagínalo así.** Piensa en un restaurante con tres cocinas que trabajan distinto. La primera tiene el menú impreso: el mesero dice «un número 5» y la cocina sabe qué es. La segunda no tiene menú: hay que decirle «200 gramos de arroz, 150 de pollo, sin sal». La tercera recibe la comanda en una sola línea, con su propio formato: «arroz/pollo», y un número de mesa que dice si se sirve completo o solo el café. El cliente pidió lo mismo en las tres mesas. El mesero lleva una libreta con una página por cocina, y es el único que sabe cómo habla cada una. Si mañana abren una cuarta cocina, se agrega una página a la libreta; el cliente sigue pidiendo igual.

En el servidor, el cliente que pide es el plan del negocio, las cocinas son las marcas de BNG y la libreta es la **capa de traducción** que este capítulo construye. Pero antes hay que entender el idioma en que están escritas las páginas.

## El diccionario: nombre, número y tipo de cada atributo

En la red, un atributo RADIUS no tiene nombre: tiene un número de tipo, un largo y un valor (capítulo [3](https://aaramirez.github.io/automatizacion-del-bng/03-radius-en-bytes.html)). Los nombres son para las personas y los programas, y los pone un **diccionario** (*dictionary*): un archivo de texto que dice, para cada atributo, cómo se llama, qué número tiene y de qué **tipo de dato** (*data type*) es su valor. El formato más usado es el de FreeRADIUS, que también entiende la biblioteca pyrad del proyecto del curso. Estas son unas líneas del diccionario estándar del proyecto, `diccionarios/dictionary`:

```
ATTRIBUTE   User-Name               1    string
ATTRIBUTE   User-Password           2    string   encrypt=1
ATTRIBUTE   Framed-IP-Address       8    ipaddr
ATTRIBUTE   Class                   25   octets
ATTRIBUTE   Vendor-Specific         26   octets
ATTRIBUTE   Session-Timeout         27   integer
ATTRIBUTE   Acct-Interim-Interval   85   integer
ATTRIBUTE   Framed-Pool             88   string
ATTRIBUTE   Delegated-IPv6-Prefix   123  ipv6prefix
VALUE       Service-Type    Framed-User   2
```

Cada línea `ATTRIBUTE` tiene cuatro campos: la palabra clave, el **nombre**, el **número** y el **tipo**. Las líneas `VALUE` les dan nombre a los valores de un atributo entero: `Service-Type = Framed-User` viaja como el número 2. Y `encrypt=1` avisa que ese valor viaja ocultado con el secreto.

El tipo decide cómo se escriben los bytes del valor:

| Tipo | Qué es | Cómo viaja | Ejemplo |
|---|---|---|---|
| `string` | Texto | Los bytes del texto, sin terminador | `Framed-Pool = "ACACIAS-CGN"`: 11 bytes |
| `octets` | Bytes sin interpretar | Tal cual | `Class`, una nota opaca |
| `integer` | Entero sin signo | 4 bytes, el más significativo primero | `Acct-Interim-Interval = 900`: `00 00 03 84` |
| `ipaddr` | Dirección IPv4 | 4 bytes | `198.51.100.25`: `c6 33 64 19` |
| `ipv6prefix` | Prefijo IPv6 | Un byte reservado, un byte de largo y el prefijo | `2001:db8:1200:3100::/56` |
| `date` | Fecha y hora | Segundos desde 1970, en 4 bytes | `Event-Timestamp` |

La **[RFC 8044](https://www.rfc-editor.org/rfc/rfc8044)** reunió en un solo documento los tipos de datos de RADIUS, que estaban repartidos en muchas normas.

*Diagrama: **Del diccionario a los bytes, y vuelta.** Arriba, una línea del diccionario partida en sus cuatro campos: `ATTRIBUTE`, el nombre `Framed-Pool`, el número `88` y el tipo `string`. Debajo, dos programas que tienen ese mismo diccionario: el servidor RADIUS, que lo usa para **escribir** (del nombre al byte `58`), y el BNG, que lo usa para **leer** (del byte `58` al nombre). Entre los dos, el cable, donde solo viajan números: `58 0d` y once letras. A la derecha, el caso que falla: un programa sin esa línea en su diccionario recibe los mismos bytes y solo puede mostrar «atributo 88, 13 bytes».* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/04-diccionarios-y-vsa.html#04-diagrama-1))

La consecuencia práctica es la idea del diccionario: **el servidor y el BNG tienen que tener el mismo diccionario**, o por lo menos estar de acuerdo en los números que usan. Si el servidor tiene una versión más nueva con un atributo que el BNG no conoce, el BNG recibe bytes que no sabe interpretar, y según la marca los ignora, los registra como desconocidos o rechaza la respuesta entera.

### Práctica (en la terminal): Lee los diccionarios públicos y el registro de números de empresa

Vas a buscar en los diccionarios de FreeRADIUS los atributos de este capítulo, con su número y su tipo, y en el registro de la IANA los números de empresa que usa el curso. Solo lees archivos públicos.

```
# Windows (PowerShell)
curl.exe -s https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/share/dictionary.rfc2865 | Select-String 'Framed-IP-Address|Class|Vendor-Specific|Session-Timeout'
curl.exe -s https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/share/dictionary.rfc2869 | Select-String 'Message-Authenticator|Acct-Interim-Interval|NAS-Port-Id|Framed-Pool'
curl.exe -s https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/share/dictionary.rfc6929 | Select-String 'ATTRIBUTE'
curl.exe -s https://www.iana.org/assignments/enterprise-numbers.txt | Select-String -Context 0,2 -Pattern '^32473$','^3561$'

# macOS y Linux
curl -s https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/share/dictionary.rfc2865 | grep -E 'Framed-IP-Address|Class|Vendor-Specific|Session-Timeout'
curl -s https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/share/dictionary.rfc2869 | grep -E 'Message-Authenticator|Acct-Interim-Interval|NAS-Port-Id|Framed-Pool'
curl -s https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/share/dictionary.rfc6929 | grep ATTRIBUTE
curl -s https://www.iana.org/assignments/enterprise-numbers.txt | grep -A 2 -E '^(32473|3561)$'
```

1. En las dos primeras salidas, anota el número y el tipo de cada atributo y compáralos con las tablas de este capítulo.
2. En la tercera, mira los números de los atributos extendidos: tienen un punto en el medio.
3. En la cuarta, lee a quién pertenece cada número de empresa. El archivo pesa unos 5 MB: tarda unos segundos.

**Qué observar:** `Vendor-Specific` aparece con el número 26 y un tipo especial, `vsa`, porque no es un atributo como los demás sino una caja para los de cada fabricante. Los extendidos se numeran `241.26`, `245.26` y así: un número de la norma, un punto y un número adentro. En el registro, el 3561 es del Broadband Forum («antes DSL Forum») y el 32473 está reservado para documentación por la [RFC 5612](https://www.rfc-editor.org/rfc/rfc5612): no es de ningún fabricante, y por eso el curso lo usa para la marca X inventada.

## Los atributos estándar que más se usan con un BNG

De los cerca de doscientos atributos estándar, un BNG de operador de fibra usa en la respuesta un puñado. Conviene conocerlos de memoria, con su número, porque aparecen en todas las capturas y en todos los registros:

| Atributo | Número y norma | Tipo | Para qué lo usa el BNG |
|---|---|---|---|
| `Framed-IP-Address` | 8 · [RFC 2865](https://www.rfc-editor.org/rfc/rfc2865) | `ipaddr` | La dirección IPv4 exacta: la IP fija de un cliente |
| `Framed-Pool` | 88 · [RFC 2869](https://www.rfc-editor.org/rfc/rfc2869) | `string` | El nombre del pool del que sacar la dirección |
| `Session-Timeout` | 27 · [RFC 2865](https://www.rfc-editor.org/rfc/rfc2865) | `integer` | La duración máxima de la sesión, en segundos: prepago y pruebas |
| `Idle-Timeout` | 28 · [RFC 2865](https://www.rfc-editor.org/rfc/rfc2865) | `integer` | Segundos sin tráfico antes de cerrar; casi no se usa en fibra |
| `Acct-Interim-Interval` | 85 · [RFC 2869](https://www.rfc-editor.org/rfc/rfc2869) | `integer` | Cada cuántos segundos mandar un aviso de contabilidad |
| `Delegated-IPv6-Prefix` | 123 · [RFC 4818](https://www.rfc-editor.org/rfc/rfc4818) | `ipv6prefix` | El bloque IPv6 que se le delega a la casa |
| `Framed-IPv6-Pool` | 100 · [RFC 3162](https://www.rfc-editor.org/rfc/rfc3162) | `string` | El pool IPv6 del enlace con la casa |
| `Class` | 25 · [RFC 2865](https://www.rfc-editor.org/rfc/rfc2865) | `octets` | Una nota que el BNG devuelve en cada registro de contabilidad |
| `Filter-Id` | 11 · [RFC 2865](https://www.rfc-editor.org/rfc/rfc2865) | `string` | El nombre de un filtro ya configurado en el BNG |
| `Message-Authenticator` | 80 · [RFC 2869](https://www.rfc-editor.org/rfc/rfc2869) | `octets` | La firma de todo el paquete con el secreto |

Fíjate en lo que falta: **ninguno dice «velocidad»**. La norma no tiene un atributo estándar para un perfil de velocidad con sus colas, sus ráfagas y sus prioridades, y tampoco para la redirección al portal ni para el grupo de CGNAT. Eso es justo lo que más le importa a un operador, y por eso cada fabricante tuvo que inventarlo por su cuenta.

## El atributo 26 (*Vendor-Specific*): el número del fabricante y sus subatributos

Para lo que la norma no cubre, RADIUS tiene una caja: el atributo 26, **Vendor-Specific** (específico del fabricante). Adentro, cada fabricante mete sus propios atributos, los **VSA** (*Vendor-Specific Attributes*, atributos específicos del fabricante). La [RFC 2865](https://www.rfc-editor.org/rfc/rfc2865) fija la forma de la caja:

- **Tipo** `26` y **largo** de toda la caja (2 bytes).
- **Número de empresa** (*Vendor-Id*, 4 bytes): el número que la **IANA** (*Internet Assigned Numbers Authority*, autoridad de números asignados de Internet) le dio al fabricante en su registro de empresas (*Private Enterprise Numbers*).
- Adentro, uno o más **subatributos**, con la forma que recomienda la norma: un byte de **tipo del fabricante** (*vendor type*), un byte de **largo** y el **valor**.

Así se ve el perfil de Elena para `BNG-NORTE-1`, que es de la marca X:

```
1a 10 | 00 00 7e d9 | 01 0a 50 4c 41 4e 2d 32 30 30
 26 16   empresa 32473  tipo 1, largo 10, «PLAN-200»
```

Con esos bytes, un programa que tiene el diccionario de la marca X lee `X-Perfil-Servicio = "PLAN-200"`. Uno que no lo tiene solo puede decir «atributo 26 del fabricante 32473, subatributo 1, ocho bytes», y no sabe si es un texto, un número o una dirección. Ese diccionario de fabricante es otro archivo, con la misma forma que el estándar y dos palabras clave más:

```
VENDOR        Marca-X   32473
BEGIN-VENDOR  Marca-X
ATTRIBUTE     X-Perfil-Servicio      1   string    # nombre del perfil configurado en el BNG
ATTRIBUTE     X-Redireccion-Portal   2   string    # a dónde redirigir el HTTP (portal cautivo)
ATTRIBUTE     X-Grupo-NAT            3   string    # grupo de CGNAT de la sesión
ATTRIBUTE     X-Tope-Sesion-Octetos  4   integer   # cuota en octetos (prepago); 0 = sin tope
END-VENDOR    Marca-X
```

Las marcas del curso son inventadas, con números que no pertenecen a nadie: la marca X usa el **32473**, el que la [RFC 5612](https://www.rfc-editor.org/rfc/rfc5612) reservó para documentación, y la marca Y usa el **4000000001**, un número **ficticio** que la IANA nunca asignó (los asignados van por las decenas de miles). Los fabricantes reales tienen los suyos, y sus diccionarios son públicos en FreeRADIUS: por ejemplo, Cisco tiene el 9, Huawei el 2011, Juniper el 4874 para su línea de BNG, Nokia el 6527 y MikroTik el 14988.

Hay dos detalles que sorprenden la primera vez. Algunos fabricantes **no siguen la forma recomendada** de los subatributos y usan dos o cuatro bytes para el tipo; el diccionario de FreeRADIUS lo declara con una opción `format=` en la línea `VENDOR`, y el programa que lee tiene que respetarla. Y otros fabricantes meten **todo en un solo subatributo de texto** con pares «clave=valor», como el conocido `Cisco-AVPair`: el diccionario dice que es un texto, pero el significado está en un formato que solo entiende el equipo.

*Diagrama: **Tres cajas para atributos de fabricante.** Arriba, el atributo 26 clásico: tipo `26`, largo, los cuatro bytes del número de empresa (32473) y adentro un subatributo con su tipo (1), su largo (10) y el valor `PLAN-200`; a la derecha, una nota recuerda que todo tiene que caber en 253 bytes. En el medio, un atributo extendido de la [RFC 6929](https://www.rfc-editor.org/rfc/rfc6929): tipo `241`, largo, un byte de tipo extendido (`26`, que dice «de fabricante»), el número de empresa, un byte de tipo del fabricante y el valor; se nombra `241.26`. Abajo, el extendido largo (`245`), con un byte de bandera que avisa que el valor sigue en el atributo siguiente, para valores de más de 253 bytes. A la derecha de cada caja, cuántos tipos permite: 255 en total en el clásico, 255 más por cada uno de los cuatro tipos extendidos.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/04-diccionarios-y-vsa.html#04-diagrama-2))

Pon a prueba la diferencia entre ver bytes y ver nombres.

> **Laboratorio interactivo: Lee un diccionario**
>
> Llega una respuesta de RADIUS con atributos de fabricante que se ven como bytes sin nombre. Carga el diccionario de la marca, o escribe uno tú, y mira cómo cada caja 26 se convierte en un nombre y un valor. Prueba con un número de empresa equivocado o con un tipo de dato cambiado, y mira qué lee el programa.
>
> Los atributos estándar (Framed-Pool, Acct-Interim-Interval, Class…) se leen siempre: están en el diccionario estándar, que el programa ya tiene cargado.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/04-diccionarios-y-vsa.html#04-lab-2

## Atributos extendidos ([RFC 6929](https://www.rfc-editor.org/rfc/rfc6929)) y los del Broadband Forum ([RFC 4679](https://www.rfc-editor.org/rfc/rfc4679))

El byte de tipo tiene un límite obvio: 255 valores. Hacia 2010 la norma ya había repartido casi todos, y la caja 26 tenía su propio techo de 253 bytes por atributo. La **[RFC 6929](https://www.rfc-editor.org/rfc/rfc6929)** agregó espacio sin romper nada, con dos mecanismos:

- **Atributos extendidos** (*extended attributes*): los tipos 241 a 244 son cajas que llevan adentro un segundo byte de tipo. Cada una abre 255 tipos nuevos, que se nombran con un punto: `241.1`, `241.2`… Un BNG viejo que no los conoce los ignora como a cualquier atributo desconocido.
- **Atributos extendidos largos** (*long extended*): los tipos 245 y 246 agregan un byte de bandera que dice «el valor continúa en el próximo atributo», para valores de más de 253 bytes, como un certificado o una lista larga.

Dentro de cada uno de esos espacios, el tipo extendido 26 está reservado para los fabricantes: es el **Extended-Vendor-Specific**, que lleva el número de empresa como el 26 clásico. Hoy casi todos los BNG siguen usando el 26 clásico para lo suyo, pero un servidor bien escrito tiene que poder leer y escribir los dos, porque las versiones nuevas de los equipos empiezan a usarlos.

El otro grupo de atributos que todo BNG de banda ancha usa son los del **Broadband Forum**, entonces DSL Forum, que registró el número de empresa 3561 y cuyos atributos publicó la **[RFC 4679](https://www.rfc-editor.org/rfc/rfc4679)**. Son VSA, pero tan comunes que se tratan casi como estándar:

| Atributo | Subtipo | Para qué sirve en Las Acacias |
|---|---|---|
| `ADSL-Agent-Circuit-Id` | 1 | La línea de la casa, que la OLT agrega en la opción 82: `OLT-NORTE-1 xpon 0/5/3:1` |
| `ADSL-Agent-Remote-Id` | 2 | El identificador remoto: en Fibra Ejemplo, el número de serie de la ONT |
| `Actual-Data-Rate-Upstream` y `-Downstream` | 129 y 130 | La velocidad real de sincronización de la línea; útil en cobre, casi siempre vacía en fibra |
| `Access-Loop-Encapsulation` | 144 | Cómo está encapsulada la línea de acceso (Ethernet, ATM…) |

Que en la red de fibra se sigan llamando «ADSL» es una herencia: el nombre quedó de la época del cobre, y cambiarlo rompería todos los diccionarios del mundo.

## El mismo plan, tres marcas: perfiles de servicio, nombres de política y formatos distintos

Ahora sí, el problema de Ramiro. El mismo `PLAN-500` (500 Mbps de bajada y 250 de subida) y el mismo estado `SUSPENDIDO` (1 Mbps y portal de pago), escritos para las tres marcas del curso:

|  | Marca X (`BNG-NORTE-1`, `BNG-NORTE-2`) | Marca Y (`BNG-SUR-1`) | Marca Z (solo en laboratorios) |
|---|---|---|---|
| Número de empresa | 32473 (documentación) | 4000000001 (ficticio) | 4000000002 (ficticio) |
| Cómo pide el plan | Por nombre: `X-Perfil-Servicio = "PLAN-500"` | Por velocidades: `Y-Tasa-Bajada-Kbps = 500000` y `Y-Tasa-Subida-Kbps = 250000` | En un solo texto, en megas: `Z-Velocidad = "500/250"` y `Z-Grupo-Acceso = 0` (sin restricción) |
| Dónde vive la definición | En el BNG: el perfil ya existe | En RADIUS: el BNG arma las colas con los números | En RADIUS, escrita como texto «bajada/subida» |
| Cómo suspende | `X-Perfil-Servicio = "SUSPENDIDO"` y `X-Redireccion-Portal` | 1 Mbps en los dos sentidos, `Y-Filtro-Entrada = "SOLO-PORTAL"` y `Y-URL-Redireccion` | `Z-Velocidad = "1/1"`, `Z-Grupo-Acceso = 7` (solo portal, un grupo configurado en el BNG) y `Z-Portal` |
| Etiqueta para la contabilidad | El nombre del perfil | `Y-Nombre-Servicio = "PLAN-500"` | No tiene |

Tres diferencias son de fondo, no de nombres. **Dónde vive la definición del plan**: en la marca X vive en el BNG, y RADIUS solo la nombra; en la Y y la Z vive en RADIUS, que manda los números. Si producto decide que el plan de 500 sube a 600, en X se cambia la configuración de los BNG (el camino lento del capítulo [2](https://aaramirez.github.io/automatizacion-del-bng/02-el-recorrido-de-una-orden.html)) y en Y y Z se cambia la tabla de RADIUS. **Qué significa cada valor**: el `7` de `Z-Grupo-Acceso` es un número cuyo significado, «solo portal», está configurado en el BNG; si ese grupo no existe en un equipo, el número no hace nada. **Qué tan expresivo es cada formato**: el texto de `Z-Velocidad` acepta cualquier cosa, y un `"500-250"` o un `"500/250M"` mal escritos no los detecta ningún diccionario: para el diccionario, todo texto es válido.

*Diagrama: **Un plan, tres marcas.** Arriba, la ficha del plan abstracto, igual para todos: `PLAN-500`, 500 000 kbps de bajada y 250 000 de subida, sin portal. Debajo, tres columnas, una por marca, con los atributos que salen hacia cada BNG y, en la marca X, sus bytes. Las filas de los atributos estándar (pool, contabilidad y `Class`) son idénticas en las tres y van en gris. La fila del plan cambia: un subatributo con el nombre en la marca X, dos enteros en la Y y un texto «500/250» con un grupo de acceso en la Z. Abajo, una segunda fila para `SUSPENDIDO`, donde cada marca arma el portal a su manera: un VSA con la dirección en X, un filtro y una dirección en Y, y el grupo 7 con la dirección en Z. Al pie, una nota recuerda lo único que cambia entre marcas: lo que traduce la capa de traducción.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/04-diccionarios-y-vsa.html#04-diagrama-3))

Antes de leer la sección siguiente, juega con la traducción.

> **Laboratorio interactivo: Traductor de planes**
>
> Elige un plan (200 Mbps, 500 Mbps o el portal de pago) y mira los atributos que se envían a tres BNG de las marcas ficticias X, Y y Z, con sus bytes. Cambia la velocidad del plan y mira en qué marcas cambia lo que manda RADIUS y en cuáles hay que cambiar la configuración del equipo.
>
> Las tres marcas y sus números de empresa son inventados: 32473 está reservado para documentación (RFC 5612) y 4000000001 y 4000000002 son ficticios. En gris, los atributos estándar, iguales en todas.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/04-diccionarios-y-vsa.html#04-lab-1

## La capa de traducción: un plan abstracto en el código y una tabla por fabricante

La solución de Ramiro tiene una regla que cabe en una línea: **en todo el código, solo un archivo conoce las marcas**. El resto del servidor, el servicio de órdenes y la base hablan de planes y estados; la traducción a atributos de fabricante pasa en un solo lugar, `radius_servidor/planes.py`. Así empieza ese archivo en el proyecto del curso:

```
@dataclass(frozen=True)
class PlanAbstracto:
    """Lo que el negocio quiere para una sesión, sin ninguna marca."""
    nombre: str          # PLAN-200, PLAN-500, SUSPENDIDO
    bajada_kbps: int
    subida_kbps: int
    portal: str | None = None
    cuota_octetos: int | None = None

def _marca_x(plan):
    """Marca X: el perfil por nombre (ya existe en el BNG) y el portal en su propio VSA."""
    atributos = [("X-Perfil-Servicio", plan.nombre)]
    if plan.portal:
        atributos.append(("X-Redireccion-Portal", plan.portal))
    if plan.cuota_octetos:
        atributos.append(("X-Tope-Sesion-Octetos", plan.cuota_octetos))
    return atributos

def _marca_y(plan):
    """Marca Y: velocidades escritas en kbps; el portal es un filtro del BNG más una URL."""
    atributos = [("Y-Tasa-Bajada-Kbps", plan.bajada_kbps),
                 ("Y-Tasa-Subida-Kbps", plan.subida_kbps),
                 ("Y-Nombre-Servicio", plan.nombre)]
    if plan.portal:
        atributos.append(("Y-Filtro-Entrada", "SOLO-PORTAL"))
        atributos.append(("Y-URL-Redireccion", plan.portal))
    return atributos

TRADUCTORES = {"X": _marca_x, "Y": _marca_y}
```

Tres decisiones de diseño están escondidas en esas líneas.

**El plan abstracto lleva todo lo que alguna marca podría necesitar**: el nombre (para X), las velocidades (para Y), el portal y la cuota. Ninguna marca usa todos los campos, pero el plan los tiene, para que una marca nueva no obligue a cambiar la base.

**Cada marca es una función pequeña y sin efectos**: recibe un plan y devuelve una lista de pares nombre y valor. No lee la base ni manda nada a la red. Por eso se prueba sola, en milisegundos, con una tabla de casos: «para `PLAN-500` en la marca Y, tienen que salir 500 000 y 250 000».

**Agregar una marca es agregar una función y una línea en `TRADUCTORES`**. El servidor elige la función por la marca del BNG que pregunta, que sale del inventario (`inventario.yaml`), no del `NAS-Identifier` ni de ninguna regla escondida en el código.

*Diagrama: **La capa de traducción en el servidor.** De izquierda a derecha: la base de suscriptores con la fila de la casa (plan y estado, sin marcas); el plan abstracto que arma el servidor según el estado (`PLAN-500`, o `SUSPENDIDO` si está en mora); la tabla de traductores, con una función por marca (X, Y y, punteada, la Z que se agregaría); y los atributos que salen hacia cada BNG. Arriba, el inventario, que dice de qué marca es el BNG que pregunta. Abajo, en otro color, las pruebas de contrato: para cada plan y cada marca, los atributos esperados; y, más a la derecha, las pruebas contra cada versión de software del BNG en el laboratorio. Una línea divide el código que conoce marcas (solo la tabla de traductores) del que no.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/04-diccionarios-y-vsa.html#04-diagrama-4))

### Práctica (en la terminal): Mira la misma ficha traducida a dos marcas

Vas a imprimir la tabla de traducción del proyecto y después preguntarle al servidor por la misma casa haciéndote pasar primero por `BNG-NORTE-1`, de la marca X, y después por `BNG-SUR-1`, de la marca Y. Necesitas el proyecto instalado (práctica del capítulo 2) y el servidor corriendo en otra terminal con `python -m radius_servidor --auth 1812 --acct 1813`.

```
python -m radius_servidor.planes
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/0:27"
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/0:27" --nas BNG-SUR-1
python -m herramientas.radclient auth --linea "OLT-SUR-1 xpon 0/2/4:3" --nas BNG-SUR-1
```

1. La primera línea imprime, para cada plan, los atributos de cada marca.
2. La segunda y la tercera preguntan por la casa de Marcos, que está suspendido, desde un BNG de cada marca. El cliente usa el secreto de cada BNG, que toma de `secretos.yaml`.
3. La cuarta pregunta por una casa de Los Pinos, que de verdad está detrás de `BNG-SUR-1`.
4. Si quieres ir más lejos, escribe una función para la marca Z de este capítulo y regístrala en `TRADUCTORES`. La solución, con su diccionario, está en `soluciones/cap04/`: córrela con `python -m soluciones.cap04.marca_z`, que imprime la tabla de las tres marcas y el Access-Accept de la Z leído con y sin su diccionario. Para abrir un Access-Accept atributo por atributo, `python -m soluciones.cap04.decodificar`, y otra vez con `--sin-marcas`: el VSA de la marca X queda como fabricante 32473, subatributo 1, sin nombre.

**Qué observar:** la ficha de Marcos es la misma en las dos preguntas, pero la respuesta cambia: con la marca X llega `X-Perfil-Servicio = "SUSPENDIDO"` y `X-Redireccion-Portal`; con la marca Y, dos velocidades de 1000 kbps, `Y-Filtro-Entrada = "SOLO-PORTAL"` y `Y-URL-Redireccion`. Los atributos estándar, como `Acct-Interim-Interval` y `Class`, salen iguales. El pool también cambia, porque es de cada BNG: `ACACIAS-CGN` en uno, `PINOS-CGN` en el otro. En la red real Marcos nunca pasaría por `BNG-SUR-1`; aquí sirve para comparar.

## Cuando el BNG ignora un atributo: probar cada versión de software

El peor error de traducción no es el que el BNG rechaza, sino el que **ignora en silencio**. El servidor manda un Access-Accept correcto según el diccionario, el BNG no conoce uno de los atributos, lo descarta sin avisar y abre la sesión con lo que tenga por defecto. Nadie ve un error: la sesión abrió, el cliente navega, pero a otra velocidad, o sin la redirección al portal, o sin la cuota de prepago.

Pasa por tres caminos, y los tres son comunes:

- **Una versión de software que no tiene el atributo.** El atributo se agregó en la versión 7 del BNG y en la red todavía hay equipos con la 6.
- **Un atributo que solo funciona combinado con otro.** En la marca Y del curso, `Y-URL-Redireccion` solo tiene efecto si viene con un `Y-Filtro-Entrada`; solo, se ignora.
- **Un atributo que se acepta al abrir la sesión pero no en un CoA.** El curso [BNG](https://aaramirez.github.io/bng/06-cambiar-en-caliente.html) cuenta cómo un `BNG-NORTE-1` con software viejo contestó NAK con el código 401 a un cambio de perfil en caliente, y el cambio de plan de Elena terminó en una desconexión.

La defensa es probar, y probar de la forma correcta: no basta con que el servidor mande los atributos que dice la tabla; hay que comprobar **qué hizo el BNG con ellos**. Para cada marca y cada versión de software que hay en la red, el equipo de Fibra Ejemplo mantiene una batería de **pruebas de contrato** (*contract tests*): para cada plan y cada estado, abre una sesión en un BNG de laboratorio, lee la sesión resultante (velocidad, dirección, filtro, tiempo) y la compara con lo esperado. Cuando llega una versión nueva de software, la batería corre antes de instalarla en un solo equipo de producción. El capítulo [Probar sin clientes reales](https://aaramirez.github.io/automatizacion-del-bng/15-probar-sin-clientes.html) la construye con el BNG simulado del proyecto.

> **Un caso real.** Un operador FTTH de la región incorporó BNG de una segunda marca después de comprar a un operador más chico. Copió la tabla de traducción de un foro, la probó con un par de sesiones y la puso en producción. Durante tres meses todo pareció funcionar, hasta que el área de producto notó que los clientes de prepago de esa zona nunca se quedaban sin servicio al vencer su saldo. El atributo de cuota que mandaba el servidor existía en el diccionario público de la marca, pero la versión de software de sus equipos no lo soportaba y lo ignoraba sin avisar. La corrección fue doble: resolver el prepago con `Session-Timeout`, que todas las marcas respetan, y agregar a la batería de pruebas un caso de vencimiento por marca y versión. La lección: que un atributo esté en el diccionario dice que existe, no que el equipo de la red lo aplique.

> **En la práctica.** Cuando una sesión tiene la velocidad equivocada, la primera pregunta es de qué marca y versión es el BNG que la atiende, y la segunda, qué atributos le mandó RADIUS. Si los atributos son los correctos para esa marca, el problema está en el BNG: un perfil que no existe o un atributo que esa versión ignora. Si no lo son, el problema está en la tabla de traducción o en el inventario, que quizás dice que el BNG es de otra marca. Por eso la pantalla de soporte del capítulo [Operar y elegir](https://aaramirez.github.io/automatizacion-del-bng/16-operar-y-elegir.html) muestra lado a lado el plan abstracto, los atributos enviados y la sesión que resultó.

La regla que Ramiro deja escrita en el código cierra el capítulo: **el negocio habla de planes; una tabla por fabricante los traduce a atributos, y nadie más en el código conoce las marcas.**

### Pruébate

- **¿Qué cuatro campos tiene una línea `ATTRIBUTE` de un diccionario de FreeRADIUS?**
  Respuesta: La palabra clave `ATTRIBUTE`, el nombre del atributo, su número de tipo y el tipo de dato de su valor (`string`, `integer`, `ipaddr`, `octets`…).
- **Un programa recibe `1a 10 00 00 7e d9 01 0a 50 4c 41 4e 2d 32 30 30` y no tiene el diccionario de la marca X. ¿Qué puede saber y qué no?**
  Respuesta: Puede saber que es un atributo 26 de fabricante, de 16 bytes, del número de empresa 32473, con un subatributo 1 de 8 bytes de valor. No sabe cómo se llama ni si esos bytes son texto, un número o una dirección.
- **¿Por qué no hay un atributo estándar para «plan de 500 Mbps»?**
  Respuesta: Porque la norma no define perfiles de velocidad con sus colas y prioridades: cada fabricante los resolvió con sus propios atributos dentro del 26.
- **La marca Y pide las velocidades y la X el nombre del perfil. Si producto sube el plan de 500 a 600 Mbps, ¿qué cambia en cada caso?**
  Respuesta: En la marca X se cambia la definición del perfil en la configuración de los BNG, por el camino lento. En la Y se cambia la tabla de planes de RADIUS, que manda los números nuevos, y la sesión los recibe en su próximo Access-Accept o por CoA.
- **¿Por qué el número de empresa 32473 sirve para una marca inventada?**
  Respuesta: Porque la [RFC 5612](https://www.rfc-editor.org/rfc/rfc5612) lo reservó para documentación y ejemplos: no pertenece a ningún fabricante, así que no choca con atributos reales.
- **¿Por qué un atributo ignorado en silencio es más peligroso que uno rechazado?**
  Respuesta: Porque la sesión abre igual y nadie ve un error: el cliente navega con lo que el BNG tenga por defecto. Solo una prueba que lea la sesión resultante lo detecta.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Cómo se pide un número de empresa (Private Enterprise Number) a la IANA y quién puede tenerlo?
   Pista: busca «IANA Private Enterprise Number application».
2. ¿Qué es un atributo con etiqueta (*tagged attribute*), como los de túneles de la [RFC 2868](https://www.rfc-editor.org/rfc/rfc2868), y por qué complican la lectura de los bytes?
   Pista: busca «RADIUS tagged attributes [RFC 2868](https://www.rfc-editor.org/rfc/rfc2868) Tunnel-Private-Group-ID».
3. ¿Qué fabricantes usan subatributos con tipos de dos o cuatro bytes, y cómo se declaran en un diccionario de FreeRADIUS?
   Pista: busca «FreeRADIUS dictionary VENDOR format=2,1».
4. ¿Por qué los enteros de RADIUS se escriben con el byte más significativo primero, y qué es el «orden de red»?
   Pista: busca «network byte order big-endian».
5. ¿Qué es una prueba de contrato en el desarrollo de software y en qué se diferencia de una prueba de integración?
   Pista: busca «contract testing vs integration testing».

### Para saber más

- [RFC 2865, sección 5.26: el atributo Vendor-Specific (inglés)](https://www.rfc-editor.org/rfc/rfc2865) · norma
- [RFC 6929: extensiones del espacio de atributos de RADIUS (inglés)](https://www.rfc-editor.org/rfc/rfc6929) · norma
- [RFC 4679: atributos del DSL Forum para la identificación de línea (inglés)](https://www.rfc-editor.org/rfc/rfc4679) · norma
- [RFC 5612: el número de empresa reservado para documentación (inglés)](https://www.rfc-editor.org/rfc/rfc5612) · norma
- [Diccionarios de FreeRADIUS en GitHub (inglés)](https://github.com/FreeRADIUS/freeradius-server/tree/v3.2.x/share) · referencia
- [BNG, capítulo «RADIUS a fondo»: los atributos de cuatro fabricantes del mercado](https://aaramirez.github.io/bng/05-radius.html) · lectura

---

# El modelo de datos del suscriptor: identidad, plan y estado

*El servidor RADIUS contesta en milésimas de segundo porque no piensa: busca una ficha y la copia en atributos. Este capítulo diseña esa ficha: cómo se reconoce a cada casa, cómo se escribe el plan una sola vez, qué estados puede tener un servicio y quién manda cuando la base y el BSS no coinciden.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/automatizacion-del-bng/05-el-modelo-del-suscriptor.html.

Martes, 9:15. Ramiro, el desarrollador líder del servidor RADIUS de Fibra Ejemplo, tiene en la pantalla la primera versión de la base de suscriptores: una tabla con una fila por casa de Las Acacias y once columnas. Funciona: el servidor ya contesta a `BNG-NORTE-1` con el plan de cada casa.

Noelia, la ingeniera de red dueña de la configuración de los BNG, se sienta a su lado y hace tres preguntas en un minuto. «¿Qué pasa si mañana cambia la velocidad del plan de 200? ¿Lo cambias en 205 filas?». «¿Dónde está el estado "en prueba"? Comercial quiere regalar una semana». «Y si la base se corrompe a las tres de la mañana, ¿de dónde la sacas?». Ramiro toma nota de las tres. Las respuestas son este capítulo.

> **Imagínalo así.** Piensa en la recepción de un hotel. Para cada huésped hay una ficha con tres datos que importan: **quién es** (el nombre, o el número de la habitación si es un congreso que reservó el piso entero), **qué tarifa tiene** (y la tarifa no se escribe en cada ficha con sus veinte condiciones: dice «tarifa corporativa», y las condiciones están en una carpeta aparte) y **en qué situación está** (con reserva, alojado, con la cuenta impaga, ya salió). La ficha no es la contabilidad del hotel: es una copia rápida que la recepción usa para atender al momento. Si se pierde, se vuelve a armar con los libros de la administración.

En la base de suscriptores, la identidad es la llave de búsqueda, la tarifa es el **plan** y la situación es el **estado**. La administración es el **BSS** (*Business Support Systems*, sistemas de soporte al negocio), donde están la venta, la facturación y la cobranza.

## La identidad: usuario y clave, o la línea

Cuando el **BNG** (*Broadband Network Gateway*, pasarela de red de banda ancha) abre una sesión, le manda al servidor **RADIUS** (*Remote Authentication Dial-In User Service*, servicio de autenticación remota de usuarios por marcación) un Access-Request. Lo primero que hace el servidor es decidir **de quién es ese pedido**. Esa decisión depende del tipo de sesión, como explica el capítulo [Un servidor RADIUS para el BNG en Python](https://aaramirez.github.io/automatizacion-del-bng/03-radius-en-bytes.html), y define la columna más importante de la tabla: la llave.

### En PPPoE, el usuario y la clave

Con **PPPoE** (*Point-to-Point Protocol over Ethernet*, protocolo punto a punto sobre Ethernet), el router de la casa se presenta con un usuario y una clave, como `jgomez@fibraejemplo`. La llave es el usuario. Con **PAP** (*Password Authentication Protocol*, protocolo de autenticación por clave) el servidor podría guardar solo un resumen (*hash*) de la clave; con **CHAP** (*Challenge Handshake Authentication Protocol*, protocolo de autenticación por desafío) necesita la clave en claro para calcular la respuesta al desafío. Por culpa de CHAP, muchas bases la guardan en claro, y entonces esa columna se trata como un secreto.

El usuario solo no alcanza: una clave copiada a otra casa funcionaría igual. Por eso la ficha puede atar el usuario a la línea que informa la OLT: «este usuario solo entra por tal circuito». En el proyecto del curso, `jgomez@fibraejemplo` está atado a su línea y `lparedes@fibraejemplo` no, a propósito, para ver la diferencia.

### En IPoE, la línea

Con **IPoE** (*IP over Ethernet*, IP sobre Ethernet) no hay usuario ni clave: la casa pide su dirección por **DHCP** (*Dynamic Host Configuration Protocol*, protocolo de configuración dinámica de equipos) y la **OLT** (*Optical Line Terminal*, terminal de línea óptica) agrega a ese pedido la opción 82 con dos datos:

- el **Circuit-ID** (identificador de circuito), que dice por qué puerto físico entró el pedido: `OLT-NORTE-1 xpon 0/5/3:1`;
- el **Remote-ID** (identificador remoto), que en Fibra Ejemplo es el número de serie de la **ONT** (*Optical Network Terminal*, terminal de red óptica), el equipo de fibra de la casa: `EJMP0001A2B3`.

El BNG los pasa a RADIUS como `ADSL-Agent-Circuit-Id` y `ADSL-Agent-Remote-Id` (los atributos de la [RFC 4679](https://www.rfc-editor.org/rfc/rfc4679), que conservan el nombre de la época del cobre) y, en Fibra Ejemplo, copia el circuito también en el `User-Name`. La llave de la ficha es, entonces, **la línea**.

Esto tiene una consecuencia práctica que conviene entender bien: con IPoE, **la ficha no es de la persona, es del puerto**. Si Elena se muda y otra familia se instala en la casa 14 con la misma fibra y la misma posición en la OLT, el pedido llega con el mismo Circuit-ID. Por eso un cambio de titular es siempre una baja y un alta en la base, aunque nadie toque un cable.

### Por línea o por ONT

También se podría reconocer a la casa por el número de serie de la ONT, el Remote-ID. Cada llave tiene su falla: la línea cambia si alguien mueve la ONT a otra posición de la OLT, y la serie cambia si se reemplaza la ONT por una avería. En los dos casos, la casa pide y nadie la reconoce. Fibra Ejemplo usa la línea como llave y guarda el número de serie como dato de control: si llega un pedido de la línea correcta con una ONT distinta de la esperada, el servidor acepta, pero deja un aviso para que alguien revise el inventario. El curso [Gestores de OLT](https://aaramirez.github.io/gestores-de-olt/temario.html) cuenta el caso de la casa 196, a la que le cambiaron la ONT y la posición (`0/5/3/24` pasó a `0/5/3/29`) sin que nadie avisara a RADIUS: con la línea como llave, esa casa quedó sin servicio hasta que la ficha se corrigió.

*Diagrama: **Tres pedidos, una llave.** A la izquierda, tres Access-Request que llegan al servidor: uno PPPoE, con usuario y clave; uno IPoE, con el circuito `OLT-NORTE-1 xpon 0/5/3:1` y la serie `EJMP0001A2B3`; y otro IPoE de una casa cuya ONT se reemplazó. En el centro, el servidor elige la llave según el tipo de sesión: el usuario en PPPoE, la línea en IPoE. A la derecha, la ficha que encuentra, con los datos de control que se comparan después (la línea esperada para el usuario PPPoE, la serie esperada para la línea IPoE). La tercera fila termina en un aviso: la línea coincide, la serie no.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/05-el-modelo-del-suscriptor.html#05-diagrama-1))

## El plan como grupo: lo común en un lugar, la excepción en la ficha

Volvamos a la primera pregunta de Noelia: si cambia el plan de 200, ¿hay que tocar 205 filas? Con la tabla de once columnas de Ramiro, sí: cada fila tiene escritos el pool, el intervalo de contabilidad y la política del BNG. El arreglo es el mismo que el hotel con sus tarifas: **el plan se escribe una vez, como grupo, y la ficha solo dice a qué grupo pertenece**.

El grupo `PLAN-200` guarda lo que tienen en común todas las casas con ese plan:

- la política del BNG, `PLAN-200`, que el capítulo [Diccionarios y atributos de fabricante (VSA)](https://aaramirez.github.io/automatizacion-del-bng/04-diccionarios-y-vsa.html) traduce al atributo de cada marca;
- el pool de direcciones, `ACACIAS-CGN`;
- el intervalo de avisos de contabilidad, 900 segundos.

La ficha de Elena, en cambio, solo dice «línea `0/5/3:1`, grupo `PLAN-200`, estado activo». Si mañana el pool cambia de nombre o el plan pasa a otra política, se cambia el grupo y las 205 casas lo heredan en su siguiente sesión. Las sesiones que ya están abiertas no se enteran solas: para ellas hace falta un CoA, que es tema del capítulo [CoA y Disconnect desde el código](https://aaramirez.github.io/automatizacion-del-bng/07-coa-desde-el-codigo.html).

### Las excepciones

Lo que es propio de una sola casa va en la ficha, y **pisa** lo que dice el grupo: una dirección fija, un plan temporal por un reclamo (con fecha de vencimiento, no un atributo suelto que nadie recuerda quitar), un intervalo de contabilidad más corto para una casa que soporte sigue de cerca. La regla de diseño es que **las excepciones sean pocas y visibles**. Una base donde la mitad de las fichas tiene atributos sueltos ya no tiene planes: tiene 205 configuraciones distintas. Por eso conviene que la base acepte un conjunto cerrado de excepciones y no cualquier atributo.

*Diagrama: **De dónde sale cada atributo de la respuesta.** Tres capas apiladas. Abajo, el grupo `PLAN-500`, con la política, el pool `ACACIAS-CGN` y el intervalo de 900 segundos. En el medio, la ficha de un cliente con dirección fija, que agrega `Framed-IP-Address = 198.51.100.30` y tacha el pool, porque una dirección fija no sale del pool. Arriba, el estado: si el servicio estuviera suspendido, la política se reemplazaría por `SUSPENDIDO`. A la derecha, el Access-Accept final, con una marca de color junto a cada atributo que dice de qué capa salió.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/05-el-modelo-del-suscriptor.html#05-diagrama-2))

En el orden de la figura está la regla completa: **el grupo da la base, la ficha agrega o pisa, y el estado tiene la última palabra**. Un cliente suspendido con dirección fija conserva su dirección, pero recibe la política `SUSPENDIDO`.

## Los estados del servicio

La segunda pregunta de Noelia, el estado «en prueba», destapa algo más grande. En la primera versión, la tabla tenía una columna `activo` que valía sí o no. Con eso no se distingue a un cliente que no pagó (que debe llegar al portal de pago) de uno dado de baja (que no debe entrar) ni de uno recién instalado (que tiene que ver la página de activación). Hacen falta **estados** con nombre, y reglas sobre cómo se pasa de uno a otro.

El servicio de Fibra Ejemplo tiene cinco:

| Estado | Qué quiere decir | Qué responde RADIUS |
|---|---|---|
| `en-portal` | La línea está instalada, pero el contrato todavía no se activó | Access-Accept con la política `SUSPENDIDO` y la dirección del portal de activación |
| `en-prueba` | Prueba gratis de siete días | Access-Accept con el plan y un `Session-Timeout` igual a los segundos que faltan para que venza |
| `activo` | Al día | Access-Accept con el plan (`PLAN-200` o `PLAN-500`) |
| `suspendido` | Factura vencida y plazo de gracia cumplido | Access-Accept con la política `SUSPENDIDO` y la dirección del portal de pago |
| `baja` | El contrato terminó | Access-Reject |

Fíjate en dos cosas de la tabla. La primera ya la explicó el curso [BNG](https://aaramirez.github.io/bng/05-radius.html): a quien no pagó **no se lo rechaza**, porque sin sesión no podría llegar al portal para pagar. El rechazo queda para lo que de verdad no debe entrar: una baja, o una línea que no está en la base. La segunda es que `en-portal` y `suspendido` usan la misma política del BNG, con distinto destino. El BNG no sabe nada de contratos: aplica el jardín amurallado de `SUSPENDIDO` y redirige adonde le diga la respuesta.

### Las transiciones son explícitas

Un estado no se escribe a mano: **se llega a él por un evento**. Esto es lo que se conoce como **máquina de estados** (*state machine*): un conjunto cerrado de estados y una tabla que dice, para cada estado y cada evento, a qué estado se pasa. Lo que no está en la tabla no se puede hacer.

| Desde | Evento | Hacia |
|---|---|---|
| `en-portal` | `activar` (primer pago) | `activo` |
| `en-portal` | `prueba` (prueba gratis) | `en-prueba` |
| `en-prueba` | `pago` o `activar` (contrata) | `activo` |
| `en-prueba` | `fin-prueba` (vence la prueba) | `en-portal` |
| `activo` | `mora` | `suspendido` |
| `suspendido` | `pago` | `activo` |
| `activo` | `pago` | `activo` (no cambia nada) |
| `suspendido` | `mora` | `suspendido` (no cambia nada) |
| cualquiera menos `baja` | `baja` | `baja` |

¿Por qué tanta formalidad? Porque los eventos llegan desordenados y repetidos (capítulo [El servicio de órdenes](https://aaramirez.github.io/automatizacion-del-bng/08-el-servicio-de-ordenes.html)), y con la tabla cada caso raro tiene una respuesta clara. **Un pago a un cliente activo** no cambia nada: la transición de `activo` a `activo` está a propósito, y por eso repetir un pago es inofensivo. **Una mora a un cliente en prueba** no tiene transición: es un error del negocio, el estado no cambia y el evento queda para revisión. **Cualquier evento a una baja** se rechaza: para volver hace falta un alta nueva.

Y cada transición tiene un efecto sobre la sesión abierta: pasar de `activo` a `suspendido` exige un CoA con la política nueva; pasar a `baja`, un Disconnect. La máquina de estados sabe qué orden mandar al BNG en cada caso.

*Diagrama: **La máquina de estados del servicio.** Cinco estados en círculos: `en-portal` a la izquierda, `en-prueba` arriba, `activo` en el centro, `suspendido` a la derecha y `baja` abajo, con borde doble porque no tiene salida. Las flechas llevan el nombre del evento: `activar`, `prueba`, `pago` o `activar` (de la prueba al servicio), `fin-prueba`, `mora`, `pago` y, desde cada estado, `baja`. Dentro de cada estado, en letra pequeña, la respuesta de RADIUS: Accept con el plan, Accept con un portal, o Reject. Sobre algunas flechas, la orden que va al BNG si la sesión está abierta: CoA o Disconnect.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/05-el-modelo-del-suscriptor.html#05-diagrama-3))

Dispara eventos y mira qué pasa con el estado y con la respuesta de RADIUS. Prueba los que no deberían hacer nada.

> **Laboratorio interactivo: La máquina de estados del cliente**
>
> Elige una casa de Las Acacias y dispara eventos: `activar`, `prueba`, `fin-prueba`, `mora`, `pago` y `baja`. Mira a qué estado pasa, qué contestaría RADIUS en el próximo Access-Request y qué orden recibiría el BNG si la sesión está abierta. Prueba también los que no cambian nada, como un pago a un cliente que ya está activo, y los que no tienen transición, como una prueba gratis a un cliente activo.
>
> X-Perfil-Servicio y X-Redireccion-Portal son los atributos de la marca X, la de BNG-NORTE-1 (capítulo 4). Las transiciones son las de `radius_servidor/estados.py`.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/05-el-modelo-del-suscriptor.html#05-lab-1

### El prepago, en la misma máquina

El estado `en-prueba` sirve también para el **prepago** (*prepaid*): el vencimiento no depende de que alguien mande una orden, porque RADIUS ya mandó en `Session-Timeout` el tiempo que queda. Para eso, la ficha guarda **la fecha de vencimiento**, no los segundos que faltan, que se calculan en cada Access-Request. El capítulo 8 vuelve sobre esto.

## La IP fija y el prefijo IPv6 son del cliente, no del pool

Casi todas las casas de Las Acacias reciben una dirección compartida del pool `100.64.12.0/22`: Elena tiene hoy la `100.64.12.37`. Esa dirección **no se guarda en la ficha**: la elige el BNG al abrir la sesión, y quién tenía una dirección a una hora se busca en la contabilidad (capítulo [Contabilidad y registros](https://aaramirez.github.io/automatizacion-del-bng/09-contabilidad-y-registros.html)).

La **IP fija** es otra cosa: es un dato del contrato. La Farmacia Las Acacias, en la manzana 14, contrató la `198.51.100.30`, del bloque de fijas `198.51.100.0/25`, y esa dirección le pertenece mientras tenga el servicio. Entonces sí va en la ficha, y el servidor la manda en `Framed-IP-Address` en lugar del pool. El curso [BNG](https://aaramirez.github.io/bng/07-asignacion-de-ip.html) explica qué hace el BNG con ella; aquí interesan tres reglas que la base tiene que hacer cumplir:

1. **Única.** Dos casas con la misma fija es una avería garantizada.
2. **Fuera de los pools.** Dentro de `198.51.100.0/25` y fuera de cualquier pool dinámico; si cayera en `100.64.12.0/22`, tarde o temprano el BNG se la prestaría a otra casa.
3. **Liberada con cuidado.** Después de una baja, queda en cuarentena un tiempo antes de darla a otro cliente.

Con **IPv6** (*Internet Protocol version 6*, protocolo de Internet versión 6) pasa algo parecido. A cada casa se le delega un **prefijo** (*prefix*): Elena tiene el `2001:db8:1200:3100::/56`. Muchos operadores prefieren que cada casa conserve siempre el mismo, porque sus equipos arman las direcciones con él. Entonces el prefijo es un dato del cliente, va en la ficha y viaja en `Delegated-IPv6-Prefix`, con las mismas tres reglas.

## La fuente de verdad está en el BSS

La tercera pregunta de Noelia, «si la base se corrompe, ¿de dónde la sacas?», es la más importante. La respuesta corta: **del BSS**. La base de suscriptores no es dueña de ningún dato: es una copia operativa, para que RADIUS conteste rápido aunque la facturación esté lenta o caída.

El capítulo [El recorrido de una orden](https://aaramirez.github.io/automatizacion-del-bng/02-el-recorrido-de-una-orden.html) reparte los datos entre sus dueños. Para la ficha del suscriptor queda así:

| Dato | Dueño | Cómo llega a la base |
|---|---|---|
| Cliente, plan contratado, fechas del contrato | BSS (curso [BSS](https://aaramirez.github.io/bss/temario.html)) | Orden de alta, cambio de plan o baja |
| Estado de la cuenta (al día, en mora) | BSS, cobranza | Evento de mora o de pago |
| Línea física, ONT, IP fija asignada | **OSS** (*Operations Support Systems*, sistemas de soporte a la operación), el inventario (curso [OSS](https://aaramirez.github.io/oss/temario.html)) | Con la orden de alta o de cambio de equipo |
| Grupo de RADIUS, estado del servicio | La propia base, derivados de lo anterior | Los calcula el servicio de órdenes |

La última fila es sutil: el estado `suspendido` no lo inventa la base. Es la consecuencia de un evento del BSS («la cuenta 48211 entró en mora») pasado por la máquina de estados.

### Copiar, sincronizar y reconstruir

Mantener una copia al día tiene tres momentos:

**Copiar en cada orden.** Cada vez que el negocio decide algo, el servicio de órdenes (capítulo 8) escribe el cambio en la base y lo empuja a la sesión, en segundos.

**Sincronizar periódicamente.** Las órdenes a veces se pierden: una cola caída, un error que nadie vio, un arreglo a mano en el BSS. Cada noche, un proceso compara la base con el BSS fila por fila y corrige las diferencias. Se llama **reconciliación** (*reconciliation*), y el capítulo 8 la usa también para comparar la base con las sesiones de los BNG.

**Reconstruir desde cero.** Si la base se pierde, se vuelve a armar entera desde el BSS y el inventario. Conviene hacerlo seguido como prueba (en el proyecto, `python -m radius_servidor init --borrar`): si la base reconstruida difiere de la que estaba funcionando, alguien escribió a mano en la base, que es justo lo que el diseño quiere evitar.

*Diagrama: **Tres formas de mantener la copia.** El BSS, el inventario, el servicio de órdenes y la base; el tiempo corre hacia abajo. Arriba, una orden: ① cambio de plan de la cuenta 48211, ② el servicio pide la línea al inventario, ③ escribe la ficha. En el medio, la reconciliación: ④ y ⑤ las listas completas del BSS y de la base, ⑥ la comparación, ⑦ la corrección de lo distinto. Abajo, ⑧ la reconstrucción desde cero. A la derecha, cuánto tarda cada camino.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/05-el-modelo-del-suscriptor.html#05-diagrama-4))

### Cuando no coinciden, ¿quién corrige?

La tentación es corregir siempre la base, porque el BSS es el dueño. Casi siempre es lo correcto: un plan distinto (el BSS dice `PLAN-500` por la orden `OS-80455` de Elena y la base sigue en `PLAN-200`), un alta que no llegó, una baja que no llegó y deja a una casa navegando sin pagar. Pero cuando **el BSS es incoherente** (dos cuentas activas en la misma línea, un plan que no existe en el catálogo, una IP fija que ya tiene otro cliente), no se copia nada: copiar un dato malo solo lo multiplica. Se abre un caso para que el dueño del dato lo corrija en su sistema.

Pruébalo con una noche de Las Acacias.

> **Laboratorio interactivo: Reconcilia**
>
> Diez casas de Las Acacias, con lo que dice el BSS a la izquierda y lo que dice la base de RADIUS a la derecha. Aprieta «Comparar» para ver qué filas no coinciden y por qué. Después decide, fila por fila, si está bien, si se corrige la base de RADIUS o si hay que corregir el BSS, y mira qué habría vivido cada cliente con tu decisión.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/05-el-modelo-del-suscriptor.html#05-lab-2

> **Un caso real.** Un operador FTTH de la región tenía una pantalla para que soporte «arreglara» fichas de RADIUS directamente. Dos años después, al migrar de servidor, reconstruyeron la base desde la facturación y la nueva difería de la vieja en varios cientos de fichas: velocidades regaladas que nadie quitó, fijas sin contrato, bajas que seguían activas. Cada arreglo había sido razonable el día que se hizo. La corrección fue quitar la pantalla, mover cada caso legítimo a la facturación como un plan o una excepción con fecha, y dejar la reconstrucción como prueba mensual.

## Un esquema en SQL y un modelo en Python con validación

Con las respuestas a las tres preguntas, el diseño cabe en cinco tablas de una base de datos relacional, que se consulta con **SQL** (*Structured Query Language*, lenguaje de consulta estructurado). Son las mismas que usa el proyecto del curso en `radius_servidor/base.py`:

- `planes`: un grupo por plan, con su nombre de política, su nombre comercial y sus velocidades. Lo común, escrito una vez.
- `atributos_plan`: los atributos extra que comparten todos los clientes de un plan, como el pool o el intervalo de contabilidad.
- `suscriptores`: una ficha por cliente, con la llave (la línea en IPoE, el usuario y la clave en PPPoE), el plan, el estado y los datos propios que sí son del cliente (IP fija, prefijo IPv6, fin de la prueba).
- `atributos_cliente`: las excepciones de un cliente, pocas y a la vista.
- `auditoria`: cada evento recibido, con el sistema que lo mandó, el estado de antes y el de después. Es la memoria de la máquina de estados, y es lo que permite contestar «¿por qué este cliente está suspendido?».

El servidor RADIUS solo lee las cuatro primeras. El servicio de órdenes escribe en todas. En producción sumarías una tabla más, la de las IP fijas en cuarentena; el proyecto no la tiene para no complicar el ejemplo.

*Diagrama: **Las cinco tablas y quién las usa.** Cinco recuadros con sus columnas principales. A la izquierda, `planes` (nombre, comercial, velocidades, portal) y debajo `atributos_plan`; en el centro, `suscriptores`, con la llave, el plan, el estado, la IP fija, el prefijo IPv6 y el fin de la prueba; a la derecha, `atributos_cliente` y `auditoria`, con el sistema que mandó el evento y el estado antes y después. Las flechas finas marcan las referencias: cada suscriptor apunta a un plan, y cada excepción y cada evento a un suscriptor. Arriba, dos actores: el servidor RADIUS, que solo lee, y el servicio de órdenes, que escribe en las cinco.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/05-el-modelo-del-suscriptor.html#05-diagrama-5))

Esta es una versión reducida del esquema del proyecto, en el dialecto de **SQLite**, la base de datos en un solo archivo que usa el curso:

```
CREATE TABLE planes (
  nombre       TEXT PRIMARY KEY,         -- PLAN-200: el nombre de la política en el BNG
  comercial    TEXT NOT NULL,            -- «Hogar 200»
  bajada_kbps  INTEGER NOT NULL CHECK (bajada_kbps > 0),
  subida_kbps  INTEGER NOT NULL CHECK (subida_kbps > 0),
  portal       TEXT                      -- solo SUSPENDIDO: adónde se redirige
);

CREATE TABLE suscriptores (
  cliente     INTEGER PRIMARY KEY,       -- el número de cliente del BSS
  acceso      TEXT NOT NULL CHECK (acceso IN ('ipoe', 'pppoe')),
  linea       TEXT UNIQUE,               -- IPoE: OLT-NORTE-1 xpon 0/5/3:1
  usuario     TEXT UNIQUE,               -- PPPoE: usuario@fibraejemplo
  clave       TEXT,                      -- PPPoE (en claro, por CHAP)
  ont_serie   TEXT,                      -- el Remote-ID esperado: dato de control
  plan        TEXT NOT NULL REFERENCES planes(nombre),
  estado      TEXT NOT NULL,             -- lo valida estados.py
  ip_fija     TEXT,                      -- dato del cliente, no del pool
  prefijo_v6  TEXT,                      -- el /56 delegado, también del cliente
  fin_prueba  REAL,                      -- en-prueba: hasta cuándo
  CHECK (linea IS NOT NULL OR usuario IS NOT NULL)
);

CREATE TABLE atributos_cliente (
  cliente   INTEGER NOT NULL REFERENCES suscriptores(cliente),
  atributo  TEXT NOT NULL,
  valor     TEXT NOT NULL,
  PRIMARY KEY (cliente, atributo)
);

CREATE TABLE auditoria (
  id        INTEGER PRIMARY KEY AUTOINCREMENT,
  cuando    REAL NOT NULL,
  sistema   TEXT NOT NULL,               -- bss, portal-pagos, soporte, reconciliacion...
  cliente   INTEGER,
  accion    TEXT NOT NULL,               -- «evento pago», «evento mora»...
  antes     TEXT,
  despues   TEXT
);
```

La base ya impide varios errores: dos fichas con la misma línea o el mismo usuario (`UNIQUE`), una ficha sin llave (`CHECK`), un plan que no existe (`REFERENCES`). Lo demás lo hace el código antes de escribir: que la IP fija caiga en `198.51.100.0/25` sin repetirse, que el estado sea uno de los cinco, que la transición esté permitida.

Del lado de Python, un **modelo** (*model*) es la clase que representa una ficha y se niega a existir si sus datos no tienen sentido. Se puede escribir con una biblioteca como Pydantic, que FastAPI ya trae, o con lo que viene en Python. En `radius_servidor/base.py` y `radius_servidor/estados.py`, el proyecto del curso separa las dos ideas: la ficha valida sus datos y la máquina de estados valida las transiciones.

### Práctica (en la terminal): Valida fichas antes de escribirlas

Vas a correr un modelo de suscriptor con validación y su máquina de estados, escritos solo con lo que trae Python (3.11 o más nuevo), contra una base SQLite en memoria. No instalas nada ni te conectas a ninguna red. Copia este programa en un archivo `modelo.py`:

```
import ipaddress, sqlite3
from dataclasses import dataclass

FIJAS = ipaddress.ip_network("198.51.100.0/25")
POOLS = [ipaddress.ip_network("100.64.12.0/22")]
PLANES = {"PLAN-200", "PLAN-500", "PLAN-1000"}
TRANSICIONES = {
    ("en-portal", "activar"): "activo", ("en-portal", "prueba"): "en-prueba",
    ("en-prueba", "pago"): "activo", ("en-prueba", "activar"): "activo",
    ("en-prueba", "fin-prueba"): "en-portal",
    ("activo", "mora"): "suspendido", ("suspendido", "pago"): "activo",
    ("activo", "pago"): "activo", ("suspendido", "mora"): "suspendido",
}

@dataclass
class Suscriptor:
    cuenta: str
    linea: str
    plan: str
    estado: str = "en-portal"
    ip_fija: str | None = None

    def __post_init__(self):
        if self.plan not in PLANES:
            raise ValueError(f"{self.cuenta}: el plan {self.plan} no existe")
        if not self.linea.startswith("OLT-"):
            raise ValueError(f"{self.cuenta}: la línea {self.linea!r} no parece un Circuit-ID")
        if self.ip_fija:
            ip = ipaddress.ip_address(self.ip_fija)
            if ip not in FIJAS or any(ip in p for p in POOLS):
                raise ValueError(f"{self.cuenta}: {ip} no está en el bloque de fijas")

    def aplicar(self, evento):
        if evento == "baja" and self.estado != "baja":
            nuevo = "baja"
        else:
            nuevo = TRANSICIONES.get((self.estado, evento))
        if nuevo is None:
            print(f"  {evento:<10} en {self.estado:<10} -> RECHAZADO: no hay transición")
        elif nuevo == self.estado:
            print(f"  {evento:<10} en {self.estado:<10} -> sin cambio")
        else:
            print(f"  {evento:<10} en {self.estado:<10} -> {nuevo}")
            self.estado = nuevo

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE suscriptores (cuenta TEXT PRIMARY KEY, linea TEXT UNIQUE, "
           "plan TEXT, estado TEXT, ip_fija TEXT UNIQUE)")

fichas = [
    dict(cuenta="48211", linea="OLT-NORTE-1 xpon 0/5/3:1", plan="PLAN-200", estado="activo"),
    dict(cuenta="48214", linea="OLT-NORTE-1 xpon 0/5/3:5", plan="PLAN-500", estado="activo"),
    dict(cuenta="50007", linea="OLT-NORTE-1 xpon 0/5/3:9", plan="PLAN-750"),
    dict(cuenta="50008", linea="OLT-NORTE-1 xpon 0/5/3:31", plan="PLAN-500", ip_fija="100.64.12.40"),
    dict(cuenta="50009", linea="OLT-NORTE-1 xpon 0/5/3:1", plan="PLAN-200"),
]
for datos in fichas:
    try:
        s = Suscriptor(**datos)
        db.execute("INSERT INTO suscriptores VALUES (?,?,?,?,?)",
                   (s.cuenta, s.linea, s.plan, s.estado, s.ip_fija))
        print("guardada  ", s.cuenta)
    except (ValueError, sqlite3.IntegrityError) as e:
        print("rechazada ", datos["cuenta"], "->", e)

print("Eventos de la cuenta 48211:")
elena = Suscriptor(cuenta="48211", linea="OLT-NORTE-1 xpon 0/5/3:1", plan="PLAN-200", estado="activo")
for ev in ["pago", "mora", "mora", "pago", "prueba", "baja", "pago"]:
    elena.aplicar(ev)
```

```
# Windows
python modelo.py

# macOS y Linux
python3 modelo.py
```

1. Mira las cinco fichas: cuáles se guardan y cuáles se rechazan, y si el rechazo lo dio el modelo (`ValueError`) o la base (`IntegrityError`).
2. Mira los siete eventos de la cuenta 48211: cuáles cambian el estado, cuáles no hacen nada y cuáles se rechazan.
3. Cambia la IP fija de la cuenta 50008 a `198.51.100.31` y vuelve a correrlo.

**Qué observar:** la ficha con `PLAN-750` y la de una IP fija dentro del pool `100.64.12.0/22` las rechaza el modelo, antes de tocar la base; la que repite la línea de Elena la rechaza la base por la restricción `UNIQUE`. En los eventos, el primer pago y la segunda mora no cambian nada porque el estado ya era ese, la prueba gratis se rechaza porque desde `activo` no hay esa transición, y el pago después de la baja también: una baja no tiene salida. Con `198.51.100.31`, la cuenta 50008 se guarda.

### El mismo modelo en el proyecto del curso

El proyecto `politicas-bng-ejemplo` (se descarga de [politicas-bng-ejemplo.zip](https://aaramirez.github.io/automatizacion-del-bng/politicas-bng-ejemplo.zip) y su `README.md` explica cómo instalarlo) lleva estas ideas a un servidor que contesta de verdad. La base, con las 512 casas de Las Acacias, la crea el propio servidor.

### Práctica (en la terminal): Cambia un estado y pregúntale al servidor

Vas a crear la base de Las Acacias, levantar el servidor RADIUS del proyecto en tu computadora, cambiar el estado de un cliente y preguntarle al servidor antes y después, con el `radclient` en Python que trae el proyecto. Necesitas el proyecto con sus dependencias instaladas como dice su `README.md` y dos terminales en su carpeta, con el entorno activado. Todo corre en `127.0.0.1`. En la primera terminal:

```
python -m radius_servidor init
python -m radius_servidor --auth 1812 --acct 1813
```

En la segunda:

```
python -m radius_servidor cliente 48211
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/3:1" --secreto secreto-norte-1
python -m radius_servidor cliente 48037
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/0:27" --secreto secreto-norte-1
python -m radius_servidor estado --cliente 48037 --evento pago
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/0:27" --secreto secreto-norte-1
python -m radius_servidor estado --cliente 48037 --evento prueba
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/3:63" --secreto secreto-norte-1
```

1. Lee la ficha de Elena (cliente 48211): la línea es su llave, y la ficha dice qué respondería RADIUS. Después mira el Access-Accept que recibe.
2. Haz lo mismo con Marcos Ibáñez (cliente 48037, casa 37, línea `0/5/0:27`), que está suspendido.
3. Registra su pago con `estado --evento pago` y repite su pedido.
4. Prueba un evento que no tiene transición desde `activo` (`prueba`) y, al final, una línea que no tiene ficha (`0/5/3:63`).
5. La solución de la sección del capítulo 5 del `README.md` del proyecto está en `soluciones/cap05/`.

**Qué observar:** Elena recibe un Access-Accept con `X-Perfil-Servicio = "PLAN-200"` (el atributo de la marca X de `BNG-NORTE-1`) y sin dirección exacta: la sacará el BNG del pool. Marcos, suspendido, también recibe un Accept, con `SUSPENDIDO` y el portal de pago; después del pago, con `PLAN-500`. El evento `prueba` desde `activo` se rechaza y la ficha no cambia. La línea sin ficha recibe un Access-Reject. Una sesión ya abierta no se entera del cambio de estado hasta su próximo pedido o un CoA (capítulo 7).

> **En la práctica.** Cuando soporte pregunta «¿por qué este cliente está suspendido?», la ficha sola no alcanza: dice el estado, pero no cómo se llegó. La tabla de auditoría sí: «mora recibida del BSS el 28 a las 00:05: de activo a suspendido; pago recibido del portal el 28 a las 10:12: de suspendido a activo; otro pago del banco a las 10:40: sin cambio, ya estaba activo». Un servidor que guarda cada evento, aplicado o no, convierte una discusión de media hora en una consulta de un minuto. Y si la consulta muestra un estado al que se llegó sin evento, alguien escribió a mano en la base: ese es el primer hallazgo.

La idea que queda de este capítulo: **el estado del servicio es una máquina con transiciones explícitas; cada estado tiene una sola respuesta de RADIUS.**

### Pruébate

- **En IPoE, ¿qué es la llave de la ficha y por qué un cambio de titular en la misma casa es una baja y un alta?**
  Respuesta: La llave es la línea (el Circuit-ID que agrega la OLT). Como la línea no cambia cuando cambia la familia, la ficha es del puerto y no de la persona: el contrato viejo termina y empieza uno nuevo en la misma línea.
- **¿Qué gana la base al guardar el plan como grupo y no en cada ficha?**
  Respuesta: Que lo común se escribe una vez: cambiar el pool, la política o el intervalo de un plan se hace en el grupo y lo heredan todas las casas en su siguiente sesión, sin tocar cientos de filas.
- **Un cliente con IP fija entra en mora. ¿Qué recibe en su próximo Access-Accept?**
  Respuesta: Su dirección fija, porque es un dato de la ficha, y la política `SUSPENDIDO`, porque el estado tiene la última palabra sobre la política.
- **¿Por qué un cliente suspendido recibe un Access-Accept y uno dado de baja un Access-Reject?**
  Respuesta: Al suspendido hay que dejarlo entrar al portal para que pague; sin sesión no podría. A la baja no hay nada que ofrecerle: el contrato terminó.
- **Llega un evento de pago para un cliente que ya está activo. ¿Qué hace la máquina de estados?**
  Respuesta: Nada: no hay transición desde `activo` con ese evento y el estado ya es el que produciría el pago. Registra el evento como no aplicado, y por eso repetir un pago es inofensivo.
- **La reconciliación encuentra dos cuentas activas en el BSS para la misma línea. ¿Se corrige la base de RADIUS?**
  Respuesta: No. El dato del BSS es incoherente y copiarlo no sirve: se abre un caso para que el dueño del dato lo corrija en el BSS, y recién entonces la base se pone al día.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es una función de resumen con sal (*salted hash*) como bcrypt o Argon2, y por qué no sirve para las claves que se validan con CHAP?
   Pista: busca «CHAP clave en claro hash bcrypt».
2. ¿Qué es la tercera forma normal de una base de datos relacional y qué problema evita?
   Pista: busca «normalización de bases de datos 3FN».
3. ¿Qué es el patrón «captura de cambios de datos» (*change data capture*) y cómo se usa para mantener una copia al día de otra base?
   Pista: busca «change data capture Debezium».
4. ¿Qué hace la extensión de PostgreSQL para direcciones de red (los tipos `inet` y `cidr`) y qué ventajas tiene sobre guardar las direcciones como texto?
   Pista: busca «PostgreSQL network address types».
5. ¿Qué es un prefijo IPv6 /56 y cuántas redes /64 caben en él?
   Pista: busca «IPv6 prefix delegation /56 /64».

### Para saber más

- [Proyecto de ejemplo del curso: politicas-bng-ejemplo.zip](https://aaramirez.github.io/automatizacion-del-bng/politicas-bng-ejemplo.zip) · código
- [RADIUS a fondo, capítulo 5 del curso BNG](https://aaramirez.github.io/bng/05-radius.html) · lectura
- [RFC 4679: atributos de identificación de línea del DSL Forum (inglés)](https://www.rfc-editor.org/rfc/rfc4679) · norma
- [Restricciones CHECK, UNIQUE y FOREIGN KEY en SQLite (inglés)](https://www.sqlite.org/lang_createtable.html) · referencia
- [Módulo ipaddress de Python (inglés)](https://docs.python.org/3/library/ipaddress.html) · referencia

---

# FreeRADIUS por dentro: secciones, módulos y SQL

*El servidor del curso está escrito en Python para que se vea entero. En la operación real, muchos operadores ponen delante un servidor de código abierto y le enseñan a leer su base. Este capítulo abre FreeRADIUS como ejemplo: cómo recorre cada pedido, cómo lee las tablas de SQL y en qué punto conviene delegarle la decisión a tu propio servicio.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/automatizacion-del-bng/06-freeradius-por-dentro.html.

Miércoles, 11:00. Ramiro presenta el servidor RADIUS en Python que contesta a `BNG-NORTE-1` desde hace un mes. Funciona y se entiende. Noelia hace la pregunta incómoda: «¿Y por qué no usamos FreeRADIUS, como medio mundo?». Ramiro no se pone a la defensiva. Abre la documentación de FreeRADIUS al lado de su código y muestra que las cuatro etapas de su servidor se llaman igual que las secciones de FreeRADIUS. No es casualidad: las copió.

La pregunta de Noelia tiene una respuesta que no es «uno u otro». FreeRADIUS hace muy bien lo que todo servidor RADIUS repite (el protocolo, los diccionarios, las firmas, los clientes, las bases de datos) y deja un lugar exacto para que tú pongas lo que es propio de tu operador. Este capítulo lo recorre por dentro para que sepas dónde está ese lugar.

> **Imagínalo así.** Piensa en una oficina de trámites con ventanillas en fila. Cada persona que llega pasa primero por la puerta, donde un guardia mira si viene de una empresa con convenio. Después, en la primera ventanilla, buscan su expediente en el archivo y anotan qué control le corresponde. En la segunda, otra persona hace ese control: le pide la cédula o la firma. En la tercera, le sellan el papel con lo que le toca y anotan en el libro de salida. Cada ventanilla tiene empleados (uno busca en el archivo de papel, otro llama por teléfono a la oficina central) y cada empleado contesta con una palabra: «listo», «no lo encontré», «rechazado». El jefe de la oficina no hace los trámites: escribe el reglamento que dice en qué orden se pasa y qué se hace con cada respuesta.

En FreeRADIUS, el guardia es la lista de **clientes RADIUS**, las ventanillas son las **secciones** (*sections*), los empleados son los **módulos** (*modules*) y el reglamento es la configuración, escrita en un lenguaje propio llamado `unlang`.

## Por qué FreeRADIUS como ejemplo

**FreeRADIUS** es un servidor RADIUS de **código abierto** (*open source*), publicado con licencia GPL desde 1999. Su propio proyecto dice que es el más usado del mundo, y es fácil de creer: corre detrás de redes de universidades, de proveedores de Internet de todos los tamaños y de redes Wi-Fi de empresas. En este curso aparece como **ejemplo público del mercado** por tres razones prácticas:

- **Es público.** El código, los diccionarios de cientos de fabricantes y los archivos de configuración de ejemplo están en GitHub. Cualquier cosa que este capítulo afirme, la puedes comprobar leyendo un archivo.
- **Está bien documentado.** La documentación oficial de la versión estable, la **3.2**, explica cada sección y cada módulo, y los archivos de configuración traen comentarios largos que son documentación en sí mismos.
- **Es el modelo de los demás.** Muchos servidores comerciales y plataformas de gestión de proveedores de Internet usan los mismos conceptos (secciones, tablas de chequeo y de respuesta, grupos) y algunos son FreeRADIUS con una interfaz encima.

Hay una versión 4 en desarrollo, con cambios grandes en la configuración. Todo lo de este capítulo es de la 3.2, que es la que se instala hoy desde los paquetes de cualquier distribución de Linux.

El protocolo RADIUS en sí, y cómo montar un FreeRADIUS paso a paso, están en el curso [RADIUS y AAA](https://aaramirez.github.io/radius-y-aaa/temario.html). Aquí interesa otra cosa: cómo encaja FreeRADIUS con la base de suscriptores del capítulo [El modelo de datos del suscriptor](https://aaramirez.github.io/automatizacion-del-bng/05-el-modelo-del-suscriptor.html) y con el código del operador.

## El recorrido de un pedido: authorize, authenticate, post-auth y accounting

La configuración de FreeRADIUS se organiza en **servidores virtuales** (*virtual servers*): archivos que dicen qué hacer con los pedidos que llegan por ciertos puertos. El de fábrica se llama `default` y vive en `raddb/sites-available/default`. Adentro tiene una sección por etapa del trabajo, y cada sección es una lista de módulos que se ejecutan en orden.

Un Access-Request recorre tres secciones:

1. **`authorize`** (autorizar) **busca y prepara.** A pesar del nombre, aquí no se decide nada todavía: los módulos buscan al usuario (en un archivo, en SQL, en un directorio), traen lo que se sabe de él y, sobre todo, anotan **cómo** hay que comprobar su identidad. Esa anotación es un atributo interno, `Auth-Type`, por ejemplo `PAP` o `CHAP`. En la configuración de fábrica esta sección corre, entre otros, `preprocess`, `chap`, `files`, `sql` y, al final, `pap`.
2. **`authenticate`** (autenticar) **comprueba.** Se ejecuta solo el bloque que corresponde al `Auth-Type` anotado: el módulo `pap` compara la clave recibida con la que trajo `sql`; el módulo `chap` calcula la respuesta al desafío. Si la prueba falla, el pedido termina en rechazo.
3. **`post-auth`** (después de autenticar) **sella.** Con la identidad comprobada, se hacen los últimos ajustes a la respuesta y se registra el resultado. Si el pedido va a terminar en rechazo, corre un bloque aparte, `Post-Auth-Type REJECT`, que en la configuración de fábrica guarda el intento fallido en SQL y filtra los atributos que no deben ir en un Access-Reject.

Los registros de contabilidad, que llegan por el otro puerto, pasan por **`preacct`** (preparar la contabilidad) y **`accounting`** (contabilidad), donde un módulo los escribe en un archivo, en SQL o en ambos. El capítulo [Contabilidad y registros](https://aaramirez.github.io/automatizacion-del-bng/09-contabilidad-y-registros.html) se ocupa de qué hacer con ellos.

*Diagrama: **Un Access-Request atraviesa FreeRADIUS.** Tres participantes: `BNG-NORTE-1`, FreeRADIUS y la base SQL; el tiempo corre hacia abajo. ① El BNG manda el Access-Request de Elena al puerto 1812. ② FreeRADIUS mira la lista de clientes: el pedido viene de un BNG conocido y la firma cuadra con su secreto. ③ En `authorize`, el módulo `sql` consulta la base y trae la clave esperada y los atributos del grupo `PLAN-200`; el módulo `pap` anota `Auth-Type = PAP`. ④ En `authenticate`, `pap` compara la clave fija de IPoE con la esperada: coincide. ⑤ En `post-auth`, se ajusta la respuesta y se registra el resultado. ⑥ El Access-Accept vuelve al BNG con la política y el pool. A la derecha, la sección en la que ocurre cada paso, y abajo, en gris, el camino del rechazo por `Post-Auth-Type REJECT`.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/06-freeradius-por-dentro.html#06-diagrama-1))

### Los módulos contestan con una palabra

Cada módulo, al terminar, devuelve un **código de retorno** (*return code*), y la sección decide qué hacer según esa palabra. Los que más aparecen:

| Código | Qué quiere decir |
|---|---|
| `ok` | Hice mi trabajo |
| `updated` | Hice mi trabajo y agregué o cambié atributos |
| `noop` | No tenía nada que hacer con este pedido |
| `notfound` | Busqué y no encontré al usuario |
| `reject` | Este pedido debe rechazarse |
| `fail` | Algo falló: la base no responde, un error de configuración |

Por defecto, una sección sigue con el módulo siguiente mientras nadie diga `reject` o `fail`. Con `unlang` se puede cambiar: `if (notfound) { reject }` después de `sql` dice «si la base no conoce a este usuario, no sigas buscando».

### Las listas de atributos

Mientras el pedido recorre las secciones, FreeRADIUS mantiene varias **listas de atributos**, y conviene distinguirlas porque los módulos escriben en una u otra:

- **`request`**: lo que mandó el BNG.
- **`control`**: notas internas del servidor que nunca salen a la red, como `Auth-Type` o la clave esperada (`Cleartext-Password`).
- **`reply`**: lo que va a viajar en la respuesta.

Cuando el módulo `sql` lee la tabla de chequeo, pone la clave esperada en `control`; cuando lee la tabla de respuesta, pone la política y el pool en `reply`. Si alguna vez un atributo «no sale» en el Access-Accept, lo primero es mirar en qué lista quedó.

> **Laboratorio interactivo: Recorre las secciones**
>
> Elige un pedido: la sesión IPoE de Elena, un usuario PPPoE con la clave equivocada, una línea que no está en la base, la casa suspendida de Marcos o un pedido desde un equipo que no está en la lista de clientes. Avanza paso a paso y mira por qué sección y qué módulo pasa, qué palabra devuelve cada uno y qué agrega a las listas `control` y `reply`. Después activa la delegación a un servicio propio y repite.
>
> Los módulos y su orden son los de `sites-available/default` de FreeRADIUS 3.2, abreviados (se omiten mschap, eap, ldap y otros que no hacen nada con estos pedidos).
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/06-freeradius-por-dentro.html#06-lab-1

### Práctica (en la terminal): Lee el servidor virtual de fábrica

El archivo `sites-available/default` de FreeRADIUS 3.2 es público. Vas a descargarlo y buscar sus secciones y en cuáles aparece el módulo `sql`. Solo lees un archivo de GitHub.

```
# Windows (PowerShell)
curl.exe -s https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/raddb/sites-available/default | Select-String '^[a-z-]+ \{'
curl.exe -s https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/raddb/sites-available/default | Select-String '^\s+-?sql$|^[a-z-]+ \{|Post-Auth-Type REJECT'

# macOS y Linux
curl -s https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/raddb/sites-available/default | grep -nE '^[a-z-]+ \{'
curl -s https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/raddb/sites-available/default | grep -nE '^\s+-?sql$|^[a-z-]+ \{|Post-Auth-Type REJECT'
```

1. En la primera salida, anota las secciones en el orden en que aparecen.
2. En la segunda, mira dentro de qué sección cae cada `-sql`.
3. Abre el archivo en el navegador y lee el comentario que acompaña a `-sql` en `authorize`.

**Qué observar:** además de cuatro bloques `listen`, aparecen `authorize`, `authenticate`, `preacct`, `accounting`, `session`, `post-auth`, `pre-proxy` y `post-proxy`. El módulo `sql` está en `authorize` (buscar al usuario), en `accounting` (guardar la contabilidad), en `post-auth` (registrar el resultado) y dentro de `Post-Auth-Type REJECT` (registrar el rechazo). El guion delante, `-sql`, marca el módulo como opcional: si no está habilitado, el servidor arranca igual y lo salta.

## Los clientes RADIUS: quién puede preguntar y con qué secreto

Antes de cualquier sección está la puerta. FreeRADIUS solo atiende pedidos de los **clientes** (*clients*) que conoce, y para RADIUS un cliente es el equipo que pregunta, no la casa: en Fibra Ejemplo, cada BNG. Un pedido que llega de una dirección que no está en la lista se descarta sin respuesta y queda una línea en el registro, del tipo «pedido de un cliente desconocido». No hay Access-Reject: el BNG desconocido no recibe nada.

Los clientes se declaran en `raddb/clients.conf`. Para los BNG de la central Norte quedaría así (las direcciones son de documentación y los secretos son los del proyecto del curso, solo de ejemplo):

```
client BNG-NORTE-1 {
    ipaddr    = 192.0.2.11
    secret    = secreto-norte-1      # de ejemplo: en producción, 32 caracteres al azar
    shortname = BNG-NORTE-1
    require_message_authenticator = yes
}

client BNG-NORTE-2 {
    ipaddr    = 192.0.2.12
    secret    = secreto-norte-2
    shortname = BNG-NORTE-2
    require_message_authenticator = yes
}
```

Tres detalles de ese bloque importan para el operador:

- **Un secreto por BNG.** El secreto firma cada paquete en los dos sentidos. Si todos los BNG compartieran uno, quien lo sacara de un equipo podría hacerse pasar por cualquiera. El propio archivo de FreeRADIUS recomienda no inventarlos a mano y trae un programa, `radsecret`, que genera uno al azar.
- **El cliente se reconoce por la dirección de origen.** FreeRADIUS elige el secreto según la dirección de la que vino el paquete, no según lo que el paquete dice ser. Por eso la red entre los BNG y el servidor tiene que impedir que alguien falsifique esa dirección (el capítulo [Seguridad](https://aaramirez.github.io/automatizacion-del-bng/14-seguridad.html) lo trata).
- **`require_message_authenticator`.** Exige que cada Access-Request traiga la firma `Message-Authenticator`. Es la defensa principal contra **Blast-RADIUS**, el ataque de 2024 que permite falsificar respuestas. El protocolo del ataque es tema del curso [RADIUS y AAA](https://aaramirez.github.io/radius-y-aaa/temario.html); aquí basta con saber que es una línea por cliente y que conviene que diga `yes`.

Con cientos de BNG, mantener `clients.conf` a mano se vuelve otra fuente de errores. Por eso el módulo `sql` puede leer los clientes de una tabla de la base, `nas`, al arrancar (opción `read_clients`). Así, dar de alta un BNG nuevo es una fila más, que puede escribir el mismo repositorio de configuración del capítulo [Plantillas y fuente de verdad](https://aaramirez.github.io/automatizacion-del-bng/10-plantillas-y-fuente-de-verdad.html).

## El módulo SQL: tablas de chequeo, de respuesta y de grupos

El módulo `sql` (en el código, `rlm_sql`) conecta FreeRADIUS con una base relacional: MySQL, PostgreSQL, SQLite y otras. Trae un esquema de ejemplo para cada una, en `raddb/mods-config/sql/main/<base>/schema.sql`, y un archivo `queries.conf` con las consultas que hace. Para autorizar usa cinco tablas:

| Tabla | Qué guarda | Una fila de ejemplo |
|---|---|---|
| `radcheck` | Lo que se **comprueba** de cada usuario | `OLT-NORTE-1 xpon 0/5/3:1` · `Cleartext-Password` · `:=` · `ipoe-acacias` |
| `radreply` | Lo que se **responde** a cada usuario | `jgomez@fibraejemplo` · `Framed-IP-Address` · `:=` · (su IP fija, si la tuviera) |
| `radusergroup` | A qué **grupos** pertenece cada usuario, con su prioridad | `OLT-NORTE-1 xpon 0/5/3:1` · `PLAN-200` · `1` |
| `radgroupcheck` | Lo que se comprueba para que un grupo se aplique | `PLAN-200-Y` · `NAS-Identifier` · `==` · `BNG-SUR-1` |
| `radgroupreply` | Lo que se responde a todos los del grupo | `PLAN-200` · `X-Perfil-Servicio` · `:=` · `PLAN-200` |

Es la misma idea del capítulo 5, con otros nombres: `radusergroup` es «el plan como grupo», `radgroupreply` es lo común escrito una vez y `radreply` son las excepciones de la ficha. Cada fila tiene un **operador** (*operator*) en la columna `op`, y el operador cambia el significado: en una tabla de chequeo, `==` compara con lo que vino en el pedido y `:=` pone un valor en la lista `control`; en una de respuesta, `:=` pone el atributo y reemplaza cualquier otro igual, `=` lo pone solo si todavía no está y `+=` agrega uno más. La documentación del módulo insiste en que la columna `op` nunca quede vacía: sin operador, el servidor no sabe qué hacer con la fila.

### El orden en que se leen

La documentación de `rlm_sql` describe el recorrido así, y entenderlo evita horas de confusión:

1. Busca al usuario en `radcheck` y compara sus filas con el pedido.
2. Si las filas coinciden, agrega las de `radreply` a la respuesta.
3. Lee de `radusergroup` sus grupos, ordenados por prioridad.
4. Para cada grupo, compara sus filas de `radgroupcheck` con el pedido. Si coinciden, agrega las de `radgroupreply`.
5. Pasa al grupo siguiente solo si el anterior **no** coincidió, o si en sus respuestas había un atributo `Fall-Through = Yes` (seguir de largo).

El punto 5 tiene una consecuencia muy útil para un operador con dos marcas de BNG. Puedes tener dos grupos por plan, `PLAN-200-X` y `PLAN-200-Y`, cada uno con un chequeo por `NAS-Identifier` y los atributos de su marca. Cuando pregunta `BNG-NORTE-1`, el primer grupo coincide y responde con `X-Perfil-Servicio`; cuando pregunta `BNG-SUR-1`, el primero no coincide, pasa al segundo y responde con las velocidades de la marca Y. Es la capa de traducción del capítulo [Diccionarios y atributos de fabricante (VSA)](https://aaramirez.github.io/automatizacion-del-bng/04-diccionarios-y-vsa.html), escrita en filas en lugar de código, y funciona mientras las marcas sean pocas. Para que FreeRADIUS conozca `X-Perfil-Servicio`, su diccionario tiene que incluir el de la marca X con una línea `$INCLUDE`.

*Diagrama: **Las cinco tablas y el orden en que se leen.** A la izquierda, el pedido de Elena con su `User-Name` y su `NAS-Identifier`. En el centro, las cinco tablas en el orden de lectura, numeradas: ① `radcheck`, de la que sale la clave esperada hacia la lista `control`; ② `radreply`, vacía para Elena; ③ `radusergroup`, que dice que Elena está en `PLAN-200-X` (prioridad 1) y en `PLAN-200-Y` (prioridad 2); ④ `radgroupcheck` del primer grupo, que compara el `NAS-Identifier` y coincide; ⑤ `radgroupreply`, de la que salen la política y el pool hacia la lista `reply`. El segundo grupo aparece apagado: como el primero coincidió y no tenía `Fall-Through`, no se lee. A la derecha, el Access-Accept resultante.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/06-freeradius-por-dentro.html#06-diagrama-2))

Edita las tablas y mira qué responde el servidor.

> **Laboratorio interactivo: Edita la base**
>
> Las cinco tablas de FreeRADIUS con las filas de Elena. Cambia su grupo, activa una excepción en `radreply`, cambia el operador, activa `Fall-Through` en los grupos del plan o cambia el BNG que pregunta, y mira cómo cambia el Access-Accept, paso a paso, con la tabla de la que sale cada atributo.
>
> El recorrido es el que describe la documentación de rlm_sql: radcheck, radreply, grupos por prioridad, chequeo del grupo y Fall-Through. Simplificado: solo los operadores `:=`, `=`, `==` y `=~`.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/06-freeradius-por-dentro.html#06-lab-2

### Práctica (en la terminal): Haz las consultas del módulo SQL a mano

Vas a cargar el esquema oficial de FreeRADIUS para SQLite en una base en memoria, poner las filas de Elena, de Marcos y de un usuario PPPoE, y correr las mismas consultas que trae `queries.conf`, en el mismo orden que el módulo `sql`. Necesitas Python 3; no instalas nada ni te conectas a otro sitio que GitHub. Copia este programa en un archivo `radsql.py`:

```
import sqlite3, sys

db = sqlite3.connect(":memory:")
db.executescript(open("schema.sql", encoding="utf-8").read())

ELENA, MARCOS, JGOMEZ = "OLT-NORTE-1 xpon 0/5/3:1", "OLT-NORTE-1 xpon 0/5/0:27", "jgomez@fibraejemplo"
filas = {
    "radcheck": [(ELENA, "Cleartext-Password", ":=", "ipoe-acacias"),
                 (MARCOS, "Cleartext-Password", ":=", "ipoe-acacias"),
                 (JGOMEZ, "Cleartext-Password", ":=", "gomez-2024")],
    "radreply": [(JGOMEZ, "Acct-Interim-Interval", ":=", "300")],
    "radusergroup": [(ELENA, "PLAN-200-X", 1), (ELENA, "PLAN-200-Y", 2),
                     (MARCOS, "SUSPENDIDO-X", 1), (JGOMEZ, "PLAN-200-X", 1)],
    "radgroupcheck": [("PLAN-200-X", "NAS-Identifier", "=~", "^BNG-NORTE-"),
                      ("PLAN-200-Y", "NAS-Identifier", "==", "BNG-SUR-1"),
                      ("SUSPENDIDO-X", "NAS-Identifier", "=~", "^BNG-NORTE-")],
    "radgroupreply": [("PLAN-200-X", "X-Perfil-Servicio", ":=", "PLAN-200"),
                      ("PLAN-200-X", "Framed-Pool", ":=", "ACACIAS-CGN"),
                      ("PLAN-200-X", "Acct-Interim-Interval", "=", "900"),
                      ("PLAN-200-Y", "Y-Tasa-Bajada-Kbps", ":=", "200000"),
                      ("PLAN-200-Y", "Y-Tasa-Subida-Kbps", ":=", "100000"),
                      ("SUSPENDIDO-X", "X-Perfil-Servicio", ":=", "SUSPENDIDO"),
                      ("SUSPENDIDO-X", "X-Redireccion-Portal", ":=", "http://pagos.fibraejemplo.example/portal")],
}
for tabla, datos in filas.items():
    if tabla == "radusergroup":
        db.executemany("INSERT INTO radusergroup (username, groupname, priority) VALUES (?,?,?)", datos)
    else:
        col = "groupname" if tabla.startswith("radgroup") else "username"
        db.executemany(f"INSERT INTO {tabla} ({col}, attribute, op, value) VALUES (?,?,?,?)", datos)

def coincide(filas_chequeo, pedido, control):
    import re
    for _, _, atributo, valor, op in filas_chequeo:
        if op == ":=":
            control[atributo] = valor           # no compara: anota en control
        elif op == "==" and pedido.get(atributo) != valor:
            return False
        elif op == "=~" and not re.search(valor, pedido.get(atributo, "")):
            return False
    return True

def agregar(reply, filas_respuesta):
    for _, _, atributo, valor, op in filas_respuesta:
        if op == ":=" or (op == "=" and atributo not in reply):
            reply[atributo] = valor

def autorizar(usuario, clave, nas):
    pedido, control, reply = {"User-Name": usuario, "NAS-Identifier": nas}, {}, {}
    q = "SELECT id, username, attribute, value, op FROM radcheck WHERE username = ? ORDER BY id"
    chequeo = db.execute(q, (usuario,)).fetchall()
    print(f"\n{usuario} desde {nas}")
    print(f"  1. radcheck: {len(chequeo)} fila(s)")
    if chequeo and coincide(chequeo, pedido, control):
        q = "SELECT id, username, attribute, value, op FROM radreply WHERE username = ? ORDER BY id"
        agregar(reply, db.execute(q, (usuario,)).fetchall())
        print(f"  2. radreply: {reply or 'nada'}")
    grupos = [g for (g,) in db.execute(
        "SELECT groupname FROM radusergroup WHERE username = ? ORDER BY priority", (usuario,))]
    print(f"  3. radusergroup: {grupos}")
    for g in grupos:
        q = "SELECT id, groupname, attribute, value, op FROM radgroupcheck WHERE groupname = ? ORDER BY id"
        if coincide(db.execute(q, (g,)).fetchall(), pedido, control):
            q = "SELECT id, groupname, attribute, value, op FROM radgroupreply WHERE groupname = ? ORDER BY id"
            agregar(reply, db.execute(q, (g,)).fetchall())
            print(f"  4. {g}: coincide y aporta su respuesta")
            if reply.get("Fall-Through", "No") != "Yes":
                break
        else:
            print(f"  4. {g}: no coincide, sigue con el próximo grupo")
    if not control.get("Cleartext-Password"):
        print("  -> Access-Reject: no hay clave esperada (usuario desconocido)")
    elif control["Cleartext-Password"] != clave:
        print("  -> Access-Reject: la clave no coincide (lo diría el módulo pap)")
    else:
        reply.pop("Fall-Through", None)         # es una orden para el módulo: no viaja
        print("  -> Access-Accept:", reply)

autorizar(ELENA, "ipoe-acacias", "BNG-NORTE-1")
autorizar(ELENA, "ipoe-acacias", "BNG-SUR-1")
autorizar(MARCOS, "ipoe-acacias", "BNG-NORTE-1")
autorizar(JGOMEZ, "otra-clave", "BNG-NORTE-1")
autorizar("OLT-NORTE-1 xpon 0/5/3:63", "ipoe-acacias", "BNG-NORTE-1")
```

En la misma carpeta, descarga el esquema y corre el programa:

```
# Windows (PowerShell)
curl.exe -s -o schema.sql https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/raddb/mods-config/sql/main/sqlite/schema.sql
python radsql.py

# macOS y Linux
curl -s -o schema.sql https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/raddb/mods-config/sql/main/sqlite/schema.sql
python3 radsql.py
```

1. Mira las cinco salidas y, para cada una, en qué paso se decidió.
2. Agrega `("PLAN-200-X", "Fall-Through", "=", "Yes")` a `radgroupreply` y vuelve a correrlo: mira qué pasa con Elena desde `BNG-NORTE-1`.
3. Abre `schema.sql` y busca las tablas que el programa no usa.

**Qué observar:** desde `BNG-NORTE-1`, Elena recibe la política y el pool del grupo `PLAN-200-X`, y el segundo grupo ni se mira. Desde `BNG-SUR-1`, el primer grupo no coincide y responde el segundo, con las velocidades de la marca Y: la misma ficha, dos idiomas. Marcos recibe `SUSPENDIDO` y el portal. El usuario PPPoE con la clave equivocada llega hasta el final de `authorize` con sus atributos armados, y aun así se rechaza: quien decide es la comprobación de la clave, no las tablas. La línea desconocida no tiene clave esperada. Con `Fall-Through = Yes`, el servidor también lee `PLAN-200-Y`, pero su chequeo no coincide y no cambia nada. En `schema.sql` aparecen además `radacct` (contabilidad), `radpostauth` (registro de autenticaciones) y `nas` (los clientes). El programa simplifica el módulo: el real maneja más operadores y más casos.

## La lógica en la configuración o en tu código

Con las tablas se resuelve mucho, pero no todo. Tarde o temprano aparece una regla que no cabe en una fila: «si la cuenta está en mora pero tiene una promesa de pago vigente, no la suspendas», «si es un cliente nuevo y es su primera conexión, avísale al servicio de bienvenida». Hay tres lugares donde escribirla.

### En `unlang`, dentro de la configuración

`unlang` es el lenguaje de FreeRADIUS: tiene condiciones, bloques `update` para escribir atributos y llamadas a módulos. Sirve para reglas cortas y estables. Por ejemplo, usar la línea como usuario cuando el BNG no la puso en el `User-Name`:

```
authorize {
    preprocess
    if (&ADSL-Agent-Circuit-Id) {
        update request {
            &User-Name := "%{string:ADSL-Agent-Circuit-Id}"
        }
    }
    sql
    if (notfound) {
        reject
    }
    pap
}
```

El atributo de la línea viene como bytes (tipo `octets` en el diccionario), y `%{string:…}` lo convierte en texto. Funciona, es rápido y no depende de ningún otro sistema. El problema aparece cuando las reglas crecen: `unlang` no tiene pruebas automáticas cómodas, lo leen pocas personas en el equipo y cada cambio es un cambio de configuración del servidor.

### En un servicio propio, con el módulo REST

El módulo `rest` (`rlm_rest`) le hace un pedido **HTTP** (*Hypertext Transfer Protocol*, protocolo de transferencia de hipertexto) a un servicio que tú escribes, en el lenguaje que quieras, y convierte la respuesta en atributos. Se configura en `raddb/mods-available/rest`, con una dirección por sección:

```
rest {
    connect_uri = "http://127.0.0.1:8080"
    authorize {
        uri    = "${..connect_uri}/radius/autorizar?usuario=%{User-Name}&nas=%{NAS-Identifier}"
        method = 'get'
    }
}
```

El código de estado HTTP que devuelve tu servicio se traduce en el código de retorno del módulo. Según la tabla del propio archivo de configuración, en `authorize` un **404** se vuelve `notfound`, un **401** se vuelve `reject`, un **204** se vuelve `ok` sin atributos, un **200** con cuerpo se vuelve `ok` o `updated` con los atributos que traiga, y un **5xx** se vuelve `fail`. El cuerpo es un **JSON** (*JavaScript Object Notation*, notación de objetos de JavaScript) con los atributos:

```
{
  "reply:X-Perfil-Servicio": "PLAN-200",
  "reply:Framed-Pool": "ACACIAS-CGN",
  "control:Cleartext-Password": "ipoe-acacias"
}
```

Así, FreeRADIUS sigue haciendo lo que hace bien (el protocolo, las firmas, los clientes, los reintentos) y la decisión de negocio vive en un servicio con pruebas, despliegue y registros como cualquier otro programa del equipo. El costo es una llamada de red por cada pedido: si tu servicio tarda o se cae, el BNG lo siente. Por eso conviene que el servicio responda desde su propia copia de la base, nunca consultando al BSS en el momento.

### En Python, dentro del proceso, con el módulo de Python

El módulo de Python (`rlm_python3`, configurado en `raddb/mods-available/python3`) carga un archivo `.py` y llama a una función por sección: `authorize`, `authenticate`, `post_auth`, `accounting`. La función recibe los atributos del pedido y devuelve un código de retorno y, si quiere, atributos para `reply` y `control`:

```
import radiusd

def authorize(p):
    atributos = dict(p)
    if atributos.get("NAS-Identifier", "").startswith("BNG-NORTE-"):
        return (radiusd.RLM_MODULE_UPDATED,
                (("X-Perfil-Servicio", "PLAN-200"),),
                (("Cleartext-Password", "ipoe-acacias"),))
    return radiusd.RLM_MODULE_NOTFOUND
```

No hay llamada de red, pero el código corre dentro del servidor: un error o una espera larga lo afecta directamente, y cada cambio exige reiniciar FreeRADIUS. Es una buena opción para una traducción o una validación rápida; para la lógica de negocio que cambia seguido, el servicio aparte suele ser más sano.

*Diagrama: **Tres lugares para la regla.** Tres columnas con el mismo recorrido de arriba hacia abajo: el BNG, FreeRADIUS y la base. En la primera, la regla vive en `unlang`, dentro de la configuración del servidor. En la segunda, el módulo `rest` sale de FreeRADIUS hacia un servicio propio, que lee su propia copia de la base y contesta un JSON. En la tercera, el módulo de Python carga el código dentro del mismo proceso. Debajo de cada columna, tres medidas: rapidez, facilidad para probar y cuánto daño hace un error. `unlang` es el más rápido y el más difícil de probar; el servicio propio, el más fácil de probar y el que agrega una llamada de red; Python, en el medio.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/06-freeradius-por-dentro.html#06-diagrama-3))

En el proyecto del curso, el servidor de `radius_servidor/` hace las tres cosas en un solo programa, sin FreeRADIUS, para que se vea todo. Sus etapas se llaman como las secciones de este capítulo, y eso permite mirarlo funcionar con los mismos ojos.

### Práctica (en la terminal): Mira las secciones en el servidor del curso

Vas a levantar el servidor RADIUS del proyecto `politicas-bng-ejemplo` con el detalle activado y mandarle tres pedidos. Necesitas el proyecto instalado como dice su `README.md`, la base creada con `python -m radius_servidor init` y dos terminales en su carpeta, con el entorno activado. Todo corre en `127.0.0.1`. En la primera:

```
python -m radius_servidor --auth 1812 --acct 1813 --detalle
```

En la segunda:

```
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/3:1" --secreto secreto-norte-1
python -m herramientas.radclient auth --usuario jgomez@fibraejemplo --clave otra-clave
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/3:1" --nas BNG-NORTE-2 --secreto secreto-norte-1
```

1. En la terminal del servidor, busca las líneas que empiezan con `[authorize]`, `[authenticate]` y `[post-auth]` del primer pedido.
2. Compáralas con las del segundo: ¿en qué etapa se decidió el rechazo?
3. Mira qué pasa con el tercero, que dice venir de `BNG-NORTE-2` pero viene firmado con el secreto de `BNG-NORTE-1`.

**Qué observar:** el pedido de Elena pasa por las tres etapas y termina en un Access-Accept con `X-Perfil-Servicio = "PLAN-200"`. El de `jgomez@fibraejemplo` encuentra al usuario en `authorize`, falla en `authenticate` por la clave y vuelve como Access-Reject con un `Reply-Message` que dice el motivo. El tercero ni siquiera entra a las etapas: la firma no cuadra con el secreto de `BNG-NORTE-2` y el servidor lo descarta en la puerta, sin responder, como FreeRADIUS con un cliente desconocido o un secreto equivocado. El `radclient` se queda esperando, repite los mismos bytes y al final se rinde.

## Respuestas por defecto, rechazos con motivo y registros

Tres decisiones de configuración separan un servidor que se opera bien de uno que confunde a todos.

**Qué pasa cuando no hay nada que decir.** En FreeRADIUS, un usuario que ningún módulo encuentra termina rechazado: sin clave esperada, `pap` no puede comprobar nada. Esa es la conducta segura. La peligrosa es la entrada `DEFAULT`, que el archivo `users` (el módulo `files`) y la tabla de grupos permiten: una respuesta para «cualquiera que no coincidió con nada». Un `DEFAULT` con un plan generoso convierte cada error de la base en Internet gratis; uno con el portal de activación, en cambio, puede ser justo lo que quieres para las casas recién instaladas. Lo importante es que sea una decisión escrita, no un resto de la configuración de fábrica.

**Por qué se rechazó.** El BNG no necesita saber por qué se rechazó un pedido, pero soporte sí. El atributo `Reply-Message` puede llevar un texto en el Access-Reject, y FreeRADIUS deja además el motivo interno en el registro (`Module-Failure-Message`, por ejemplo «la clave no coincide»). En la configuración de fábrica, `Post-Auth-Type REJECT` guarda cada rechazo en la tabla `radpostauth` con el usuario, la respuesta y la hora. Con eso, «el cliente dice que no conecta» se responde con una consulta: ¿hay rechazos de esa línea? ¿desde cuándo? ¿con qué motivo?

**Qué queda escrito.** Para buscar un problema, el modo de depuración, `radiusd -X` (en Debian y Ubuntu el programa se llama `freeradius`), muestra cada pedido pasando por cada sección y cada módulo con su código de retorno: es la herramienta que todo el que opera FreeRADIUS aprende primero. Pero no se deja encendido en producción, porque escribe demasiado y muestra claves. Para el día a día hacen falta registros más cortos: una línea por pedido con el BNG, la línea, el resultado, el motivo y el tiempo, que el módulo `linelog` puede escribir en el formato que quieras. El capítulo [Operar y elegir](https://aaramirez.github.io/automatizacion-del-bng/16-operar-y-elegir.html) usa esos registros para seguir a un cliente de punta a punta.

> **Un caso real.** Un operador FTTH de la región heredó un servidor FreeRADIUS que había configurado un proveedor años antes. Al revisarlo, encontraron una entrada `DEFAULT` en el archivo `users` que respondía a cualquier usuario desconocido con un perfil de velocidad básica, puesta en su momento para «no dejar a nadie sin servicio» durante una migración. Cientos de líneas dadas de baja seguían navegando a esa velocidad, y en los registros no había ni un rechazo que lo delatara. La corrección fue reemplazar ese `DEFAULT` por un rechazo explícito con su motivo registrado, y agregar una alarma por cantidad de rechazos por hora: un número que de golpe sube o baja a cero dice que algo cambió.

## Servidores comerciales y en la nube: qué cambia y qué no

FreeRADIUS no es la única opción. Algunos ejemplos públicos del mercado:

- **Servidores RADIUS comerciales**, como Radiator, con soporte del fabricante y extensiones propias.
- **Plataformas de control de acceso de redes empresariales**, como Cisco ISE o Aruba ClearPass, pensadas sobre todo para Wi-Fi y redes de oficina.
- **Plataformas de gestión de suscriptores** de los grandes fabricantes de redes, que suman a RADIUS la base de clientes, las reglas de políticas y la conexión con el BSS.
- **RADIUS como servicio en la nube**, que se contrata por usuario y apunta sobre todo a redes Wi-Fi de empresas.
- **Interfaces web sobre FreeRADIUS**, como daloRADIUS u OpenWISP RADIUS, que agregan pantallas para cargar clientes y planes.

**Lo que cambia** entre unos y otros es la forma de configurarlos (archivos, pantallas o una API), cuántos pedidos por segundo aguantan, cómo se duplican, quién responde de madrugada y cuánto cuestan. **Lo que no cambia** es casi todo lo demás: el protocolo, los diccionarios y los atributos de cada marca de BNG, la separación entre buscar, comprobar y responder, la idea de grupos y excepciones, y la necesidad de una base propia que el servicio de órdenes mantenga al día. Por eso lo que aprendiste con FreeRADIUS se traslada casi entero a cualquier otro. La comparación de construir o comprar, con números, está en el capítulo [Operar y elegir](https://aaramirez.github.io/automatizacion-del-bng/16-operar-y-elegir.html).

> **En la práctica.** Cuando un cliente «no conecta» y el BNG muestra rechazos, el orden que más ahorra es el del recorrido. ¿El pedido llegó al servidor? Si no hay ni una línea en el registro, el BNG no está en la lista de clientes o su secreto no coincide. ¿Se encontró al usuario en `authorize`? Si no, la ficha no existe o la llave no es la que llega (una línea vieja, un usuario mal escrito). ¿Falló en `authenticate`? Entonces es la clave. ¿Pasó todo y el cliente igual no navega? Entonces el problema está en la respuesta: un perfil que no existe en ese BNG o un atributo de otra marca.

La idea que queda de este capítulo: **el servidor RADIUS es un enrutador de decisiones: lee la base, aplica reglas simples y delega lo complejo a un servicio propio.**

### Pruébate

- **¿Qué hace la sección `authorize` y por qué su nombre confunde?**
  Respuesta: Busca al usuario, trae sus datos y anota cómo hay que comprobar su identidad (`Auth-Type`). No decide si entra: eso pasa en `authenticate`, donde se comprueba la clave.
- **Llega un pedido de un BNG que no está en `clients.conf`. ¿Qué responde FreeRADIUS?**
  Respuesta: Nada: lo descarta sin respuesta y deja una línea en el registro. El BNG no recibe ni un Access-Reject.
- **¿En qué se diferencian `radcheck` y `radreply`?**
  Respuesta: `radcheck` guarda lo que se comprueba o se anota internamente para cada usuario (por ejemplo la clave esperada, que va a la lista `control`); `radreply` guarda lo que viaja en la respuesta.
- **Elena está en los grupos `PLAN-200-X` (prioridad 1) y `PLAN-200-Y` (prioridad 2). Pregunta `BNG-NORTE-1` y el primer grupo coincide. ¿Se lee el segundo?**
  Respuesta: No, salvo que el primer grupo tenga `Fall-Through = Yes` en su respuesta. El módulo pasa al grupo siguiente solo si el anterior no coincidió o si pidió seguir de largo.
- **Tu servicio, llamado por el módulo `rest` en `authorize`, contesta 404. ¿Qué código de retorno ve FreeRADIUS?**
  Respuesta: `notfound`. Un 401 sería `reject`, un 204 `ok` sin atributos, un 200 con cuerpo `ok` o `updated`, y un 5xx `fail`.
- **¿Por qué es peligrosa una entrada `DEFAULT` con un plan de velocidad?**
  Respuesta: Porque responde a cualquier usuario que no coincidió con nada: cada error de la base o cada baja que no llegó se convierte en Internet gratis, sin rechazos que lo delaten.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué diferencia hay entre las licencias GPL y MIT, y qué obliga la GPL a quien modifica FreeRADIUS y lo distribuye?
   Pista: busca «GPL vs MIT obligaciones al distribuir».
2. ¿Qué es un grupo de conexiones (*connection pool*) a una base de datos y por qué el módulo SQL de FreeRADIUS abre varias conexiones al arrancar?
   Pista: busca «database connection pool».
3. ¿Qué es EAP y por qué casi todo el código de autenticación de FreeRADIUS existe por las redes Wi-Fi de empresas y no por los BNG?
   Pista: busca «EAP 802.1X FreeRADIUS».
4. ¿Qué es LDAP y por qué tantas instalaciones de FreeRADIUS leen los usuarios de un directorio en lugar de SQL?
   Pista: busca «LDAP directorio autenticación».
5. ¿Qué es una expresión regular y qué significan `^` y `=~` en una condición?
   Pista: busca «expresiones regulares ancla inicio».

### Para saber más

- [Documentación oficial de FreeRADIUS 3.2 (inglés)](https://www.freeradius.org/documentation/freeradius-server/3.2.12/) · referencia
- [Configurar un usuario en SQL, tutorial oficial de FreeRADIUS (inglés)](https://www.freeradius.org/documentation/freeradius-server/3.2.12/tutorials/sql_user.html) · tutorial
- [El lenguaje unlang, documentación oficial (inglés)](https://www.freeradius.org/documentation/freeradius-server/3.2.12/unlang/index.html) · referencia
- [El servidor virtual de fábrica, sites-available/default (inglés)](https://github.com/FreeRADIUS/freeradius-server/blob/v3.2.x/raddb/sites-available/default) · código
- [La documentación del módulo SQL, doc/modules/rlm_sql (inglés)](https://github.com/FreeRADIUS/freeradius-server/blob/v3.2.x/doc/modules/rlm_sql) · referencia
- [La configuración del módulo REST, mods-available/rest (inglés)](https://github.com/FreeRADIUS/freeradius-server/blob/v3.2.x/raddb/mods-available/rest) · código

---

# CoA y Disconnect desde el código

*Mandar un CoA son veinte líneas de Python. Mandarlo bien es otra cosa: elegir con qué identificar la sesión según la marca, leer el NAK y decidir qué hacer con cada código, reintentar sin hacer daño y saber cuándo conviene cortar. Este capítulo se sienta del lado de quien envía.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/automatizacion-del-bng/07-coa-desde-el-codigo.html.

Viernes, 20:30. Elena Paredes confirma en la aplicación de Fibra Ejemplo que quiere pasar de 200 a 500 Mbps: es la orden `OS-80455`. En el registro del servicio de órdenes quedan cuatro líneas en menos de dos segundos:

```
20:30:04.112  OS-80455  cliente 48211  CoA-Request -> BNG-NORTE-1:3799  X-Perfil-Servicio=PLAN-500
20:30:04.131  OS-80455  cliente 48211  CoA-NAK  Error-Cause=Unsupported-Attribute (401)
20:30:04.133  OS-80455  cliente 48211  plan B: Disconnect-Request -> BNG-NORTE-1:3799
20:30:04.150  OS-80455  cliente 48211  Disconnect-ACK
```

El curso [BNG](https://aaramirez.github.io/bng/06-cambiar-en-caliente.html) cuenta lo que vivió Elena: la videollamada se congeló un minuto, porque `BNG-NORTE-1` tenía una versión de software que no sabía cambiar ese perfil en caliente. El lunes, después de la actualización, su vecina Ana Torres subió de plan sin notar nada. Este capítulo mira esas cuatro líneas desde el otro lado: quién las escribió, por qué el programa tomó cada decisión y qué habría pasado si el BNG hubiera contestado otra cosa, o nada.

> **Imagínalo así.** Piensa en una carta certificada con acuse de recibo. La mandas a una dirección exacta, con un número de envío, y no das el trámite por hecho hasta que vuelve el acuse firmado. Si el acuse dice «rechazada: el destinatario se mudó», no la vuelves a mandar a la misma dirección: averiguas la nueva. Si dice «rechazada: no entiendo el formulario», mandarla otra vez no sirve; cambias el formulario o vas en persona. Y si no vuelve nada, la reenvías **con el mismo número**, para que, si la primera sí llegó, el destinatario reconozca la segunda como repetida y no haga el trámite dos veces.

## CoA en una línea, y el lado de quien lo envía

**CoA** (*Change of Authorization*, cambio de autorización) es la orden que cambia las condiciones de una sesión ya abierta sin cerrarla. La explica, desde el BNG, el capítulo [Cambiar en caliente](https://aaramirez.github.io/bng/06-cambiar-en-caliente.html) del curso BNG: el **BNG** (*Broadband Network Gateway*, pasarela de red de banda ancha) recibe la orden, busca la sesión, aplica el cambio y contesta.

La norma, la **[RFC 5176](https://www.rfc-editor.org/rfc/rfc5176)**, les da nombre a los dos lados. El BNG es el **servidor de autorización dinámica** (*Dynamic Authorization Server*, DAS): escucha en el puerto 3799 de **UDP** (*User Datagram Protocol*, protocolo de datagramas de usuario). Quien manda la orden es el **cliente de autorización dinámica** (*Dynamic Authorization Client*, DAC). En Fibra Ejemplo, el cliente es el servicio de órdenes que construye Ramiro, y este capítulo trata de las responsabilidades de ese cliente: armar bien el pedido, mandarlo al BNG correcto, esperar la respuesta, entenderla y decidir. La RFC es explícita en un punto que define todo el diseño: **la responsabilidad de retransmitir es del cliente**. Si el pedido o la respuesta se pierden, el BNG no va a insistir.

## Los mensajes de [RFC 5176](https://www.rfc-editor.org/rfc/rfc5176)

La RFC define seis mensajes, en dos pares de pedido y respuesta más sus rechazos. Cada uno se reconoce por el primer byte del paquete, el **código** (*code*):

| Código | Mensaje | Quién lo manda | Qué dice |
|---|---|---|---|
| 43 | CoA-Request | El cliente (servicio de órdenes) | «A esta sesión, cámbiale esto» |
| 44 | CoA-ACK | El BNG | «Hecho» |
| 45 | CoA-NAK | El BNG | «No pude», casi siempre con un `Error-Cause` |
| 40 | Disconnect-Request | El cliente | «Cierra esta sesión» |
| 41 | Disconnect-ACK | El BNG | «Cerrada» |
| 42 | Disconnect-NAK | El BNG | «No pude cerrarla» |

El formato es el mismo de cualquier paquete RADIUS: código, un **identificador** (*Identifier*) de un byte, el largo, un **autenticador** (*Authenticator*) de 16 bytes y los atributos. El autenticador se calcula como en un Accounting-Request: un resumen MD5 del paquete entero junto con el secreto compartido. Eso significa que un CoA firmado con otro secreto no pasa: el BNG lo descarta en silencio, sin contestar ni siquiera un NAK. El protocolo en bytes y sus debilidades están en el curso [RADIUS y AAA](https://aaramirez.github.io/radius-y-aaa/temario.html).

Los atributos de un CoA-Request cumplen dos papeles. Unos **identifican** la sesión (la siguiente sección) y otros dicen **qué cambiar**: son los mismos que vendrían en un Access-Accept, en el idioma de la marca de ese BNG. Para la marca X de `BNG-NORTE-1`, subir a Elena es `X-Perfil-Servicio = "PLAN-500"`. La RFC agrega dos reglas que importan al programar:

- **Todo o nada.** Si el BNG no puede hacer alguno de los cambios pedidos, no hace ninguno y contesta NAK. No hay cambios a medias.
- **Todos los atributos son obligatorios.** Un atributo que el BNG no conoce o no sabe cambiar en caliente no se ignora: produce un NAK. Por eso no conviene «mandar de más por si acaso».

*Diagrama: **Un CoA desde el servicio de órdenes.** Cuatro participantes: el servicio de órdenes, la tabla de sesiones vivas, `BNG-NORTE-1` y la casa de Ana Torres; el tiempo corre hacia abajo. ① El servicio busca en la tabla en qué BNG está la sesión de Ana y con qué `Acct-Session-Id`. ② Arma el CoA-Request (código 43) con el identificador de la sesión y `X-Perfil-Servicio = "PLAN-500"`, lo firma con el secreto de ese BNG y lo manda al puerto 3799. ③ El BNG comprueba la firma, encuentra la sesión y cambia sus colas; a la casa no le llega ningún mensaje. ④ El BNG contesta CoA-ACK (código 44). ⑤ El servicio marca el trabajo como hecho. A la derecha, el reloj del servicio: espera la respuesta un segundo y medio antes de repetir.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/07-coa-desde-el-codigo.html#07-diagrama-1))

Del lado del código, armar un CoA con `pyrad`, la biblioteca pública de Python que usa el proyecto del curso, y mandarlo por UDP cabe en unas líneas. Este fragmento no es el código del proyecto (que lo reparte en `comun/pedidos.py`, `comun/radius.py` y `servicio_ordenes/coa.py`), pero hace lo mismo, y funciona igual en Windows, macOS y Linux:

```
import socket
from pyrad import packet
from pyrad.dictionary import Dictionary

dic = Dictionary("diccionarios/dictionary", "diccionarios/dictionary.marca_x")
pedido = packet.CoAPacket(code=packet.CoARequest, secret=b"secreto-norte-1", dict=dic)
pedido["Acct-Session-Id"] = "N1-000075"          # a quién: la sesión, según la tabla de sesiones vivas
pedido["X-Perfil-Servicio"] = "PLAN-500"         # qué: el plan, en el idioma de la marca X
crudo = pedido.RequestPacket()                   # los bytes ya firmados: si hay que repetir, se repiten tal cual

s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.bind(("127.0.0.1", 0))                         # salir siempre del mismo puerto de origen
s.settimeout(1.5)                                # cuánto esperar la respuesta
for intento in (1, 2):                           # un reintento, con los mismos bytes
    s.sendto(crudo, ("127.0.0.1", 3799))
    try:
        datos, _ = s.recvfrom(4096)
    except (socket.timeout, ConnectionResetError):   # Windows avisa así un puerto cerrado
        continue
    respuesta = pedido.CreateReply(packet=datos)
    if not pedido.VerifyReply(respuesta, datos):  # firmada con el secreto de ese BNG
        continue
    if respuesta.code == packet.CoAACK:
        print("hecho")
    else:
        print("NAK:", respuesta.get("Error-Cause", ["sin motivo"])[0])
    break
else:
    print("sin respuesta: se reintentará más tarde")
```

Cuatro líneas merecen atención. La del secreto: es el de **ese** BNG, porque cada uno tiene el suyo. La de `Acct-Session-Id`: el valor no sale de la orden del BSS, sale de la tabla de sesiones vivas. La de `RequestPacket()`: el paquete se arma y se firma **una vez**, y si no llega respuesta en un segundo y medio se manda otra vez el mismo `crudo`, desde el mismo puerto. Y la de `VerifyReply`: una respuesta que no está firmada con el secreto de ese BNG se ignora. Todo lo que sigue en el capítulo es qué hacer con cada una de las tres salidas posibles: hecho, NAK o silencio.

## Identificar la sesión: a quién va la orden

Un CoA tiene que apuntar a **una sola sesión, sin ambigüedad**. La RFC permite varios atributos para identificarla, y cada marca de BNG acepta algunos y no otros:

| Atributo | Qué es | Ventaja | Riesgo |
|---|---|---|---|
| `Acct-Session-Id` | El identificador que el BNG le dio a la sesión y mandó en el Accounting Start | Único dentro del BNG; es el más seguro | Hay que tenerlo: sale de la contabilidad |
| `User-Name` | La cuenta: la línea en IPoE, el usuario en PPPoE | Lo sabe cualquiera | Si el cliente tiene dos sesiones (por ejemplo, IPv4 e IPv6 por separado), apunta a varias |
| `Framed-IP-Address` | La dirección que tiene hoy la casa | Fácil de ver en una pantalla | Las direcciones del pool se reasignan: una orden atrasada puede caer en otra casa |
| `NAS-Port-Id` | El puerto y las VLAN de la sesión | Atado a lo físico | Formato distinto en cada marca |

En el proyecto del curso, la marca X acepta `Acct-Session-Id`, `User-Name` o `Framed-IP-Address`; la marca Y, más estricta, solo `Acct-Session-Id`. Un CoA a `BNG-SUR-1` que identifica la sesión por `User-Name` vuelve con un NAK `Missing-Attribute` (402): «no me dijiste a qué sesión con un atributo que yo use».

Por eso la regla práctica del servicio de órdenes es **identificar siempre por `Acct-Session-Id`**, y eso tiene una consecuencia de arquitectura: el servicio tiene que saber, en todo momento, en qué BNG está cada cliente y con qué identificador. Ese dato vive en la **tabla de sesiones vivas**, que se arma con los registros de contabilidad (el capítulo [Contabilidad y registros](https://aaramirez.github.io/automatizacion-del-bng/09-contabilidad-y-registros.html) la construye). Si la tabla se equivoca, el CoA va al BNG equivocado o a una sesión que ya cerró.

Hay un atributo más que conviene agregar: `NAS-Identifier`, con el nombre del BNG al que va la orden. No identifica la sesión, pero funciona como un control. Si el paquete llega a un BNG que no es el que dice, ese BNG contesta `NAS-Identification-Mismatch` (403) en lugar de buscar una sesión que no tiene. Así, un error de direcciones en el inventario se ve como lo que es.

*Diagrama: **Cuatro formas de decir «esta sesión».** Una tabla con cuatro filas, una por atributo (`Acct-Session-Id`, `User-Name`, `Framed-IP-Address` y `NAS-Port-Id`), y tres columnas: si lo acepta la marca X, si lo acepta la marca Y y qué puede salir mal. La primera fila está marcada en verde: es única y la aceptan las dos. La tercera tiene un ejemplo de riesgo: una orden atrasada con `Framed-IP-Address = 100.64.12.37` que llega cuando esa dirección ya es de otra casa. Abajo, una nota: `NAS-Identifier` no identifica la sesión, pero hace que el BNG equivocado conteste 403 en lugar de 503.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/07-coa-desde-el-codigo.html#07-diagrama-2))

## Cuando el BNG responde NAK

Un CoA-NAK casi siempre trae un atributo `Error-Cause` con un número. La [RFC 5176](https://www.rfc-editor.org/rfc/rfc5176) los agrupa por centenas: los **2xx** son avisos que no impiden el cambio, los **4xx** dicen que el pedido tiene un problema y los **5xx** dicen que el problema está del lado del BNG o del camino. La tabla completa, con la decisión que toma un servicio de órdenes bien escrito:

| Código | Nombre en la RFC | Qué quiere decir | Qué hace el servicio |
|---|---|---|---|
| 201 | *Residual Session Context Removed* | Respuesta a un Disconnect: quedaban restos de la sesión y se borraron | Nada: es un ACK con nota |
| 401 | *Unsupported Attribute* | El BNG no sabe cambiar ese atributo en caliente | Plan B: Disconnect, para que la sesión nueva entre con lo nuevo |
| 402 | *Missing Attribute* | Falta un atributo necesario, casi siempre el que identifica la sesión para esa marca | Error del programa: alarma, sin reintentar |
| 403 | *NAS Identification Mismatch* | El pedido dice ser para otro BNG | Volver a buscar en qué BNG está la sesión |
| 404 | *Invalid Request* | El pedido está mal armado (por ejemplo, no pide ningún cambio) | Error del programa: alarma, sin reintentar |
| 405 | *Unsupported Service* | El BNG no admite el `Service-Type` pedido | Error del programa o de configuración: alarma |
| 406 | *Unsupported Extension* | El BNG no implementa esa extensión | Configuración: alarma |
| 407 | *Invalid Attribute Value* | El valor no sirve en ese BNG, por ejemplo un perfil que no existe | Comprobar el perfil; si existe para una sesión nueva, plan B; si no, alarma a red |
| 501 | *Administratively Prohibited* | El BNG tiene prohibido atender ese pedido | Configuración: alarma |
| 502 | *Request Not Routable (Proxy)* | El proxy no supo a qué BNG mandarlo | Revisar el ruteo del proxy |
| 503 | *Session Context Not Found* | No hay ninguna sesión con esos datos | Nada: el cliente no está conectado; al volver, recibe lo nuevo. Marcar la sesión como fantasma (cerrada sin Stop) |
| 504 | *Session Context Not Removable* | Respuesta a un Disconnect: la sesión no se puede cerrar | Alarma |
| 505 | *Other Proxy Processing Error* | Otro error en el proxy | Reintentar más tarde; si sigue, alarma |
| 506 | *Resources Unavailable* | El BNG está ocupado | Reintentar con una espera que crece |
| 507 | *Request Initiated* | Respuesta a un pedido de «solo autorizar»: el BNG va a preguntar él a RADIUS | Esperar ese Access-Request |
| 508 | *Multiple Session Selection Unsupported* | Los datos apuntan a varias sesiones y el BNG no cambia varias a la vez | Identificar mejor: por `Acct-Session-Id` |

No hace falta memorizarla. Lo que hace falta es que el código distinga **tres familias de respuesta**, porque cada una lleva a un camino distinto:

1. **Reintentar más tarde**: 506, 505 y la falta de respuesta. El problema es momentáneo.
2. **Cambiar de camino**: 401 y, con cuidado, 407 llevan al plan B (Disconnect); 403 y 508, a volver a buscar la sesión. Repetir lo mismo no sirve.
3. **No reintentar nunca**: 402, 404, 405, 501 y los demás dicen que el pedido o la configuración están mal. Reintentar solo llena la cola. Va a una alarma, para que lo mire una persona.

Y 503 merece su propio lugar: no es un error. Si la base ya tiene el estado nuevo, la casa lo recibirá en su próximo Access-Request. El servicio no tiene nada más que hacer, salvo anotar que esa sesión ya no existe, para que la tabla de sesiones vivas no siga apuntando a ella.

*Diagrama: **Qué hacer con cada respuesta.** Un árbol de decisión que empieza en «llega una respuesta (o no llega)». La primera rama separa ACK, NAK y silencio. El ACK termina en «hecho». El silencio y el NAK 506 van a «reintentar con espera creciente: 2, 4, 8, 16 segundos», y de ahí, después de cinco intentos, a «trabajo muerto: lo mira una persona». El NAK 503 va a «nada que hacer: lo recibirá al volver». Los NAK 401 y 407 van a «plan B: Disconnect», con una nota en 407: comprobar antes que el perfil exista. Los NAK 403 y 508 vuelven a «buscar la sesión». El resto de los 4xx y 5xx va directo a «alarma, sin reintentar». Cada hoja tiene el color de su familia: verde lo resuelto, azul lo que prueba otro intento u otro camino y naranja lo que necesita una persona.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/07-coa-desde-el-codigo.html#07-diagrama-3))

Provoca cada uno y mira qué decide el servicio.

> **Laboratorio interactivo: Provoca un NAK**
>
> Elige qué sale mal: una sesión que ya cerró, un BNG equivocado (con y sin `NAS-Identifier`), un atributo que la marca no sabe cambiar en caliente, un perfil que no existe, una marca que solo acepta `Acct-Session-Id`, un BNG ocupado o un secreto equivocado. Manda el CoA y mira qué contesta el BNG, con qué `Error-Cause`, qué decide el servicio de órdenes y cuántos intentos hace hasta terminar.
>
> Tiempos del servicio del proyecto: espera la respuesta 1,5 s y repite una vez los mismos bytes; si no hay suerte, vuelve a la cola y espera 2, 4, 8 y 16 s. Al quinto intento, el trabajo queda «muerto».
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/07-coa-desde-el-codigo.html#07-lab-2

### Práctica (en la terminal): Los códigos de error, en la RFC

La [RFC 5176](https://www.rfc-editor.org/rfc/rfc5176) es un documento público en texto plano. Vas a descargarla y buscar la tabla de valores de `Error-Cause` y la regla de las retransmisiones. Solo lees un archivo público.

```
# Windows (PowerShell)
curl.exe -s https://www.rfc-editor.org/rfc/rfc5176.txt | Select-String '^\s{6}[245]0[0-9]\s{4}'
curl.exe -s https://www.rfc-editor.org/rfc/rfc5176.txt | Select-String 'retransmission'
curl.exe -s https://www.rfc-editor.org/rfc/rfc5176.txt | Select-String '300 seconds'

# macOS y Linux
curl -s https://www.rfc-editor.org/rfc/rfc5176.txt | grep -E '^\s{6}[245]0[0-9]\s{4}'
curl -s https://www.rfc-editor.org/rfc/rfc5176.txt | grep -i 'retransmission'
curl -s https://www.rfc-editor.org/rfc/rfc5176.txt | grep '300 seconds'
```

1. En la primera salida, cuenta los códigos y sepáralos en las familias 2xx, 4xx y 5xx.
2. En la segunda, busca la frase que empieza con «The responsibility for retransmission». Termina en la línea siguiente del documento: ábrelo en el navegador para leerla entera.
3. En la tercera, lee qué ventana de tiempo se recomienda para detectar pedidos repetidos.

**Qué observar:** aparecen 17 códigos: dos avisos (201 y 202), siete errores del pedido (401 a 407) y ocho del lado del BNG o del proxy (501 a 508). La RFC dice que la responsabilidad de retransmitir un CoA-Request o un Disconnect-Request es del cliente, es decir, de tu servicio. Y recomienda una ventana de 300 segundos para detectar repetidos y pedidos viejos, que es la misma ventana en la que el `Event-Timestamp` de un pedido se considera vigente.

## Tiempos de espera, reintentos y por qué repetir no debe hacer daño

UDP no garantiza la entrega. Un CoA puede perderse de ida, o puede llegar, aplicarse, y perderse el ACK de vuelta. Desde el servicio, los dos casos se ven igual: silencio. Y la regla de la RFC es clara: el que reintenta es el cliente.

### Repetir con los mismos bytes

La RFC pide que una retransmisión del mismo pedido al mismo BNG use **el mismo identificador, el mismo autenticador y el mismo puerto de origen**, y que el BNG reconozca los repetidos por esos datos y conteste otra vez lo mismo, sin volver a aplicar el cambio. Por eso la retransmisión inmediata, la de un segundo y medio, reenvía el paquete ya armado, como el `crudo` del fragmento de arriba. Si en cambio el servicio arma un pedido nuevo (porque cambió algo, o porque pasó mucho tiempo), ese pedido lleva un identificador y un autenticador nuevos, y el BNG lo trata como una orden distinta.

### Reintentar más tarde, con espera creciente

Cuando la biblioteca agota sus intentos, o llega un 506, el trabajo vuelve a la cola para más tarde. El servicio del proyecto espera 2, 4, 8 y 16 segundos entre un intento y el siguiente, y después del quinto marca el trabajo como **muerto** (*dead*): ya no lo intenta solo, aparece en una lista que alguien revisa. La espera que crece (*exponential backoff*, espera exponencial) tiene una razón: si el BNG está ocupado, martillarlo lo empeora. El curso [Gestores de OLT](https://aaramirez.github.io/gestores-de-olt/10-tareas-idempotentes.html) desarrolla el mismo patrón para las tareas sobre las OLT.

### Por qué un CoA repetido no debe hacer daño

Todo lo anterior supone algo: que **mandar el mismo CoA dos veces deje la sesión igual que mandarlo una vez**. Esa propiedad se llama **idempotencia** (*idempotency*), y depende de cómo se escribe el pedido:

- **«Pon la política PLAN-500»** es idempotente: aplicada dos veces, la sesión queda en `PLAN-500`.
- **«Sube un escalón de plan»** no lo es: aplicada dos veces, la sesión sube dos.

Los atributos RADIUS ya son de la primera clase, porque dicen el valor final. El riesgo está en el código que los arma. Un servicio que calcula el atributo a partir de lo que dice la orden («la orden dice subir») en lugar de lo que dice la base («el plan vigente es `PLAN-500`») puede convertir un reintento en un error.

Hay un segundo riesgo, más sutil: **dos órdenes distintas para la misma sesión, en vuelo a la vez**. Si a Marcos le llega un corte y, segundos después, una reconexión, y el CoA del corte se demora y llega al BNG después del de la reconexión, Marcos queda suspendido habiendo pagado. El proyecto del curso lo evita de dos maneras: el trabajador no manda lo que decía la orden, sino **el estado que tiene la base en el momento de mandar** (si llegaron dos órdenes seguidas, manda la última verdad), y procesa un solo trabajo por cliente a la vez. El capítulo [El servicio de órdenes](https://aaramirez.github.io/automatizacion-del-bng/08-el-servicio-de-ordenes.html) completa la idea con las órdenes atrasadas que llegan del BSS.

La RFC recomienda además el atributo `Event-Timestamp` (la hora en que se armó el pedido) para que el BNG descarte pedidos viejos, fuera de una ventana de 300 segundos. No todos los BNG lo usan, pero no cuesta nada mandarlo, y en una retransmisión no se recalcula: es parte de los mismos bytes.

Ahora manda uno.

> **Laboratorio interactivo: Manda un CoA**
>
> Elige una sesión de Las Acacias, con qué atributo identificarla y la política nueva. Manda el CoA y mira el paquete que sale, la respuesta del BNG simulado y la sesión antes y después: el mismo `Acct-Session-Id`, la misma dirección y la velocidad que cambia sin cortarse. Repite el mismo envío y mira por qué no pasa nada malo.
>
> Los identificadores de sesión son los de un arranque limpio del BNG simulado del proyecto; cambian si el BNG se reinicia, así que búscalos con `python -m bng_simulado.control sesion 48211`.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/07-coa-desde-el-codigo.html#07-lab-1

### Práctica (en la terminal): Un CoA al BNG simulado, y tres NAK

Vas a levantar el servidor RADIUS y `BNG-NORTE-1` simulado del proyecto `politicas-bng-ejemplo`, buscar la sesión de Elena, cambiarle la política con un CoA y provocar tres rechazos. Necesitas el proyecto instalado como dice su `README.md`, la base creada con `python -m radius_servidor init` y tres terminales en su carpeta, con el entorno activado. Todo corre en `127.0.0.1`. En la primera, el servidor RADIUS; en la segunda, el BNG:

```
python -m radius_servidor --auth 1812 --acct 1813
python -m bng_simulado --nombre BNG-NORTE-1 --marca X --secreto secreto-norte-1 --coa 3799 --netconf 8302
```

En la tercera, cuando el BNG termine de conectar las casas:

```
python -m bng_simulado.control sesion 48211
python -m herramientas.radclient coa --linea "OLT-NORTE-1 xpon 0/5/3:1" --perfil PLAN-500
python -m bng_simulado.control sesion 48211
python -m herramientas.radclient coa --linea "OLT-NORTE-1 xpon 0/5/3:1" --perfil PLAN-750
python -m herramientas.radclient coa --sesion N1-999999 --perfil PLAN-500
python -m herramientas.radclient coa --linea "OLT-NORTE-1 xpon 0/5/3:1" --perfil PLAN-500 --nas BNG-NORTE-2 --bng 3799 --secreto secreto-norte-1 --con-nas
python -m herramientas.radclient disconnect --linea "OLT-NORTE-1 xpon 0/5/3:1"
python -m bng_simulado.control sesion 48211
```

1. Anota el `Acct-Session-Id`, la dirección y la política de Elena antes del CoA.
2. Manda el CoA con `PLAN-500` y vuelve a mirar la sesión: ¿cambió el identificador? ¿y la dirección?
3. Mira los tres NAK: un perfil que no existe, una sesión que no existe y un pedido que dice ser para `BNG-NORTE-2` pero llega a `BNG-NORTE-1`.
4. Manda un Disconnect a la sesión de Elena, espera unos segundos a que vuelva a conectarse y mira su sesión: el identificador y la política.
5. La sección del capítulo 7 del `README.md` del proyecto propone más casos; las soluciones están en `soluciones/cap07/`.

**Qué observar:** el CoA vuelve con CoA-ACK y la sesión conserva su `Acct-Session-Id` y su dirección `100.64.12.37`: solo cambió la política. Los NAK traen `Invalid-Attribute-Value` (407, porque `BNG-NORTE-1` no tiene una política `PLAN-750`), `Session-Context-Not-Found` (503) y `NAS-Identification-Mismatch` (403), y la terminal del BNG explica cada uno. Lo más importante está al final: el Disconnect vuelve con Disconnect-ACK, la casa abre una sesión nueva, con otro `Acct-Session-Id`, y recibe otra vez `PLAN-200`. El CoA cambió la sesión, pero nadie cambió la base, y RADIUS contesta lo que dice la base. Por eso el servicio de órdenes escribe primero en la base y después manda el CoA, que es el tema del capítulo 8.

## CoA o desconexión: qué cambia para el cliente y para el código

El **Disconnect-Request** no cambia nada: cierra la sesión. El BNG contesta Disconnect-ACK y manda a la contabilidad un Stop con el motivo `Admin-Reset`. La casa se queda sin servicio hasta que abre una sesión nueva, y esa sesión nueva le pregunta a RADIUS y recibe lo que diga la base en ese momento.

|  | CoA | Disconnect |
|---|---|---|
| Qué vive el cliente | Nada: la velocidad cambia sin corte | Un corte: segundos en PPPoE, hasta minutos en IPoE (el curso BNG explica por qué) |
| La sesión | Sigue: mismo `Acct-Session-Id`, misma dirección | Termina; la nueva tiene otro identificador y, quizá, otra dirección |
| De dónde sale lo nuevo | De los atributos del CoA | Del Access-Accept de la sesión nueva, es decir, de la base |
| Cuándo se usa | Cambio de plan, corte con portal, reconexión | Baja, cambio de IP fija, plan B de un CoA rechazado, sesión colgada |
| Qué tiene que hacer el código después | Nada más | Verificar que la sesión nueva abrió (llega su Start) con lo esperado |

Para el código, la diferencia más importante está en la penúltima fila. Con un CoA, lo nuevo viaja en el pedido: el servicio decide exactamente qué recibe la sesión. Con un Disconnect, el servicio no manda nada nuevo: delega en RADIUS. Si la base no tiene el estado nuevo, la sesión vuelve con el viejo. Por eso un Disconnect solo tiene sentido **después** de escribir en la base, y por eso conviene comprobar, cuando llega el Accounting Start de la sesión nueva, que trae la política esperada.

La regla de Fibra Ejemplo es simple: **CoA primero, Disconnect solo cuando el CoA no puede o cuando la relación terminó**. Un servicio que corta por las dudas convierte cada cambio de plan en una llamada al centro de atención.

> **Un caso real.** Un operador FTTH de la región tenía un servicio de órdenes que, ante cualquier NAK, mandaba un Disconnect «para asegurar». Funcionaba, y nadie lo cuestionó durante meses. Un día, una actualización de la configuración de los BNG dejó mal escrito el nombre del perfil de suspensión en un equipo. Cada corte por mora volvía con un NAK 407, el servicio mandaba un Disconnect y la sesión volvía a abrirse con el mismo perfil inexistente, al que el BNG le aplicaba su perfil por defecto, sin portal. Los clientes en mora seguían navegando, y cada uno había sufrido un corte inútil. La corrección fue separar las familias de respuesta: el 407 pasó a ser una alarma para el área de red, y el plan B quedó solo para el 401, que es el caso en que la sesión nueva sí trae lo que el CoA no pudo cambiar.

## Enviar a través de un proxy o directo al BNG

El CoA puede salir del servicio de órdenes directo hacia cada BNG, o pasar primero por el servidor RADIUS, que lo reenvía. Las dos formas existen en el mercado.

**Directo al BNG.** El servicio conoce la dirección y el puerto de CoA de cada BNG (en el proyecto, en `inventario.yaml`: 3799 para `BNG-NORTE-1`, 3800 para `BNG-NORTE-2` y 3801 para `BNG-SUR-1`, porque todo corre en la misma computadora) y tiene el secreto de cada uno. Es lo más simple y lo más rápido. A cambio, el servicio necesita llegar por la red de gestión a todos los BNG, y cada BNG tiene que tener al servicio en su lista de clientes autorizados para CoA. El BNG simulado del proyecto la tiene: un CoA desde una dirección que no está en `cliente-permitido` se descarta sin respuesta.

**A través de un proxy.** El servicio le manda el CoA al servidor RADIUS, y este lo reenvía al BNG que corresponde, según un atributo del pedido como el `NAS-Identifier` o la dirección del BNG. FreeRADIUS lo permite con una sección `home_server` de tipo CoA por cada BNG. La ventaja es que solo el servidor RADIUS necesita llegar a los BNG y conocer sus secretos; el servicio de órdenes conoce un solo destino. La desventaja es un salto más, un lugar más donde algo puede fallar (de ahí los códigos 502 y 505) y una configuración más que mantener al día cada vez que se agrega un BNG.

*Diagrama: **Directo o por proxy.** Dos filas sobre las mismas tres franjas: sistemas, red de gestión y red de acceso. Arriba, directo: el servicio de órdenes tiene tres flechas, una a cada BNG (`BNG-NORTE-1`, `BNG-NORTE-2` y `BNG-SUR-1`), cada una con su secreto y su puerto. Abajo, por proxy: el servicio tiene una sola flecha, hacia el servidor RADIUS, y es el servidor el que tiene las tres flechas a los BNG. Debajo de cada fila, quién guarda los secretos de los BNG y cuántos saltos hace un CoA: uno o dos.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/07-coa-desde-el-codigo.html#07-diagrama-4))

La decisión suele depender de la red más que del código. Si la red de gestión ya deja que el servicio de órdenes llegue a los BNG, y el equipo de seguridad acepta que ese servicio guarde sus secretos, lo directo es más simple de operar. Si la política es que solo el servidor RADIUS hable con los BNG, el proxy es la forma de respetarla. El capítulo [Seguridad](https://aaramirez.github.io/automatizacion-del-bng/14-seguridad.html) vuelve sobre quién debería poder mandar un CoA.

> **En la práctica.** Cuando un cambio «no se aplicó», el registro del servicio de órdenes tiene la respuesta en una línea, si escribe lo correcto: la orden, el cliente, el BNG, el `Acct-Session-Id`, la respuesta y el `Error-Cause`. Con eso, soporte sabe si fue un 503 (el cliente no estaba conectado y recibirá el cambio al volver), un 506 que se está reintentando o un 407 que necesita a alguien de red. Sin eso, la única herramienta es pedirle al cliente que reinicie el equipo, que a veces lo arregla y siempre esconde el problema.

La idea que queda de este capítulo: **un CoA no se da por hecho hasta que llega el ACK, y repetirlo tiene que ser seguro.**

### Pruébate

- **¿Quién es el responsable de retransmitir un CoA-Request que no tuvo respuesta?**
  Respuesta: El cliente de autorización dinámica, es decir, el servicio que lo mandó. El BNG no insiste: si el pedido o la respuesta se pierden, solo el cliente puede repetir.
- **¿Por qué conviene identificar la sesión por `Acct-Session-Id` y no por `Framed-IP-Address`?**
  Respuesta: Porque el identificador de sesión es único dentro del BNG, mientras que una dirección del pool se reasigna: una orden atrasada que apunta a una dirección puede caer en otra casa. Además, algunas marcas solo aceptan el identificador de sesión.
- **Un CoA vuelve con NAK 503. ¿Qué hace el servicio?**
  Respuesta: Nada más que anotarlo: no hay ninguna sesión con esos datos, el cliente no está conectado. Si la base ya tiene el estado nuevo, lo recibirá en su próximo Access-Request.
- **¿Qué diferencia hay, para el código, entre un 401 y un 402?**
  Respuesta: El 401 dice que el BNG no sabe cambiar ese atributo en caliente: el camino es el plan B, un Disconnect. El 402 dice que faltó un atributo necesario, casi siempre el que identifica la sesión para esa marca: es un error del programa, y reintentar no sirve.
- **¿Por qué «pon PLAN-500» es un pedido seguro de repetir y «sube un escalón» no?**
  Respuesta: Porque el primero dice el valor final: aplicado dos veces deja la sesión igual. El segundo es relativo: aplicado dos veces sube dos escalones.
- **Después de un Disconnect, ¿de dónde saca la sesión nueva sus condiciones?**
  Respuesta: Del Access-Accept de RADIUS, es decir, de la base de suscriptores. Si la base no se actualizó antes, la sesión vuelve con lo viejo.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Cómo se calcula el autenticador de un Accounting-Request y por qué el de un CoA-Request se calcula igual?
   Pista: busca «RADIUS Request Authenticator accounting MD5».
2. ¿Qué es un puerto de origen efímero en UDP y por qué importa que una retransmisión salga del mismo puerto?
   Pista: busca «ephemeral port UDP».
3. ¿Qué es el atributo `Service-Type = Authorize-Only` y para qué sirve en un CoA?
   Pista: busca «[RFC 5176](https://www.rfc-editor.org/rfc/rfc5176) Authorize Only».
4. ¿Qué es el patrón «disyuntor» (*circuit breaker*) y cómo se combinaría con los reintentos de CoA a un BNG que no responde?
   Pista: busca «circuit breaker pattern retries».
5. ¿Cómo hacen las redes móviles el equivalente de un CoA con el protocolo Diameter?
   Pista: busca «Diameter Re-Auth-Request Gx».

### Para saber más

- [RFC 5176: extensiones de autorización dinámica de RADIUS, CoA y Disconnect (inglés)](https://www.rfc-editor.org/rfc/rfc5176) · norma
- [Cambiar en caliente, capítulo 6 del curso BNG](https://aaramirez.github.io/bng/06-cambiar-en-caliente.html) · lectura
- [pyrad, la biblioteca RADIUS en Python (inglés)](https://pypi.org/project/pyrad/) · herramienta
- [Timeouts, retries, and backoff with jitter, Amazon Builders' Library (inglés)](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/) · lectura
- [Proyecto de ejemplo del curso: politicas-bng-ejemplo.zip](https://aaramirez.github.io/automatizacion-del-bng/politicas-bng-ejemplo.zip) · código

---

# El servicio de órdenes: del BSS a RADIUS y CoA

*El BSS decide que una cuenta entra en mora; tres segundos después, la sesión de esa casa ya está en el portal de pago. En el medio hay un programa que recibe la orden, la guarda, cambia la base, encuentra la sesión, manda el CoA y, si algo falla, lo vuelve a intentar sin duplicar nada. Este capítulo lo construye.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/automatizacion-del-bng/08-el-servicio-de-ordenes.html.

Último día del mes, 00:05. El sistema de facturación de Fibra Ejemplo termina su proceso de cobranza y decide que 40 casas de Las Acacias pasan a mora. En los próximos diez minutos van a llegar al servicio de órdenes 40 pedidos de corte, cada uno con su número de orden, y el servicio tiene que convertir cada uno en una sesión que, sin cortarse, pasa al portal de pago.

Ramiro sabe, por el capítulo [CoA y Disconnect desde el código](https://aaramirez.github.io/automatizacion-del-bng/07-coa-desde-el-codigo.html), que algunos de esos CoA van a fallar: un BNG ocupado, una casa que justo se desconectó, un paquete perdido. Y sabe algo peor: a las 10:00 de la mañana, alguna de esas casas va a pagar desde el celular, y el sistema de facturación, que no recibió a tiempo la confirmación, va a mandar la misma reconexión dos veces. Este capítulo trata de cómo se escribe un servicio que no pierde la primera orden ni cumple dos veces la segunda.

> **Imagínalo así.** Piensa en la ventanilla de pedidos de una cocina. El mozo trae una comanda con su número; el cocinero la clava en el riel, la anota y recién entonces cocina. Si el mozo, nervioso, vuelve a traer la misma comanda, el cocinero mira el número, ve que ya la tiene y no cocina dos veces el mismo plato. Si una comanda vieja aparece tarde debajo de una bandeja («la mesa 4 cancela el postre», escrita antes de que la mesa 4 pidiera otro), el cocinero mira la hora y la descarta. Y al cierre, alguien recorre las mesas y compara lo que dice cada comanda con lo que de verdad se sirvió.

En el servicio de órdenes, el número de comanda es la **clave de idempotencia**, el riel es la **cola**, la hora es la **fecha de emisión** de la orden y el recorrido del cierre es la **reconciliación**.

## El contrato con el BSS: órdenes, respuestas y eventos

El **BSS** (*Business Support Systems*, sistemas de soporte al negocio) es el dueño del contrato y de la cobranza (curso [BSS](https://aaramirez.github.io/bss/temario.html)). No sabe nada de BNG, de RADIUS ni de sesiones, y no debería: le habla al servicio de órdenes en el idioma del negocio. Ese idioma es el **contrato** de la **API** (*Application Programming Interface*, interfaz de programación de aplicaciones) del servicio, y conviene escribirlo antes que el código. El diseño de APIs en general está en el curso [Backend y APIs](https://aaramirez.github.io/backend/temario.html); aquí, lo que necesita este servicio.

En el proyecto del curso, el servicio es una aplicación **FastAPI**, una biblioteca pública de Python para escribir APIs web, y su contrato tiene tres partes.

**La orden.** El BSS manda un pedido **HTTP** (*Hypertext Transfer Protocol*, protocolo de transferencia de hipertexto) `POST /ordenes` con un cuerpo en **JSON** (*JavaScript Object Notation*, notación de objetos de JavaScript):

```
POST /ordenes
Idempotency-Key: bss-OS-80455
X-Sistema: bss

{"orden": "OS-80455", "tipo": "cambiar-plan", "cliente": 48211, "plan": "PLAN-500",
 "emitida": "2026-11-27T20:30:00"}
```

Los tipos son cuatro: `cortar`, `reconectar`, `cambiar-plan` y `baja`. Fíjate en lo que **no** viene: ni el BNG, ni la línea, ni el atributo de la marca. El BSS dice qué quiere el negocio; dónde y cómo, lo resuelve el servicio.

**La respuesta.** El servicio contesta enseguida, sin esperar al BNG, con un **202** (*Accepted*, aceptada): «la recibí, la guardé y la voy a cumplir». La respuesta trae el estado de antes y el de después, y una dirección para seguirla:

```
{"orden": "OS-80455", "clave": "bss-OS-80455", "cliente": 48211, "nombre": "Elena Paredes",
 "tipo": "cambiar-plan", "antes": {"estado": "activo", "plan": "PLAN-200"},
 "despues": {"estado": "activo", "plan": "PLAN-500"},
 "estado": "encolada", "seguimiento": "/ordenes/bss-OS-80455"}
```

Si la orden no se puede cumplir, el rechazo también es inmediato y dice por qué: **404** si el cliente no existe, **422** si la orden está mal escrita (un tipo o un plan que no existe), **409** si choca con el estado del cliente (una transición que la máquina de estados no permite, o una orden atrasada, como se ve más abajo).

**Los eventos.** Cuando la orden termina, de verdad, en la sesión, el BSS quiere saberlo: para avisarle al cliente, para cerrar el caso de atención, para cobrar un cargo de reconexión. Puede preguntar (`GET /ordenes/bss-OS-80455`) o, mejor, recibir un **evento** cuando el estado cambia: `aplicada`, `sin-sesion` (no había sesión abierta: el cliente lo recibirá al conectarse) o `fallida`.

¿Por qué 202 y no esperar al BNG? Porque el BNG puede tardar, reintentar o estar caído, y el BSS no tiene por qué esperar. Responder «aceptada» y avisar después separa el tiempo del negocio (milisegundos) del de la red (a veces minutos). El capítulo [El recorrido de una orden](https://aaramirez.github.io/automatizacion-del-bng/02-el-recorrido-de-una-orden.html) discute cuándo conviene cada estilo.

## El orden de los pasos: primero la base, después la sesión

Recibida la orden, el servicio hace dos cosas: cambia la base de suscriptores y cambia la sesión. El orden no es indiferente.

**Si primero cambia la base y el CoA falla**, la sesión queda con lo viejo un rato. Pero la base ya dice lo nuevo: el próximo Access-Request de esa casa recibe la respuesta correcta, el trabajo se reintenta y, si todo falla, la reconciliación de la noche encuentra la diferencia. Nada se pierde.

**Si primero manda el CoA y después la base falla**, la sesión tiene lo nuevo, pero la base dice lo viejo. El día que la casa se reconecte (un corte de luz, un reinicio de la ONT), RADIUS le va a responder lo que dice la base. El cambio se pierde, y nadie se entera. Es lo que viste en la práctica del capítulo 7: un CoA mandado a mano, sin tocar la base, se deshace en la próxima sesión.

Por eso el servicio del proyecto hace, en una sola **transacción** (*transaction*) de la base, cuatro escrituras: guarda la orden, cambia la ficha del cliente, anota la auditoría y deja un trabajo en la cola. O entran las cuatro, o ninguna. Recién después, fuera de la transacción, un **trabajador** (*worker*) toma el trabajo de la cola y manda el CoA. Este patrón, el de escribir «lo que hay que avisar» en la misma transacción que el cambio, se conoce como **bandeja de salida** (*outbox pattern*): garantiza que no exista un cambio en la base sin su trabajo pendiente, ni un trabajo sin su cambio.

*Diagrama: **Una orden de punta a punta.** Cinco participantes: el BSS, la API del servicio de órdenes, la base, el trabajador y `BNG-NORTE-1`; el tiempo corre hacia abajo. ① El BSS manda `POST /ordenes` con su `Idempotency-Key`. ② En una sola transacción, la API guarda la orden, cambia la ficha, anota la auditoría y encola el trabajo. ③ Responde 202 al BSS: aceptada. ④ El trabajador toma el trabajo y busca la sesión viva del cliente. ⑤ Manda el CoA con el plan que dice la base **en ese momento**. ⑥ El BNG contesta ACK. ⑦ El trabajador marca la orden como aplicada y el BSS recibe el evento. A la derecha, dos tiempos: el del negocio (pasos ① a ③, milisegundos) y el de la red (④ a ⑦, de un segundo a varios minutos si hay reintentos).* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/08-el-servicio-de-ordenes.html#08-diagrama-1))

Hay un detalle del paso ⑤ que vale la pena repetir: el trabajador **no** manda lo que decía la orden, sino lo que dice la base cuando le toca mandar. Si llegaron dos órdenes seguidas para el mismo cliente, el primer trabajo ya manda la verdad final, y el segundo manda lo mismo: repetir un CoA que dice el valor final no hace daño.

## Saber dónde está la sesión

Para mandar el CoA, el trabajador necesita dos datos que la orden no trae: **en qué BNG** está hoy la sesión del cliente y **con qué `Acct-Session-Id`**. La respuesta parece obvia (`BNG-NORTE-1`, el BNG de Las Acacias) y casi siempre lo es. El problema es el «casi».

`BNG-NORTE-1` y `BNG-NORTE-2` trabajan en espejo: si el principal falla o entra en mantenimiento, las sesiones se abren en el respaldo (curso [BNG](https://aaramirez.github.io/bng/temario.html)). Un servicio que manda los CoA de Las Acacias siempre al principal funciona perfecto hasta el día de la falla, que es justo el día en que más órdenes pendientes hay. Esa tarde, cada CoA vuelve con un NAK 503, el servicio concluye que los clientes no están conectados y da las órdenes por cumplidas. Las sesiones siguen vivas en el respaldo, con lo viejo.

La fuente correcta es la **tabla de sesiones vivas**, que se arma con la contabilidad: cada Accounting Start agrega una sesión con su BNG y su identificador, cada Interim-Update confirma que sigue viva y cada Stop la cierra. El capítulo [Contabilidad y registros](https://aaramirez.github.io/automatizacion-del-bng/09-contabilidad-y-registros.html) la construye y explica qué hacer con las sesiones fantasma, las que se quedaron «vivas» porque su Stop nunca llegó. En el proyecto, el servicio la consulta en `GET /sesiones?cliente=48211`.

Con la tabla, el trabajador tiene tres casos:

- **Una sesión viva.** Manda el CoA a ese BNG con ese identificador.
- **Ninguna sesión.** No hay nada que empujar: la casa está desconectada, y cuando vuelva recibirá lo nuevo en su Access-Request, porque la base ya cambió. El trabajo termina como `sin-sesion`, que no es un error.
- **Una sesión que el BNG ya no tiene.** El CoA vuelve con 503. La tabla tenía una fantasma: se marca como tal (cerrada sin Stop) y el trabajo termina igual que en el caso anterior.

*Diagrama: **De dónde sabe el servicio dónde está cada cliente.** Abajo, `BNG-NORTE-1` y `BNG-NORTE-2` mandan su contabilidad a `radius-1` y `radius-2`, y de ahí sale la tabla de sesiones vivas: cliente, BNG, `Acct-Session-Id` y último aviso. Arriba, el servicio de órdenes la consulta antes de cada CoA. La flecha tachada es el atajo que no conviene: suponer que Las Acacias siempre está en `BNG-NORTE-1`. Con el principal en mantenimiento, Elena y Carmen están en `BNG-NORTE-2`, y solo la tabla lo sabe.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/08-el-servicio-de-ordenes.html#08-diagrama-2))

## Colas, idempotencia y reintentos: la misma orden dos veces es una sola orden

El BSS es un sistema como cualquier otro: a veces manda un pedido, no recibe la respuesta a tiempo (porque la red tardó, porque el servicio estaba reiniciando) y lo vuelve a mandar. Desde el servicio, eso llega como dos órdenes iguales. Si las cumple las dos, en el mejor caso hay dos registros y dos CoA; en el peor, dos cargos de reconexión en la factura del cliente.

### La clave de idempotencia

La solución es la del cocinero: un número de comanda. El BSS manda cada orden con un encabezado **`Idempotency-Key`**, una clave única que inventa él (por ejemplo, `bss-OS-80455`) y que repite tal cual si reintenta. El servicio guarda la clave junto con la orden y la respuesta, y antes de hacer nada se fija:

- **Clave nueva**: procesa la orden normalmente y responde 202.
- **Clave conocida, mismo cuerpo**: no hace nada nuevo. Responde **exactamente la misma respuesta** que la primera vez, con un 200 y el encabezado `Idempotent-Replayed: true`. Para el BSS, la orden se cumplió una vez.
- **Clave conocida, cuerpo distinto**: es un error del BSS, que reutilizó una clave para otra cosa. Responde 422 y no hace nada.

Hay un detalle de concurrencia: si las dos copias llegan **al mismo tiempo**, las dos podrían mirar la tabla, no encontrar la clave y procesarse las dos. El servicio del proyecto lo evita abriendo la transacción con un bloqueo de escritura (`BEGIN IMMEDIATE` en SQLite) antes de buscar la clave: la segunda copia espera a que la primera termine, y cuando busca, ya la encuentra.

### La orden atrasada

La clave resuelve los duplicados, pero no el desorden. Imagina el caso que más le cuesta al centro de atención: el BSS emite el corte de Marcos Ibáñez a las 20:55, pero ese mensaje se demora en alguna cola de integración. A las 21:10, Marcos paga desde el celular y el BSS emite la reconexión, que llega primero. A las 21:12 llega, por fin, el corte de las 20:55. Si el servicio lo cumple, Marcos queda suspendido después de haber pagado.

Para eso está el campo `emitida`: la hora en que el BSS tomó la decisión, no la hora en que llegó. El servicio guarda la fecha de emisión de cada orden aplicada y rechaza con un **409** cualquier orden de ese cliente emitida **antes** que la última que ya aplicó. El corte de las 20:55, que llega después de la reconexión de las 21:10, se rechaza con el motivo escrito: «orden atrasada».

### La cola y los reintentos

Mientras tanto, del lado de la red, la **cola** (*queue*) desacopla los dos ritmos. Cada orden aceptada deja un trabajo; el trabajador los toma de a uno, manda el CoA y anota el resultado, con las reglas del capítulo 7: ACK, hecho; 503, sin sesión; 401, plan B; 407, plan B solo si el perfil está en la configuración del BNG y, si no, alarma a red (el trabajo queda muerto); 506 o silencio, reintentar más tarde con esperas de 2, 4, 8 y 16 segundos; al quinto fracaso, el trabajo queda **muerto** y aparece en `GET /cola?estado=muerto` para que lo mire alguien. Que un trabajo muera no deja al cliente en un estado inconsistente: la base ya tiene lo correcto, y la reconciliación lo va a encontrar.

*Diagrama: **Tres filtros antes de cocinar.** Una orden entra por la izquierda y pasa por tres compuertas en fila. La primera mira la `Idempotency-Key`: si ya la conoce con el mismo cuerpo, devuelve la misma respuesta de antes (200, repetida) y no sigue; si la conoce con otro cuerpo, 422. La segunda mira la fecha de emisión: si es anterior a la última orden aplicada de ese cliente, 409, orden atrasada. La tercera es la máquina de estados del capítulo 5: si la transición no existe, 409. Lo que pasa las tres entra a la transacción (orden, ficha, auditoría y trabajo en la cola) y recibe un 202. A la derecha, la cola con el trabajador, que reintenta con esperas de 2, 4, 8 y 16 segundos.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/08-el-servicio-de-ordenes.html#08-diagrama-3))

Ahora, la mañana después del cierre de mes.

> **Laboratorio interactivo: Pagó dos veces**
>
> El corte de Marcos se emitió a las 20:55, pero se demora; a las 21:10 paga y el BSS manda la reconexión dos veces, porque no recibió la primera respuesta a tiempo; a las 21:12 llega el corte atrasado. Activa o desactiva la clave de idempotencia y el control de la fecha de emisión, avanza evento por evento y mira cómo queda Marcos, cuántas órdenes se registran y cuántos CoA salen.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/08-el-servicio-de-ordenes.html#08-lab-2

### Práctica (en la terminal): Manda órdenes al servicio, repetidas y atrasadas

Vas a levantar el servidor RADIUS, `BNG-NORTE-1` simulado y el servicio de órdenes del proyecto `politicas-bng-ejemplo`, y a mandarle órdenes como lo haría el BSS. Necesitas el proyecto instalado como dice su `README.md`, la base recién creada con `python -m radius_servidor init --borrar` y cuatro terminales en su carpeta, con el entorno activado. Todo corre en `127.0.0.1`. En las tres primeras, un servicio por terminal:

```
python -m radius_servidor --auth 1812 --acct 1813
python -m bng_simulado --nombre BNG-NORTE-1 --marca X --secreto secreto-norte-1 --coa 3799 --netconf 8302
uvicorn servicio_ordenes.api:app --port 8000
```

En la cuarta, cuando el BNG haya conectado las casas, manda el cambio de plan de Elena, repítelo, mira cómo quedó su sesión y prueba una orden atrasada para Marcos (cliente 48037):

```
# Windows (PowerShell)
Invoke-WebRequest -UseBasicParsing -Method Post -Uri http://127.0.0.1:8000/ordenes -Headers @{"Idempotency-Key"="bss-OS-80455"} -ContentType "application/json" -Body '{"orden":"OS-80455","tipo":"cambiar-plan","cliente":48211,"plan":"PLAN-500"}' | Select-Object StatusCode, Content
Invoke-WebRequest -UseBasicParsing -Method Post -Uri http://127.0.0.1:8000/ordenes -Headers @{"Idempotency-Key"="bss-OS-80455"} -ContentType "application/json" -Body '{"orden":"OS-80455","tipo":"cambiar-plan","cliente":48211,"plan":"PLAN-500"}' | Select-Object StatusCode, Content
python -m bng_simulado.control sesion 48211
Invoke-WebRequest -UseBasicParsing -Method Post -Uri http://127.0.0.1:8000/ordenes -Headers @{"Idempotency-Key"="bss-pago-7781"} -ContentType "application/json" -Body '{"orden":"OS-81001","tipo":"reconectar","cliente":48037,"emitida":"2026-11-30T21:10:00"}' | Select-Object StatusCode, Content
Invoke-WebRequest -UseBasicParsing -Method Post -Uri http://127.0.0.1:8000/ordenes -Headers @{"Idempotency-Key"="bss-mora-5523"} -ContentType "application/json" -Body '{"orden":"OS-81000","tipo":"cortar","cliente":48037,"emitida":"2026-11-30T20:55:00"}' | Select-Object StatusCode, Content

# macOS y Linux
curl -s -i -X POST http://127.0.0.1:8000/ordenes -H "Idempotency-Key: bss-OS-80455" -H "Content-Type: application/json" -d '{"orden":"OS-80455","tipo":"cambiar-plan","cliente":48211,"plan":"PLAN-500"}'
curl -s -i -X POST http://127.0.0.1:8000/ordenes -H "Idempotency-Key: bss-OS-80455" -H "Content-Type: application/json" -d '{"orden":"OS-80455","tipo":"cambiar-plan","cliente":48211,"plan":"PLAN-500"}'
python -m bng_simulado.control sesion 48211
curl -s -i -X POST http://127.0.0.1:8000/ordenes -H "Idempotency-Key: bss-pago-7781" -H "Content-Type: application/json" -d '{"orden":"OS-81001","tipo":"reconectar","cliente":48037,"emitida":"2026-11-30T21:10:00"}'
curl -s -i -X POST http://127.0.0.1:8000/ordenes -H "Idempotency-Key: bss-mora-5523" -H "Content-Type: application/json" -d '{"orden":"OS-81000","tipo":"cortar","cliente":48037,"emitida":"2026-11-30T20:55:00"}'
```

1. Compara las dos primeras respuestas: el código y el contenido. En macOS y Linux, busca también el encabezado `idempotent-replayed`.
2. Mira la terminal del servicio: ¿cuántas veces dice que encoló un trabajo y cuántas que la orden era repetida?
3. Mira la sesión de Elena en el BNG: la política y el `Acct-Session-Id`.
4. Mira las dos órdenes de Marcos: la reconexión de las 21:10 y el corte de las 20:55, que llega después.
5. Abre `http://127.0.0.1:8000/docs` en el navegador: es la documentación interactiva que FastAPI arma sola con el contrato. La sección del capítulo 8 del `README.md` del proyecto propone más casos; las soluciones están en `soluciones/cap08/`.

**Qué observar:** la primera orden responde 202 y la segunda 200, con el mismo contenido: el servicio la reconoció por la clave y no hizo nada nuevo (en macOS y Linux aparece `idempotent-replayed: true`). La sesión de Elena pasó a `PLAN-500` sin cambiar de identificador. La reconexión de Marcos se acepta y, como estaba suspendido, sale un CoA que lo saca del portal. El corte de las 20:55 se rechaza con un 409, «orden atrasada»: en PowerShell aparece como un error rojo con ese detalle. Si la reconexión hubiera llegado antes de que Marcos estuviera suspendido, el evento `pago` desde `activo` no habría cambiado nada.

## Corte con portal, reconexión al pagar y cambio de plan de 200 a 500 Mbps

Con las piezas anteriores, las tres órdenes de todos los días se escriben casi igual. Lo que cambia es el evento de la máquina de estados y qué recibe la sesión:

| Orden | Evento | En la base | Lo que recibe la sesión (marca X) |
|---|---|---|---|
| `cortar` | `mora` | `activo` → `suspendido` | CoA con `X-Perfil-Servicio = "SUSPENDIDO"` y `X-Redireccion-Portal` con el portal de pago |
| `reconectar` | `pago` | `suspendido` → `activo` | CoA con `X-Perfil-Servicio` igual a su plan, sin portal |
| `cambiar-plan` | (ninguno) | el plan cambia; el estado no | CoA con el plan nuevo, por ejemplo `PLAN-500` |
| `baja` | `baja` | cualquiera → `baja` | Disconnect: la sesión se cierra y el próximo Access-Request recibe un Reject |

**El corte con portal.** La casa conserva la sesión y la dirección: pasa a `SUSPENDIDO`, con 1 Mbps y el jardín amurallado del curso [BNG](https://aaramirez.github.io/bng/06-cambiar-en-caliente.html). El CoA lleva dos atributos, la política y el portal, y la marca X aplica los dos o ninguno.

**La reconexión al pagar.** Es la orden más sensible: el cliente pagó y está mirando la pantalla. Lo que más tarda suele ser el canal de pago (capítulo [Corte y reconexión](https://aaramirez.github.io/telco/44-corte-y-reconexion.html) de Cómo funciona un telco), pero el servicio puede hacer su parte: atender las reconexiones antes que los cortes en la cola.

**El cambio de plan de 200 a 500 Mbps.** Es la orden `OS-80455` de Elena. El techo de la línea en la OLT también sube; esa parte es del gestor de OLT (curso [Gestores de OLT](https://aaramirez.github.io/gestores-de-olt/temario.html)), y el servicio de órdenes, o un orquestador por encima, coordina las dos.

*Diagrama: **Corte y reconexión de la casa 37.** Cuatro participantes: el BSS, el servicio de órdenes, `BNG-NORTE-1` y la casa de Marcos; el tiempo corre hacia abajo. Arriba, el corte: ① el BSS manda `cortar` con su clave y su fecha de emisión; ② el servicio pasa la ficha de `activo` a `suspendido` y responde 202; ③ el trabajador manda el CoA con `SUSPENDIDO` y el portal; ④ ACK: Marcos ve el portal al abrir una página. Abajo, la reconexión: ⑤ Marcos paga y el BSS manda `reconectar`; ⑥ la ficha vuelve a `activo`; ⑦ CoA con `PLAN-500`; ⑧ ACK: navega. En gris, una copia repetida de ⑤ con la misma clave, que recibe la misma respuesta sin generar un segundo CoA.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/08-el-servicio-de-ordenes.html#08-diagrama-4))

## Prepago: tiempos, cuotas y la sesión que vence sola

En el **prepago** (*prepaid*), el cliente paga por adelantado un tiempo o un volumen, y el servicio vence solo cuando se acaba. El curso [BNG](https://aaramirez.github.io/bng/06-cambiar-en-caliente.html) muestra las dos formas de hacerlo desde la red; para el servicio de órdenes, cada una cambia qué guarda la base y qué hace una recarga.

**Por tiempo.** La ficha guarda **la fecha y hora de vencimiento**, no los segundos que quedan. En cada Access-Request, el servidor RADIUS calcula los segundos que faltan y los manda en `Session-Timeout`: cuando se cumplen, el BNG cierra la sesión, la casa vuelve a entrar y RADIUS, que ve la fecha vencida, contesta según el estado nuevo (en Fibra Ejemplo, el portal). Es el mismo mecanismo que el estado `en-prueba` del capítulo [El modelo de datos del suscriptor](https://aaramirez.github.io/automatizacion-del-bng/05-el-modelo-del-suscriptor.html): el servidor del proyecto manda `Session-Timeout` con lo que falta para el fin de la prueba. La ventaja es que el vencimiento ocurre aunque el servicio de órdenes esté caído. Una **recarga** es una orden más: corre la fecha hacia adelante en la base y manda un CoA con el `Session-Timeout` nuevo, que la marca X sabe cambiar en caliente.

**Por volumen.** El cliente compra, por ejemplo, 50 GB. Algunas marcas aceptan un tope de octetos por sesión en un atributo propio (la marca X del proyecto tiene `X-Tope-Sesion-Octetos`); otras, como la marca Y, no, y hay que contar desde afuera con la contabilidad: cuando el consumo acumulado llega al tope, el servicio manda el CoA de suspensión. Contar desde afuera tiene un retraso de hasta un intervalo de contabilidad (15 minutos en Fibra Ejemplo), así que el cliente puede pasarse un poco. Es una decisión comercial más que técnica: cuánto exceso se tolera a cambio de no depender de una función de la marca.

En los dos casos, una regla sale del capítulo 7: el CoA de recarga dice el **valor final** («vence el 15 de diciembre a las 23:59», «te quedan 50 GB»), nunca «suma 30 días». Una recarga repetida no puede regalar el doble.

## La reconciliación nocturna: comparar lo que debería ser con lo que es

Todo lo anterior reduce las fallas, pero no las elimina. Un CoA que murió después de cinco intentos, un BNG que se reinició a mitad de la tanda, alguien de red que cambió una sesión a mano desde la consola, un trabajo que nunca se encoló por un error en el código. Cada uno deja una sesión que no coincide con la base. La **reconciliación** es la red de seguridad: cada noche, o cada pocas horas, compara **lo que debería ser** (la base) con **lo que es** (las sesiones que de verdad tiene cada BNG) y corrige las diferencias.

El capítulo 5 reconciliaba la base con el BSS. Esta es la otra mitad: la base con la red. En el proyecto, `python -m servicio_ordenes reconciliar` pide a cada BNG su lista de sesiones y, para cada una, compara su política con la que corresponde según la base:

| Lo que encuentra | Qué hace |
|---|---|
| Política distinta de la que dice la base | Encola un CoA con la política correcta |
| Cliente dado de baja con una sesión abierta | Encola un Disconnect |
| Sesión que el BNG tiene y la base no conoce | Lo informa: alguien tiene que mirarla |
| Sesión viva en la tabla que el BNG ya no tiene | La marca como fantasma |
| Un BNG que no responde | Lo informa y no compara: mejor nada que una comparación a medias |

Con `--corregir`, encola los arreglos, que el trabajador cumple con las mismas reglas de siempre. Sin esa opción, solo informa, que es lo prudente la primera vez que se corre contra una red nueva: una reconciliación con un error puede «corregir» miles de sesiones que estaban bien.

Hay dos números que conviene mirar cada mañana: **cuántas diferencias encontró** y **de qué tipo**. Un día con 3 diferencias es un día normal. Un día con 300 dice que algo se rompió en la cadena, y el tipo dice dónde: si todas son de un BNG, el problema está en ese equipo; si todas son cortes, en la tanda de cobranza.

*Diagrama: **La reconciliación de una noche.** Cuatro participantes: el proceso de reconciliación, la base, `BNG-NORTE-1` y la cola. ① Pide a la base la política que corresponde a cada cliente. ② Pide al BNG su lista de sesiones vivas. ③ Compara fila por fila: la mayoría coincide (en verde); tres no (en naranja): una casa en mora que sigue navegando con `PLAN-200` porque su CoA murió, una reconexión que no llegó y una sesión de un cliente dado de baja. ④ Encola dos CoA y un Disconnect. ⑤ El trabajador los cumple al día siguiente con las reglas del capítulo 7. A la derecha, el informe de la mañana: revisadas, bien, diferencias por tipo.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/08-el-servicio-de-ordenes.html#08-diagrama-5))

Pruébalo con el cierre de mes del principio del capítulo.

> **Laboratorio interactivo: Fin de mes en Las Acacias**
>
> Corta a 40 casas en mora. Elige si el servicio usa cola con reintentos o manda cada CoA una sola vez y lo da por hecho, y mueve cuántos CoA fallan al azar. Mira cuántas casas quedan en el portal, cuántas siguen navegando sin pagar y cuántas no tenían sesión. Después corre la reconciliación nocturna y mira cuántas encuentra y corrige.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/08-el-servicio-de-ordenes.html#08-lab-1

### Práctica (en la terminal): Provoca una diferencia y deja que la reconciliación la encuentre

Con los tres servicios de la práctica anterior todavía corriendo, vas a cambiar a mano la sesión de Carmen Díaz (cliente 48214) con un CoA directo, sin pasar por el servicio de órdenes, como si alguien lo hubiera hecho desde la consola del BNG. Después vas a correr la reconciliación. En la cuarta terminal:

```
python -m bng_simulado.control sesion 48214
python -m herramientas.radclient coa --linea "OLT-NORTE-1 xpon 0/5/3:5" --perfil PLAN-200
python -m servicio_ordenes reconciliar
python -m servicio_ordenes reconciliar --corregir
python -m servicio_ordenes cola
python -m bng_simulado.control sesion 48214
```

1. Anota la política de Carmen antes del CoA a mano: `PLAN-500`, la de su plan «Hogar 500 + Voz».
2. Después del CoA, corre la reconciliación sin corregir y lee el informe: cuántas sesiones revisó, cuántas estaban bien y qué diferencia encontró.
3. Córrela con `--corregir`, mira el trabajo que quedó en la cola y vuelve a mirar la sesión de Carmen.

**Qué observar:** el informe revisa todas las sesiones de `BNG-NORTE-1` y encuentra una sola diferencia: la sesión de Carmen tiene `PLAN-200` y la base dice `PLAN-500`. Con `--corregir` encola un CoA, el trabajador del servicio lo manda y la sesión vuelve a `PLAN-500` sin cortarse. Nadie tuvo que enterarse por un reclamo de Carmen: lo encontró la comparación. Si `BNG-NORTE-2` no está levantado, el informe lo nombra entre los BNG que no respondieron.

> **Un caso real.** Un operador FTTH de la región tenía un servicio de órdenes cuidadoso, con cola, reintentos y claves de idempotencia, pero ninguna reconciliación: «si cada orden se cumple, no hace falta». Un fin de semana largo, una actualización del sistema de colas dejó de entregar los trabajos de un solo tipo, las reconexiones, durante unas horas. Los cortes salían, las reconexiones no. Los clientes que pagaron en esas horas siguieron en el portal hasta que llamaron, y el centro de atención los reconectaba a mano uno por uno sin saber que eran cientos. La corrección fue agregar una reconciliación cada cuatro horas, con una alarma por cantidad de diferencias por tipo: la primera corrida después del arreglo encontró a todos los que faltaban en un minuto.

> **En la práctica.** La pantalla de soporte del proyecto, `GET /clientes/48211`, junta en una sola respuesta lo que soporte necesita ante un «pagué y sigo sin Internet»: la ficha (qué dice la base), qué respondería RADIUS, las sesiones vivas (qué tiene el BNG), las últimas órdenes con su estado y la auditoría (quién mandó qué y cuándo). Con esas cinco cosas lado a lado, la pregunta deja de ser «¿qué le pasa al cliente?» y pasa a ser «¿en qué eslabón se cortó la cadena?»: el pago no llegó al BSS, la orden no llegó al servicio, el CoA está en la cola reintentando o la sesión ya tiene lo correcto y el problema es otro.

La idea que queda de este capítulo: **cada orden se guarda, se aplica y se verifica; lo que falle lo encuentra la reconciliación, no el cliente.**

### Pruébate

- **¿Por qué el servicio responde 202 y no espera el CoA-ACK para contestarle al BSS?**
  Respuesta: Porque el BNG puede tardar, reintentar o estar caído, y el BSS no tiene por qué esperar esos tiempos. El 202 dice «la recibí, la guardé y la voy a cumplir»; el resultado final llega después, como un evento o una consulta.
- **¿Qué se pierde si el servicio manda el CoA antes de cambiar la base, y la escritura en la base falla?**
  Respuesta: El cambio entero: la sesión tiene lo nuevo, pero la próxima vez que la casa se conecte RADIUS le responderá lo que dice la base, que es lo viejo. Con la base primero, un CoA fallido solo retrasa el cambio.
- **El BSS manda dos veces la misma reconexión con la misma `Idempotency-Key`. ¿Qué responde el servicio a la segunda?**
  Respuesta: Exactamente la misma respuesta que a la primera, con un 200 y `Idempotent-Replayed: true`, sin registrar otra orden ni mandar otro CoA.
- **Llega un corte emitido a las 20:55 cuando ya se aplicó una reconexión emitida a las 21:10. ¿Qué hace el servicio y por qué?**
  Respuesta: Lo rechaza con un 409, «orden atrasada», porque fue emitido antes que la última orden ya aplicada de ese cliente. Si lo cumpliera, suspendería a alguien que ya pagó.
- **¿Por qué el trabajador busca la sesión en la tabla de sesiones vivas y no supone que Las Acacias está en `BNG-NORTE-1`?**
  Respuesta: Porque si el principal falla, las sesiones se abren en el respaldo. Con el atajo, los CoA irían al BNG equivocado, volverían con 503 y las órdenes se darían por cumplidas con las sesiones intactas.
- **¿Qué compara la reconciliación nocturna y qué hace con lo que encuentra?**
  Respuesta: La política que corresponde a cada cliente según la base con la que tiene de verdad cada sesión en cada BNG. Encola un CoA por cada política distinta, un Disconnect por cada baja con sesión abierta, informa las sesiones que la base no conoce y marca las fantasmas.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué diferencia hay entre una cola de mensajes como RabbitMQ o Kafka y una tabla de trabajos en la base de datos, y cuándo conviene cada una?
   Pista: busca «database as a queue vs message broker».
2. ¿Qué propone el borrador de la IETF sobre el encabezado `Idempotency-Key` y en qué estado está?
   Pista: busca «draft-ietf-httpapi-idempotency-key-header».
3. ¿Qué son los niveles de aislamiento de una transacción y qué problema evita `BEGIN IMMEDIATE` en SQLite?
   Pista: busca «SQLite BEGIN IMMEDIATE locking».
4. ¿Qué es un *webhook* y cómo se asegura quien lo recibe de que el aviso viene del sistema que dice?
   Pista: busca «webhook signature HMAC».
5. ¿Qué es el patrón «captura de cambios de datos» (*change data capture*) y en qué se parece y se diferencia del patrón de bandeja de salida?
   Pista: busca «outbox pattern vs change data capture».

### Para saber más

- [El patrón de bandeja de salida transaccional, en microservices.io (inglés)](https://microservices.io/patterns/data/transactional-outbox.html) · lectura
- [Making retries safe with idempotent APIs, Amazon Builders' Library (inglés)](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/) · lectura
- [Documentación de FastAPI (inglés)](https://fastapi.tiangolo.com/) · herramienta
- [Corte y reconexión, capítulo 44 de Cómo funciona un telco](https://aaramirez.github.io/telco/44-corte-y-reconexion.html) · lectura
- [Proyecto de ejemplo del curso: politicas-bng-ejemplo.zip](https://aaramirez.github.io/automatizacion-del-bng/politicas-bng-ejemplo.zip) · código

---

# Contabilidad y registros: cada sesión, cada byte

*Cada sesión de Las Acacias manda postales: «empecé», «sigo viva y llevo tanto», «terminé». Llegan por UDP, a veces repetidas, a veces tarde y a veces nunca. Este capítulo construye el lado que las recibe: cómo se guardan sin perder ninguna, cómo se arma con ellas la lista de sesiones vivas, cómo se cierran las que quedaron colgadas y cómo se suma el consumo sin equivocarse por un contador que da la vuelta.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/automatizacion-del-bng/09-contabilidad-y-registros.html.

Es lunes a primera hora y Ramiro, el desarrollador líder del servicio de órdenes y del servidor RADIUS de Fibra Ejemplo, tiene dos mensajes en la bandeja. El primero es de soporte: el servicio de órdenes intentó cambiarle el plan a Elena (la orden `OS-80455`, de 200 a 500 Mbps) y el **CoA** (*Change of Authorization*, cambio de autorización), el mensaje que cambia una sesión abierta, volvió con un error de «sesión desconocida». Según la tabla de sesiones, Elena tenía **tres** sesiones abiertas a la vez, y el servicio eligió la más vieja. El segundo es de finanzas: un cliente de la manzana 9 aparece con 4 GB de consumo en un mes en que vio series todas las noches.

Los dos problemas tienen el mismo origen. La contabilidad no es una consulta que se hace cuando hace falta: es un **flujo de eventos** que el BNG manda por su cuenta, sin garantía de entrega, y que el servidor tiene que guardar y ordenar con cuidado. Si se lo trata como una lista prolija de filas, aparecen sesiones fantasma y consumos imposibles. Este capítulo arma ese lado del sistema, pieza por pieza.

## La contabilidad en una línea, y cómo se recibe

La contabilidad, en una línea: el **BNG** (*Broadband Network Gateway*, puerta de enlace de banda ancha), el equipo de la central que abre la sesión de cada casa, le avisa al servidor **RADIUS** (*Remote Authentication Dial-In User Service*, servicio de autenticación remota de usuarios) cuándo empieza cada sesión, cómo va y cuándo termina. El capítulo [«RADIUS a fondo» del curso BNG](https://aaramirez.github.io/bng/05-radius.html) muestra esos mensajes desde el lado del equipo, con la semana de la casa 14. Aquí interesa el otro lado: el programa que los recibe, los guarda y los convierte en información útil.

> **Imagínalo así.** Piensa en el vigilante de un estacionamiento grande que, en lugar de llevar un cuaderno, manda postales a la oficina central: «entró el auto de la casa 14 a las 9:14», «sigue adentro, lleva dos horas», «salió a las 18:02». El correo no es perfecto. Algunas postales se pierden, otras llegan dos veces porque el vigilante, sin respuesta, mandó una copia, y otras llegan después que la siguiente. La oficina no puede pedir que el correo funcione mejor. Lo que sí puede hacer es guardar **todas** las postales tal como llegan, en una caja, y después, con calma, armar con ellas la historia de cada auto.

La norma que fija cómo viajan esas postales es la **[RFC 2866](https://www.rfc-editor.org/rfc/rfc2866)** (*Request for Comments*, el nombre histórico de las normas de Internet), que define la contabilidad de RADIUS. El BNG manda un **Accounting-Request** (pedido de contabilidad) al puerto **UDP** 1813 del servidor; **UDP** (*User Datagram Protocol*, protocolo de datagramas de usuario) es el transporte que no confirma la entrega ni ordena los paquetes. El servidor contesta con un **Accounting-Response** (respuesta de contabilidad), que no lleva datos: solo dice «la recibí». Si esa respuesta no llega a tiempo, el BNG manda el registro otra vez, y otra, hasta agotar sus reintentos o pasarse al servidor de respaldo, `radius-2`.

De esa norma salen tres reglas de diseño que ordenan todo el capítulo:

1. **Primero se guarda, después se contesta.** La [RFC 2866](https://www.rfc-editor.org/rfc/rfc2866) lo dice sin rodeos: si el servidor no puede registrar el pedido, *no debe* mandar la respuesta. Contestar «la recibí» y perderla después es el peor error posible, porque el BNG la borra de su memoria y nadie más la tiene.
2. **Se guarda tal cual llega.** El registro crudo, con todos sus atributos y la hora de llegada, va a un **diario** (*journal* o *log*) en el que solo se agrega y nunca se corrige. Cualquier cálculo posterior (sesiones vivas, consumo por día, búsquedas por dirección) se puede rehacer leyendo el diario de nuevo.
3. **El trabajo pesado va después.** Unir el registro con el cliente, actualizar la tabla de sesiones o avisar al **BSS** (*Business Support System*, sistema de soporte del negocio, donde viven las cuentas y la facturación) se hace fuera del camino de la respuesta, leyendo del diario.

*Diagrama: **De la postal a la información.** De izquierda a derecha. En la franja de la red del operador, `BNG-NORTE-1` y `BNG-NORTE-2` mandan registros de contabilidad por UDP al puerto 1813. En la franja de sistemas, el receptor de `radius-1` hace solo dos cosas: escribe cada registro en el diario crudo y contesta. Detrás, separado por una línea punteada que marca «fuera del camino de la respuesta», el procesador lee el diario y alimenta tres tablas: las sesiones vivas, el historial de sesiones y el consumo por día. A la derecha, quién lee cada tabla: el servicio de órdenes (para saber dónde mandar un CoA), el área legal (quién tenía una dirección a una hora) y el BSS (el consumo, por una cola).* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/09-contabilidad-y-registros.html#09-diagrama-1))

Si el receptor consultara el BSS antes de contestar, un BSS lento haría reintentar al BNG, y cada reintento sumaría carga. El receptor tiene que ser el programa más aburrido del sistema: recibe, escribe en disco, contesta.

## Inicio, intermedios y fin, y el intervalo de avisos

Cada registro lleva el atributo `Acct-Status-Type`, que dice qué clase de postal es. El diccionario de la [RFC 2866](https://www.rfc-editor.org/rfc/rfc2866) le da un número a cada valor, y conviene reconocerlos porque así aparecen en las capturas y en las bases:

| Valor | Nombre | Qué cuenta | Qué hace el procesador |
|---|---|---|---|
| 1 | `Start` | Empezó una sesión | Crea la fila en sesiones vivas |
| 3 | `Interim-Update` | La sesión sigue, con sus totales hasta ahora | Actualiza la hora del último aviso y los contadores |
| 2 | `Stop` | Terminó, con los totales finales y el motivo | Mueve la sesión al historial |
| 7 | `Accounting-On` | El BNG arrancó | Cierra todas las sesiones abiertas de ese BNG |
| 8 | `Accounting-Off` | El BNG se va a apagar | Igual que el anterior |

Todos los registros de una sesión comparten el mismo **`Acct-Session-Id`** (identificador de la sesión), que el BNG inventa al abrirla. Ese identificador es único **dentro de un BNG**, no en todo el operador: dos BNG pueden repetir uno. Por eso la llave de una sesión en la base es el par «qué BNG» (`NAS-Identifier` o `NAS-IP-Address`) y «qué identificador». Y un buen BNG no lo repite ni después de reiniciarse (muchos le agregan la hora de arranque): si lo repitiera, el Start de una sesión nueva se confundiría con la copia de uno viejo. El BNG simulado del proyecto sí lo repite (vuelve a `N1-000001` en cada arranque), así que su servidor reconoce la sesión por el identificador y la hora de inicio: un Start que empieza después de que la vieja terminó es otra sesión, y la anterior queda guardada como `N1-000001@fecha-hora`.

### Cada cuánto llega un aviso

Entre el inicio y el fin, el BNG manda avisos intermedios cada cierto tiempo. Ese ritmo lo fija el atributo **`Acct-Interim-Interval`** (número 85), definido en la **[RFC 2869](https://www.rfc-editor.org/rfc/rfc2869)**, que el servidor manda en el Access-Accept al abrir la sesión, o una configuración fija del BNG. La norma dice que el valor no puede bajar de 60 segundos y recomienda no bajar de 600. Fibra Ejemplo usa 900: un aviso cada quince minutos.

Elegir el intervalo es un equilibrio entre dos costos, y se puede hacer la cuenta:

- **Registros por segundo** = sesiones ÷ intervalo. `BNG-NORTE-1` atiende unas cincuenta mil sesiones: con 900 segundos son unos 56 registros por segundo, todo el día; con 60 segundos serían más de 830. Las Acacias sola, con unas 200 casas, manda uno cada cuatro o cinco segundos.
- **Lo que se pierde si la sesión muere sin aviso** es, como mucho, un intervalo de consumo: lo que pasó entre el último aviso y el corte. Con quince minutos y un plan de 500 Mbps a pleno, son hasta 56 GB que nadie contó.
- **Lo que tarda en descubrirse una sesión fantasma** también depende del intervalo, como se ve más abajo.

Hay un detalle que confunde a quien escribe el procesador: si el BNG no logra entregar un registro y lo reintenta, puede agregar el atributo **`Acct-Delay-Time`** (número 41), los segundos que lleva tratando de mandarlo. La hora real del evento es la de llegada menos esa demora. Y como el atributo cambia, la [RFC 2866](https://www.rfc-editor.org/rfc/rfc2866) obliga a que cada reintento lleve un **identificador de paquete nuevo**. Consecuencia práctica: para reconocer un registro repetido no sirve el identificador del paquete RADIUS. Hay que mirar el contenido: el mismo BNG, la misma sesión, el mismo tipo y el mismo tiempo de sesión (`Acct-Session-Time`) son la misma postal, aunque el sobre sea distinto.

*Diagrama: **La contabilidad de una sesión, vista desde el servidor.** Cuatro participantes: `BNG-NORTE-1`, el receptor de `radius-1`, el diario crudo y el procesador; el tiempo corre hacia abajo. ① Llega el Start de la línea `0/5/3:1`; el receptor lo escribe en el diario y recién entonces contesta. ② Llega un aviso intermedio con `Acct-Session-Time = 900`; se escribe, pero la respuesta se pierde en la red. ③ A los tres segundos el BNG lo reintenta con otro identificador de paquete y `Acct-Delay-Time = 3`; el receptor también lo escribe y contesta: el diario guarda los dos. ④ El procesador lee el diario y descarta el repetido porque sesión, tipo y tiempo de sesión coinciden. ⑤ Llega el Stop con el motivo `User-Request`. A la derecha, la regla de cada fase: guardar antes de contestar, guardar también lo repetido y limpiar después.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/09-contabilidad-y-registros.html#09-diagrama-2))

¿Por qué el receptor no descarta el repetido en el momento? Porque para eso tendría que consultar lo que ya guardó, y esa consulta es justamente el trabajo que conviene sacar del camino de la respuesta. Guardar dos veces cuesta unos bytes; contestar tarde cuesta reintentos.

Mira un pedido de contabilidad de verdad, tal como lo describe el diccionario público de FreeRADIUS, un servidor RADIUS de código abierto muy usado.

### Práctica (en la terminal): Lee los atributos de contabilidad en un diccionario público

FreeRADIUS publica sus diccionarios en GitHub. Vas a descargar los de las [RFC 2866](https://www.rfc-editor.org/rfc/rfc2866) y [2869](https://www.rfc-editor.org/rfc/rfc2869) y buscar los números de los atributos y de los valores que usa este capítulo. Solo se lee un archivo público.

```
# Windows (PowerShell)
curl.exe -s https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/share/dictionary.rfc2866 | Select-String "ATTRIBUTE|Acct-Status-Type"
curl.exe -s https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/share/dictionary.rfc2866 | Select-String "Acct-Terminate-Cause"
curl.exe -s https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/share/dictionary.rfc2869 | Select-String "Gigawords|Interim|Event-Timestamp"

# macOS y Linux
curl -s https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/share/dictionary.rfc2866 | grep -E "ATTRIBUTE|Acct-Status-Type"
curl -s https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/share/dictionary.rfc2866 | grep "Acct-Terminate-Cause"
curl -s https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/share/dictionary.rfc2869 | grep -E "Gigawords|Interim|Event-Timestamp"
```

1. En la primera salida, anota el número de `Acct-Session-Id`, de `Acct-Session-Time` y de los dos contadores de bytes, y los valores de `Acct-Status-Type`.
2. En la segunda, cuenta cuántos motivos de cierre define la norma y busca `Lost-Carrier`, `Admin-Reset` y `NAS-Reboot`.
3. En la tercera, mira el tipo de `Event-Timestamp` y el número de los dos atributos de *gigawords*.

**Qué observar:** los contadores de bytes (42 y 43) son de tipo `integer`, es decir, de 32 bits: ahí nace el problema de la sección de los contadores. `Acct-Status-Type` tiene un valor `Alive` marcado como duplicado de `Interim-Update`: es el nombre viejo del mismo 3, y un procesador tiene que aceptar los dos. `Event-Timestamp` (55) es de tipo `date`: la hora del evento puesta por el propio BNG, mejor que la hora de llegada cuando el BNG la manda.

## La tabla de sesiones vivas

El diario sirve para no perder nada, pero nadie le pregunta directamente. La pregunta más frecuente del sistema la hace el servicio de órdenes del [capítulo 08](https://aaramirez.github.io/automatizacion-del-bng/08-el-servicio-de-ordenes.html), y es muy concreta: **«¿en qué BNG está hoy la sesión de esta línea, y con qué identificador?»**. Sin esa respuesta no puede mandar el CoA que el [capítulo 07](https://aaramirez.github.io/automatizacion-del-bng/07-coa-desde-el-codigo.html) arma desde el código.

La respuesta vive en una tabla aparte, que el procesador mantiene al día con cada registro:

```
CREATE TABLE sesiones_vivas (
    bng             TEXT    NOT NULL,   -- NAS-Identifier: BNG-NORTE-1
    acct_session_id TEXT    NOT NULL,
    cuenta          TEXT    NOT NULL,   -- en IPoE, la línea: OLT-NORTE-1 xpon 0/5/3:1
    direccion       TEXT,               -- Framed-IP-Address: 100.64.12.37
    inicio          TEXT    NOT NULL,   -- hora del evento, siempre en UTC
    ultimo_aviso    TEXT    NOT NULL,
    bytes_bajada    INTEGER NOT NULL DEFAULT 0,
    bytes_subida    INTEGER NOT NULL DEFAULT 0,
    estado          TEXT    NOT NULL DEFAULT 'abierta',  -- abierta | dudosa
    PRIMARY KEY (bng, acct_session_id)
);
CREATE INDEX sesiones_por_cuenta    ON sesiones_vivas (cuenta);
CREATE INDEX sesiones_por_direccion ON sesiones_vivas (direccion);
```

El lenguaje es **SQL** (*Structured Query Language*, lenguaje de consultas estructurado), y los dos índices existen porque son las dos búsquedas que más se repiten: por cuenta (el servicio de órdenes) y por dirección (soporte y el área legal). Con **IPoE** (*IP over Ethernet*, IP sobre Ethernet), como en Las Acacias, la cuenta es la línea física, `OLT-NORTE-1 xpon 0/5/3:N`, que agrega la **OLT** (*Optical Line Terminal*, terminal de línea óptica); el [capítulo 05](https://aaramirez.github.io/automatizacion-del-bng/05-el-modelo-del-suscriptor.html) explica por qué.

Tres reglas mantienen la tabla honesta:

- **Un Start crea, un Stop cierra.** La sesión pasa al historial con su hora de fin y su motivo.
- **Un Accounting-On cierra todo lo de ese BNG.** Si `BNG-NORTE-1` se reinicia de golpe, no alcanza a mandar los Stop de sus sesiones; cuando vuelve, avisa con un Accounting-On, y el procesador cierra todas sus filas con el motivo `NAS-Reboot` y la hora del último aviso de cada una.
- **El BNG puede cambiar sin que la sesión cambie.** `BNG-NORTE-1` y `BNG-NORTE-2` están en espejo: si el primero cae, el segundo sigue con las mismas sesiones, como cuenta el capítulo [«Escala y alta disponibilidad» del curso BNG](https://aaramirez.github.io/bng/10-escala-y-alta-disponibilidad.html). Desde ahí, los avisos de Elena llegan desde `BNG-NORTE-2`. Si el par conserva el `Acct-Session-Id` (depende de la marca), el procesador actualiza la columna `bng`; si no, llega un Start nuevo y la sesión vieja hay que cerrarla. Cada marca se prueba antes, como se ve en el capítulo [«Probar sin clientes»](https://aaramirez.github.io/automatizacion-del-bng/15-probar-sin-clientes.html).

La tercera es la que más se olvida: un CoA mandado al BNG equivocado vuelve con «sesión desconocida». Fue, en parte, lo que le pasó a la orden de Elena.

## Sesiones fantasma: el fin que nunca llegó

Una **sesión fantasma** (*stale session* o *ghost session*) es una fila de la tabla de sesiones vivas que ya no corresponde a nada en el BNG. Nace siempre igual: el Stop no llegó. Las causas habituales son cuatro:

1. El Stop se perdió en la red y el BNG agotó sus reintentos.
2. El BNG se reinició y el Accounting-On también se perdió, o el BNG no lo manda.
3. El servidor estaba caído y el Stop fue a `radius-2`, que guarda en otra base.
4. La sesión pasó al BNG gemelo con otro identificador, y nadie cerró la vieja.

Las tres sesiones de Elena eran una mezcla de la segunda y la cuarta: un reinicio del sábado sin Accounting-On, y un paso al gemelo durante una ventana de mantenimiento.

### Cómo se detectan

El procesador no puede preguntarle al BNG por cada fila, pero tiene pistas muy buenas:

- **El silencio.** Una sesión viva manda un aviso cada 900 segundos. Si pasaron dos intervalos y algo más sin ninguno, la sesión es **dudosa**; si pasan tres, se cierra. Fibra Ejemplo usa 35 minutos para marcarla dudosa y 50 para cerrarla, lo que deja margen para un aviso que llegó tarde.
- **Un Start nuevo de la misma cuenta.** En IPoE, una línea física tiene una sola sesión a la vez. Si llega un Start de `0/5/3:1` con otro identificador, la sesión anterior de esa línea ya no existe.
- **La misma dirección en otra sesión.** Si `100.64.12.37` aparece en un Start de otra cuenta, la sesión que la tenía antes terminó: el BNG no presta una dirección que está en uso.
- **La reconciliación con el BNG.** De noche, el sistema pide al BNG su lista real de sesiones por la interfaz de gestión ([capítulo 11](https://aaramirez.github.io/automatizacion-del-bng/11-hablarle-al-bng.html)) y la compara con la tabla.

*Diagrama: **La vida de una fila en la tabla de sesiones.** Cuatro estados en recuadros: abierta, dudosa, cerrada por el BNG y cerrada por el servidor. Un Start crea la fila abierta. Cada aviso intermedio la mantiene abierta (flecha que vuelve sobre sí misma). Un Stop la lleva a «cerrada por el BNG», con el motivo que manda el equipo. Si pasan 35 minutos sin avisos, pasa a dudosa; si llega un aviso, vuelve a abierta; si pasan 50, se cierra por el servidor con la hora del último aviso como fin. Tres flechas más llevan directo de abierta o dudosa a «cerrada por el servidor»: un Accounting-On del mismo BNG, un Start nuevo de la misma línea y la misma dirección en otra sesión. Abajo, en gris, la regla: el fin que pone el servidor es una estimación, y queda marcado como tal.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/09-contabilidad-y-registros.html#09-diagrama-3))

### Cómo se cierran

Cerrar una fantasma no es borrarla. El procesador escribe en el historial un fin **estimado**, la hora del último aviso, con un motivo propio que no se confunda con los de la norma (`cerrada-por-servidor`) y la causa (`silencio`, `start-nuevo`, `direccion-reusada`). Si después llega el Stop verdadero, corrige el fin. La marca importa: para finanzas, el consumo de esa sesión es un mínimo; para el área legal, «terminó entre las 21:30 y las 22:20» no es lo mismo que «terminó a las 21:30».

Prueba el procesador con un flujo de registros como los que llegan de verdad: desordenados, con huecos y con copias.

> **Laboratorio interactivo: Reconstruye la sesión**
>
> Llegan, en este orden, los registros de una noche de cuatro líneas de Las Acacias. Procésalos de a uno o todos juntos y mira cómo se arma la línea de tiempo de cada línea y la tabla de sesiones vivas. Activa o desactiva el descarte de repetidos, el orden por hora del evento y el cierre por silencio, y mira qué cambia: cuántas sesiones fantasma quedan, qué consumo se calcula y a qué BNG mandaría hoy un CoA el servicio de órdenes.
>
> Avisos cada 15 minutos. Las horas son locales; el total es lo que bajó la sesión desde su inicio, en GB. Detrás del lab hay una verdad que el procesador no conoce: a medianoche solo sigue viva la sesión de Elena en `BNG-NORTE-2`.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/09-contabilidad-y-registros.html#09-lab-1

## Contadores que se desbordan: bytes, gigawords y la suma correcta

Los contadores de bytes de una sesión son `Acct-Input-Octets` (lo que **entró** al BNG desde la casa: la subida) y `Acct-Output-Octets` (lo que **salió** hacia la casa: la bajada). Cada aviso trae el total desde el inicio de la sesión, no lo de los últimos quince minutos. Y cada uno es un número de 32 bits: llega como máximo a 4 294 967 295 bytes, unos 4,3 GB, y vuelve a cero.

Para no perder las vueltas, la [RFC 2869](https://www.rfc-editor.org/rfc/rfc2869) agregó `Acct-Input-Gigawords` y `Acct-Output-Gigawords`, que cuentan cuántas veces dio la vuelta cada contador. El total real se arma así:

**bytes = gigawords × 2³² + octets**

El curso BNG muestra el error de lectura. Para quien programa el procesador, la pregunta interesante es otra: **¿cuánto tarda en dar la vuelta?** Un contador de 32 bits se llena con 2³² bytes, que son unos 34 400 millones de bits. A 500 Mbps sostenidos, eso son **69 segundos**. A 200 Mbps, 172 segundos. El aviso, en cambio, llega cada 900. Entre un aviso y el siguiente, el contador de bajada de Elena, con el plan de 500 y una descarga grande, puede dar trece vueltas.

Eso cierra la puerta a un truco frecuente cuando un BNG no manda gigawords: restar dos avisos «con módulo 2³²», suponiendo que si el número bajó es porque dio una vuelta. Solo funciona si entre dos avisos hay **como mucho una vuelta**, y con 69 segundos por vuelta ni el mínimo de la norma, 60 segundos, alcanza con holgura. La única salida correcta es leer los gigawords; si una marca no los manda, se enciende la opción en el equipo y se prueba antes de facturar nada.

### Del total al consumo de un día

Con los totales bien armados todavía queda una trampa: el consumo de un **día** no es el total de una sesión. Una sesión de IPoE puede durar semanas. El consumo del lunes es la diferencia entre el total del último aviso del lunes y el del último aviso del domingo, calculada por sesión y sumada por cliente. Tres reglas lo hacen robusto:

1. **Diferencias, nunca sumas de totales.** Sumar los avisos es el error más común: con 96 avisos al día, multiplica el consumo por cincuenta.
2. **Si el total baja, es una anomalía.** Se registra y se toma el total nuevo como consumo desde cero, en lugar de inventar una diferencia negativa.
3. **El repetido no suma.** Como cada aviso trae totales, procesar dos veces el mismo no cambia nada si se calcula por diferencia con el último guardado. Esa es otra ventaja de los contadores acumulados: hacen que el procesador sea **idempotente** (que aplicar dos veces lo mismo dé el mismo resultado), igual que las órdenes del capítulo 08.

Este programa corto aplica las tres reglas a los avisos de una sesión. Úsalo para jugar con los números del laboratorio que sigue.

```
M = 2**32

def total(gigawords, octets):
    return gigawords * M + octets

def consumo_por_diferencias(avisos):
    """avisos: lista de (gigawords, octets) en orden de tiempo de sesión."""
    anterior, suma = 0, 0
    for gw, oc in avisos:
        actual = total(gw, oc)
        if actual < anterior:          # el total bajó: anomalía, otra sesión
            suma += actual
        else:
            suma += actual - anterior  # repetido: diferencia cero
        anterior = actual
    return suma

avisos = [(0, 3_200_000_000), (13, 1_000_000_000), (13, 1_000_000_000), (26, 2_500_000_000)]
print(consumo_por_diferencias(avisos) / 1e9, "GB")
print(sum(oc for _, oc in avisos) / 1e9, "GB si se suman los octets y se ignoran los gigawords")
```

El primer resultado da unos 114 GB, que es lo que bajó la sesión. El segundo da 7,7 GB, una cifra que no se parece a nada: así nacen los consumos imposibles del mensaje de finanzas.

> **Laboratorio interactivo: El contador que da la vuelta**
>
> Elige la velocidad promedio de un cliente de Las Acacias, el intervalo de los avisos y cuántas horas dura la sesión. Mira el contador de 32 bits subir y volver a cero, y compara tres maneras de calcular el consumo: leer solo los octets del último aviso, restar avisos «con módulo» sin gigawords y armar el total con los gigawords. Fíjate en el momento en que la segunda deja de funcionar.
>
> Abajo, un acercamiento a los dos primeros intervalos: el diente de sierra es el contador `Acct-Output-Octets`, que vuelve a cero cada 4,29 GB, y los puntos son lo único que ve el servidor.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/09-contabilidad-y-registros.html#09-lab-2

### Práctica (en la terminal): Mira la contabilidad del BNG simulado: gigawords y sesiones fantasma

Vas a levantar el servidor RADIUS y el BNG simulado del proyecto `politicas-bng-ejemplo`, cargarle tráfico a la sesión de Elena para que su contador dé la vuelta y cortar la luz de 40 casas sin que lleguen sus Stop. Necesitas el proyecto instalado como dice su `README.md`, con su entorno virtual activado, y tres terminales.

```
# Terminal 1: la base de Las Acacias y el servidor RADIUS (queda corriendo)
python -m radius_servidor init --borrar
python -m radius_servidor --auth 1812 --acct 1813
# Terminal 2: el BNG simulado, con avisos cada 20 segundos (queda corriendo)
python -m bng_simulado --nombre BNG-NORTE-1 --marca X --secreto secreto-norte-1 --coa 3799 --netconf 8302 --interim 20
# Terminal 3: la sesión de Elena, 5 GB de tráfico y un aviso ya
python -m bng_simulado.control sesion 48211
python -m bng_simulado.control trafico 48211 --gb 5
python -m bng_simulado.control interim
python -m radius_servidor sesiones --cliente 48211
# Terminal 3: se corta la luz en 40 casas y sus Stop no llegan
python -m bng_simulado.control cortar-luz --casas 40 --sin-stop
python -m radius_servidor fantasmas --intervalo 20
python -m radius_servidor fantasmas --intervalo 20 --cerrar
python -m radius_servidor quien-tenia --ip 100.64.12.37
python -m bng_simulado.control volver-luz
```

1. `sesion 48211` muestra la sesión de Elena (cliente 48211): su `Acct-Session-Id`, su línea `OLT-NORTE-1 xpon 0/5/3:1` y su dirección, `100.64.12.37`. `trafico` le suma 5 GB.
2. Después de `interim`, mira en la terminal 1 la línea del aviso de Elena y compárala con lo que muestra `sesiones`.
3. Después de cortar la luz, corre `fantasmas` enseguida y otra vez al cabo de un minuto.
4. Cierra las fantasmas, pregunta quién tenía la dirección de Elena y devuélveles la luz a las casas.

**Qué observar:** con 5 GB, el contador de bajada pasó de 4 294 967 295 bytes: el servidor lo informa como una vuelta de gigawords más los octets, y `sesiones` muestra unos 5 GB, no 0,8. Recién cortada la luz no hay fantasmas, porque no pasó ni un intervalo; al minuto (dos intervalos y medio de 20 segundos, el criterio del proyecto) aparecen las 40 sesiones sin avisos, y `--cerrar` las cierra. Es el silencio de la sección de las fantasmas, con un intervalo corto para no esperar media hora. La sección de este capítulo en el `README.md` del proyecto agrega más casos (un aviso sin gigawords, un aviso sin Start) y las soluciones `soluciones/cap09/linea_de_tiempo.py` y `contador_que_da_la_vuelta.py`.

## Retención y consultas: quién tenía esta dirección a esta hora

El historial de sesiones contesta una pregunta que llega por la vía legal: **«¿qué cliente tenía la dirección `100.64.12.37` el martes a las 21:47?»**. Los registros del **CGNAT** (*Carrier-Grade NAT*, traducción de direcciones de nivel de operador), que convierten una dirección pública y un puerto en la dirección compartida, son del BNG y están en el capítulo [«CGNAT» del curso BNG](https://aaramirez.github.io/bng/09-cgnat.html). Aquí empieza la segunda mitad de esa búsqueda: con la dirección compartida y la hora, encontrar la sesión.

La consulta es la de un intervalo que contiene un instante:

```
SELECT bng, acct_session_id, cuenta, inicio, fin, fin_estimado
FROM sesiones_historial
WHERE direccion = '100.64.12.37'
  AND inicio <= '2026-11-25T01:47:00Z'
  AND (fin IS NULL OR fin >= '2026-11-25T01:47:00Z');
```

Fíjate en la hora: el martes a las 21:47 en la zona horaria del operador (UTC−4 en este ejemplo) son las 01:47 del miércoles en **UTC** (*Coordinated Universal Time*, tiempo universal coordinado). La regla de oro de cualquier historial es **guardar todo en UTC y convertir solo al mostrar**. Un historial con horas locales se rompe dos veces al año en los países con cambio de horario, y una conversión olvidada lleva a la fila equivocada, que en un pedido judicial es una persona inocente.

*Diagrama: **La dirección `100.64.12.37` en una noche.** Una línea de tiempo de 18:00 a 02:00, hora local, con la hora UTC debajo. Tres barras en la misma fila, porque la dirección pasó por tres sesiones: la de la línea `0/5/3:1` hasta las 20:12, la de la línea `0/5/3:8` de 20:40 a 23:05 y otra vez la `0/5/3:1` desde las 23:30. Una línea vertical marca las 21:47 y cae sobre la segunda barra: esa es la respuesta. Abajo, el mismo dibujo con una barra cuyo fin es estimado (rayada): si la consulta cae en la zona rayada, la respuesta lleva la advertencia «fin estimado».* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/09-contabilidad-y-registros.html#09-diagrama-4))

Dos decisiones de diseño completan esta parte:

- **Cuánto se guarda.** El plazo lo fija la regulación de cada país. Lo habitual es **particionar** el historial por mes, para que borrar lo vencido sea tirar una partición entera y no un `DELETE` de millones de filas.
- **Quién consulta.** El historial tiene datos personales: qué línea, a qué hora, con qué dirección. Las consultas legales pasan por una pantalla aparte, con registro de quién preguntó qué; el [capítulo 14](https://aaramirez.github.io/automatizacion-del-bng/14-seguridad.html) trata esa auditoría.

## Entregar el consumo al BSS sin bloquear al servidor RADIUS

El último consumidor es el BSS. Hay planes con cuota, reportes de uso para el cliente y, en prepago, saldos que se descuentan. Facturar es tarea del [curso BSS](https://aaramirez.github.io/bss/temario.html); aquí solo importa **cómo se le entrega el dato** sin poner en riesgo lo demás.

La tentación es llamar a la **API** (*Application Programming Interface*, interfaz de programación) del BSS con cada aviso: cincuenta y seis llamadas por segundo por BNG a un sistema que no fue hecho para eso. El día que el BSS esté en mantenimiento, el receptor dejará de contestar y la contabilidad entera se atrasará.

La forma correcta tiene tres piezas:

1. **Agregar antes de entregar.** El procesador acumula, por cuenta y por día, la suma de diferencias de la sección anterior. Cincuenta mil sesiones generan millones de avisos al día, pero solo cincuenta mil filas de consumo diario.
2. **Una cola entre los dos.** Cada hora (o al cerrar el día), el procesador publica los totales en una **cola de mensajes** (*message queue*), y el BSS los lee a su ritmo. Si el BSS está caído, la cola espera; el servidor RADIUS ni se entera. Es el mismo patrón de la cola del servicio de órdenes, ahora en sentido contrario.
3. **Mensajes que se pueden repetir.** Cada mensaje lleva su llave (cuenta, día y versión) y el total del día, no un incremento. Si el BSS lo recibe dos veces, o si el procesador lo recalcula porque llegó un Stop tardío, el BSS reemplaza la cifra en lugar de sumarla.

Para prepago, donde el saldo puede vencer a media sesión, el camino es otro: el BSS no espera la contabilidad para cortar, sino que el servidor RADIUS da al abrir la sesión un tiempo o una cuota y el BNG la cierra solo al cumplirse, como se vio en el capítulo 08. La contabilidad confirma después lo que pasó.

> **Un caso real.** Un operador FTTH de la región calculaba el consumo mensual sumando todos los avisos intermedios de cada cliente, porque el primer informe se había hecho así «para probar». Durante meses nadie lo notó. Cuando el operador lanzó un plan con cuota, los primeros clientes recibieron avisos de «cuota agotada» al segundo día. La corrección fue doble: calcular por diferencias entre avisos y marcar como estimado todo consumo de sesiones cerradas por silencio. Desde entonces, cada cambio en el cálculo se prueba contra una semana de registros reales guardados en el diario crudo, que se puede volver a procesar entera.

> **En la práctica.** Cuando un cliente reclama «según ustedes no estoy conectado» o «me cobran un consumo que no hice», la tabla de sesiones y el historial son lo primero que mira soporte, y conviene saber leerlos. Una sesión marcada como cerrada por el servidor dice que el Stop no llegó: el fin es aproximado. Dos sesiones abiertas para la misma línea dicen que hay una fantasma, y que cualquier CoA puede ir al lugar equivocado hasta que se limpie. Y un consumo que cae justo cerca de 4,3 GB, o de un múltiplo, es la firma de un contador leído sin gigawords.

Las tres sesiones de Elena se cerraron en cuanto el procesador aprendió las reglas de este capítulo: la del reinicio, por el Accounting-On que el BNG ahora manda; la del paso al gemelo, por el Start nuevo de la misma línea. El CoA de la `OS-80455` llegó al BNG correcto al segundo intento. La idea con la que cierra este capítulo es la que ordena todo lo demás: **la contabilidad es un flujo de eventos que llega incompleto y desordenado; se guarda tal cual y se reconstruye con cuidado.**

### Pruébate

- **¿Por qué el receptor de contabilidad escribe el registro en el diario antes de contestar, y no al revés?**
  Respuesta: Porque la [RFC 2866](https://www.rfc-editor.org/rfc/rfc2866) prohíbe contestar si no se pudo registrar: con la respuesta, el BNG da el registro por entregado y lo borra, y si el servidor lo pierde después ya no lo tiene nadie.
- **¿Por qué no sirve el identificador del paquete RADIUS para reconocer un aviso repetido?**
  Respuesta: Porque al reintentar, el BNG puede actualizar `Acct-Delay-Time`, y entonces la norma le exige usar un identificador nuevo. El repetido se reconoce por el contenido: mismo BNG, misma sesión, mismo tipo y mismo tiempo de sesión.
- **¿Cuál es la llave de una sesión en la tabla de sesiones vivas y por qué no basta el `Acct-Session-Id`?**
  Respuesta: El par BNG y `Acct-Session-Id`, porque el identificador es único solo dentro de cada BNG y dos equipos pueden repetirlo.
- **Con 50 000 sesiones y avisos cada 900 segundos, ¿cuántos registros por segundo recibe el servidor, sin contar inicios y fines?**
  Respuesta: 50 000 ÷ 900 ≈ 56 registros por segundo.
- **¿Cuánto tarda en dar la vuelta un contador de 32 bits a 500 Mbps, y qué consecuencia tiene para calcular el consumo sin gigawords?**
  Respuesta: Unos 69 segundos (2³² × 8 ÷ 500 millones). Como el aviso llega cada 900 segundos, entre dos avisos hay muchas vueltas y es imposible reconstruirlas restando con módulo: hacen falta los gigawords.
- **Una sesión se cierra por silencio. ¿Qué hora de fin se guarda y por qué se marca?**
  Respuesta: La del último aviso recibido, marcada como estimada, porque entre ese aviso y el corte real hubo tiempo y tráfico que nadie registró.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es un número entero de 32 bits sin signo y por qué 2³² es 4 294 967 296?
   Pista: busca «entero sin signo 32 bits rango».
2. ¿Qué diferencia hay entre `NAS-Identifier` y `NAS-IP-Address`, y cuál conviene usar como llave cuando un BNG tiene varias direcciones?
   Pista: busca «NAS-Identifier NAS-IP-Address [RFC 2865](https://www.rfc-editor.org/rfc/rfc2865)».
3. ¿Qué es un registro de escritura anticipada (*write-ahead log*) y por qué lo usan las bases de datos para no perder datos en un corte de luz?
   Pista: busca «write-ahead logging».
4. ¿Qué es el formato de hora ISO 8601 y qué significa la «Z» al final de `2026-11-25T01:47:00Z`?
   Pista: busca «ISO 8601 UTC Zulu».
5. ¿Qué es el particionado de tablas en una base de datos como PostgreSQL y en qué se diferencia de un índice?
   Pista: busca «PostgreSQL table partitioning».

### Para saber más

- [RFC 2866: RADIUS Accounting (inglés)](https://www.rfc-editor.org/rfc/rfc2866) · norma
- [RFC 2869: RADIUS Extensions, con Acct-Interim-Interval y los gigawords (inglés)](https://www.rfc-editor.org/rfc/rfc2869) · norma
- [RADIUS a fondo, capítulo del curso BNG](https://aaramirez.github.io/bng/05-radius.html) · lectura
- [CGNAT y los registros para la justicia, capítulo del curso BNG](https://aaramirez.github.io/bng/09-cgnat.html) · lectura
- [AAA y RADIUS, capítulo 20 de Cómo funciona un telco](https://aaramirez.github.io/telco/20-aaa-y-radius.html) · lectura

---

# Plantillas y fuente de verdad: el BNG descrito en archivos

*La configuración de un BNG cambia pocas veces al año, y justamente por eso nadie se acuerda de cómo se hizo la última vez. Este capítulo describe los pools, los perfiles, el CGNAT y la redundancia de los BNG de Fibra Ejemplo en archivos de datos, genera con plantillas el texto de cada marca y guarda todo en un repositorio donde cada cambio tiene autor, motivo y revisión.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/automatizacion-del-bng/10-plantillas-y-fuente-de-verdad.html.

Noelia, la ingeniera de red dueña de la configuración de los BNG de Fibra Ejemplo, tiene que agregar un pool. Las Acacias entra en su segunda etapa: la urbanizadora suma manzanas nuevas junto al barrio, y planificación decidió darles su propio pool, separado del `100.64.12.0/22` de la primera. El cambio en sí es pequeño, unas pocas líneas. Lo difícil es todo lo demás: hay que escribirlo igual en `BNG-NORTE-1` y en `BNG-NORTE-2`, que están en espejo; hay que elegir un bloque que no pise a ningún otro; y la última vez que alguien tocó los pools fue hace once meses, a mano, por consola, y nadie anotó por qué el pool quedó con ese nombre.

Este capítulo empieza la parte 4 del curso: lo que cambia poco también se automatiza. La idea central es dejar de **escribir** configuración y empezar a **generarla**. Los datos (qué pools, qué perfiles, qué servidores) viven en archivos; unas plantillas, una por marca de BNG, los convierten en el texto que entiende cada equipo; y todo queda en un repositorio. Los capítulos siguientes llevan ese texto al equipo ([capítulo 11](https://aaramirez.github.io/automatizacion-del-bng/11-hablarle-al-bng.html)) y lo despliegan sin cortar a nadie ([capítulo 12](https://aaramirez.github.io/automatizacion-del-bng/12-desplegar-sin-cortar.html)).

> **Imagínalo así.** Piensa en la función de combinar correspondencia de un procesador de textos. Tienes una carta modelo con huecos («Estimada {nombre}, su plan {plan} cambia el {fecha}…») y una planilla con quinientas filas, una por cliente. Con un clic salen quinientas cartas, todas correctas y todas iguales en lo que deben ser iguales. Si te equivocaste en un nombre, no corriges la carta: corriges la fila y vuelves a combinar. Y si mañana el banco cambia el membrete, cambias el modelo una vez y las quinientas cartas salen con el membrete nuevo.

En la configuración del BNG, la planilla son los **datos**, la carta modelo es la **plantilla** (*template*) y cada carta es la configuración de un equipo.

## Qué entra en la configuración del BNG

El **BNG** (*Broadband Network Gateway*, puerta de enlace de banda ancha) es el equipo de la central que abre la sesión de cada casa, le pide permiso al servidor **RADIUS** (*Remote Authentication Dial-In User Service*, servicio de autenticación remota de usuarios), le da una dirección y le aplica la política de su plan. Todo lo que hace por cada cliente lo decide RADIUS en el momento; pero para poder hacerlo, el equipo necesita tener armado de antemano un escenario. Ese escenario es su configuración, y tiene seis piezas. Cada una está explicada a fondo en el [curso BNG](https://aaramirez.github.io/bng/temario.html); aquí interesa qué datos tiene cada una y cada cuánto cambian.

En la tabla aparecen tres siglas que vuelven en todo el capítulo: la **S-VLAN** (*Service VLAN*, VLAN de servicio), la etiqueta que la **OLT** (*Optical Line Terminal*, terminal de línea óptica) pone a todo el tráfico de un barrio; el **CGNAT** (*Carrier-Grade NAT*, traducción de direcciones de nivel de operador), que comparte direcciones públicas entre muchos clientes; y el **CoA** (*Change of Authorization*, cambio de autorización), el mensaje que cambia una sesión abierta.

| Pieza | Datos que la describen | En `BNG-NORTE-1` | Cambia… |
|---|---|---|---|
| Interfaces | puerto, descripción, S-VLAN | `lag-1`, con las S-VLAN 2001 (barrio antiguo) y 2010 (todo Las Acacias) | al sumar un barrio |
| Pools | nombre, tipo, bloque | `ACACIAS-CGN` (`100.64.12.0/22`) y las IP fijas, `FIJAS-NORTE` (`198.51.100.0/25`) | al crecer un barrio |
| Perfiles de velocidad | nombre, bajada y subida en kbps, si es de portal | `PLAN-200`, `PLAN-500`, `PLAN-1000` y `SUSPENDIDO` | al lanzar un plan |
| CGNAT | bloque público, puertos por cliente | `203.0.113.0/26`, 2048 puertos por cliente | una o dos veces al año |
| Servidores RADIUS | direcciones, puertos, intervalo de avisos, quién puede mandar CoA | `radius-1` y `radius-2`, avisos cada 900 s | casi nunca |
| Redundancia | el gemelo, el rol, la prioridad | principal, con prioridad 200; su gemelo es `BNG-NORTE-2` | casi nunca |

La tabla tiene una consecuencia práctica que conviene subrayar: **los nombres de los perfiles son un contrato**. A los BNG de la marca X, la de la central Norte, el servidor RADIUS no les manda «500 Mbps» sino el nombre `PLAN-500` (el [capítulo 04](https://aaramirez.github.io/automatizacion-del-bng/04-diccionarios-y-vsa.html) muestra el atributo), y el BNG busca un perfil con ese nombre. Si un día la configuración de `BNG-NORTE-2` tiene `PLAN500` sin el guion, nadie lo nota hasta que Elena pasa al gemelo durante una falla y su sesión queda sin perfil. Por eso la lista de perfiles es uno de los datos que más se cuida, y el [capítulo 12](https://aaramirez.github.io/automatizacion-del-bng/12-desplegar-sin-cortar.html) la prueba antes de cada despliegue.

*Diagrama: **Del dato a la configuración de cada BNG.** Tres columnas de izquierda a derecha. En la primera, las fuentes: los archivos de datos del repositorio (lo común a todos los BNG y lo de cada equipo, que se mezcla encima) y, punteado, el inventario del OSS, del que se pueden importar las interfaces y sus VLAN. En el medio, el generador: valida los datos, elige la plantilla según la marca del equipo (`marca_x.j2` o `marca_y.j2`) y produce el texto. A la derecha, tres configuraciones generadas: `BNG-NORTE-1` y `BNG-NORTE-2`, de la marca X, casi idénticas porque están en espejo, y `BNG-SUR-1`, de la marca Y, con otra sintaxis. Debajo, el aviso: la configuración es un resultado, nadie la edita a mano.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/10-plantillas-y-fuente-de-verdad.html#10-diagrama-1))

## La fuente de verdad: datos en archivos, configuración como resultado

Una **fuente de verdad** (*source of truth*) es el único lugar donde un dato es oficial. Si el pool de Las Acacias figura en tres lugares (la consola del BNG, una planilla de Noelia y un documento de diseño de hace dos años), en algún momento los tres van a decir cosas distintas, y nadie va a saber cuál vale. La regla de este capítulo es que cada dato de la configuración tiene **un solo lugar**, y que todo lo demás, empezando por la configuración que corre en el equipo, se deriva de ahí.

Para los BNG de Fibra Ejemplo, ese lugar es una carpeta de archivos **YAML** (*YAML Ain't Markup Language*, un formato de texto para datos que se lee casi como una lista escrita a mano): en el proyecto del curso, `config_bng/datos/`. Los datos se ordenan en dos **capas**, para no repetir nada. La primera, `comun.yaml`, tiene lo que comparten todos los BNG del operador:

```
# config_bng/datos/comun.yaml (un fragmento)
perfil:
  - nombre: PLAN-200
    bajada-kbps: 200000
    subida-kbps: 100000
  - nombre: PLAN-500
    bajada-kbps: 500000
    subida-kbps: 250000
  - nombre: SUSPENDIDO          # 1 Mbps y solo el portal de pago
    bajada-kbps: 1000
    subida-kbps: 1000
    portal: true
radius:
  interim: 900
  exigir-message-authenticator: true
  servidor:
    - {nombre: radius-1, direccion: 127.0.0.1, auth: 1812, acct: 1813, prioridad: 1}
    - {nombre: radius-2, direccion: 127.0.0.1, auth: 1822, acct: 1823, prioridad: 2}
  coa:
    cliente-permitido: [127.0.0.1]   # el servicio de órdenes, y nadie más
```

La segunda, un archivo por equipo, tiene lo propio de cada BNG:

```
# config_bng/datos/BNG-NORTE-1.yaml (un fragmento)
nombre: BNG-NORTE-1
marca: X
redundancia: {par: BNG-NORTE-2, rol: principal, prioridad: 200}
interfaz:
  - nombre: lag-1
    descripcion: hacia AGR-NORTE-1 (clientes)
    s-vlan: [2001, 2010]
pool:
  - {nombre: ACACIAS-CGN, tipo: cgnat, prefijo: 100.64.12.0/22, descripcion: Las Acacias}
  - {nombre: FIJAS-NORTE, tipo: fijas, prefijo: 198.51.100.0/25, descripcion: IP fijas}
cgnat:
  pool-publico: 203.0.113.0/26
```

El generador junta las dos capas: primero lo común y encima lo del equipo; un bloque se mezcla campo por campo, y una lista del equipo reemplaza entera a la común. `BNG-NORTE-2.yaml` es casi igual al de arriba: cambian el rol (respaldo), la prioridad (100, para que quede en espera) y el bloque público del CGNAT. Los pools son los mismos, porque un par en espejo tiene que poder atender los mismos barrios con las mismas direcciones. En el proyecto, todo apunta a `127.0.0.1` para que corra en tu computadora; en producción, esas direcciones serían las de la red de gestión.

### ¿Y el inventario?

En un operador más grande, parte de esos datos ya existe en otro sistema: el **OSS** (*Operations Support System*, sistema de soporte de operaciones) guarda el inventario de la red, con los barrios, sus VLAN y qué OLT cuelga de qué BNG. Llevar el inventario es tarea del [curso OSS](https://aaramirez.github.io/oss/temario.html). Lo que aquí importa es la regla del [capítulo 02](https://aaramirez.github.io/automatizacion-del-bng/02-el-recorrido-de-una-orden.html): cada dato tiene un solo dueño. Si las interfaces y sus VLAN ya viven en el OSS, el generador las **lee** de ahí (por su API o con una exportación diaria) en lugar de copiarlas a mano al YAML. Lo que el OSS no sabe, como los perfiles de velocidad o los parámetros de RADIUS, se queda en los archivos. Muchos operadores empiezan con todo en YAML y van moviendo datos al inventario a medida que el inventario se vuelve confiable.

## Plantillas con Jinja2: variables, bucles y una plantilla por marca

Con los datos en orden, falta la carta modelo. Para escribir plantillas de texto en Python, la biblioteca más usada es **Jinja2**, de código abierto, la misma que usan muchos sitios web para armar sus páginas y muchas herramientas de redes para armar configuraciones. Una plantilla de Jinja2 es el texto final con tres tipos de marcas:

- `{{ algo }}` es una **variable** (*variable*): se reemplaza por el dato. `{{ bng.nombre }}` se convierte en `BNG-NORTE-1`.
- `{% for … %}` y `{% if … %}` son **instrucciones** (*statements*): repiten un bloque por cada elemento de una lista o lo incluyen solo si se cumple una condición.
- `{{ dato | filtro }}` aplica un **filtro** (*filter*), una función que transforma el dato antes de escribirlo: unir una lista con comas (`join`), dar un valor por defecto (`default`), ordenar (`sort`) o uno propio, como el de la marca Y que se ve más abajo.

Este es un pedazo de `config_bng/plantillas/marca_x.j2`, la plantilla de `BNG-NORTE-1` y `BNG-NORTE-2`. Las marcas X, Y y Z son marcas ficticias de este curso, con una sintaxis inventada pero parecida a la de los equipos reales:

```
{%- for p in bng.pool %}
address-pool {{ p.nombre }}
  type {{ p.tipo }}
  prefix {{ p.prefijo }}
{%- if p.get("descripcion") %}
  description "{{ p.descripcion }}"
{%- endif %}
!
{%- endfor %}
{%- for p in bng.perfil %}
subscriber-profile {{ p.nombre }}
  rate-limit downstream {{ p["bajada-kbps"] }} upstream {{ p["subida-kbps"] }}
{%- if p.get("portal") %}
  http-redirect from-radius
  allow-only portal-pago dns
{%- endif %}
!
{%- endfor %}
```

Y esto es lo que produce para `BNG-NORTE-1` (un fragmento):

```
address-pool ACACIAS-CGN
  type cgnat
  prefix 100.64.12.0/22
  description "Las Acacias"
!
subscriber-profile PLAN-500
  rate-limit downstream 500000 upstream 250000
!
subscriber-profile SUSPENDIDO
  rate-limit downstream 1000 upstream 1000
  http-redirect from-radius
  allow-only portal-pago dns
!
```

Dos detalles de lectura. El guion de `{%-` le pide a Jinja2 que se coma el salto de línea de antes, para que las instrucciones no dejen renglones vacíos en el texto final. Y `p["bajada-kbps"]` se escribe entre corchetes porque el nombre tiene un guion, que Jinja2 confundiría con una resta.

### Una plantilla por marca

`BNG-SUR-1`, de la marca Y, atiende Los Pinos desde la central Sur. Su sintaxis es completamente distinta: una línea por objeto, con pares `clave=valor`, y las velocidades en megabits. Su plantilla, `marca_y.j2`, produce esto con los mismos perfiles:

```
qos-policy PLAN-200 down=200m up=100m
qos-policy PLAN-500 down=500m up=250m
qos-policy PLAN-1000 down=1000m up=500m
qos-policy SUSPENDIDO down=1m up=1m
acl SOLO-PORTAL permit=dns,portal-pago deny=any
```

En la marca Y, la sesión recibe sus velocidades desde RADIUS, como se vio en el capítulo 04; la plantilla del proyecto igual describe cada plan en su configuración, con los mismos datos, para que el equipo y RADIUS no digan cosas distintas. Lo importante es lo que **no** cambia entre marcas: los datos. `comun.yaml` dice una sola vez que `PLAN-500` es 500 000 kbps de bajada y 250 000 de subida, que es como lo pide el modelo de datos del curso, y cada plantilla lo traduce. La marca X lo escribe tal cual; la marca Y lo quiere en megas, y para eso la plantilla usa un filtro propio, `megas`, que divide entre mil y, si la cuenta no da exacta, deja los kilobits con una `k`. Es la misma idea de la capa de traducción de RADIUS del [capítulo 04](https://aaramirez.github.io/automatizacion-del-bng/04-diccionarios-y-vsa.html), aplicada a la configuración: el negocio habla de planes, y solo las plantillas conocen las marcas. El [curso Gestores de OLT](https://aaramirez.github.io/gestores-de-olt/09-plantillas-de-planes.html) usa el mismo patrón para los perfiles de las OLT.

Un detalle de oficio evita dolores de cabeza: hacer que una variable que falta sea un **error** y no un hueco vacío. Jinja2 lo permite con `StrictUndefined`, y el proyecto lo usa: si alguien escribe `{{ p.prefjo }}`, mal escrito, la plantilla falla al generar en lugar de producir un pool sin bloque que el BNG rechace a las tres de la mañana.

### Práctica (en la terminal): Genera la configuración de dos marcas con Jinja2

Vas a combinar unos datos en YAML con una plantilla de la marca X y otra de la marca Y, con un programa de Python que trae todo adentro. No necesitas el proyecto del curso, solo Python 3.11 o más nuevo y dos bibliotecas públicas.

```
# Windows
python -m pip install jinja2 pyyaml
python plantilla_bng.py

# macOS y Linux
python3 -m pip install jinja2 pyyaml
python3 plantilla_bng.py
```

Antes de correr el segundo comando, guarda este programa como `plantilla_bng.py`:

```
import yaml
from jinja2 import Environment, StrictUndefined

DATOS = """
nombre: BNG-NORTE-1
pool:
  - {nombre: ACACIAS-CGN, tipo: cgnat, prefijo: 100.64.12.0/22}
perfil:
  - {nombre: PLAN-200, bajada-kbps: 200000, subida-kbps: 100000}
  - {nombre: PLAN-500, bajada-kbps: 500000, subida-kbps: 250000}
"""

MARCA_X = """\
# {{ bng.nombre }} - marca X - generado, no editar a mano
{% for p in bng.pool %}
address-pool {{ p.nombre }}
  type {{ p.tipo }}
  prefix {{ p.prefijo }}
{% endfor %}
{% for p in bng.perfil %}
subscriber-profile {{ p.nombre }}
  rate-limit downstream {{ p["bajada-kbps"] }} upstream {{ p["subida-kbps"] }}
{% endfor %}"""

MARCA_Y = """\
## {{ bng.nombre }} (marca Y) -- generado, no editar a mano
{% for p in bng.pool %}
ip-pool {{ p.nombre }} kind={{ p.tipo }} net={{ p.prefijo }}
{% endfor %}
{% for p in bng.perfil %}
qos-policy {{ p.nombre }} down={{ p["bajada-kbps"] | megas }} up={{ p["subida-kbps"] | megas }}
{% endfor %}"""

def megas(kbps):
    return f"{kbps // 1000}m" if kbps % 1000 == 0 else f"{kbps}k"

entorno = Environment(trim_blocks=True, lstrip_blocks=True, undefined=StrictUndefined)
entorno.filters["megas"] = megas
datos = yaml.safe_load(DATOS)
for plantilla in (MARCA_X, MARCA_Y):
    print(entorno.from_string(plantilla).render(bng=datos))
```

1. Corre el programa y compara las dos salidas: los mismos datos, dos sintaxis.
2. Agrega a `pool` una línea `- {nombre: ACACIAS-2-CGN, tipo: cgnat, prefijo: 100.64.16.0/22}` y vuelve a correrlo.
3. Cambia `bajada-kbps` de `PLAN-500` a 600500 y mira la línea de la marca Y.
4. Escribe mal una variable de la plantilla X (por ejemplo, `p.prefjo`) y corre otra vez.

**Qué observar:** el pool nuevo aparece en las dos marcas sin que hayas escrito una sola línea de configuración. Con 600 500 kbps, la marca X escribe el número tal cual y la marca Y, que no puede expresarlo en megas exactos, escribe `600500k`: la conversión vive en la plantilla, no en los datos. Con la variable mal escrita, el programa se detiene con un error `UndefinedError` en lugar de generar un pool sin bloque: eso es `StrictUndefined` trabajando a tu favor.

## Ansible: una herramienta que junta datos, plantillas y equipos

Lo que hace el programa de la práctica (leer datos, aplicar una plantilla, producir un archivo) es tan común que existen herramientas enteras para eso. La más conocida en redes es **Ansible**, de código abierto, que se describe como una herramienta de automatización «sin agente»: no hay que instalarle nada al equipo, porque Ansible se conecta a él desde afuera por **SSH** (*Secure Shell*, intérprete de comandos seguro) o por **NETCONF** (*Network Configuration Protocol*, protocolo de configuración de red), que es el tema del capítulo siguiente. Aquí aparece como ejemplo público del mercado; hay otras con ideas parecidas, como SaltStack o Nornir, esta última una biblioteca de Python.

Ansible organiza el mismo trabajo con otros nombres:

- El **inventario** (*inventory*): la lista de equipos y sus grupos (`bng_norte`, `bng_sur`, `marca_x`).
- Las **variables por grupo y por equipo** (`group_vars/` y `host_vars/`): las mismas capas de datos de la sección anterior, en YAML.
- El **libro de jugadas** (*playbook*): una lista de tareas que se corre contra un grupo de equipos. Una de ellas usa el módulo `template`, que aplica una plantilla de Jinja2 y deja el resultado en un archivo.
- Los **módulos de red**, como `netconf_config`, que llevan ese resultado al equipo.

Un libro de jugadas mínimo para generar las configuraciones de los BNG de la marca X se ve así:

```
- name: Generar la configuración de los BNG de la marca X
  hosts: marca_x
  gather_facts: false
  tasks:
    - name: Aplicar la plantilla con los datos de cada equipo
      ansible.builtin.template:
        src: plantillas/marca_x.j2
        dest: "generado/{{ inventory_hostname }}.cfg"
      delegate_to: localhost
```

La ventaja de Ansible es que ya trae resuelto lo aburrido: el inventario, las conexiones a muchos equipos a la vez, los reintentos y un formato que muchos ingenieros de red ya conocen. El costo es que la lógica compleja (validar que dos pools no se pisen, comparar contra lo que corre en el equipo, decidir el orden de un despliegue) termina escrita en YAML, que no fue hecho para programar. En el proyecto del curso, el paquete `config_bng` hace lo mismo en Python puro, para que se vea cada paso por dentro; en un operador real, las dos opciones son razonables y muchas veces conviven.

## El repositorio: cada cambio con autor, motivo y revisión

Los datos y las plantillas viven en un **repositorio** (*repository*) de **Git**, el sistema de control de versiones que usa casi todo el software del mundo. Git guarda cada cambio como un **commit** (una confirmación con fecha, autor y mensaje) y permite ver exactamente qué cambió entre dos versiones. Para la configuración de los BNG, eso resuelve de un golpe las tres preguntas que nadie podía contestar el día del pool de hace once meses: **quién** cambió, **qué** cambió y **por qué**.

El camino de un cambio en Fibra Ejemplo es siempre el mismo:

1. Noelia crea una **rama** (*branch*), una copia de trabajo aparte, y cambia los datos: agrega el pool `ACACIAS-2-CGN` en `BNG-NORTE-1.yaml` y en `BNG-NORTE-2.yaml`.
2. Abre una **solicitud de cambio** (*pull request* o *merge request*): un pedido para que su rama se sume a la principal, con un texto que explica el motivo («segunda etapa de Las Acacias: manzanas nuevas con pool propio»).
3. La integración continua genera las configuraciones de **todos** los BNG con los datos nuevos y publica en la solicitud el **diff** (diferencia línea por línea) del texto generado, no solo el de los datos.
4. Otra persona revisa. Un archivo de dueños (`CODEOWNERS` en GitHub y GitLab) puede exigir que cualquier cambio en `config_bng/` lo apruebe alguien del equipo de red, y que un cambio en `radius` lo apruebe también Ramiro, el dueño del servidor RADIUS.
5. Con la aprobación, el cambio se suma a la rama principal. Ese momento **no** cambia ningún BNG todavía: el despliegue es un paso aparte, el del [capítulo 12](https://aaramirez.github.io/automatizacion-del-bng/12-desplegar-sin-cortar.html).

*Diagrama: **Un cambio de configuración, del archivo a la aprobación.** Cuatro participantes: Noelia, el repositorio, la integración continua y quien revisa; el tiempo corre hacia abajo. ① Noelia sube su rama con el pool nuevo en dos archivos de datos. ② Abre la solicitud de cambio con el motivo. ③ El repositorio avisa a la integración continua, que ④ genera las configuraciones de todos los BNG con los datos nuevos y ⑤ publica en la solicitud el diff del texto generado: 5 líneas nuevas en `BNG-NORTE-1`, las mismas 5 en `BNG-NORTE-2` y ninguna en `BNG-SUR-1`. ⑥ Quien revisa lee el diff generado y aprueba. ⑦ El cambio entra a la rama principal. Abajo, la nota: hasta aquí ningún BNG cambió.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/10-plantillas-y-fuente-de-verdad.html#10-diagrama-2))

El paso 3 es el que más vale. Revisar solo el diff de los datos («se agregó un pool») es fácil de aprobar y difícil de entender; revisar el diff de la configuración generada («estas cinco líneas van a entrar en estos dos equipos, y en ningún otro») muestra el efecto real. Si un cambio de datos que parecía inocente produce cien líneas distintas en `BNG-SUR-1`, es que algo está mal, y se ve antes de tocar nada.

Pruébalo con el pool de la segunda etapa.

> **Laboratorio interactivo: Renderiza y mira el diff**
>
> Agrega en los datos el pool de la segunda etapa de Las Acacias: elige el bloque y el nombre, y aprieta «Agregar el pool nuevo». Mira la configuración resultante de `BNG-NORTE-1` y `BNG-NORTE-2` con las líneas que entran en verde y las que salen en rojo. Prueba también cambiar el intervalo de avisos de RADIUS y fíjate cuántas líneas cambian en cada equipo y por qué. Algunos bloques que puedes elegir tienen trampa.
>
> Es la plantilla de la marca X del proyecto del curso, con los datos de `config_bng/datos/`. En verde, lo que entra; tachado en rojo, lo que sale; el resto no se toca. `BNG-NORTE-1` anuncia al core el bloque `100.64.0.0/16`; `CENTRO-CGN` usa `100.64.20.0/24` y las IP fijas, `198.51.100.0/25`.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/10-plantillas-y-fuente-de-verdad.html#10-lab-1

### Práctica (en la terminal): Renderiza y compara con el proyecto del curso

Vas a usar el paquete `config_bng` del proyecto `politicas-bng-ejemplo` para generar la configuración de los BNG a partir de sus datos, cambiar un dato y ver la diferencia contra lo que tiene el BNG simulado. Necesitas el proyecto instalado como dice su `README.md`, con el entorno virtual activado, y el BNG simulado corriendo en otra terminal para el último comando.

```
# Terminal 1: el BNG simulado (queda corriendo)
python -m bng_simulado --nombre BNG-NORTE-1 --marca X --secreto secreto-norte-1 --coa 3799 --netconf 8302
# Terminal 2: generar, validar y comparar
python -m config_bng render --bng BNG-NORTE-1
python -m config_bng render --bng BNG-SUR-1
python -m config_bng validar
python -m config_bng diff --bng BNG-NORTE-1
```

1. Compara las configuraciones generadas de `BNG-NORTE-1` (marca X) y `BNG-SUR-1` (marca Y): busca el perfil `PLAN-500` en las dos.
2. Abre `config_bng/datos/BNG-NORTE-1.yaml` y agrega a la lista `pool` el de la segunda etapa: `- {nombre: ACACIAS-2-CGN, tipo: cgnat, prefijo: 100.64.16.0/22, descripcion: Las Acacias 2}`.
3. Vuelve a correr `validar` y, después, `diff`, que compara lo que generan los datos con la configuración que tiene el BNG simulado.
4. Abre `config_bng/plantillas/marca_y.j2` y busca dónde se usa el filtro `megas`.

**Qué observar:** el mismo perfil sale como `rate-limit downstream 500000 upstream 250000` en la marca X y como `down=500m up=250m` en la Y. Después del cambio, `validar` sigue diciendo «válido» y `diff` muestra solo las cinco líneas del pool nuevo, con el signo `+` delante: es exactamente lo que se aplicaría al equipo. Si en lugar de `100.64.16.0/22` escribes `100.64.14.0/23`, `validar` lo rechaza porque se pisa con `ACACIAS-CGN`. Antes de seguir, deja el archivo como estaba.

## Lo que no va en la plantilla: secretos y datos de cada cliente

Dos clases de datos no entran nunca en la plantilla ni en los archivos del repositorio, por razones distintas.

**Los secretos.** La configuración de un BNG lleva el secreto compartido con RADIUS, uno distinto por equipo (`secreto-norte-1`, `secreto-norte-2`, en el código de ejemplo), y quizá claves de acceso o certificados. Un repositorio se copia en la computadora de cada persona que trabaja en él, queda en el historial para siempre y suele terminar en más lugares de los que uno cree. Por eso el valor vive en una **bóveda de secretos** (*secrets vault*), un servicio que guarda claves cifradas y registra quién las lee; HashiCorp Vault y los servicios equivalentes de las nubes públicas son ejemplos del mercado. La plantilla no escribe el secreto sino una **referencia** a él: en la marca X, `key <boveda:radius/BNG-NORTE-1>`. El valor se busca en la bóveda en el último momento, al aplicar la configuración al equipo, y nunca aparece en el texto que se revisa. El proyecto agrega una defensa más: `validar` rechaza cualquier dato cuyo nombre parezca de un secreto (`secret`, `clave`, `password`). Cómo se rotan esos secretos es tema del [capítulo 14](https://aaramirez.github.io/automatizacion-del-bng/14-seguridad.html).

**Los datos de cada cliente.** La configuración del BNG no tiene ni a Elena ni a Carmen. No tiene sus planes, ni sus direcciones fijas, ni su estado de cuenta: el pool `FIJAS-NORTE` dice de qué bloque salen las IP fijas, pero cuál es de quién lo manda RADIUS en cada sesión. Todo eso vive en la base de suscriptores y llega a la sesión por RADIUS y por CoA, como en toda la parte 3 del curso. Si alguna vez se ve la tentación de poner un cliente en la plantilla («a esta casa dale 1 Gbps fijo»), es la señal de que el dato va en el otro sistema. La frontera es la del [capítulo 01](https://aaramirez.github.io/automatizacion-del-bng/01-lo-que-cambia-y-lo-que-no.html): lo que cambia por cliente se decide en RADIUS; la plantilla describe el escenario donde ocurren todas las sesiones.

*Diagrama: **Dónde vive cada dato.** Cuatro columnas: la plantilla (cómo escribe cada marca), los datos del repositorio (qué pools, perfiles y servidores hay), la bóveda de secretos (los secretos compartidos con RADIUS) y la base de suscriptores (el plan, el estado y la IP fija de cada cliente). Cada fila es un dato de ejemplo con una marca en la columna que le corresponde: la sintaxis `rate-limit downstream` y la referencia `<boveda:radius/BNG-NORTE-1>` en la plantilla; «`PLAN-500` = 500 000/250 000 kbps» y el pool `100.64.12.0/22` en los datos; `secreto-norte-1` en la bóveda; «Elena tiene `PLAN-500`» en la base de suscriptores. Abajo, cada columna dice quién la cambia y cada cuánto.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/10-plantillas-y-fuente-de-verdad.html#10-diagrama-3))

Ahora mira el otro lado del contrato: un solo dato, dos marcas.

> **Laboratorio interactivo: Una plantilla, dos marcas**
>
> Cambia la bajada y la subida del perfil `PLAN-500` en los datos y mira, lado a lado, la configuración que generan la plantilla de la marca X para `BNG-NORTE-1` y la de la marca Y para `BNG-SUR-1`. Las líneas que cambian se marcan. Fíjate en las unidades que pide cada marca, en lo que pasa con un valor que no da megas exactos y en lo que hace el modelo con uno que no acepta.
>
> Las plantillas son las del proyecto del curso: la marca X escribe los kbps tal cual; la marca Y usa el filtro `megas`, que divide entre mil y, si no da exacto, deja los kbps con una `k`. Antes de las dos, `validar` revisa los datos contra el modelo YANG, que acepta de 64 a 10 000 000 kbps. Las marcas son ficticias.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/10-plantillas-y-fuente-de-verdad.html#10-lab-2

> **Un caso real.** Un operador FTTH de la región tenía cuatro BNG y una costumbre: cuando había que cambiar algo, el ingeniero de turno copiaba la configuración del equipo que «estaba mejor» y la adaptaba a mano para los demás. Con los años, los cuatro equipos terminaron con diferencias que nadie podía explicar: un perfil con la subida distinta, un servidor RADIUS que solo uno conocía, un pool encadenado en dos y no en los otros. El día que uno falló y sus clientes pasaron al gemelo, parte de ellos quedó sin perfil. El operador pasó a describir los BNG en datos y plantillas, empezando por algo modesto: generar la configuración y compararla con la que corría, sin aplicar nada. La primera comparación encontró más de cuarenta diferencias; corregirlas llevó un mes, y desde entonces ninguna configuración se escribe a mano.

> **En la práctica.** Cuando alguien de otra área pregunta «¿qué velocidad tiene el plan de 500 en el BNG?», la respuesta ya no está en la consola de un equipo sino en un archivo que se puede leer en el navegador del repositorio, con la historia completa de cada cambio. Eso sirve para cosas muy concretas: finanzas puede confirmar que el perfil coincide con lo que se vende, atención puede ver desde cuándo un plan tiene cierta subida y auditoría puede revisar quién aprobó cada cambio. Para Noelia, el pool de la segunda etapa dejó de ser una tarde de consola: fue una solicitud con dos archivos cambiados, un diff generado de cinco líneas por equipo y una revisión de diez minutos.

La idea con la que cierra este capítulo es el giro de toda la parte 4: **la configuración no se escribe, se genera; se cambian los datos y la plantilla produce el texto de cada equipo.**

### Pruébate

- **¿Qué es la fuente de verdad de la configuración de un BNG y qué lugar ocupa la configuración que corre en el equipo?**
  Respuesta: Es el único lugar donde cada dato es oficial: aquí, los archivos de datos del repositorio (o el inventario, para lo que ya vive ahí). La configuración del equipo es un resultado que se deriva de esos datos, no un lugar donde se cambian cosas.
- **¿Por qué los nombres de los perfiles de velocidad son un contrato entre la configuración y RADIUS?**
  Respuesta: Porque a los BNG de la marca X RADIUS les manda el nombre, por ejemplo `PLAN-500`, y el BNG busca un perfil con ese nombre exacto. Si en algún BNG falta o está mal escrito, las sesiones que lleguen ahí quedan sin perfil.
- **En una plantilla de Jinja2, ¿qué diferencia hay entre `{{ … }}` y `{% … %}`?**
  Respuesta: `{{ … }}` escribe el valor de una variable (o de una expresión con filtros); `{% … %}` es una instrucción, como un bucle o una condición, que controla qué partes del texto se generan.
- **¿Por qué conviene que la conversión de kbps a megas esté en la plantilla de la marca Y y no en los datos?**
  Respuesta: Porque los datos son los mismos para todas las marcas y cada plantilla conoce las unidades de su equipo. Así un mismo dato sirve para la marca X, que pide kbps, y para la Y, que pide megas.
- **Al revisar un cambio, ¿por qué se mira el diff de la configuración generada y no solo el de los datos?**
  Respuesta: Porque muestra el efecto real: qué líneas van a entrar en qué equipos. Un cambio de datos que parece pequeño puede producir diferencias inesperadas en otro BNG, y eso solo se ve en el texto generado.
- **¿Qué escribe la plantilla donde va el secreto RADIUS de un BNG, y cuándo se busca el valor?**
  Respuesta: Una referencia a la bóveda, como `<boveda:radius/BNG-NORTE-1>`. El valor se busca en la bóveda en el momento de aplicar la configuración al equipo, y no aparece en el texto que se revisa.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué reglas de sangría y de comillas tiene YAML, y por qué el valor `no` puede convertirse en un falso sin que lo pidas?
   Pista: busca «YAML Norway problem».
2. ¿Qué es la inyección de plantillas del lado del servidor y por qué no se le debe dar a un usuario la posibilidad de escribir una plantilla de Jinja2?
   Pista: busca «server-side template injection Jinja2».
3. ¿Qué diferencia hay entre un enfoque «declarativo» y uno «imperativo» en la automatización de redes?
   Pista: busca «infraestructura como código declarativa imperativa».
4. ¿Qué es NetBox y cómo se usa como fuente de verdad de una red?
   Pista: busca «NetBox source of truth».
5. ¿Cómo calcula Git las diferencias entre dos versiones de un archivo, y qué es el algoritmo de Myers?
   Pista: busca «git diff Myers algorithm».

### Para saber más

- [Documentación de plantillas de Jinja2 (inglés)](https://jinja.palletsprojects.com/en/stable/templates/) · referencia
- [El módulo template de Ansible (inglés)](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/template_module.html) · referencia
- [Automatización de red, capítulo 30 de Cómo funciona un telco](https://aaramirez.github.io/telco/30-automatizacion-de-red.html) · lectura
- [Plantillas de planes, capítulo del curso Gestores de OLT](https://aaramirez.github.io/gestores-de-olt/09-plantillas-de-planes.html) · lectura
- [Asignación de direcciones: pools, IP fija e IPv6, capítulo del curso BNG](https://aaramirez.github.io/bng/07-asignacion-de-ip.html) · lectura

---

# Hablarle al BNG: consola, NETCONF y YANG, y gNMI

*La configuración ya se genera desde datos y plantillas; falta llevarla al equipo. Este capítulo recorre las tres puertas de un BNG: la consola manejada por un programa, que funciona hasta que cambia la versión; NETCONF con su modelo YANG, que valida antes de tocar y deshace solo lo que nadie confirma; y gNMI, que escribe por el mismo canal por el que mide.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/automatizacion-del-bng/11-hablarle-al-bng.html.

Son las 2:10 de un martes y Noelia tiene abierta la ventana de mantenimiento. El cambio de esta noche está aprobado desde el viernes: la segunda etapa de Las Acacias, con su pool nuevo, generada y revisada como en el [capítulo 10](https://aaramirez.github.io/automatizacion-del-bng/10-plantillas-y-fuente-de-verdad.html). Empieza por `BNG-NORTE-2`, el gemelo en espera. Además del pool, el cambio ajusta la lista de acceso de la red de gestión, la que dice desde qué direcciones se puede entrar al equipo. Si esa lista queda mal, la conexión de Noelia con el BNG se corta en el mismo instante en que el cambio se aplica, y para arreglarlo habría que ir a la central Norte con un cable de consola.

No va a hacer falta. Noelia no pega comandos: manda una transacción que el equipo valida antes de aplicar y que, si ella no la confirma en dos minutos, se deshace sola. Este capítulo explica las formas de hablarle a un BNG, de la más frágil a la más segura, y por qué la red de seguridad de esa noche existe.

> **Imagínalo así.** Piensa en un cerrajero que cambia la cerradura de la puerta de un edificio de noche, con los vecinos adentro. El cerrajero prudente no tira la cerradura vieja: la deja colgada al lado, con un mecanismo de reloj. Instala la nueva y sale a probar su llave. Si en diez minutos no vuelve a apretar el botón de «la nueva funciona», el reloj vuelve a poner la cerradura vieja, y los vecinos pueden salir aunque el cerrajero se haya quedado afuera con una llave que no abre. Lo peor que puede pasar es perder diez minutos, nunca dejar el edificio cerrado.

## La consola por programa: funciona, pero se rompe con cada versión

La forma más antigua de configurar un **BNG** (*Broadband Network Gateway*, puerta de enlace de banda ancha) desde un programa es la misma que usa una persona: abrir la **consola** (*command-line interface*, la interfaz de comandos del equipo) por **SSH** (*Secure Shell*, intérprete de comandos seguro), escribir comandos y leer lo que el equipo contesta. Hay bibliotecas públicas de Python que lo hacen cómodo, como **Netmiko**, que sabe cómo es el indicador de comandos de cientos de modelos y cuándo esperar a que el equipo termine de responder.

Funciona, y en muchos operadores es la única puerta para ciertos cambios. Pero tiene tres problemas que crecen con la cantidad de equipos:

- **El texto está hecho para personas.** El equipo contesta con tablas alineadas con espacios y mensajes en prosa. El programa los lee con expresiones regulares, y cada versión nueva de software que mueve una columna o cambia una palabra rompe el programa en silencio. El [curso Gestores de OLT](https://aaramirez.github.io/gestores-de-olt/03-consola-y-screen-scraping.html) dedica un capítulo entero a ese oficio, que allí se llama *screen scraping*.
- **Cada línea se aplica al llegar.** Si el cambio tiene diez líneas y la séptima falla, las seis primeras ya están en el equipo. No hay «todo o nada»: el programa tiene que saber deshacer a mano lo que alcanzó a entrar.
- **No hay red de seguridad.** Si la quinta línea corta el acceso de gestión, las cinco siguientes nunca llegan, y nada vuelve atrás solo.

Algunos fabricantes agregan sobre la consola un modo de **configuración por lotes** (*batch*) o un `commit` propio, que alivia el segundo problema. Pero sigue siendo texto, propio de cada marca, sin un modelo que diga qué es válido antes de mandarlo.

## NETCONF: candidato, validar, confirmar y el commit que se deshace solo

**NETCONF** (*Network Configuration Protocol*, protocolo de configuración de red), definido en la **[RFC 6241](https://www.rfc-editor.org/rfc/rfc6241)**, cambia la consola por mensajes con estructura. El capítulo [«NETCONF, YANG y APIs» del curso Gestores de OLT](https://aaramirez.github.io/gestores-de-olt/05-netconf-yang-y-apis.html) lo explica completo con una OLT; aquí va el resumen, en tres ideas, y después lo que más importa para un BNG.

1. **Mensajes XML sobre SSH.** El programa abre SSH, pide el subsistema `netconf` (el puerto asignado es el 830, por la [RFC 6242](https://www.rfc-editor.org/rfc/rfc6242)) y desde ahí todo son **RPC** (*Remote Procedure Call*, llamada a procedimiento remoto) en **XML** (*Extensible Markup Language*, lenguaje de marcado extensible): el programa manda un `<rpc>` con una operación y el equipo contesta con un `<rpc-reply>` que trae `<ok/>`, los datos pedidos o un `<rpc-error>` que dice exactamente qué dato falló.
2. **Almacenes separados.** El equipo tiene `running`, la configuración que usa ahora, y, si lo anuncia, `candidate`, un **borrador** donde se escribe sin que nada cambie. Las operaciones son pocas: `get-config` para leer, `edit-config` para escribir en un almacén, `validate` para revisar el borrador, `commit` para pasarlo a `running` de una vez, `discard-changes` para tirarlo y `lock` para que nadie más escriba mientras tanto.
3. **Transacción.** Todo lo que está en el borrador entra junto en el `commit`, o no entra nada. Si el pool nuevo está bien pero la lista de acceso tiene un error, el `commit` falla y el pool tampoco llega a `running`.

### El commit confirmado

Lo que la consola no tiene, y lo que salvó la noche de Noelia, es el **commit confirmado** (*confirmed commit*), definido en la sección 8.4 de la [RFC 6241](https://www.rfc-editor.org/rfc/rfc6241). Funciona como el reloj del cerrajero:

1. El programa manda `<commit>` con dos parámetros: `<confirmed/>` y `<confirm-timeout>` con los segundos de plazo. Si no dice plazo, la norma fija 600 segundos, diez minutos.
2. El equipo aplica el borrador a `running` **de verdad**: el cambio está activo y se puede probar. Pero guarda la configuración anterior y arranca el reloj.
3. El programa verifica lo que le importa: que sigue pudiendo conectarse, que las sesiones no cayeron, que **RADIUS** (*Remote Authentication Dial-In User Service*, servicio de autenticación remota de usuarios), el servidor que autoriza cada sesión, contesta.
4. Si todo está bien, manda un segundo `<commit>`, esta vez normal, **antes de que venza el plazo**. Ese es el botón de «la nueva funciona»: el cambio queda firme.
5. Si el plazo vence sin confirmación, o si la sesión NETCONF se cierra por cualquier motivo antes de confirmar, el equipo **vuelve solo** a la configuración anterior.

Hay dos detalles finos. El primero es el parámetro `<persist>`: con él, la confirmación pendiente sobrevive al cierre de la sesión y se puede confirmar desde otra conexión, presentando el mismo identificador. Sin él, cortar la conexión deshace el cambio al instante. El segundo es `<cancel-commit>`, que deshace el cambio pendiente sin esperar al reloj, para cuando la verificación del paso 3 sale mal y no hace falta esperar.

*Diagrama: **Un cambio con commit confirmado en `BNG-NORTE-2`.** Dos participantes: el programa de despliegue, que usa la biblioteca ncclient, y `BNG-NORTE-2`; el tiempo corre hacia abajo. En el saludo (①), el BNG anuncia sus capacidades: `candidate`, `validate` y `confirmed-commit:1.1`. En el trabajo (② a ④), el programa bloquea el borrador, escribe el pool nuevo y la lista de acceso con `edit-config` y pide `validate`; cada paso vuelve con `<ok/>`. En la prueba (⑤ y ⑥), manda el commit confirmado con 120 segundos de plazo, el BNG aplica el cambio y arranca su reloj, y el programa verifica sesiones y RADIUS. En el cierre (⑦ y ⑧), confirma con un `commit` normal y libera el bloqueo. A la derecha, en naranja, el otro camino: si la conexión se corta entre ⑤ y ⑦, el BNG vuelve solo a la configuración anterior.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/11-hablarle-al-bng.html#11-diagrama-1))

Fíjate en lo que cambia para el diseño del programa de despliegue. La verificación del paso ⑥ ya no es opcional: es lo que decide si se confirma. Y el plazo tiene que ser lo bastante largo para verificar con calma, pero no tanto que, si algo sale mal, el equipo pase diez minutos con una configuración rota. Fibra Ejemplo usa 120 segundos para los BNG.

> **Laboratorio interactivo: Transacción con red de seguridad**
>
> Elige el cambio (subir el perfil `PLAN-500` o tocar la lista de acceso de gestión) y el plazo de confirmación, y recorre la transacción paso a paso: conectar, editar el borrador, commit confirmado. Después corta la conexión antes de confirmar y mira cómo el BNG vuelve solo a la configuración anterior. Prueba también con `persist` y con un commit normal, sin red de seguridad, y compara.
>
> El BNG es `BNG-NORTE-2`, simulado en la página. El reloj del BNG corre solo, diez veces más rápido que el real; también puedes adelantarlo.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/11-hablarle-al-bng.html#11-lab-1

### Práctica (en la terminal): Encuentra el commit confirmado en el modelo de NETCONF

El propio protocolo NETCONF tiene un modelo YANG publicado, `ietf-netconf`, donde están sus operaciones y sus parámetros. Vas a descargarlo del repositorio público de modelos y buscar el commit confirmado. Solo se lee un archivo público.

```
# Windows (PowerShell)
curl.exe -s -o ietf-netconf.yang https://raw.githubusercontent.com/YangModels/yang/main/standard/ietf/RFC/ietf-netconf@2011-06-01.yang
Select-String -Path ietf-netconf.yang -Pattern "feature confirmed-commit" -Context 0,8
Select-String -Path ietf-netconf.yang -Pattern "leaf confirm-timeout" -Context 0,12
Select-String -Path ietf-netconf.yang -Pattern "rpc cancel-commit" -Context 0,6

# macOS y Linux
curl -s -o ietf-netconf.yang https://raw.githubusercontent.com/YangModels/yang/main/standard/ietf/RFC/ietf-netconf@2011-06-01.yang
grep -A8 "feature confirmed-commit" ietf-netconf.yang
grep -A12 "leaf confirm-timeout" ietf-netconf.yang
grep -A6 "rpc cancel-commit" ietf-netconf.yang
```

1. En la primera salida, mira de qué otra capacidad depende `confirmed-commit` (la línea `if-feature`).
2. En la segunda, anota el tipo, las unidades, el rango y el valor por defecto de `confirm-timeout`.
3. En la tercera, lee para qué sirve `cancel-commit` y qué parámetro opcional lleva.

**Qué observar:** el commit confirmado depende de `candidate`: sin borrador no hay nada que aplicar a prueba. `confirm-timeout` es un `uint32` en segundos, con rango desde 1 y un valor por defecto de 600, los diez minutos de la norma. Es un buen primer contacto con YANG: el modelo dice, en un formato que una máquina puede leer, exactamente qué acepta el protocolo y con qué límites, que es lo que la próxima sección aplica a la configuración del BNG. Al terminar, puedes borrar el archivo descargado.

## YANG: el modelo que dice qué se puede configurar

Si NETCONF es la ventanilla, **YANG** (*Yet Another Next Generation*, «otra nueva generación más»), definido en la **[RFC 7950](https://www.rfc-editor.org/rfc/rfc7950)**, es el formulario. Es un lenguaje para describir el árbol de configuración de un equipo: qué contenedores hay, qué listas, qué hojas, de qué tipo es cada una y qué reglas cumplen. El [curso Gestores de OLT](https://aaramirez.github.io/gestores-de-olt/05-netconf-yang-y-apis.html) explica sus piezas (`container`, `list`, `leaf`, `typedef`) con el modelo de una OLT; aquí se ve lo que aporta en un BNG.

Este es un pedazo del modelo YANG del proyecto del curso, `config_bng/yang/ejemplo-bng.yang`. Es un modelo propio y simplificado, ni de OpenConfig ni de un fabricante, pero escrito con las mismas reglas de la [RFC 7950](https://www.rfc-editor.org/rfc/rfc7950):

```
module ejemplo-bng {
  yang-version 1.1;
  namespace "urn:ejemplo:automatizacion-del-bng:bng";
  prefix ebng;

  typedef nombre-corto {
    type string {
      length "1..32";
      pattern "[A-Z0-9][A-Z0-9-]*";
    }
  }
  typedef kbps {
    type uint32 { range "64..10000000"; }
    units "kbit/s";
  }
  container bng {
    list perfil {
      key nombre;
      leaf nombre      { type nombre-corto; }
      leaf bajada-kbps { type kbps; mandatory true; }
      leaf subida-kbps { type kbps; mandatory true; }
      leaf portal      { type boolean; default false; }
    }
  }
}
```

Cada línea es una regla que el equipo hace cumplir: el nombre tiene entre 1 y 32 caracteres, solo mayúsculas, números y guiones (`length` y `pattern`, en un tipo propio, `typedef`, que el modelo reutiliza para pools y perfiles); la bajada y la subida están entre 64 kbps y 10 Gbps (`range`) y son obligatorias (`mandatory`); `portal` es verdadero o falso, y si falta vale falso (`default`). Los modelos de los fabricantes suelen agregar reglas que miran varias hojas a la vez con `must`, una condición escrita en **XPath** (*XML Path Language*, el lenguaje para señalar partes de un documento XML): por ejemplo, `must ". <= ../bajada-kbps"` en la subida. Un perfil de 50 Gbps, un nombre en minúsculas o un perfil sin subida no llegan nunca a `running`: el equipo contesta con un `<rpc-error>` que dice qué hoja falló y por qué.

### Validar antes de tocar el equipo

La parte más útil para el software es que el modelo es un **archivo público**. El fabricante lo publica (en su sitio o en el repositorio público `YangModels/yang`) y el programa de despliegue puede validar los datos **en su propia máquina**, sin conectarse a ningún BNG. Herramientas públicas como `pyang` (que lee modelos y dibuja su árbol) o `yangson` y `libyang` (que validan datos contra un modelo) hacen ese trabajo. En el proyecto del curso, `python -m config_bng arbol` dibuja el árbol del modelo y `python -m config_bng validar` revisa los datos contra él, y el BNG simulado aplica las mismas reglas en cada `edit-config`. En la tubería del [capítulo 12](https://aaramirez.github.io/automatizacion-del-bng/12-desplegar-sin-cortar.html), esa validación corre en cada solicitud de cambio, mucho antes de la ventana de mantenimiento.

*Diagrama: **El árbol del modelo y dónde se detiene un dato malo.** A la izquierda, la rama de perfiles del módulo `ejemplo-bng`, como la dibujan `pyang -f tree` o `python -m config_bng arbol`: el contenedor `bng`, la lista `perfil` con su llave `nombre` y las hojas `bajada-kbps`, `subida-kbps` y `portal`, cada una con su tipo. A la derecha, el camino de un perfil con la bajada en 50 000 000 kbps: la validación local con el mismo modelo lo detiene en la integración continua (primera barrera); si alguien lo mandara igual, el BNG lo rechaza en el `edit-config` con un `rpc-error` `invalid-value` y la ruta de la hoja (segunda barrera); `running` nunca lo ve. Abajo, en gris, la consola: el mismo valor puede pasar como texto y fallar recién al aplicarse, o recortarse sin aviso.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/11-hablarle-al-bng.html#11-diagrama-2))

Prueba las reglas del modelo con un perfil escrito por ti.

> **Laboratorio interactivo: Valida contra el modelo**
>
> Escribe un perfil de velocidad: nombre, bajada, subida y si es de portal. Mira cómo lo valida el modelo YANG del curso, en tu máquina y sin tocar el equipo: qué regla se cumple, cuál falla y qué error devolvería el BNG. Usa los ejemplos rápidos para provocar un valor fuera de rango, un nombre que no cumple el patrón, un dato que falta, texto donde va un número y, con la regla `must` que traen los modelos de fabricante, una subida mayor que la bajada.
>
> El modelo es el del proyecto del curso, `config_bng/yang/ejemplo-bng.yang` (la regla `must` es un agregado opcional del laboratorio). La validación corre en tu navegador, como la haría `python -m config_bng validar`, `yangson` o `libyang` en la integración continua: no se abre ninguna conexión al BNG.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/11-hablarle-al-bng.html#11-lab-2

## Modelos del fabricante y OpenConfig

Si todos los BNG hablaran el mismo YANG, el programa de despliegue no necesitaría una plantilla por marca. Ese es el sueño de **OpenConfig**, un grupo de operadores de red, en su mayoría grandes empresas de Internet y de nube, que publica modelos YANG comunes, **neutrales respecto del fabricante** (*vendor-neutral*), en un repositorio público. Y para buena parte del equipo, el sueño se cumplió: OpenConfig tiene modelos maduros y muy implementados para las interfaces, el enrutamiento hacia el core, la información del sistema y hasta los servidores **AAA** (*Authentication, Authorization and Accounting*, autenticación, autorización y contabilidad) del propio equipo, que es donde se configura RADIUS para entrar a la consola.

Pero lo propio de un BNG, lo que lo hace un BNG, casi nunca está ahí: los pools de suscriptores, los perfiles de servicio que nombra RADIUS, las colas por cliente, el CGNAT, la redundancia de sesiones. Cada fabricante lo modela a su manera, en sus propios módulos, y cambia esos módulos entre versiones. El Broadband Forum trabaja en modelos para el BNG desagregado (su arquitectura TR-459), pero en los equipos que se compran hoy, la regla práctica es esta:

| Parte de la configuración | Modelo habitual |
|---|---|
| Interfaces, VLAN, direcciones del equipo | OpenConfig o IETF |
| Enrutamiento hacia el core | OpenConfig |
| Usuarios y RADIUS para entrar al equipo | OpenConfig (con extensiones) |
| Pools, perfiles de servicio, colas por cliente | **del fabricante** |
| CGNAT y sus registros | **del fabricante** |
| Redundancia de sesiones entre gemelos | **del fabricante** |

La consecuencia para el software es la misma que en RADIUS y en las plantillas: **una capa de traducción**. Los datos del repositorio describen pools y perfiles una sola vez; un módulo por marca los convierte en el XML del modelo de ese fabricante (o, si el equipo solo tiene consola, en texto). El resto del sistema no sabe de marcas. Y cada versión nueva de software del BNG se prueba contra el modelo nuevo antes de llegar a producción, porque un módulo del fabricante que cambió de nombre una hoja rompe la traducción igual que una columna movida rompía la consola, con una diferencia: aquí el error es explícito.

## gNMI: leer y escribir por el mismo canal que la telemetría

La tercera puerta es **gNMI** (*gRPC Network Management Interface*, interfaz de gestión de red sobre gRPC), una especificación pública de OpenConfig. Usa **gRPC** (*gRPC Remote Procedure Calls*, un sistema de llamadas remotas creado por Google), que viaja sobre **HTTP/2** (*Hypertext Transfer Protocol 2*, la segunda versión del protocolo de la web) cifrado con **TLS** (*Transport Layer Security*, seguridad de la capa de transporte), y los mismos modelos YANG, escritos en **JSON** (*JavaScript Object Notation*, notación de objetos de JavaScript, el formato de llaves y comillas de casi todas las APIs web) en lugar de XML. La **IANA** (*Internet Assigned Numbers Authority*, autoridad de números asignados de Internet) le registró el puerto 9339. Tiene solo cuatro operaciones:

- **Capabilities**: qué modelos y qué codificaciones soporta el equipo.
- **Get**: leer una rama del árbol, por ejemplo `/interfaces/interface[name=eth1]/state`.
- **Set**: escribir. Un solo pedido puede llevar borrados (`delete`), reemplazos (`replace`) y actualizaciones (`update`), y la especificación exige que se apliquen como una **transacción**: todos o ninguno.
- **Subscribe**: pedir que el equipo mande datos solos, cada cierto tiempo (*sample*) o cada vez que cambian (*on change*). Es la **telemetría por suscripción** (*streaming telemetry*) con que los sistemas de monitoreo modernos leen contadores, y es tema del [curso NMS](https://aaramirez.github.io/nms/temario.html).

La ventaja de gNMI es esa última: **un solo canal** para configurar y para observar. El programa que aplica un cambio puede quedarse suscrito a los contadores de sesiones del BNG y ver, en segundos, si cayeron después del `Set`. La desventaja, para un BNG, es doble. Primero, gNMI no tiene almacén candidato: cada `Set` va directo a la configuración activa. Una extensión publicada en 2023 agrega un **commit confirmado** para gNMI, con la misma idea que el de NETCONF, pero todavía no está en todos los equipos. Segundo, el soporte de gNMI para lo propio del BNG (pools, perfiles) depende de que el fabricante haya publicado esos modelos, y muchas veces solo los publica para NETCONF.

*Diagrama: **Tres puertas hacia el mismo BNG.** Tres columnas: la consola por SSH, NETCONF con YANG y gNMI. Cada fila responde una pregunta: qué viaja (texto, XML con modelo, JSON con modelo sobre gRPC), si el equipo valida contra un modelo antes de aplicar, si hay transacción, si hay borrador, si hay vuelta atrás automática, si sirve para la telemetría y qué tan común es para lo propio del BNG. Las celdas verdes son ventajas y las naranjas, trabajo extra o riesgo. La consola está en casi todos los equipos pero no tiene nada de lo demás; NETCONF es la única con borrador y commit confirmado; gNMI es la mejor para observar y todavía la menos común para configurar pools y perfiles.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/11-hablarle-al-bng.html#11-diagrama-3))

En Fibra Ejemplo, la decisión fue simple: NETCONF con commit confirmado para configurar los BNG de la marca X, que lo soportan completo; consola con un programa cuidadoso para los de la marca Y, que solo tienen NETCONF para las interfaces; y gNMI solo para leer, en la verificación posterior al cambio.

## Python con ncclient y pygnmi

Las dos bibliotecas públicas de Python más usadas para estas puertas son **ncclient**, para NETCONF, y **pygnmi**, para gNMI. Este es el corazón del programa de despliegue de Noelia, con ncclient, contra un BNG de la marca X (el contenido de `CAMBIO` es el XML que produce la traducción a partir de los datos del repositorio):

```
from ncclient import manager

with manager.connect(host="10.10.2.12", port=830, username="despliegue",
                     password=secreto("netconf/BNG-NORTE-2"),
                     hostkey_verify=True) as bng:
    assert ":confirmed-commit:1.1" in " ".join(bng.server_capabilities)
    with bng.locked("candidate"):
        bng.discard_changes()
        bng.edit_config(target="candidate", config=CAMBIO)
        bng.validate(source="candidate")
        bng.commit(confirmed=True, timeout="120")
        if verificar(bng):          # sesiones, RADIUS, acceso de gestión
            bng.commit()            # confirma: el cambio queda firme
        else:
            bng.cancel_commit()     # vuelve atrás sin esperar el reloj
```

Tres decisiones de ese código merecen nombre. El bloqueo (`locked`) evita que otro programa, o una persona por consola, escriba en el borrador al mismo tiempo. El `discard_changes` al empezar tira cualquier borrador que haya dejado un intento anterior a medias. Y la verificación decide entre confirmar y cancelar; si el programa muere entre una cosa y la otra, la sesión se cierra y el BNG vuelve atrás solo.

Con pygnmi, leer y escribir se ve así (un esbozo: la ruta exacta depende de los modelos del equipo):

```
from pygnmi.client import gNMIclient

with gNMIclient(target=("10.10.2.12", 9339), username="lectura",
                password=secreto("gnmi/BNG-NORTE-2")) as bng:
    print(bng.capabilities())
    print(bng.get(path=["openconfig-interfaces:interfaces/interface[name=eth1]/state/counters"]))
    bng.set(update=[("openconfig-interfaces:interfaces/interface[name=eth1]/config",
                     {"description": "hacia AGR-NORTE-1"})])
```

### Práctica (en la terminal): Aplica un cambio con commit confirmado al BNG simulado y córtalo antes de confirmar

Vas a conectarte por NETCONF al BNG simulado del proyecto `politicas-bng-ejemplo`, cambiar la bajada de `PLAN-500` en el borrador, aplicarla con un commit confirmado de 30 segundos y salir sin confirmar. Necesitas el proyecto instalado como dice su `README.md`, con su entorno virtual activado. El último comando hace lo mismo con la herramienta del proyecto, para toda la configuración.

```
# Terminal 1: el BNG simulado (queda corriendo)
python -m bng_simulado --nombre BNG-NORTE-1 --marca X --secreto secreto-norte-1 --coa 3799 --netconf 8302
# Terminal 2: el programa de prueba, que guardas abajo, y la misma prueba con el proyecto
python confirmado.py
python -m config_bng aplicar --bng BNG-NORTE-1 --confirmar-en 30 --cortar
```

Antes de correrlo, guarda este programa como `confirmado.py` en la carpeta del proyecto. El usuario y la clave son los del BNG simulado, que están en `secretos.yaml`; si cambian, el `README.md` del proyecto manda.

```
import re
import time
from ncclient import manager

NS = "urn:ejemplo:automatizacion-del-bng:bng"
CAMBIO = (f'<config><bng xmlns="{NS}"><perfil><nombre>PLAN-500</nombre>'
          '<bajada-kbps>600000</bajada-kbps></perfil></bng></config>')
DATOS = dict(host="127.0.0.1", port=8302, username="noelia", password="noelia-netconf",
             hostkey_verify=False, look_for_keys=False, allow_agent=False)

def bajada(bng):
    xml = bng.get_config("running").data_xml
    return re.search(r"<nombre>PLAN-500</nombre><bajada-kbps>(\d+)", xml).group(1)

with manager.connect(**DATOS) as bng:
    print("Capacidades:", [c for c in bng.server_capabilities if "confirmed-commit" in c])
    print("ANTES, bajada de PLAN-500:", bajada(bng))
    bng.edit_config(target="candidate", config=CAMBIO)
    bng.commit(confirmed=True, timeout="30")
    print("CON EL COMMIT CONFIRMADO:", bajada(bng))
print("Sesión cerrada sin confirmar. Espero 5 segundos...")
time.sleep(5)
with manager.connect(**DATOS) as bng:
    print("DESPUÉS:", bajada(bng))
```

1. Corre el programa y compara las tres lecturas de la bajada de `PLAN-500` en `running`.
2. Agrega `bng.commit()` justo después de la segunda lectura, dentro del primer bloque, y vuelve a correrlo.
3. Cambia `600000` por `50000000` y mira qué contesta el BNG simulado en el `edit_config`.
4. Corre el comando del proyecto y lee lo que va diciendo paso a paso.

**Qué observar:** con el commit confirmado, `running` ya muestra 600 000 kbps: el cambio está activo de verdad. Al cerrarse la sesión sin confirmar, el BNG simulado vuelve a la configuración anterior, y la tercera lectura muestra otra vez 500 000. Con el `commit()` agregado, el cambio queda firme (vuelve a correr la versión original para dejarlo en 500 000, o reinicia el BNG simulado). Con 50 000 000, ncclient levanta un `RPCError` con el mensaje del BNG: «fuera de rango (el modelo dice 64..10000000)», y nada se aplicó. El comando del proyecto bloquea el borrador, edita, valida y hace el commit confirmado, y después corta la conexión de golpe, como un cable que se cae: el BNG simulado vuelve solo a la configuración anterior. Hay más ejemplos en `soluciones/cap11/`.

> **Un caso real.** Un operador FTTH de la región actualizaba de noche la lista de acceso de gestión de sus BNG con un programa que pegaba comandos por consola. Una madrugada, una línea de la lista nueva tenía una máscara equivocada: el primer BNG aplicó la línea y dejó de aceptar conexiones desde el servidor de automatización. El programa, que no esperaba perder la conexión, siguió con el segundo BNG y repitió el error. Los clientes no se enteraron, porque el plano de datos siguió funcionando, pero el operador pasó seis horas sin poder gestionar dos BNG hasta que un técnico llegó a cada central con un cable de consola. Desde entonces, todo cambio que toca el acceso de gestión se aplica con commit confirmado y un plazo de dos minutos, y el programa se detiene ante el primer equipo que no responde.

> **En la práctica.** Para quien opera, la diferencia entre puertas se nota en una pregunta muy concreta: «¿qué pasa si se corta a la mitad?». Con la consola, la respuesta es «depende de en qué línea se cortó», y hay que revisar el equipo a mano. Con NETCONF y commit confirmado, la respuesta es «o entró entero y alguien lo confirmó, o en dos minutos está como antes». Por eso, antes de elegir un BNG, el equipo de automatización pide al fabricante la lista de capacidades NETCONF que anuncia cada versión de software, y verifica en el laboratorio que el commit confirmado funcione de verdad, también cuando se corta la conexión.

Esa noche, Noelia confirmó el cambio en `BNG-NORTE-2` a los cuarenta segundos: la conexión siguió viva, la lista de acceso quedó bien y el pool nuevo apareció en la configuración. La idea con la que cierra este capítulo es la que hace posible todo lo que sigue: **con un protocolo transaccional, un cambio entra entero o no entra, y lo que no se confirma se deshace solo.**

### Pruébate

- **¿Por qué la consola manejada por un programa se rompe con cada versión de software del equipo?**
  Respuesta: Porque el programa lee texto pensado para personas con expresiones regulares; si la versión nueva mueve una columna o cambia la redacción de un mensaje, el programa deja de entender la respuesta, muchas veces sin dar error.
- **¿Qué diferencia hay entre los almacenes `running` y `candidate` de NETCONF?**
  Respuesta: `running` es la configuración que el equipo usa ahora; `candidate` es un borrador donde se escribe sin cambiar nada, y que pasa a `running` entero con un `commit`.
- **En un commit confirmado, ¿qué tres cosas hacen que el equipo vuelva solo a la configuración anterior?**
  Respuesta: Que venza el plazo sin una confirmación, que la sesión NETCONF se cierre antes de confirmar (si no se usó `persist`) o que el programa mande `cancel-commit`.
- **¿Qué plazo usa el commit confirmado si el programa no lo indica?**
  Respuesta: 600 segundos, diez minutos, según la [RFC 6241](https://www.rfc-editor.org/rfc/rfc6241).
- **¿Por qué un modelo YANG permite validar un cambio sin conectarse al BNG?**
  Respuesta: Porque el modelo es un archivo público con los tipos, rangos, patrones y condiciones de cada dato; una herramienta puede revisar los datos contra él en la computadora de quien despliega o en la integración continua.
- **¿Por qué los pools y los perfiles de un BNG casi nunca se configuran con modelos OpenConfig?**
  Respuesta: Porque OpenConfig cubre bien lo común a todos los equipos (interfaces, enrutamiento, sistema), pero lo propio del BNG, como pools de suscriptores, perfiles de servicio, CGNAT o redundancia de sesiones, cada fabricante lo modela en sus propios módulos.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es XPath y cómo se escribe una condición `must` que compare dos hojas de un modelo YANG?
   Pista: busca «YANG must statement XPath examples».
2. ¿Qué es la arquitectura NMDA y qué almacenes nuevos, como `operational`, agrega la [RFC 8342](https://www.rfc-editor.org/rfc/rfc8342)?
   Pista: busca «NMDA [RFC 8342](https://www.rfc-editor.org/rfc/rfc8342) datastores».
3. ¿Qué es RESTCONF y en qué se diferencia de NETCONF para usar los mismos modelos YANG?
   Pista: busca «RESTCONF [RFC 8040](https://www.rfc-editor.org/rfc/rfc8040) vs NETCONF».
4. ¿Qué es Protocol Buffers y por qué gRPC lo usa para codificar sus mensajes?
   Pista: busca «Protocol Buffers gRPC serialización».
5. ¿Cómo funciona la verificación de la clave del equipo en SSH (`known_hosts`) y por qué no conviene desactivarla en producción?
   Pista: busca «SSH host key verification known_hosts».

### Para saber más

- [RFC 6241: Network Configuration Protocol (NETCONF), sección 8.4, commit confirmado (inglés)](https://www.rfc-editor.org/rfc/rfc6241#section-8.4) · norma
- [RFC 7950: The YANG 1.1 Data Modeling Language (inglés)](https://www.rfc-editor.org/rfc/rfc7950) · norma
- [Especificación de gNMI, de OpenConfig (inglés)](https://github.com/openconfig/reference/blob/master/rpc/gnmi/gnmi-specification.md) · norma
- [NETCONF, YANG y APIs, capítulo del curso Gestores de OLT](https://aaramirez.github.io/gestores-de-olt/05-netconf-yang-y-apis.html) · lectura
- [ncclient, cliente NETCONF para Python (inglés)](https://github.com/ncclient/ncclient) · herramienta
- [pygnmi, cliente gNMI para Python (inglés)](https://github.com/akarneliuk/pygnmi) · herramienta

---

# Validar y desplegar sin cortar a nadie

*Un cambio de configuración aprobado todavía puede dejar a miles de casas sin Internet. Este capítulo recorre el camino que lo separa de producción: pruebas de los datos y de las plantillas, un laboratorio con BNG virtuales, una tubería que se detiene en el primer error, el despliegue por etapas que empieza por el gemelo de respaldo, la verificación con números, la vigilancia de lo que alguien cambió a mano y la vuelta atrás a un comando.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/automatizacion-del-bng/12-desplegar-sin-cortar.html.

El cambio de la segunda etapa de Las Acacias ya pasó por todo lo de los capítulos anteriores. Los datos están en el repositorio, la plantilla generó cinco líneas por BNG, la revisión las aprobó y el programa de despliegue sabe hablar **NETCONF** (*Network Configuration Protocol*, protocolo de configuración de red) con commit confirmado. Falta decidir **cómo** llega a los dos **BNG** (*Broadband Network Gateway*, puerta de enlace de banda ancha) de la central Norte, que juntos atienden a unos cien mil clientes, sin que ninguno de ellos se entere.

La respuesta no es una herramienta sino un camino con controles, como el de los medicamentos: primero el laboratorio, después unos pocos pacientes, después todos, y en cada paso alguien mide. Noelia, la ingeniera de red dueña de la configuración de los BNG, y Ramiro, el desarrollador líder del servidor RADIUS, lo armaron juntos, porque un error en la configuración del BNG se ve primero como un problema de **RADIUS** (*Remote Authentication Dial-In User Service*, servicio de autenticación remota de usuarios): sesiones que no abren, rechazos que suben, **CoA** (*Change of Authorization*, cambio de autorización) que fallan.

> **Imagínalo así.** Piensa en una aerolínea que cambia el software de navegación de sus aviones. Nadie lo instala de una vez en toda la flota. Primero se prueba en el simulador; después en un avión que vuela sin pasajeros; después en un solo avión con pasajeros, mientras su gemelo sigue con el software viejo y listo para salir; y recién entonces en el resto, de a uno por noche. En cada paso, alguien mira los instrumentos con una lista escrita de lo que tiene que dar bien. Y en cualquier momento se puede volver al software anterior, porque está guardado y probado.

## Pruebas de las plantillas y de los datos: que un pool no pise a otro

La primera barrera corre en segundos, en la computadora de quien hace el cambio y en la **integración continua** (*continuous integration*, CI), el servicio que corre las pruebas automáticamente con cada solicitud de cambio. No necesita ningún equipo: revisa los datos y las plantillas del [capítulo 10](https://aaramirez.github.io/automatizacion-del-bng/10-plantillas-y-fuente-de-verdad.html) con pruebas escritas en Python con **pytest**, la biblioteca de pruebas más usada del lenguaje.

Las pruebas de los datos son reglas del negocio y de la red que ningún modelo YANG conoce, porque miran **varios datos a la vez**:

- **Ningún pool se pisa con otro**, ni dentro de un BNG ni entre BNG distintos. Si dos pools comparten direcciones, tarde o temprano dos casas reciben la misma.
- **El bloque de las IP fijas no se pisa con ningún pool dinámico.** Las de Fibra Ejemplo salen de `198.51.100.0/25`; si un pool dinámico las incluye, el BNG terminará prestando la dirección fija de un cliente a otro.
- **Cada pool está dentro del bloque que su BNG anuncia al core**: `100.64.0.0/16` para `BNG-NORTE-1`. Si no, el tráfico de vuelta no encuentra el camino.
- **Los perfiles del contrato existen en todos los BNG.** `PLAN-200`, `PLAN-500` y `SUSPENDIDO` son los nombres que manda RADIUS; si falta uno en un solo equipo, las sesiones que caigan ahí quedan sin perfil.
- **Los dos BNG de un par atienden las mismas zonas**, con los mismos pools, porque uno tiene que poder tomar las sesiones del otro.
- **Cada S-VLAN** (*Service VLAN*, VLAN de servicio, la etiqueta de todo un barrio) **aparece una sola vez** por BNG.
- **Cada BNG exige la firma `Message-Authenticator`** en los pedidos RADIUS: un cambio que la quite no pasa ([capítulo 14](https://aaramirez.github.io/automatizacion-del-bng/14-seguridad.html)).
- **Cada BNG nombra un secreto que existe en la bóveda** y que no es el de otro equipo. La prueba conoce los nombres, nunca los valores.

Así se ven dos de ellas, escritas sobre el paquete `config_bng` del proyecto y el módulo `ipaddress` de la biblioteca estándar de Python. La primera revisa los pools de **todos** los BNG a la vez, algo que la validación de un solo equipo no ve:

```
import ipaddress
from itertools import combinations
from config_bng import datos

def test_ningun_pool_se_pisa_entre_bng():
    pools = [(nombre, p["nombre"], ipaddress.ip_network(p["prefijo"]))
             for nombre in datos.nombres() for p in datos.cargar(nombre)["pool"]]
    for (b1, p1, r1), (b2, p2, r2) in combinations(pools, 2):
        if p1 == p2 and r1 == r2:
            continue          # el mismo pool en los dos BNG de un par
        if r1.version == r2.version:
            assert not r1.overlaps(r2), f"{p1} en {b1} pisa a {p2} en {b2}"

def test_perfiles_del_contrato_en_todos():
    for nombre in datos.nombres():
        perfiles = {p["nombre"] for p in datos.cargar(nombre)["perfil"]}
        assert {"PLAN-200", "PLAN-500", "SUSPENDIDO"} <= perfiles, nombre
```

A las pruebas de los datos se suman dos más. La **validación contra el modelo YANG** (el lenguaje de modelos de datos del [capítulo 11](https://aaramirez.github.io/automatizacion-del-bng/11-hablarle-al-bng.html)) atrapa tipos y rangos. Y las **pruebas de archivo dorado** (*golden files* o *snapshot tests*) protegen las plantillas: se guarda en el repositorio la configuración generada esperada para cada BNG, y la prueba falla si una plantilla nueva produce otra cosa. Así, quien cambia una plantilla ve en la revisión exactamente qué líneas cambian en cada equipo, aunque no haya cambiado ningún dato.

### Práctica (en la terminal): Corre las pruebas de la configuración y rompe un pool a propósito

Vas a correr las pruebas del proyecto `politicas-bng-ejemplo`, validar los datos de los BNG y meter un error a propósito para ver cuál prueba lo atrapa. Necesitas el proyecto instalado como dice su `README.md`, con el entorno virtual activado. No hace falta tener nada corriendo.

```
python -m pytest tests -q
python -m config_bng validar
python -m config_bng render --bng BNG-NORTE-1
```

1. Corre los tres comandos y anota cuántas pruebas pasan.
2. Abre `config_bng/datos/BNG-NORTE-1.yaml` y agrega a la lista `pool` el de la segunda etapa con un bloque equivocado: `- {nombre: ACACIAS-2-CGN, tipo: cgnat, prefijo: 100.64.14.0/23}`.
3. Vuelve a correr `validar`.
4. Deshaz el cambio y prueba otro: borra el perfil `SUSPENDIDO` de `config_bng/datos/comun.yaml` y corre `validar` otra vez. Al terminar, deja los dos archivos como estaban.

**Qué observar:** con los datos originales todo pasa. El bloque `100.64.14.0/23` va de `100.64.14.0` a `100.64.15.255`, que es la mitad de arriba del pool de Las Acacias (`100.64.12.0/22`): `validar` lo rechaza con el nombre de los dos pools. Con `100.64.16.0/22`, el bloque correcto, pasa. Sin `SUSPENDIDO`, todos los BNG fallan con «falta: RADIUS manda este perfil por nombre», porque el perfil vivía en la capa común. Ninguno de estos errores llegó a un equipo: se detuvieron en tu computadora. Con los dos BNG simulados levantados (`BNG-NORTE-1` y `BNG-NORTE-2`), `python -m soluciones.cap12.tuberia --error pool` corre la tubería completa del proyecto con un error a propósito, y sin `--error` la recorre entera: valida, prueba las plantillas, mira la deriva y aplica primero en el respaldo y después en el principal.

## Un laboratorio con BNG virtuales para probar antes de producción

Las pruebas sin equipos no ven lo que solo pasa en un equipo: que el BNG acepte la configuración de verdad, que el commit confirmado funcione, que las sesiones abran con el pool nuevo y que RADIUS siga contestando. Para eso existe el **laboratorio** (*lab* o *staging*): una copia pequeña de la red con equipos del mismo fabricante y la misma versión de software que producción.

Hace unos años, eso significaba un rack con BNG físicos que nadie podía pagar. Hoy, casi todos los fabricantes venden su BNG también como **máquina virtual** (*virtual machine*) o como contenedor, el mismo software sin el hardware, que corre en un servidor común. Herramientas públicas como **containerlab** arman con un archivo de texto una topología entera: dos BNG virtuales, un router de agregación, un servidor RADIUS de laboratorio y clientes simulados que abren sesiones. Se crea en minutos, se rompe sin miedo y se destruye al terminar.

El laboratorio de Fibra Ejemplo copia la central Norte en pequeño: `LAB-BNG-NORTE-1` y `LAB-BNG-NORTE-2`, de la marca X, en espejo; un servidor RADIUS de laboratorio con la misma base de suscriptores (las 512 casas de Las Acacias, con datos inventados); y el simulador de clientes que abre unas cuantas sesiones PPPoE e IPoE. En el proyecto del curso, el BNG simulado (`bng_simulado`) hace un papel parecido, mucho más simple: entiende NETCONF con borrador y commit confirmado, abre sesiones de Las Acacias contra el servidor RADIUS de prueba y responde CoA.

Dos reglas mantienen útil el laboratorio. **Mismos datos, mismo camino**: la configuración del laboratorio sale del mismo repositorio y la misma tubería que la de producción, con su propia capa de datos (`LAB-BNG-NORTE-1.yaml`) y sus propios secretos. Y **misma versión**: si producción actualiza el software del BNG, el laboratorio se actualiza primero, porque es justamente ahí donde se descubre que el fabricante cambió una hoja de su modelo YANG.

## La tubería de integración continua: revisar, probar, aprobar y desplegar

Todo lo anterior se encadena en una **tubería** (*pipeline*): una secuencia de etapas que corre sola con cada cambio y que **se detiene en la primera que falla**. Cómo se construyen y se operan las tuberías en general es tema del [curso DevOps](https://aaramirez.github.io/devops/temario.html); la de la configuración de los BNG tiene estas etapas:

1. **Revisar el formato.** Archivos **YAML** (*YAML Ain't Markup Language*, el formato de texto de los datos del capítulo 10) bien escritos y plantillas que compilan.
2. **Probar los datos.** Las reglas de la primera sección.
3. **Generar** la configuración de todos los BNG y compararla con los archivos dorados.
4. **Validar contra el modelo YANG** de cada marca.
5. **Publicar el diff** en la solicitud de cambio.
6. **Aprobar.** Una persona, que no es quien hizo el cambio.
7. **Laboratorio.** Aplicar a los BNG virtuales con commit confirmado, abrir sesiones de prueba y verificar.
8. **Respaldo.** Aplicar al gemelo en espera, en la ventana de mantenimiento, y verificar.
9. **Principal.** Aplicar al otro BNG del par y verificar.

Las etapas 1 a 5 corren en minutos con cada solicitud. La 6 es humana. Las 7 a 9 corren cuando alguien aprueba el despliegue y, las dos últimas, solo dentro de una ventana de mantenimiento.

*Diagrama: **La tubería de un cambio de configuración.** Nueve etapas de izquierda a derecha, agrupadas en tres tramos. En el primero, sin equipos y en minutos: formato, pruebas de los datos, generar con archivos dorados, validar contra YANG y publicar el diff. En el segundo, la aprobación de otra persona. En el tercero, con equipos: laboratorio, gemelo de respaldo y principal, cada uno con su verificación. Debajo de cada etapa, un ejemplo del error que atrapa: un tabulador en el YAML; un pool que pisa a otro; una plantilla que cambió sin querer las líneas de otro BNG; una bajada fuera de rango; un cambio inesperado en `BNG-SUR-1`; un cambio sin motivo; un secreto equivocado que impide abrir sesiones; una caída de sesiones en el gemelo; una diferencia que solo aparece con tráfico real. Cuanto más a la derecha se atrapa un error, más caro es.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/12-desplegar-sin-cortar.html#12-diagrama-1))

Fíjate en la última línea de la figura. El mismo error, un secreto RADIUS mal nombrado en los datos de un BNG, cuesta muy distinto según dónde se atrape: en la etapa 2, si hay una prueba que compara los nombres con la bóveda, es un mensaje rojo en la solicitud de cambio; en la etapa 7, una sesión de laboratorio que no abre; en la etapa 9, miles de casas que no pueden volver a conectarse. Por eso, cada vez que un error se escapa hasta una etapa tardía, la corrección incluye una prueba nueva en una etapa temprana.

Pruébalo metiendo errores en la tubería.

> **Laboratorio interactivo: La tubería**
>
> Elige un error para meter en el cambio de la segunda etapa de Las Acacias (un pool que se pisa, un perfil con otro nombre, una bajada fuera de rango, una plantilla que toca otro BNG, un secreto equivocado en la bóveda o un error que solo aparece con sesiones de verdad) y aprieta «Correr la tubería». Mira en qué etapa se detiene cada uno y qué habría pasado si esa etapa no existiera: apaga etapas y vuelve a correr.
>
> Las etapas con casilla se pueden apagar para ver qué pasa sin ellas. La 1, la 5 y la 9 siempre corren. «Verificar» decide si después de aplicar a cada BNG se miran sesiones, rechazos, CoA y una sesión de prueba en estado suspendido.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/12-desplegar-sin-cortar.html#12-lab-1

## Primero el BNG de respaldo, después el principal

Las etapas 8 y 9 son el corazón del despliegue sin cortes, y se apoyan en algo que Fibra Ejemplo ya tiene: los dos BNG de la central Norte están en espejo, como cuenta el capítulo [«Escala y alta disponibilidad» del curso BNG](https://aaramirez.github.io/bng/10-escala-y-alta-disponibilidad.html). Para las sesiones de Las Acacias, `BNG-NORTE-1` es el activo y `BNG-NORTE-2` está en espera, con una copia de cada sesión.

El orden sale solo:

1. **Primero el gemelo en espera.** Se aplica el cambio a `BNG-NORTE-2`, con commit confirmado. Si la configuración nueva tiene un problema, las casas de Las Acacias no lo ven, porque sus sesiones las atiende `BNG-NORTE-1`. Se verifica que el equipo aceptó todo, que sigue copiando las sesiones del activo y que sus propias zonas, las que atiende como activo, siguen sanas.
2. **Un tiempo de observación.** Treinta minutos con el gemelo cambiado y el activo intacto. Muchos problemas no aparecen en el primer minuto: una alarma de memoria, un proceso que se reinicia, una sincronización de sesiones que se atrasa.
3. **Después el activo.** Se aplica a `BNG-NORTE-1`. Para los cambios más delicados, primero se drena: se pasan sus zonas al gemelo ya actualizado, como en una actualización de software, se cambia `BNG-NORTE-1` sin clientes y se le devuelven.
4. **Un par por noche, una región por vez.** Nunca los dos BNG de un par en la misma ventana, para que siempre quede uno con la configuración conocida. Y `BNG-SUR-1`, de la marca Y, otro día, porque su plantilla es otra y su riesgo también.

*Diagrama: **El despliegue por etapas en la central Norte.** Una línea de tiempo de una ventana de mantenimiento, de 2:00 a 4:00. Arriba, `BNG-NORTE-2` (en espera para Las Acacias): a las 2:05 recibe el cambio con commit confirmado, a las 2:07 se confirma tras la verificación rápida, y queda en observación hasta las 2:40. Abajo, `BNG-NORTE-1` (activo): sigue intacto hasta las 2:40, cuando recibe el cambio, se confirma a las 2:42 y se verifica con números hasta las 3:00. En cada punto de decisión, un rombo: si la verificación falla, la flecha naranja lleva a «volver atrás» y la tubería se detiene; el otro BNG nunca se toca. A la derecha, en gris, `BNG-SUR-1`: otra noche.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/12-desplegar-sin-cortar.html#12-diagrama-2))

## Verificar después: sesiones, rechazos y tráfico antes y después

«El equipo aceptó la configuración» no quiere decir «los clientes están bien». La verificación compara **números de antes y de después** del cambio, con umbrales escritos de antemano, para que la decisión de seguir o volver atrás no dependa del humor de nadie a las tres de la mañana.

Hay dos ritmos de verificación, y cada uno encaja con una herramienta del capítulo 11:

- **La verificación rápida** cabe en el plazo del commit confirmado (120 segundos en Fibra Ejemplo): el programa sigue pudiendo conectarse, el BNG anuncia lo que tiene que anunciar, el gemelo sigue sincronizado y las sesiones activas no cayeron. Si algo falla, `cancel-commit` y el equipo vuelve atrás solo.
- **La verificación con números** necesita más tiempo, unos quince minutos, porque compara tasas: cuántas autenticaciones por minuto, qué proporción de rechazos, cuántos CoA con éxito. Si falla, ya no hay commit confirmado pendiente; se vuelve atrás aplicando la versión anterior (última sección).

| Indicador | De dónde sale | Umbral de Fibra Ejemplo |
|---|---|---|
| Sesiones activas en el BNG | contadores del equipo, por **gNMI** (*gRPC Network Management Interface*, capítulo 11) | no bajan más de un 1 % |
| Access-Reject por minuto, por motivo | registros del servidor RADIUS | no más del doble que antes |
| Tiempo de respuesta de RADIUS | servidor RADIUS | sin cambios notables |
| CoA con ACK | servicio de órdenes | al menos el 99 % |
| Uso de cada pool | contadores del equipo | el pool nuevo aparece y empieza vacío |
| Tráfico por zona | contadores del equipo | dentro del rango de esa hora de la semana |

Fíjate en que la mitad de esos números no vienen del BNG sino del software de este curso: el servidor RADIUS y el servicio de órdenes. Por eso Ramiro está en la ventana con Noelia. Un perfil `PLAN-500` mal escrito no se ve en el BNG, que acepta la configuración sin protestar; se ve en RADIUS, en los rechazos y en las sesiones que abren sin perfil. La telemetría del propio software es el tema del [capítulo 16](https://aaramirez.github.io/automatizacion-del-bng/16-operar-y-elegir.html); la de la red, del [curso NMS](https://aaramirez.github.io/nms/temario.html).

## La deriva: lo que alguien cambió a mano

Un sábado a las 3:10, Rodrigo, el ingeniero de guardia del **NOC** (*Network Operations Center*, centro de operaciones de la red), atiende una tormenta de sesiones y baja a mano, por consola, el límite de sesiones nuevas por segundo de `BNG-NORTE-1`. Funciona: la tormenta se calma. El lunes, nadie se acuerda. La configuración del equipo ya no es la del repositorio. A esa diferencia se le llama **deriva** (*configuration drift*), y es inevitable: siempre habrá emergencias, pruebas olvidadas y cambios hechos por alguien que no conocía el repositorio.

Lo que no puede pasar es que la deriva sea invisible. Cada noche, un proceso pide a cada BNG su configuración viva (`get-config` sobre `running`, como en el capítulo 11), la compara con la que generaría el repositorio y publica las diferencias. El oficio está en clasificarlas, y hay tres clases:

1. **Ruido.** Diferencias que no son cambios: el equipo agrega valores por defecto que la plantilla no escribe, ordena las líneas a su manera o guarda una fecha de modificación. Se **normalizan** antes de comparar (ordenar, quitar lo que el equipo agrega solo) para que no tapen lo importante. El [curso Gestores de OLT](https://aaramirez.github.io/gestores-de-olt/11-reconciliacion-y-deriva.html) dedica un capítulo a esa normalización con las OLT.
2. **Un cambio que debe quedar.** El de Rodrigo era bueno: la tormenta mostró que el límite estaba alto. Se **incorpora**: alguien abre una solicitud de cambio que lleva el valor nuevo a los datos del repositorio, para los dos BNG del par, y la tubería lo procesa como cualquier otro.
3. **Un cambio que no debe quedar.** Una prueba que alguien olvidó deshacer, un valor equivocado, un cambio sin dueño. Se **corrige**: se vuelve a aplicar la configuración del repositorio, con la misma tubería y el mismo commit confirmado.

La decisión entre incorporar y corregir no es técnica: depende de quién hizo el cambio, por qué y si hay un registro (un ticket del incidente, una nota de guardia). Por eso el detector de deriva no corrige solo; muestra la diferencia con el contexto que tenga y deja la decisión a una persona. Lo que sí hace solo es **insistir**: una deriva sin decidir aparece en el reporte de cada noche hasta que alguien la resuelve.

> **Laboratorio interactivo: Detector de deriva**
>
> Compara la configuración viva de `BNG-NORTE-1` y `BNG-NORTE-2` con la del repositorio. Para cada diferencia, lee el contexto (quién, cuándo, si hay ticket) y decide: incorporar al repositorio, corregir en el equipo o ignorar como ruido. Al final, mira cómo quedan los dos equipos y el repositorio, y qué consecuencias tuvo cada decisión.
>
> Es el reporte de deriva del lunes a las 6:00. «Incorporar» abre una solicitud de cambio que lleva el valor vivo al repositorio; «corregir» vuelve a aplicar la configuración del repositorio por la tubería; «ignorar» agrega una regla de normalización para que la diferencia no vuelva a aparecer.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/12-desplegar-sin-cortar.html#12-lab-2

### Práctica (en la terminal): Provoca una deriva en el BNG simulado y encuéntrala

Vas a cambiar a mano la configuración del BNG simulado, como lo haría alguien de guardia por consola, y a pedirle al proyecto que la compare con el repositorio. Necesitas el proyecto `politicas-bng-ejemplo` instalado como dice su `README.md`, con su entorno virtual activado.

```
# Terminal 1: el BNG simulado (queda corriendo)
python -m bng_simulado --nombre BNG-NORTE-1 --marca X --secreto secreto-norte-1 --coa 3799 --netconf 8302
# Terminal 2: aplica el repositorio, cambia algo a mano y compara
python -m config_bng aplicar --bng BNG-NORTE-1
python -m bng_simulado.control a-mano perfil/PLAN-500/bajada-kbps 600000
python -m config_bng deriva --bng BNG-NORTE-1
python -m config_bng diff --bng BNG-NORTE-1
# Terminal 2: corrige el equipo y vuelve a comparar
python -m config_bng aplicar --bng BNG-NORTE-1
python -m config_bng deriva --bng BNG-NORTE-1
```

1. Después del primer `aplicar`, el BNG simulado tiene exactamente la configuración del repositorio, aplicada con commit confirmado.
2. `a-mano` sube la bajada de `PLAN-500` a 600 000 kbps sin pasar por el repositorio: es el cambio «de guardia».
3. Lee el reporte de `deriva` (qué hoja cambió, cuánto vale en el repositorio y cuánto en el equipo) y el de `diff`, que muestra la misma diferencia como líneas de configuración.
4. Corrige con el segundo `aplicar` y compara otra vez. Para practicar el otro camino, repite el cambio a mano y, en lugar de corregir, sube la bajada en `config_bng/datos/comun.yaml`: la deriva también desaparece (después, deja el archivo como estaba).

**Qué observar:** la deriva aparece como una sola diferencia, `/perfil[PLAN-500]/bajada-kbps: repositorio 500000, BNG 600000`, y desaparece por cualquiera de los dos caminos: corrigiendo el equipo o incorporando el valor al repositorio. Fíjate en que incorporarlo en `comun.yaml` sube el plan en todos los BNG, no solo en uno: esa es una decisión de negocio, no de guardia. Lo que no debería pasar es dejar la deriva ahí: un `PLAN-500` de 600 Mbps en un solo BNG del par hace que el plan de Elena cambie de velocidad el día que su sesión pase al gemelo. Hay más ejemplos en `soluciones/cap12/`.

## Volver atrás: la versión anterior siempre a un comando

Todo el camino anterior reduce la probabilidad de un error, pero no la lleva a cero. Lo que falta es que volver atrás sea **aburrido**: rápido, probado y sin decisiones a mano. Hay cuatro maneras, de la más rápida a la más lenta:

1. **Dentro del plazo del commit confirmado**, `cancel-commit`, o simplemente dejar que el plazo venza. Es instantáneo y lo hace el equipo.
2. **Aplicar la versión anterior del repositorio.** Como cada configuración generada sale de un commit de **Git**, el sistema de control de versiones del repositorio, la versión de ayer está siempre disponible: se vuelven los datos a esa versión, el programa de despliegue la genera de nuevo y la aplica, con commit confirmado, por el mismo camino que cualquier cambio. En el proyecto del curso, son dos comandos: `git checkout` de la versión anterior de `config_bng/datos/` y `python -m config_bng aplicar`. Después, en el repositorio, un `git revert` del cambio deja la historia en orden: queda registrado que el cambio entró y que se deshizo, y por qué.
3. **La vuelta atrás del propio equipo.** Muchos BNG guardan sus últimas configuraciones y tienen un comando para volver a una de ellas. Sirve cuando el programa de despliegue no puede llegar al equipo, pero se sale del repositorio: después hay que reconciliar.
4. **Ir a la central** con un cable de consola. Es lo que todo lo anterior existe para evitar.

*Diagrama: **Cuatro maneras de volver atrás.** Cuatro filas, de la más rápida a la más lenta: `cancel-commit` o dejar vencer el plazo (segundos, la hace el equipo, solo dentro del plazo); aplicar la versión anterior del repositorio (un par de minutos, por la tubería, siempre disponible si el equipo responde); la vuelta atrás del propio equipo (minutos, por consola, deja el repositorio desalineado); e ir a la central con un cable de consola (horas, una persona en la central, el último recurso). Para cada una, tres columnas: cuánto tarda, quién la hace y qué deja pendiente. Las dos primeras en verde, la tercera en blanco y la cuarta en naranja.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/12-desplegar-sin-cortar.html#12-diagrama-3))

La regla de oro es practicarlo. Un camino de vuelta que nunca se usó no es un camino: es una esperanza. Fibra Ejemplo hace un ensayo de vuelta atrás en el laboratorio cada vez que cambia la versión del programa de despliegue, y uno en producción, con un cambio inofensivo, una vez por trimestre.

> **Un caso real.** Un operador FTTH de la región desplegaba los cambios de configuración en sus BNG con un programa que aplicaba a todos los equipos a la vez, de noche, para terminar rápido. Un cambio en los perfiles de velocidad tenía un error que solo aparecía con sesiones reales: el perfil de portal de pago quedaba sin la lista de destinos permitidos. Esa noche, todos los clientes suspendidos de todas las centrales quedaron sin poder entrar ni siquiera al portal para pagar, y a la mañana siguiente las llamadas a atención se multiplicaron. El operador cambió dos cosas: el despliegue pasó a ser por etapas, empezando por el gemelo de respaldo de una sola central, y la verificación posterior agregó una prueba concreta, una sesión simulada en estado suspendido que tiene que poder abrir el portal.

> **En la práctica.** Para el resto del operador, este camino se ve como un calendario predecible: los cambios de configuración de los BNG salen en ventanas conocidas, de madrugada, un par de equipos por noche, y cada uno queda registrado con su solicitud, su aprobación y sus números de antes y después. Si atención recibe a la mañana siguiente una ola de llamadas de una zona, el NOC puede ver en un minuto si hubo un cambio esa noche, en qué equipo y quién lo aprobó, y volver atrás con un comando mientras se investiga. Y cuando un cambio sale mal, la pregunta del día siguiente no es «¿quién fue?», sino «¿qué prueba temprana agregamos para que no vuelva a pasar?».

La segunda etapa de Las Acacias entró en los dos BNG en dos noches distintas, sin que ningún cliente lo notara. La idea con la que cierra este capítulo, y la parte 4 del curso, es esta: **ningún cambio llega a producción sin pasar por pruebas, un equipo de respaldo y una verificación con números.**

### Pruébate

- **¿Qué tipo de error atrapan las pruebas de los datos que no puede atrapar un modelo YANG?**
  Respuesta: Las reglas que miran varios datos a la vez: que dos pools no se pisen, que las IP fijas queden fuera de los pools, que los perfiles del contrato existan en todos los BNG o que los dos BNG de un par tengan las mismas zonas.
- **¿Para qué sirven las pruebas de archivo dorado?**
  Respuesta: Para proteger las plantillas: guardan la configuración esperada de cada BNG y fallan si una plantilla cambiada produce otra cosa, de modo que la revisión muestra el efecto exacto del cambio en cada equipo.
- **¿Por qué el despliegue empieza por el BNG que está en espera y no por el activo?**
  Respuesta: Porque si la configuración nueva tiene un problema, las sesiones de esa zona las sigue atendiendo el activo con la configuración conocida, y nadie lo nota. Recién después de verificar y observar el gemelo se toca el activo.
- **¿Por qué no se cambian los dos BNG de un par en la misma ventana de mantenimiento?**
  Respuesta: Para que siempre quede un equipo con la configuración conocida, que pueda tomar las sesiones si el cambio resulta malo.
- **Una verificación con números falla a los diez minutos de confirmar el cambio. ¿Sirve `cancel-commit`? ¿Qué se hace?**
  Respuesta: No: el commit ya se confirmó y no hay nada pendiente. Se aplica la versión anterior del repositorio por la tubería, con commit confirmado, y después se registra la vuelta atrás con un `git revert`.
- **¿Cuáles son las tres clases de deriva y qué se hace con cada una?**
  Respuesta: El ruido (valores por defecto, orden, fechas), que se normaliza e ignora; el cambio que debe quedar, que se incorpora al repositorio con una solicitud de cambio; y el cambio que no debe quedar, que se corrige volviendo a aplicar la configuración del repositorio.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es un despliegue «canario» y de dónde viene el nombre?
   Pista: busca «canary deployment origen».
2. ¿Qué diferencia hay entre integración continua, entrega continua y despliegue continuo?
   Pista: busca «continuous integration delivery deployment diferencias».
3. ¿Qué es Batfish y cómo puede analizar una configuración de red sin aplicarla a ningún equipo?
   Pista: busca «Batfish network configuration analysis».
4. ¿Qué es un análisis posterior sin culpables (*blameless postmortem*) y por qué lo usan los equipos de operación?
   Pista: busca «blameless postmortem SRE».
5. ¿Cómo se define una topología en containerlab y qué sistemas de red virtuales soporta?
   Pista: busca «containerlab topology file kinds».

### Para saber más

- [containerlab, laboratorios de red con contenedores (inglés)](https://containerlab.dev/) · herramienta
- [Escala y alta disponibilidad, capítulo del curso BNG](https://aaramirez.github.io/bng/10-escala-y-alta-disponibilidad.html) · lectura
- [Reconciliación y deriva, capítulo del curso Gestores de OLT](https://aaramirez.github.io/gestores-de-olt/11-reconciliacion-y-deriva.html) · lectura
- [El NOC, capítulo 31 de Cómo funciona un telco](https://aaramirez.github.io/telco/31-el-noc.html) · lectura
- [RFC 6241: NETCONF, con el commit confirmado (inglés)](https://www.rfc-editor.org/rfc/rfc6241) · norma

---

# Cuando vuelve la luz: escala y alta disponibilidad de RADIUS

*Un servidor RADIUS pasa el día contestando unos pocos pedidos por segundo, hasta que vuelve la luz en la zona norte y veinte mil casas piden sesión en el mismo minuto. Este capítulo dimensiona el lado del software para ese minuto: la base de datos que no da abasto, los reintentos que empeoran todo, los límites que lo frenan y el segundo servidor que entra cuando el primero se cae.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/automatizacion-del-bng/13-cuando-vuelve-la-luz.html.

Es martes y es la una y cuarto de la madrugada. Hace hora y media que una falla en una subestación dejó sin energía la zona norte de la ciudad: Las Acacias y una docena de barrios más, unas veinte mil casas con fibra de Fibra Ejemplo. Ramiro, el desarrollador líder del servicio de órdenes y del servidor RADIUS, no está de guardia, pero dejó el teléfono con sonido. Sabe que lo difícil no fue el apagón. Lo difícil viene ahora.

Vuelve la luz. En menos de dos minutos, veinte mil equipos de fibra se encienden, se sincronizan con su OLT y piden sesión a `BNG-NORTE-1` y `BNG-NORTE-2`. Cada pedido de sesión se convierte en una pregunta a `radius-1` o a `radius-2`, y cada pregunta, en varias consultas a la base de suscriptores. A la una y diecisiete, el tablero de Rodrigo, el ingeniero de guardia del NOC, muestra que el tiempo de respuesta de RADIUS pasó de 4 milisegundos a 6 segundos. Los BNG empiezan a repetir los pedidos. Los equipos de las casas, también.

Este capítulo cuenta qué pasa en el servidor ese minuto y cómo se construye para que a la una y veinte todos naveguen.

## La tormenta de sesiones en una línea

La **tormenta de sesiones** (*session storm*, también *login storm*) es el aluvión de pedidos de sesión que llega al BNG cuando miles de equipos se encienden a la vez, por ejemplo al volver la luz. El curso «BNG» la cuenta desde el lado de la red en [Escala y alta disponibilidad](https://aaramirez.github.io/bng/10-escala-y-alta-disponibilidad.html): el plano de control del BNG se llena, los equipos de las casas reintentan y, sin un **límite de tasa** (*rate limiting*), el BNG trabaja al cien por ciento y casi nadie entra.

Aquí miramos el otro lado del cable. Cada sesión que el BNG intenta abrir es un **Access-Request** (pedido de acceso) al servidor RADIUS (*Remote Authentication Dial-In User Service*, servicio de autenticación remota de usuarios), y cada sesión que abre manda después un **Accounting-Request** de inicio (el registro de contabilidad que dice «esta sesión empezó»). Si el BNG está bien protegido pero el servidor RADIUS no, el cuello de botella solo se muda de lugar: el BNG acepta los pedidos a tiempo, los reenvía al servidor y el servidor tarda tanto en contestar que el BNG los da por perdidos.

> **Imagínalo así.** Piensa en la cocina de un restaurante el día de la madre. El salón tiene un portero que deja entrar a la gente de a poco (el límite de tasa del BNG), pero adentro todos los platos pasan por un solo cocinero que tiene que ir a la despensa a buscar cada ingrediente. Si el cocinero tarda, los mozos vuelven a la cocina a preguntar por el mismo pedido, el cocinero se distrae contestando y cocina más lento. Lo que salva la noche no es un portero más estricto, sino que el cocinero tenga los ingredientes a mano, que los mozos no pregunten dos veces y que los postres, que pueden esperar, se preparen en otra mesa.

La despensa es la base de suscriptores, los mozos que preguntan dos veces son las retransmisiones del BNG y los postres son la contabilidad.

*Diagrama: **La tormenta vista desde RADIUS.** Cuatro participantes: el equipo de la casa, `BNG-NORTE-1`, `radius-1` y la base de suscriptores; el tiempo corre hacia abajo. ① El equipo pide sesión y ② el BNG manda el Access-Request. ③ El servidor consulta la base tres veces (la línea, el plan y el estado), pero la base está saturada y tarda. ④ A los 3 segundos el BNG no tiene respuesta y repite el mismo pedido, que entra a la fila detrás de los demás. ⑤ A los 4 segundos el equipo de la casa se cansa y pide sesión de nuevo, con un pedido nuevo. ⑥ Cuando la respuesta del primer pedido llega, ya nadie la espera. A la derecha, la cuenta de la fase: un solo cliente generó tres pedidos y nueve consultas, y ninguno sirvió.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/13-cuando-vuelve-la-luz.html#13-diagrama-1))

La figura muestra la trampa que hace que una tormenta pueda no terminar: **cuando el servidor tarda más que la paciencia de quien pregunta, cada respuesta llega tarde y cada pedido se multiplica.** El servidor trabaja a tope y la cuenta de clientes conectados no sube.

## Dimensionar: autenticaciones, contabilidad y consultas a la base

**Dimensionar** (*dimensioning*) es calcular cuánta carga debe aguantar un sistema y elegir su tamaño. Para el servidor RADIUS de Fibra Ejemplo hay que contar tres cosas por segundo, en un día normal y en el peor minuto.

**Autenticaciones por segundo.** En un día normal son muy pocas, porque una sesión de fibra dura días: unos cientos de casas que reinician su router a lo largo del día. Con unos cien mil clientes en toda la red, el servidor recibe del orden de unas pocas autenticaciones por segundo. En la tormenta de la zona norte, veinte mil equipos que entran en una ventana de unos cuarenta segundos son **unas 500 autenticaciones por segundo**, sin contar reintentos.

**Contabilidad por segundo.** Este es el número que más sorprende a quien llega de otros sistemas, porque nunca descansa. Cada sesión manda un **aviso intermedio** (*Interim-Update*) cada `Acct-Interim-Interval` segundos, que en Fibra Ejemplo son 900 (quince minutos; el detalle está en el capítulo [Contabilidad y registros](https://aaramirez.github.io/automatizacion-del-bng/09-contabilidad-y-registros.html)). Cien mil sesiones ÷ 900 segundos son **unos 111 registros por segundo**, todo el día. En la tormenta se suman los registros de inicio de las sesiones nuevas: otros 500 por segundo, justo cuando las autenticaciones están en su pico.

**Consultas a la base.** Una autenticación no es una consulta, son varias. El servidor del curso (`radius_servidor`) busca la línea para saber de quién es, lee el plan del cliente y su estado (activo, suspendido, en portal) y, si hace falta, la IP fija. Son tres consultas por pedido en el diseño simple. Cada registro de contabilidad es al menos una escritura. Así, el peor minuto pide a la base:

| Qué llega | Por segundo | Consultas por cada uno | Consultas por segundo |
|---|---|---|---|
| Autenticaciones de la tormenta | 500 | 3 lecturas | 1.500 |
| Registros de inicio | 500 | 1 escritura | 500 |
| Avisos intermedios de toda la red | 111 | 1 escritura | 111 |
| **Total** |  |  | **unas 2.100** |

Una base de datos relacional modesta en un servidor común contesta miles de consultas simples por segundo, así que la cuenta parece holgada. No lo es, por dos motivos. El primero: estos números no incluyen reintentos, y la sección siguiente muestra que, si el servidor se atrasa, los reintentos pueden duplicar o triplicar la carga. El segundo: las escrituras de contabilidad compiten con las lecturas de autenticación por los mismos discos y los mismos bloqueos.

*Diagrama: **Un día normal frente al peor minuto.** Tres pares de barras, en escala logarítmica, con la carga de un día normal (gris) y la del minuto en que vuelve la luz en la zona norte (color): autenticaciones por segundo (unas 3 frente a 500), registros de contabilidad por segundo (111 frente a 611) y consultas a la base por segundo (unas 120 frente a unas 2.100). La línea punteada de cada fila es la capacidad de ejemplo de un servidor: las autenticaciones y la contabilidad caben, pero la base queda justa aun sin reintentos. Números de ejemplo.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/13-cuando-vuelve-la-luz.html#13-diagrama-2))

La regla de dimensionamiento que sale de esta cuenta es la misma del BNG: **no se dimensiona para el promedio, sino para el minuto en que vuelve la luz**, y se dimensiona para que un solo servidor aguante toda la carga, porque el otro puede estar caído justo esa noche.

Falta un número: la **latencia** (*latency*), cuánto tarda el servidor en contestar. Se mide con **percentiles** (*percentiles*): el **p95** es el tiempo por debajo del cual contestan 95 de cada 100 pedidos. En un día normal ronda unos pocos milisegundos; lo que no debe pasar nunca, ni en la tormenta, es el **tiempo de espera** (*timeout*) del BNG: 3 segundos.

## El cuello de botella es la base: conexiones reutilizadas, réplicas y caché

Cuando un servidor RADIUS se pone lento, casi nunca es por el protocolo: armar y firmar un paquete cuesta microsegundos. Lo que cuesta milisegundos es ir a la base, y lo que cuesta segundos es hacer fila para ir. Hay tres herramientas para cuidar ese recurso.

### Conexiones reutilizadas

Abrir una conexión a una base de datos cuesta caro, y un servidor que abre una por cada pedido gasta en eso más tiempo que en la consulta misma. La solución es un **grupo de conexiones** (*connection pool*): el servidor abre al arrancar unas pocas conexiones, por ejemplo veinte, y cada pedido toma una prestada y la devuelve al terminar.

El tamaño del grupo también es un límite útil. Si llegan quinientos pedidos a la vez y hay veinte conexiones, solo veinte consultas llegan a la base al mismo tiempo; los demás esperan su turno en el servidor RADIUS. Parece peor, pero es mejor: una base con veinte consultas a la vez contesta rápido, y una base con quinientas se ahoga en bloqueos y no contesta ninguna. FreeRADIUS, el servidor de código abierto que el capítulo [FreeRADIUS por dentro](https://aaramirez.github.io/automatizacion-del-bng/06-freeradius-por-dentro.html) usa como ejemplo, configura este grupo en su módulo SQL con un número inicial y uno máximo de conexiones.

### Réplicas de lectura

La autenticación solo lee; la contabilidad y el servicio de órdenes escriben. Eso permite separar el trabajo: una base **principal** (*primary*) recibe todas las escrituras y las copia a una o más **réplicas de lectura** (*read replicas*), que contestan las consultas de autenticación. Así, la avalancha de registros de inicio no frena las lecturas, y si hace falta más capacidad de lectura se agrega otra réplica.

El precio es la **demora de réplica** (*replication lag*): una réplica va unos milisegundos, o a veces segundos, por detrás de la principal. Si el servicio de órdenes acaba de cortar a Marcos Ibáñez y la réplica todavía no se enteró, un pedido de sesión de Marcos en ese segundo podría leer el estado viejo. Por eso el orden de los pasos del capítulo [El servicio de órdenes](https://aaramirez.github.io/automatizacion-del-bng/08-el-servicio-de-ordenes.html) importa: primero se escribe la base, después se manda el CoA, y para entonces la réplica normalmente ya tiene el dato. Para los casos que no admiten esa demora, el servidor puede leer de la principal.

### Caché

La herramienta más poderosa es no ir a la base. Una **caché** (*cache*) es una copia en memoria de lo que se consultó hace poco, con un **tiempo de vida** (*TTL*, *Time To Live*) después del cual se descarta. La parte que menos cambia es la que más se repite: los planes. `PLAN-200` y `PLAN-500` tienen los mismos atributos para todos sus clientes y cambian unas pocas veces al año. Guardarlos en memoria con un tiempo de vida de un minuto elimina una de las tres consultas de cada autenticación.

Lo que identifica a cada cliente, en cambio, pide más cuidado. Guardar «la línea `OLT-NORTE-1 xpon 0/5/3:1` es de Elena Paredes, activa, `PLAN-500`» durante una hora haría que un corte tardara una hora en tener efecto en una sesión nueva. Hay dos salidas. La primera, tiempos de vida cortos, de segundos, que en la tormenta igual ayudan porque los reintentos de un mismo equipo llegan muy juntos. La segunda, más precisa: **invalidar** (*invalidate*) la entrada cuando cambia. El servicio de órdenes, al cortar a Marcos, borra su entrada de la caché en el mismo paso en que escribe la base. Con eso, la caché puede durar mucho y nunca miente.

*Diagrama: **El lado del software, preparado para la tormenta.** A la izquierda, `BNG-NORTE-1` y `BNG-NORTE-2`; en el medio, `radius-1` y `radius-2`, cada uno con su caché de planes y clientes y su grupo de conexiones. A la derecha, la base: la principal recibe las escrituras del servicio de órdenes y las copia a dos réplicas de lectura, que contestan las autenticaciones. Abajo, el camino de la contabilidad: los dos servidores escriben cada registro en una cola, y un proceso aparte lo guarda en la base de contabilidad por lotes. Las flechas gruesas son el camino de la autenticación, que tiene que contestar en milisegundos; las punteadas, el de la contabilidad, que puede esperar.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/13-cuando-vuelve-la-luz.html#13-diagrama-3))

## Reintentos que empeoran la tormenta, y los límites que la frenan

Ahora el mecanismo que convierte un servidor lento en un servidor caído. En una tormenta hay **tres** relojes que disparan reintentos, y se suman.

1. **El del BNG hacia RADIUS.** El BNG espera la respuesta 3 segundos. Si no llega, repite el mismo pedido, con el mismo identificador. RADIUS viaja sobre **UDP** (*User Datagram Protocol*, protocolo de datagramas de usuario), que no confirma la entrega, así que el reintento es la única forma de recuperar un paquete perdido.
2. **El del equipo de la casa hacia el BNG.** Con IPoE, el equipo repite su pedido DHCP a los 4 segundos, luego a los 8, a los 16, y así; con PPPoE, repite su aviso de descubrimiento. Cada repetición que llega al BNG es un pedido nuevo, con otro identificador, y se convierte en otro Access-Request.
3. **El del propio servidor hacia la base.** Si el código reintenta una consulta que tardó, suma carga justo a la base saturada.

Si el servidor contesta en milisegundos, ningún reloj se dispara; si tarda más de 3 segundos, todos. Un cliente puede generar, en diez segundos, cuatro o cinco pedidos, y el servidor contesta los primeros cuando ya nadie los espera. Ese trabajo inútil le roba tiempo a los pedidos que todavía sirven, la fila crece y la respuesta tarda más. Es el **colapso por congestión** (*congestion collapse*) que el curso «BNG» describe para el BNG, ahora en el servidor.

### Las defensas del servidor

Contra el reintento del BNG, la defensa es la del capítulo [Un servidor RADIUS para el BNG](https://aaramirez.github.io/automatizacion-del-bng/03-radius-en-bytes.html): **detectar el pedido repetido** (mismo BNG, mismo identificador, mismo contenido) y no procesarlo dos veces. Si la respuesta ya está lista, se devuelve la misma; si el original sigue en proceso, el duplicado se descarta sin hacer nada. La detección de duplicados no es un adorno: en una tormenta, puede ser la mitad de la carga.

Contra la fila que crece, la defensa es **descartar lo viejo** (*load shedding*, desprenderse de carga). Un pedido que lleva más de 3 segundos en la fila ya no le sirve a nadie, porque el BNG lo dio por perdido. Procesarlo es trabajo tirado. El servidor mira la hora de llegada de cada pedido al sacarlo de la fila y, si es demasiado viejo, lo descarta sin consultar la base. Además pone un tope a la fila: si ya hay más pedidos de los que puede contestar en 3 segundos, los nuevos se descartan al llegar. Descartar sin contestar parece cruel, pero el BNG reintenta y el reintento encuentra una fila corta.

> **En la práctica.** FreeRADIUS trae estas defensas en su configuración: el tamaño máximo de la fila de pedidos, el tiempo máximo que un pedido puede estar en proceso y la ventana en que recuerda las respuestas para contestar igual a un pedido repetido. Un servidor propio en Python, como el del curso, tiene que programarlas. Lo que no conviene es contestar un **Access-Reject** (rechazo) cuando el servidor está saturado: el rechazo es definitivo, y algunos equipos esperan mucho antes de volver a intentar. Un pedido descartado se reintenta en segundos; un cliente rechazado puede quedar afuera media hora.

### Las defensas de afuera

Del lado del BNG está el límite de tasa de su plano de control, que el curso «BNG» explica: el BNG acepta solo los pedidos que puede atender a tiempo. Para el servidor RADIUS es un regalo, porque le llega un caudal acotado en lugar de una ola. Por eso el límite de los BNG se fija mirando también la capacidad de RADIUS: si `radius-1` aguanta 600 autenticaciones por segundo con la base sana, la suma de lo que dejan pasar todos los BNG que le preguntan no debería superarla.

La otra defensa es el **retraso aleatorio** (*jitter*): que cada equipo espere un tiempo al azar antes de su primer pedido, o entre reintentos. Veinte mil equipos que esperan entre 0 y 60 segundos al azar convierten una ola de 40 segundos en una de 100, y el pico baja de unos 500 a unos 330 pedidos por segundo. Algunos equipos de casa lo traen y algunos BNG lo aplican al demorar sus respuestas; el código del servidor no lo controla, pero quien dimensiona tiene que saber si existe.

> **Laboratorio interactivo: La avalancha**
>
> Vuelve la luz en 20 000 casas. Mira, segundo a segundo, los pedidos que llegan a RADIUS (con sus reintentos), los que se contestan a tiempo y el porcentaje de casas que ya navega. Empieza sin defensas y agrega una por vez: caché, límites (tasa en los BNG y descarte de lo viejo en el servidor), retraso aleatorio y contabilidad en su propia cola. Después mueve la capacidad de la base y busca la combinación más barata que conecta a todos en menos de dos minutos.
>
> Modelo simplificado con números de ejemplo: los equipos tardan entre 60 y 100 s en encender y quedar en línea; cada autenticación cuesta 3 consultas a la base (0,6 con caché), cada registro de contabilidad en la misma fila cuesta 1, el servidor no pasa de 2.000 pedidos por segundo, el BNG espera 3 s y repite una vez, y los equipos reintentan a los 4, 8, 16, 32 y 64 s. Con límites, los BNG dejan pasar 600 pedidos por segundo en total y el servidor descarta los que esperarían más de 3 s.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/13-cuando-vuelve-la-luz.html#13-lab-1

### Práctica (en la terminal): Provoca una tormenta contra tu servidor del curso

Vas a levantar en tu computadora el servidor RADIUS del código de ejemplo y lanzarle la prueba de carga del proyecto: primero por escalones, después como una tormenta de las casas de Las Acacias, con y sin retraso aleatorio, y por último con una base lenta. Todo corre en `127.0.0.1`; ningún paquete sale de tu computadora. Necesitas el proyecto `politicas-bng-ejemplo` instalado con su entorno virtual, como en la práctica del capítulo [El recorrido de una orden](https://aaramirez.github.io/automatizacion-del-bng/02-el-recorrido-de-una-orden.html). Usa una terminal para el servidor y otra para la carga.

```
# Windows (PowerShell)
cd politicas-bng-ejemplo
.venv\Scripts\Activate.ps1
python -m radius_servidor init
python -m radius_servidor --auth 1812 --acct 1813
python -m herramientas.radclient status
python -m herramientas.cargar --rps 50,200,500,1000 --duracion 5
python -m herramientas.cargar --tormenta 512
python -m herramientas.cargar --tormenta 512 --dispersion 5
python -m radius_servidor --auth 1812 --acct 1813 --demora-base 0.01

# macOS y Linux
cd politicas-bng-ejemplo
source .venv/bin/activate
python -m radius_servidor init
python -m radius_servidor --auth 1812 --acct 1813
python -m herramientas.radclient status
python -m herramientas.cargar --rps 50,200,500,1000 --duracion 5
python -m herramientas.cargar --tormenta 512
python -m herramientas.cargar --tormenta 512 --dispersion 5
python -m radius_servidor --auth 1812 --acct 1813 --demora-base 0.01
```

1. Deja el servidor corriendo en la primera terminal. En la segunda, manda un Status-Server con el `radclient` del proyecto: el servidor contesta con un Access-Accept firmado que dice «radius-1 vivo», como pide la [RFC 5997](https://www.rfc-editor.org/rfc/rfc5997) de más abajo.
2. Corre la carga por escalones y anota, para cada uno, los pedidos contestados, los perdidos y la latencia p50 y p95 que resume la herramienta.
3. Corre la tormenta: 512 pedidos de sesión a la vez, uno por casa del barrio (la herramienta repite las líneas de las 202 casas con servicio). Después repítela repartida en 5 segundos (`--dispersion 5`), que es el retraso aleatorio de esta sección, y compara.
4. Detén el servidor con Ctrl+C y levántalo con el último comando, que simula una base que tarda 10 milisegundos en cada consulta. Repite la tormenta sin dispersión.

**Qué observar:** con los escalones bajos, la latencia p95 queda en pocos milisegundos; en algún escalón sube de golpe y aparecen pedidos sin respuesta: ese es el punto en que tu computadora, con SQLite y un solo proceso, deja de dar abasto. La tormenta repartida en 5 segundos tiene menos pedidos perdidos y menos latencia que la de golpe, aunque son las mismas casas. Con la base lenta, el cuello de botella de este capítulo se ve solo: el protocolo es el mismo y lo único que cambió es lo que tarda la base. Los números exactos dependen de tu máquina; lo que importa es la forma. El capítulo [Probar sin clientes reales](https://aaramirez.github.io/automatizacion-del-bng/15-probar-sin-clientes.html) vuelve sobre esta prueba para encontrar el codo con cuidado.

## Varios servidores: balanceo, proxy y Status-Server

Un solo servidor RADIUS es un **punto único de falla** (*single point of failure*): si se cae, ningún cliente nuevo entra en toda la red. Fibra Ejemplo tiene dos, `radius-1` y `radius-2`, con la misma base detrás. La pregunta de diseño es cómo se reparten los pedidos entre ellos.

**Principal y respaldo, en el BNG.** Es la forma más común, y la cuenta el curso «BNG»: el BNG pregunta a `radius-1`; si no contesta en 3 segundos, repite una vez; si sigue sin contestar, lo marca como caído un minuto y pregunta a `radius-2`. Es simple, pero `radius-2` pasa el año ocioso y nadie sabe si aguanta la carga hasta la noche en que la recibe toda.

**Reparto entre BNG.** Una mejora sin costo: la mitad de los BNG tiene `radius-1` como principal y la otra mitad, `radius-2`. Los dos servidores trabajan todos los días, cada uno con la mitad de la carga, y cada uno es el respaldo del otro. Es la misma idea del reparto activo y activo de los BNG.

**Un balanceador o un proxy en el medio.** Un **balanceador de carga** (*load balancer*) recibe los pedidos de todos los BNG en una sola dirección y los reparte entre varios servidores; los reintentos de un pedido tienen que llegar al mismo servidor que el original, o la detección de duplicados no funciona. Un **proxy RADIUS** (*RADIUS proxy*) hace lo mismo entendiendo el protocolo, y FreeRADIUS puede serlo. Agregar un tercer servidor ya no obliga a reconfigurar cada BNG, pero lo que está en el medio también puede fallar y hay que duplicarlo.

### Saber si el otro está vivo: Status-Server

Las tres formas tienen el mismo problema de fondo: ¿cómo sabe quien pregunta que un servidor está caído? Sin ayuda, solo lo descubre cuando un pedido real no tiene respuesta. Eso tiene tres costos:

- **Los pedidos de la detección se pierden.** Durante los 6 segundos que el BNG espera y repite, cada cliente que pide sesión queda esperando.
- **Volver a probar cuesta clientes.** Pasado el minuto en que lo marcó como caído, el BNG vuelve a mandarle pedidos reales a `radius-1`. Si sigue caído, otros 6 segundos de pedidos perdidos, y así cada minuto.
- **De madrugada nadie se entera.** Si no hay pedidos, nadie sabe que `radius-1` está caído hasta que el primer cliente lo sufre.

La solución es preguntar «¿estás vivo?» con un paquete que no sea un pedido de un cliente. Es el **Status-Server** (código 12 de RADIUS), cuyas prácticas fija la **[RFC 5997](https://www.rfc-editor.org/rfc/rfc5997)**. Quien pregunta (el BNG, un proxy o un balanceador) manda un Status-Server cada pocos segundos a cada servidor; el servidor, si está vivo, contesta con un **Access-Accept** (en el puerto de autenticación, 1812) o con un **Accounting-Response** (en el de contabilidad, 1813). El paquete lleva el atributo `Message-Authenticator`, una firma que el capítulo [Seguridad](https://aaramirez.github.io/automatizacion-del-bng/14-seguridad.html) explica, para que nadie pueda falsificarlo. Y un servidor nunca reenvía un Status-Server: la respuesta habla de él, no de alguien detrás.

La RFC desaconseja la alternativa que muchos usaban: un **usuario de prueba** con el que se manda un Access-Request para ver si el servidor contesta. Ensucia la base, sus rechazos se confunden con los reales y es una cuenta que funciona.

*Diagrama: **Status-Server: saber quién está vivo sin gastar clientes.** Tres participantes: `BNG-NORTE-1`, `radius-1` y `radius-2`; el tiempo corre hacia abajo. ① Cada 6 segundos el BNG manda un Status-Server a cada servidor y ② los dos contestan Access-Accept. ③ `radius-1` se cae: el siguiente Status-Server queda sin respuesta, y el que sigue también. ④ El BNG lo marca como caído y ⑤ los pedidos de los clientes van a `radius-2` sin esperar. ⑥ El BNG sigue mandando Status-Server a `radius-1`, nunca un pedido real. ⑦ Cuando `radius-1` vuelve y contesta, el BNG le devuelve su parte de la carga. A la derecha, el tiempo de cada fase.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/13-cuando-vuelve-la-luz.html#13-diagrama-4))

No todos los BNG del mercado mandan Status-Server, y la norma pide que venga apagado por omisión: hay que encenderlo en cada equipo. Del lado del servidor, contestarlo bien es más que «el proceso está vivo»: un servidor sin conexión a la base no puede autenticar a nadie y no debería contestar. Uno que dice «estoy vivo» y después no contesta los pedidos es peor que uno caído.

> **Laboratorio interactivo: Se cae un servidor**
>
> `radius-1` se cae a los 20 segundos y vuelve cuando tú digas. Elige la carga (una madrugada tranquila, un día normal o una tormenta) y mira, en la línea de tiempo, a qué servidor manda el BNG cada pedido y cuántos se pierden o esperan 6 segundos, con y sin Status-Server. Mueve cada cuánto se manda el Status-Server y el tiempo que el BNG deja marcado como caído a un servidor.
>
> El BNG espera 3 s cada respuesta y repite una vez: sin Status-Server, descubre que un servidor está caído cuando un pedido real lleva 6 s sin respuesta, y vuelve a probarlo con pedidos reales cuando vence el tiempo marcado como caído. Con Status-Server, lo marca caído cuando dos Status-Server seguidos quedan 3 s sin respuesta (o antes, si un pedido real ya esperó 6 s) y lo vuelve a usar cuando contesta uno. radius-1 se cae a los 20 s.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/13-cuando-vuelve-la-luz.html#13-lab-2

### Práctica (en el navegador): Lee lo que la norma pide a quien pregunta

Vas a leer las secciones de la [RFC 5997](https://www.rfc-editor.org/rfc/rfc5997) que fijan cómo debe usar Status-Server un BNG o un proxy. Es una norma corta, informativa, en inglés.

1. Abre la [RFC 5997](https://www.rfc-editor.org/rfc/rfc5997) y busca la sección 2.1.1, *Recommendation against Access-Request*.
2. Ve a la sección 4.1, *Client Requirements*, y anota tres cosas: si Status-Server viene encendido por omisión, qué pasa con el identificador cuando un Status-Server no tiene respuesta (¿se retransmite?) y qué atributo es obligatorio.
3. En la misma sección, sigue el enlace a la [RFC 5080](https://www.rfc-editor.org/rfc/rfc5080), sección 2.2.1, y lee cómo se decide cuándo mandar el siguiente paquete de vigilancia.
4. Vuelve a la sección 6 de la [RFC 5997](https://www.rfc-editor.org/rfc/rfc5997) y mira los ejemplos de paquetes.

**Qué observar:** que un Status-Server sin respuesta no se repite como un pedido común, sino que se manda uno nuevo con otro identificador; que debe llevar siempre `Message-Authenticator`, porque si no cualquiera podría falsificar respuestas y hacer creer que un servidor caído está vivo; y que la norma pide no crear usuarios de prueba. Compara eso con lo que hace el BNG de la sección anterior sin Status-Server: detectar la falla con clientes reales.

## Si todo falla: rechazar a todos o dejar entrar con una regla de respaldo

Los dos servidores pueden caer a la vez: basta con que compartan algo que falle, como la base, la red o una versión con un error. Entonces el BNG no puede abrir sesiones nuevas, y qué hacer con los clientes que llegan es una decisión de negocio. El curso «BNG» presenta las dos opciones desde el equipo: nadie entra, o entran con un perfil de respaldo configurado en el BNG, por ejemplo `PLAN-200`.

Desde el software hay una tercera opción, que empieza antes: **reducir lo que tiene que estar vivo para autenticar.** El servidor RADIUS puede seguir contestando aunque la base principal esté caída, si tiene lo necesario más cerca.

- **Las réplicas siguen leyendo.** Si cae la principal, las réplicas tienen los datos hasta el último segundo copiado. Las autenticaciones siguen; lo que se detiene son las órdenes del negocio, que esperan en la cola del servicio de órdenes.
- **Una copia local de último recurso.** Cada servidor RADIUS puede guardar en su propio disco una copia de la base, con la línea, el plan y el estado de cada cliente, y refrescarla cada pocos minutos. Si no llega a ninguna base, contesta con esa copia y lo anota. Un cliente cortado hace diez minutos podría entrar como activo; para el negocio, casi siempre es mejor que dejar afuera a toda una zona.
- **Degradar con criterio.** Si el servidor no puede leer el plan de un cliente pero sí sabe que la línea existe, puede aceptar con el plan básico y una marca en `Class`, la nota que el BNG devuelve en cada registro de contabilidad, para que el servicio de órdenes la corrija con un CoA cuando vuelva todo.

Esa decisión no se improvisa la noche del problema: se aprueba antes con negocio y finanzas, se programa y se prueba con el simulador del capítulo [Probar sin clientes reales](https://aaramirez.github.io/automatizacion-del-bng/15-probar-sin-clientes.html).

> **Un caso real.** Un operador FTTH de la región tenía dos servidores RADIUS en máquinas distintas, pero los dos leían la misma base de datos en un único servidor. Una madrugada, una tarea de mantenimiento de la base la bloqueó durante doce minutos. Los dos servidores RADIUS contestaban la vigilancia, así que los BNG no pasaron a ninguna regla de respaldo, pero no podían autenticar a nadie. Coincidió con el regreso de la luz en un barrio, que pasó la madrugada sin servicio. El operador hizo tres cambios: el servidor dejó de contestar la vigilancia cuando no llegaba a la base, agregó réplicas de lectura en otra máquina y una copia local de último recurso en cada servidor, y prohibió las tareas que bloquean la base fuera de una ventana de mantenimiento con aviso al NOC.

## La contabilidad en cola, para que no compita con las autenticaciones

Queda la última pieza de la analogía: los postres. Un pedido de autenticación tiene que contestarse en milisegundos, porque hay un cliente esperando para navegar. Un registro de contabilidad no: el BNG necesita que el servidor confirme que lo recibió, pero guardarlo en la base puede esperar unos segundos o unos minutos sin que nadie lo note. El BNG reintenta hasta recibir el **Accounting-Response** (la confirmación), así que lo único urgente es contestar.

Por eso el diseño robusto separa los dos caminos. Cuando llega un registro de contabilidad, el servidor hace lo mínimo: lo valida, lo escribe en una **cola** (*queue*) duradera, contesta el Accounting-Response y sigue. Un proceso aparte, el **escritor por lotes** (*batch writer*), saca los registros de la cola de a cientos y los guarda en la base de contabilidad con una sola operación. Guardar quinientos registros juntos cuesta mucho menos que quinientas escrituras sueltas.

*Diagrama: **La contabilidad, por su propio camino.** Cuatro participantes: el BNG, el servidor RADIUS, la cola y el escritor por lotes con la base de contabilidad; el tiempo corre hacia abajo. ① El BNG manda el registro de inicio de la sesión de Elena. ② El servidor lo valida y lo escribe en la cola, en menos de un milisegundo, y ③ contesta el Accounting-Response. ④ Mientras tanto siguen llegando registros. ⑤ Cada segundo, o cada 500 registros, el escritor saca un lote de la cola y ⑥ lo guarda en la base con una sola escritura; ⑦ también actualiza la tabla de sesiones vivas. A la derecha, el tiempo de cada fase: el BNG espera milisegundos; la base recibe un lote por segundo en lugar de quinientas escrituras.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/13-cuando-vuelve-la-luz.html#13-diagrama-5))

La cola tiene que ser **duradera** (*durable*): un archivo en disco que se escribe antes de contestar, o un sistema de colas del mercado, como RabbitMQ, Kafka o Redis con persistencia. Una lista en la memoria del proceso no sirve: si el servidor cae, el BNG ya recibió la confirmación y no repetirá el registro.

Hay un costo que conviene ver: la **tabla de sesiones vivas** (*live sessions table*), la que dice en qué BNG está cada cliente y que el servicio de órdenes usa para saber adónde mandar un CoA, ahora se actualiza con unos segundos de atraso. Si en ese segundo llega un corte, el servicio de órdenes podría no encontrar la sesión recién abierta. La reconciliación del capítulo [El servicio de órdenes](https://aaramirez.github.io/automatizacion-del-bng/08-el-servicio-de-ordenes.html) es la red que atrapa esos casos, y un número a vigilar en el tablero del capítulo [Operar y elegir](https://aaramirez.github.io/automatizacion-del-bng/16-operar-y-elegir.html) es justamente cuántos registros esperan en la cola.

Con la caché, las réplicas, la detección de duplicados, el descarte de lo viejo, el límite de los BNG y la contabilidad en su cola, el tiempo de respuesta de RADIUS no pasa de unos milisegundos aun en el pico, y a la una y diecinueve la zona norte vuelve a tener las sesiones de antes del apagón. Ramiro ve la curva subir sin un escalón y vuelve a dormir.

La regla con la que cierra este capítulo: **el servidor RADIUS se dimensiona para el minuto en que vuelve la luz, y la base de datos es lo primero que se protege.**

### Pruébate

- **Con cien mil sesiones y un aviso intermedio cada 900 segundos, ¿cuántos registros de contabilidad por segundo recibe el servidor en un día normal?**
  Respuesta: Unos 111 (100.000 ÷ 900), todo el día, aunque nadie abra sesiones nuevas.
- **¿Por qué un servidor RADIUS que tarda más de 3 segundos en contestar recibe más pedidos, y no menos?**
  Respuesta: Porque el BNG repite el pedido a los 3 segundos y el equipo de la casa repite el suyo a los 4; cada repetición entra a la fila, y el servidor gasta trabajo en pedidos que ya nadie espera.
- **¿Qué problema trae leer de una réplica y cómo lo evita el servicio de órdenes?**
  Respuesta: La demora de réplica: la réplica puede tener por unos instantes el estado viejo de un cliente. El servicio de órdenes escribe primero la base y después manda el CoA, y para los casos que no admiten demora se lee de la principal.
- **¿Por qué es mejor descartar en silencio un pedido viejo que contestar un Access-Reject cuando el servidor está saturado?**
  Respuesta: Porque el rechazo es definitivo y algunos equipos esperan mucho antes de volver a intentar, mientras que un pedido sin respuesta se reintenta en segundos y encuentra una fila más corta.
- **¿Qué ventajas tiene Status-Server sobre un usuario de prueba para saber si un servidor está vivo?**
  Respuesta: No necesita una cuenta falsa en la base, no se confunde con rechazos reales, lleva firma obligatoria, ningún proxy lo reenvía y permite volver a probar un servidor caído sin gastar pedidos de clientes.
- **¿Por qué la cola de contabilidad tiene que ser duradera?**
  Respuesta: Porque el servidor ya contestó el Accounting-Response al BNG, que no va a repetir el registro; si la cola vive solo en memoria y el servidor cae, esas sesiones se pierden.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es la teoría de colas y qué dice la ley de Little sobre la relación entre la fila, el caudal y la espera?
   Pista: busca «ley de Little L = λW».
2. ¿Cómo funciona la replicación de PostgreSQL o MySQL por debajo, y qué diferencia hay entre replicación sincrónica y asincrónica?
   Pista: busca «streaming replication synchronous asynchronous».
3. ¿Qué es el retroceso exponencial con *jitter* completo y por qué los servicios en la nube lo recomiendan para los reintentos?
   Pista: busca «exponential backoff full jitter».
4. ¿Qué es un disyuntor (*circuit breaker*) en el diseño de software y en qué se parece a marcar un servidor como caído?
   Pista: busca «circuit breaker pattern».
5. ¿Cómo se usa *anycast* para repartir servicios como DNS entre varios sitios, y por qué es menos común con RADIUS?
   Pista: busca «anycast DNS RADIUS stateful UDP».

### Para saber más

- [RFC 5997: Use of Status-Server Packets in RADIUS (inglés)](https://www.rfc-editor.org/rfc/rfc5997) · norma
- [RFC 5080: Common RADIUS Implementation Issues and Suggested Fixes (inglés)](https://www.rfc-editor.org/rfc/rfc5080) · norma (reintentos, duplicados y vigilancia)
- [Escala y alta disponibilidad, del curso BNG](https://aaramirez.github.io/bng/10-escala-y-alta-disponibilidad.html) · lectura (la tormenta desde la red)
- [Handling Overload, del libro de SRE de Google (inglés)](https://sre.google/sre-book/handling-overload/) · lectura
- [Timeouts, retries and backoff with jitter (Amazon Builders' Library, inglés)](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/) · lectura

---

# Seguridad: secretos, red de gestión y auditoría

*Quien controla RADIUS decide quién navega, con qué velocidad y quién queda cortado. Este capítulo protege esa llave en el tramo que le toca al software del operador: la firma exigida en cada BNG, un secreto distinto por equipo y fuera del código, quién puede mandar un CoA y el registro que permite responder, meses después, quién cortó a un cliente y por qué.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/automatizacion-del-bng/14-seguridad.html.

Un lunes a las nueve, Lucía, agente de atención, recibe una llamada que no sabe cómo contestar. Raquel Montes, de la casa 143 de Las Acacias, está sin Internet desde las ocho y dice que no debe nada: pagó su factura el viernes. En la pantalla de Lucía la cuenta aparece al día, pero la sesión de Raquel está en `SUSPENDIDO`, con el portal de pago. Alguien la cortó. ¿Quién? ¿Un proceso del sistema de facturación, un error del servicio de órdenes, un técnico que se equivocó de línea o alguien que no debía poder hacerlo?

Esa pregunta tiene que tener respuesta en minutos, y para eso el sistema se diseña desde el primer día con la seguridad adentro. El servidor RADIUS y el servicio de órdenes de Fibra Ejemplo deciden quién navega, a qué velocidad y quién queda cortado. Un atacante que logre hablar con ellos en su idioma puede regalar 500 Mbps, cortar a un barrio entero o meterse en la red como si fuera un cliente. Por eso Irene, la responsable de seguridad que ya revisó el gestor de OLT, pide para este sistema lo mismo que para aquel: una firma que no se pueda falsificar, secretos que nadie tenga escritos, un solo sistema autorizado a dar órdenes y un registro de cada una.

## Lo que ya está en otros cursos y lo que se aplica aquí

El protocolo RADIUS tiene debilidades conocidas desde hace años: protege la integridad de los paquetes con **MD5** (*Message-Digest 5*, un algoritmo de resumen que ya no se considera seguro) y un **secreto compartido** (*shared secret*), una clave que conocen el BNG y el servidor. En 2024 se publicó **Blast-RADIUS** (CVE-2024-3596, [blastradius.fail](https://www.blastradius.fail/)), un ataque que permite a quien está en el camino convertir un rechazo en una aceptación cuando las respuestas no llevan firma; y existe **RadSec** ([RFC 6614](https://www.rfc-editor.org/rfc/rfc6614)), que mete RADIUS dentro de un canal cifrado. Las tres cosas, el protocolo byte por byte y el ataque paso a paso, están en [RADIUS y AAA](https://aaramirez.github.io/radius-y-aaa/temario.html).

Aquí importa cómo se aplica eso entre los BNG de Fibra Ejemplo y su servidor: qué se configura en cada equipo, qué se programa en el servidor y cómo se comprueba, todos los días, que toda la flota cumple. La seguridad del gestor de OLT, con su bóveda de credenciales, sus roles y su auditoría de comandos, está en [Seguridad](https://aaramirez.github.io/gestores-de-olt/15-seguridad.html) del curso «Gestores de OLT»; este capítulo no la repite, y se concentra en lo propio de RADIUS.

> **Imagínalo así.** Piensa en la sala de cajas de seguridad de un banco. La puerta de la sala tiene una sola llave por sucursal, y nunca la misma en dos sucursales: si se pierde una, solo hay que cambiar esa cerradura. Cada orden de abrir una caja llega firmada, y el guardia compara la firma antes de abrir. La sala está en un piso al que solo llega un ascensor con tarjeta. Y en la entrada hay un libro donde se anota quién pidió abrir qué caja, cuándo y por qué orden. Si un cliente dice que alguien abrió su caja, el banco no adivina: abre el libro.

Las cinco secciones que siguen son esas cinco piezas: la firma, el canal, la llave, el ascensor y el libro.

## Exigir Message-Authenticator en cada BNG

### La firma de cada paquete

RADIUS tiene un atributo pensado para firmar paquetes completos: **Message-Authenticator** (el atributo 80). Lo definió la [RFC 2869](https://www.rfc-editor.org/rfc/rfc2869) y lo precisó la [RFC 3579](https://www.rfc-editor.org/rfc/rfc3579): es un **HMAC-MD5** (*Hash-based Message Authentication Code*, código de autenticación de mensajes basado en un resumen) de todo el paquete, calculado con el secreto compartido como clave. Quien no conoce el secreto no puede calcularlo, y si alguien cambia un solo byte del paquete en el camino, la firma deja de coincidir y el paquete se descarta.

Durante décadas, el atributo fue opcional en los pedidos y respuestas comunes. Blast-RADIUS mostró por qué eso ya no alcanza: sin él, el resto del paquete queda protegido solo por un cálculo con MD5 que un atacante en el camino puede manipular. La defensa que recomiendan los autores del ataque y los fabricantes de servidores es concreta:

1. **Todos los Access-Request llevan `Message-Authenticator`**, y el servidor descarta los que no lo traen.
2. **Todas las respuestas a un Access-Request lo llevan, y como primer atributo.** Así el BNG puede comprobar la firma antes de leer nada más.
3. **El BNG descarta las respuestas sin firma.**

*Diagrama: **Un Access-Accept firmado, casilla por casilla.** De izquierda a derecha, las partes del paquete que `radius-1` le devuelve a `BNG-NORTE-1` por la sesión de Elena: el código (2, Access-Accept), el identificador, el largo y el autenticador de respuesta; después, los atributos. El primero es `Message-Authenticator`, 16 bytes que son el HMAC-MD5 de todo el paquete con `secreto-norte-1` como clave; luego vienen `Framed-Pool`, el perfil `PLAN-200`, `Acct-Interim-Interval` y `Class`. Debajo, dos filas: lo que puede hacer alguien en el camino sin el secreto (leer los atributos, intentar cambiarlos) y lo que pasa si lo intenta (la firma no coincide y el BNG descarta la respuesta).* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/14-seguridad.html#14-diagrama-1))

### Configurarlo en el servidor y en cada BNG

Del lado del servidor, FreeRADIUS lo resuelve con dos opciones que aparecieron en sus versiones posteriores al ataque: `require_message_authenticator`, que exige la firma en los pedidos de cada cliente, y `limit_proxy_state`, que cierra una variante del ataque. Pueden fijarse para todos los clientes o para cada uno, y la primera admite el valor `auto`: el servidor la activa sola para un BNG en cuanto ve llegar su primer pedido firmado. En el servidor propio del curso, `radius_servidor`, la regla equivalente se programa en el punto donde se recibe cada paquete: si es un Access-Request y no trae `Message-Authenticator` válido, se descarta y se cuenta, con el nombre del BNG.

Del lado del BNG, cada fabricante tiene su forma de pedir que firme todos los pedidos y que exija la firma en las respuestas, y en equipos con software viejo puede no existir. Por eso la configuración de los BNG que vive en el repositorio, la del capítulo [Plantillas y fuente de verdad](https://aaramirez.github.io/automatizacion-del-bng/10-plantillas-y-fuente-de-verdad.html), incluye esa línea en la plantilla de cada marca, y la tubería del capítulo [Validar y desplegar sin cortar a nadie](https://aaramirez.github.io/automatizacion-del-bng/12-desplegar-sin-cortar.html) rechaza un cambio que la quite.

### Comprobar que todos lo cumplen

Configurar no es lo mismo que cumplir. Un BNG que alguien tocó a mano, uno que volvió a valores de fábrica o uno de una marca que ignora la opción pueden seguir mandando pedidos sin firma. La forma de saberlo es medir del lado que recibe: el servidor cuenta, por cada BNG, cuántos Access-Request llegaron con firma y cuántos sin ella, y publica ese número en su telemetría (capítulo [Operar y elegir](https://aaramirez.github.io/automatizacion-del-bng/16-operar-y-elegir.html)). La meta es simple: **cero pedidos sin firma, de todos los BNG, todos los días.**

El orden del cambio importa. Si se activa la exigencia en el servidor antes de que todos los BNG firmen, los que no firman se quedan sin clientes. El camino seguro es primero medir; después configurar los BNG que faltan, uno por uno, hasta que el contador de cada uno quede en cero; y recién entonces exigir en el servidor, como recomienda el propio archivo de configuración de FreeRADIUS. Con `auto` el servidor hace parte de ese trabajo, pero el contador sigue siendo la prueba.

### Práctica (en la terminal): Lee la configuración pública de FreeRADIUS y genera un secreto como recomienda

Vas a descargar a tu pantalla el archivo de clientes de ejemplo de FreeRADIUS, en su repositorio público, para leer cómo explica la exigencia de firma y cómo recomienda crear los secretos. Después vas a generar un secreto aleatorio de la forma que recomienda. Solo lees un archivo público y generas un número al azar en tu computadora.

```
# Windows (PowerShell)
curl.exe -s https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/raddb/clients.conf -o clients.conf
Select-String -Path clients.conf -Pattern "require_message_authenticator|limit_proxy_state|BlastRADIUS"
Select-String -Path clients.conf -Pattern "at LEAST 16|count=24" -Context 0,2
python -c "import secrets, base64; print(base64.b64encode(secrets.token_bytes(24)).decode())"

# macOS y Linux
curl -s https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/raddb/clients.conf -o clients.conf
grep -n -E "require_message_authenticator|limit_proxy_state|BlastRADIUS" clients.conf
grep -n -A2 -E "at LEAST 16|count=24" clients.conf
python3 -c "import secrets, base64; print(base64.b64encode(secrets.token_bytes(24)).decode())"
```

1. Abre `clients.conf` con un editor de texto y lee el bloque que rodea `require_message_authenticator`: qué valores admite y qué recomienda.
2. Lee el bloque que empieza en *A note on security*: cuántos caracteres recomienda para un secreto y cuánto tarda alguien con una buena tarjeta gráfica en probar todos los de 8 caracteres.
3. Corre el último comando dos o tres veces y mira el resultado. Es lo mismo que propone el archivo con `dd` y `base64`: 24 bytes al azar escritos como 32 caracteres.
4. Borra `clients.conf` y no guardes los secretos que generaste: eran de prueba.

**Qué observar:** el propio archivo dice que la mejor protección contra Blast-RADIUS es actualizar todos los servidores y poner `require_message_authenticator` en `yes` para todos los clientes, y que el valor `no` existe solo por compatibilidad con equipos viejos. También dice que un secreto escrito a mano no es aleatorio y se adivina fácil. Un secreto como `secreto-norte-1`, el del código de ejemplo del curso, sirve para el laboratorio y para nada más.

## Cuándo vale la pena RadSec, y cuándo basta la red de gestión

La firma impide que alguien falsifique o cambie un paquete, pero no impide que lo lea. Un Access-Request de Fibra Ejemplo lleva la línea del cliente, la dirección física de su equipo y, en las sesiones PPPoE, su usuario; la contabilidad lleva cuánto navegó y desde qué dirección. Todo eso viaja **en claro** (*in clear text*) por UDP, salvo la clave del usuario, que va ofuscada con el secreto.

**RadSec** ([RFC 6614](https://www.rfc-editor.org/rfc/rfc6614)) resuelve eso: RADIUS viaja dentro de una conexión **TLS** (*Transport Layer Security*, seguridad de la capa de transporte) sobre **TCP** (*Transmission Control Protocol*, protocolo de control de transmisión), en el puerto 2083, con certificados en cada punta. Cifra todo, autentica a los dos extremos con certificados en lugar de un secreto que se puede adivinar y, de paso, quita del medio a MD5 como única protección.

La pregunta práctica es cuándo vale el esfuerzo, porque RadSec cuesta: certificados que emitir, renovar y revocar en cada BNG, equipos que no siempre lo soportan y una conexión TCP que se comporta distinto de UDP en una tormenta. Una regla que sirve:

| Por dónde viaja RADIUS | ¿RadSec? |
|---|---|
| Por la red de gestión propia, del BNG al centro de datos, sin salir de equipos del operador | Basta la red de gestión con su filtro, la firma exigida y secretos fuertes; RadSec es una mejora, no una urgencia |
| Entre centrales por enlaces de terceros, alquilados o compartidos | Vale la pena, o un túnel cifrado entre las dos puntas |
| Hacia un servidor en la nube o de otra empresa (por ejemplo, un servicio de RADIUS administrado) | Sí, sin discusión |
| A través de un proxy de un tercero (como en el *roaming* entre redes) | Sí |

En Fibra Ejemplo, los BNG de las ocho centrales llegan al centro de datos por la red de gestión, `10.10.0.0/16`, separada de la de clientes. Noelia, la ingeniera de red dueña de la configuración de los BNG, y Ramiro acordaron una regla escrita: mientras RADIUS no salga de esa red, firma exigida y un secreto por BNG; el día que un servidor se mude a la nube o una central se conecte por un enlace alquilado, ese tramo pasa a RadSec o a un túnel cifrado. Las alternativas, como IPsec, que la propia [RFC 5176](https://www.rfc-editor.org/rfc/rfc5176) recomienda para proteger el CoA, están en el curso de [RADIUS y AAA](https://aaramirez.github.io/radius-y-aaa/temario.html).

## Secretos fuera del código: bóvedas, rotación y uno distinto por BNG

### Uno distinto por BNG

El secreto compartido es la llave de la sala de cajas. Si todos los BNG usan el mismo, quien lo obtenga de uno, por un respaldo de configuración olvidado o un técnico que se fue, puede hacerse pasar por cualquier BNG ante el servidor, o por el servidor ante cualquier BNG. Con un secreto por BNG, el daño queda en un equipo y la rotación es de un equipo. Por eso el código de ejemplo del curso usa `secreto-norte-1` para `BNG-NORTE-1` y `secreto-norte-2` para `BNG-NORTE-2`, nunca el mismo, aunque los dos sean de prueba. La [RFC 5176](https://www.rfc-editor.org/rfc/rfc5176) pide lo mismo para el CoA: un secreto distinto por cada sistema autorizado a mandar órdenes.

Cada secreto tiene que ser **aleatorio y largo**. FreeRADIUS recomienda al menos 16 caracteres y de preferencia 32, sacados de un generador aleatorio, como en la práctica anterior. Un secreto de 8 caracteres se prueba completo en cuestión de horas.

### En una bóveda, no en el código

Un secreto escrito en el código, en el YAML de la configuración del BNG o en una variable de un repositorio termina copiado en el portátil de cada desarrollador, en cada respaldo y en el historial para siempre. La regla es la misma que el curso «Gestores de OLT» aplica a las claves de las OLT: el código sabe **dónde** pedir el secreto, nunca **cuál** es. El secreto vive en una **bóveda de secretos** (*secrets vault*), un servicio que guarda secretos cifrados y los entrega solo a quien tiene permiso, dejando registro. HashiCorp Vault, OpenBao o los servicios de secretos de las nubes son ejemplos del mercado.

En este sistema hay dos consumidores de cada secreto, y los dos lo piden a la bóveda:

- **El servidor RADIUS**, al arrancar, pide la lista de BNG con su secreto. Si la bóveda no está disponible, arranca con la última copia cifrada que tenía en disco.
- **El despliegue de configuración**, al generar la configuración de cada BNG con las plantillas del capítulo [Plantillas y fuente de verdad](https://aaramirez.github.io/automatizacion-del-bng/10-plantillas-y-fuente-de-verdad.html), pide el secreto en el momento de aplicar. En el repositorio, la plantilla tiene una referencia (por ejemplo, «el secreto RADIUS de `BNG-NORTE-1`»), nunca el valor; el diff que revisa una persona muestra que el secreto cambió, no cuál es.

### Rotar sin cortar a nadie

**Rotar** (*rotate*) un secreto es cambiarlo por uno nuevo, cada cierto tiempo o enseguida si hay sospecha de que se filtró. El problema es que el secreto vive en dos lugares, el BNG y el servidor, y no se pueden cambiar en el mismo instante. Si el servidor cambia primero, durante unos minutos rechaza en silencio todos los pedidos de ese BNG, y sus clientes no entran. La salida es una **ventana con dos secretos**.

*Diagrama: **Rotar el secreto de `BNG-NORTE-1` sin cortar a nadie.** Cuatro participantes: la bóveda, el servidor RADIUS, el despliegue de configuración y `BNG-NORTE-1`; el tiempo corre hacia abajo. ① Se genera un secreto nuevo en la bóveda, que guarda los dos. ② El servidor pasa a aceptar los dos para ese BNG: prueba la firma con el nuevo y, si no coincide, con el viejo. ③ El despliegue aplica el secreto nuevo en el BNG, con la transacción del capítulo «Hablarle al BNG». ④ Los pedidos llegan firmados con el nuevo, y el contador del servidor lo confirma. ⑤ Pasada una espera, se retira el viejo de la bóveda y del servidor. A la derecha, el tiempo de cada fase: minutos, con el BNG atendiendo clientes todo el tiempo.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/14-seguridad.html#14-diagrama-2))

FreeRADIUS no acepta dos secretos por cliente en su configuración común, así que con él la ventana se arma de otra forma: durante el cambio, el BNG se registra temporalmente con dos direcciones de origen, o se acepta un corte de unos segundos en una ventana de mantenimiento. Un servidor propio puede programar la ventana directamente, como en la figura. Sea como sea, la rotación de cada BNG queda escrita como un procedimiento automático, porque un procedimiento que se hace a mano una vez al año se hace mal.

## Redes de gestión y quién puede mandar un CoA

Un **CoA** (*Change of Authorization*, cambio de autorización) es la orden más poderosa del sistema: cambia la política de una sesión abierta o la desconecta, en segundos, sin preguntar. El curso «BNG» ya advierte que el BNG solo acepta CoA de una lista corta de sistemas, cada uno con su secreto. Del lado del software, la pregunta es quiénes van en esa lista. La respuesta de Fibra Ejemplo es corta: **solo el servicio de órdenes.** Si hubiera elegido mandar los CoA a través de un proxy, como permite el capítulo [CoA y Disconnect desde el código](https://aaramirez.github.io/automatizacion-del-bng/07-coa-desde-el-codigo.html), la lista serían los servidores RADIUS que los reenvían; la regla no cambia: un solo sistema, conocido y con su secreto.

Eso significa tres barreras, una detrás de otra:

1. **La red.** El puerto 3799 de cada BNG, donde escucha los CoA, solo se alcanza desde la red de gestión, nunca desde la de clientes ni desde Internet. Y dentro de la red de gestión, un filtro deja llegar a ese puerto solo a las dos máquinas del servicio de órdenes. Los equipos de los técnicos, del NOC y de los desarrolladores están en la misma red de gestión, pero no en esa lista.
2. **El BNG.** Su lista de clientes de autorización dinámica tiene solo esas dos direcciones, cada una con su secreto. Un CoA de cualquier otra dirección se descarta aunque traiga un secreto válido.
3. **El paquete.** Cada CoA lleva `Message-Authenticator` y `Event-Timestamp`, la hora en que se emitió, que la [RFC 5176](https://www.rfc-editor.org/rfc/rfc5176) recomienda para que el BNG descarte un CoA viejo que alguien grabó y repite. Eso exige que el servicio de órdenes y los BNG tengan la hora sincronizada.

*Diagrama: **Quién puede hablarle a quién.** Tres franjas: la red de clientes abajo, con las casas de Las Acacias; la red de gestión `10.10.0.0/16` en el medio, con `BNG-NORTE-1`, `BNG-NORTE-2`, los equipos del NOC y los portátiles de los técnicos; y el centro de datos arriba, con `radius-1`, `radius-2`, el servicio de órdenes y la bóveda. Flechas permitidas: de cada BNG a los servidores RADIUS (1812 y 1813), del servicio de órdenes a cada BNG (3799, el CoA) y de los servidores y el despliegue a la bóveda. Flechas cortadas con una cruz: de un portátil de la red de gestión al puerto 3799 de un BNG, y de una casa al servidor RADIUS. El NOC y atención piden cortes y reconexiones a la API del servicio de órdenes, nunca al BNG.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/14-seguridad.html#14-diagrama-3))

¿Y si Rodrigo, de guardia un sábado a las tres, necesita reconectar a un cliente urgente? No manda un CoA desde su portátil con una herramienta de línea de comandos. Usa la misma API del servicio de órdenes que usa el BSS, con su usuario y un rol que le permite reconectar, y queda registrado. Las herramientas como `radclient`, que el capítulo [Probar sin clientes reales](https://aaramirez.github.io/automatizacion-del-bng/15-probar-sin-clientes.html) usa para probar, no tienen lugar en producción para dar órdenes.

Revisar que toda la flota cumple estas reglas es trabajo de todos los días, porque los BNG cambian. Pruébalo con diez.

> **Laboratorio interactivo: Revisa la flota**
>
> Diez BNG de Fibra Ejemplo, con lo que dice el inventario de cada uno: si exige `Message-Authenticator`, la huella de su secreto RADIUS y desde qué direcciones acepta CoA. Marca en cada fila los problemas que veas (no exige firma, comparte secreto con otro BNG, acepta CoA desde una red demasiado amplia) y aprieta «Revisar» para ver qué encontraste, qué se te pasó y qué riesgo trae cada uno.
>
> La huella son los primeros 4 bytes del SHA-256 del secreto: dos huellas iguales son el mismo secreto, sin mostrarlo. El servicio de órdenes está en `10.10.20.31` y `10.10.20.32`; la red de gestión es `10.10.0.0/16`.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/14-seguridad.html#14-lab-1

### Práctica (en la terminal): Mira qué hace el servidor con un secreto equivocado y sin firma

Vas a mandarle al servidor RADIUS del código de ejemplo el mismo pedido de sesión de Elena tres veces: con el secreto de su BNG, con el de otro BNG y sin `Message-Authenticator`. Todo corre en `127.0.0.1`. Necesitas el proyecto `politicas-bng-ejemplo` instalado con su entorno virtual y el servidor corriendo en otra terminal, como en la práctica del capítulo [Cuando vuelve la luz](https://aaramirez.github.io/automatizacion-del-bng/13-cuando-vuelve-la-luz.html).

```
python -m radius_servidor --auth 1812 --acct 1813
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/3:1"
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/3:1" --secreto secreto-norte-2
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/3:1" --sin-ma
python -m soluciones.cap14.revisar_flota
```

1. Con el servidor corriendo, manda el primer pedido. El `radclient` del proyecto pregunta en nombre de `BNG-NORTE-1` y, si no le das otro, usa su secreto de `secretos.yaml`: `secreto-norte-1`. Anota la respuesta.
2. Mándalo con `secreto-norte-2`, el de `BNG-NORTE-2`, y mira cuánto tarda en volver el control a la terminal y qué te sugiere el cliente.
3. Mándalo sin firma (`--sin-ma`) y mira qué pasa.
4. En la terminal del servidor, lee qué registró en cada caso. Después busca en `radius_servidor/servidor.py` dónde se elige el secreto de cada BNG (por su `NAS-Identifier`, porque en tu computadora todos salen de `127.0.0.1`) y dónde se exige `Message-Authenticator`.
5. Corre la revisión automática de la flota que trae el proyecto: revisa la configuración de los BNG del propio proyecto y una flota de práctica de diez BNG, con problemas distintos de los del laboratorio, y una regla más: el largo del secreto.

**Qué observar:** con el secreto correcto llega un Access-Accept con el plan de Elena. Con el equivocado no llega nada: el cliente reintenta con los mismos bytes y se rinde, y el servidor anota que la firma no coincide. Sin firma, tampoco: el servidor descarta el pedido porque exige `Message-Authenticator` (se puede apagar con la opción `--sin-exigir-ma`, solo para ver la diferencia). En ningún caso el servidor contesta un rechazo: no puede firmar una respuesta para alguien que no supo firmar el pedido, y contestar le daría pistas a un atacante. Ese silencio es el síntoma de una rotación de secreto mal hecha: el BNG no recibe rechazos, solo deja de recibir respuestas, y sus clientes no entran.

## Auditoría: quién cortó, reconectó o cambió qué, cuándo y por qué orden

Volvamos a Raquel. Para contestar «¿quién me cortó?» hace falta el libro de la entrada del banco: una **auditoría** (*audit trail*, rastro de auditoría), el registro de cada acción que cambia el servicio de un cliente, escrito de forma que no se pueda borrar ni cambiar después.

### Qué se anota

Cada orden que el servicio de órdenes recibe y ejecuta deja una entrada con siete datos:

- **Quién la pidió:** el sistema de origen (el BSS, el lote de cobranza, la API del NOC) y, si fue una persona, su usuario.
- **Qué pidió:** cortar, reconectar o cambiar de plan, con el plan nuevo.
- **A quién:** el cliente y su línea, por ejemplo `OLT-NORTE-1 xpon 0/5/2:7`.
- **Por qué:** el número de orden del BSS y su motivo (factura vencida, pago recibido, cambio de plan pedido por el cliente).
- **Cuándo:** la hora en que llegó, la hora en que se aplicó en la base y la hora de la respuesta del BNG, todas con la misma referencia de hora.
- **Cómo terminó:** el CoA que se mandó, a qué BNG, con qué `Acct-Session-Id`, y si volvió un ACK o un NAK con su `Error-Cause`.
- **Una referencia común:** un **identificador de correlación** (*correlation ID*), el mismo en el BSS, en el servicio de órdenes, en el registro del servidor RADIUS y, cuando el BNG lo permite, en el propio CoA. Es el hilo que une los registros de todos los sistemas.

*Diagrama: **Una orden de corte y su rastro.** Cinco participantes: el BSS, el servicio de órdenes, la base de suscriptores, `BNG-NORTE-1` y el registro de auditoría a la derecha; el tiempo corre hacia abajo. ① El BSS manda la orden de cortar la línea `0/5/2:7` por la factura vencida, con su número de orden. ② El servicio la guarda y anota «recibida». ③ Cambia el estado del cliente a suspendido en la base y anota «aplicada en la base». ④ Manda el CoA con la política `SUSPENDIDO` a `BNG-NORTE-1`; ⑤ vuelve el CoA-ACK y anota «confirmada por el BNG». Cada anotación lleva el mismo identificador de correlación. Abajo, la regla del registro: se agrega, nunca se cambia ni se borra.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/14-seguridad.html#14-diagrama-4))

### Dónde se guarda

Un registro de auditoría que el propio sistema puede editar no prueba nada. Por eso se escribe en modo **solo agregar** (*append-only*): una tabla donde la cuenta del servicio puede insertar pero no actualizar ni borrar, y una copia que sale enseguida hacia un sistema de registros aparte, administrado por otro equipo. Quien tenga acceso de administrador al servicio de órdenes no debería poder borrar el rastro de lo que hizo. Se guarda el tiempo que fijen las políticas del operador y las leyes del país, que suelen ser años.

La auditoría del servicio de órdenes tiene un punto ciego: solo ve lo que pasa por el servicio. Un CoA mandado desde otro lado no aparece. Por eso se cruza con el registro que el propio BNG manda de cada CoA que recibe, por **syslog** (*system logging*, el registro de eventos del equipo), y se busca lo que no coincide: un CoA en el BNG sin orden en la auditoría es una alarma, no una curiosidad.

Sigue el rastro de Raquel, y de un segundo caso que no se parece.

> **Laboratorio interactivo: Sigue el rastro**
>
> Dos clientes dicen que los cortaron sin deber nada. Para cada caso, mira tres registros (la auditoría del servicio de órdenes, el registro de CoA de `BNG-NORTE-1` y el historial del BSS), filtra por la línea del cliente y une las piezas por la hora y por el identificador de correlación. Después elige quién mandó el corte y desde qué sistema, y mira qué habría que cambiar para que no se repita.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/14-seguridad.html#14-lab-2

En el caso de Raquel, la auditoría responde en un minuto: la orden vino del lote de cobranza del BSS, armado a las seis de la mañana con los datos de la noche anterior, y el pago del viernes se registró recién a las siete y cuarenta, cuando el lote ya estaba armado. Nadie hizo nada indebido, pero la orden era vieja. La corrección no es de seguridad sino de diseño: el servicio de órdenes vuelve a consultar el estado de la cuenta en el BSS justo antes de ejecutar un corte, y si ya no corresponde, lo descarta y lo anota.

## Datos personales en la base y en los registros

La base de suscriptores y los registros de este sistema tienen **datos personales** (*personal data*): nombres, direcciones, líneas, y algo más delicado, el rastro de cuándo navegó cada casa y con qué dirección IP. Con eso se puede saber a qué hora se levanta una familia o si está de vacaciones. La seguridad informática en general está en el curso [Seguridad informática](https://aaramirez.github.io/seguridad-informatica/temario.html); para este sistema bastan cuatro reglas:

- **Lo mínimo en cada lugar.** RADIUS no necesita el nombre ni la dirección postal del cliente: le alcanza con la línea, el plan y el estado. El nombre vive en el BSS. La base de suscriptores guarda un número de cliente para unir con el BSS cuando haga falta.
- **Nada sensible en los registros técnicos.** Los registros del servidor muestran la línea y el número de cliente, nunca la clave PPPoE, que se enmascara siempre, y nunca el secreto de un BNG.
- **Acceso con motivo.** Quien consulta «qué cliente tenía esta IP a esta hora», el pedido típico de una autoridad, lo hace desde una herramienta que pide el número de caso y deja su propio registro de auditoría. El curso «BNG» explica por qué con CGNAT esa pregunta necesita además el puerto.
- **Retención con fecha de fin.** Los registros de contabilidad y de sesiones se guardan lo que pida la ley y se borran después, con un proceso automático que también queda registrado.

> **Un caso real.** Un operador FTTH de la región descubrió, en una revisión de rutina, que todos sus BNG usaban el mismo secreto RADIUS desde hacía años, y que ese secreto estaba escrito en un archivo de configuración de ejemplo dentro de un repositorio interno al que tenían acceso decenas de personas, incluidos proveedores. No había señales de abuso, pero tampoco forma de descartarlo: el servidor no registraba de dónde llegaba cada CoA. El operador rotó los secretos BNG por BNG en dos semanas, uno distinto por equipo y guardados en una bóveda, limitó el puerto de CoA a las máquinas de su sistema de órdenes, activó la firma obligatoria y agregó una alarma que salta con cada CoA que llega a un BNG sin una orden en la auditoría.

La regla con la que cierra este capítulo: **RADIUS es la llave de la red: una firma exigida en cada BNG, secretos rotados, CoA solo desde el sistema de órdenes y un registro de cada orden.**

### Pruébate

- **¿Qué es `Message-Authenticator` y qué tres reglas recomiendan aplicar con él después de Blast-RADIUS?**
  Respuesta: Es el atributo 80, un HMAC-MD5 de todo el paquete con el secreto compartido como clave. Todos los Access-Request deben llevarlo, todas sus respuestas también y como primer atributo, y el BNG debe descartar las respuestas que no lo traigan.
- **¿Por qué no se activa primero la exigencia de firma en el servidor?**
  Respuesta: Porque los BNG que todavía no firman quedarían sin clientes. Primero se mide cuántos pedidos sin firma manda cada BNG, se configuran los que faltan hasta que el contador quede en cero y recién entonces se exige.
- **¿Cuándo vale la pena RadSec en lugar de confiar en la red de gestión?**
  Respuesta: Cuando RADIUS sale de la red propia del operador: enlaces de terceros, servidores en la nube o de otra empresa, o proxies ajenos.
- **¿Por qué un secreto distinto por BNG?**
  Respuesta: Porque si se filtra uno, el daño y la rotación quedan en ese equipo; con un secreto común, quien lo obtiene puede hacerse pasar por cualquier BNG o por el servidor ante todos.
- **¿Qué tres barreras impiden que alguien mande un CoA desde su portátil?**
  Respuesta: El filtro de la red de gestión, que solo deja llegar al puerto 3799 a las máquinas del servicio de órdenes; la lista de clientes del BNG, con solo esas direcciones y su secreto; y la firma y el `Event-Timestamp` del paquete, que impiden falsificarlo o repetirlo.
- **¿Por qué se cruza la auditoría del servicio de órdenes con el registro de CoA del BNG?**
  Respuesta: Porque la auditoría solo ve lo que pasa por el servicio; un CoA que aparece en el BNG sin una orden en la auditoría revela que alguien dio una orden por fuera.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es una colisión de MD5 de prefijo elegido y por qué hizo falta tanto cómputo para el ataque de 2024?
   Pista: busca «chosen-prefix collision MD5».
2. ¿Cómo funciona un HMAC y por qué es más resistente que calcular MD5 sobre el secreto pegado al mensaje?
   Pista: busca «HMAC [RFC 2104](https://www.rfc-editor.org/rfc/rfc2104) length extension».
3. ¿Qué es mTLS y cómo se emiten y revocan certificados para cientos de equipos de red?
   Pista: busca «mutual TLS PKI certificate revocation OCSP».
4. ¿Qué son los registros inmutables o WORM, y cómo los ofrecen los servicios de almacenamiento?
   Pista: busca «WORM storage object lock».
5. ¿Qué exigen las leyes de tu país sobre cuánto tiempo guardar los registros de conexión de un proveedor de Internet?
   Pista: busca «retención de datos de tráfico proveedores de Internet» junto con el nombre de tu país.

### Para saber más

- [Blast-RADIUS: el sitio de los autores del ataque (inglés)](https://www.blastradius.fail/) · lectura
- [RFC 3579: RADIUS Support for EAP, sección 3.2 sobre Message-Authenticator (inglés)](https://www.rfc-editor.org/rfc/rfc3579) · norma
- [RFC 6614: TLS Encryption for RADIUS (RadSec, inglés)](https://www.rfc-editor.org/rfc/rfc6614) · norma
- [RFC 5176: Dynamic Authorization Extensions to RADIUS, sección 6 sobre seguridad (inglés)](https://www.rfc-editor.org/rfc/rfc5176) · norma
- [clients.conf de ejemplo de FreeRADIUS 3.2 (inglés)](https://github.com/FreeRADIUS/freeradius-server/blob/v3.2.x/raddb/clients.conf) · referencia
- [Seguridad, del curso Gestores de OLT](https://aaramirez.github.io/gestores-de-olt/15-seguridad.html) · lectura (bóvedas, roles y auditoría de comandos)

---

# Probar sin clientes reales: radclient, simuladores y carga

*Un error en el servidor RADIUS no rompe una pantalla: deja sin Internet a un barrio. Por eso cada pieza se ensaya antes con clientes y BNG de mentira: pedidos a mano con radclient, pruebas automáticas con pytest, un BNG simulado que abre sesiones y contesta CoA, pruebas por marca y una prueba de carga que busca el punto en que el servidor se quiebra.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/automatizacion-del-bng/15-probar-sin-clientes.html.

Es jueves a las cuatro de la tarde y Ramiro tiene un cambio listo: el servicio de órdenes ahora manda el cambio de plan a los BNG de la marca Y con el atributo de su diccionario, y no con el de la marca X. Es un cambio de veinte líneas. Antes, cuando el sistema era más chico, un cambio así se probaba a las dos de la mañana con un cliente amigo: se le cambiaba el plan, se le preguntaba por teléfono si navegaba y se cruzaban los dedos. Fibra Ejemplo ya no trabaja así.

El cambio de Ramiro no toca ningún BNG de verdad hasta pasar por cinco ensayos, todos en su computadora o en la tubería de integración continua: un pedido a mano con una herramienta de línea de comandos, unas cincuenta pruebas automáticas, una prueba de punta a punta contra un BNG simulado, la batería de pruebas de cada marca y, una vez por semana, una prueba de carga. Si algo se rompe, se rompe ahí, con clientes inventados. Este capítulo recorre esos ensayos, uno por uno.

> **Imagínalo así.** Piensa en cómo se entrena a un piloto de avión. No aprende a aterrizar con tormenta en un vuelo con pasajeros: lo practica en un simulador, que reproduce el avión, el viento y las fallas, y donde estrellarse no le cuesta nada a nadie. Antes del simulador revisa cada instrumento por separado en tierra. Y antes de volar un modelo nuevo, lo certifica contra la lista de lo que ese avión debe hacer. El primer vuelo con pasajeros no es una prueba: es lo que pasa después de todas las pruebas.

Los ensayos del sistema de políticas de Fibra Ejemplo forman una **pirámide de pruebas** (*test pyramid*): abajo, muchas pruebas chicas, rápidas y baratas; arriba, pocas pruebas grandes, lentas y caras. El curso «Gestores de OLT» usa la misma idea para su gestor en [Escala y operación](https://aaramirez.github.io/gestores-de-olt/16-escala-y-operacion.html); aquí la pirámide tiene los pisos propios de RADIUS.

*Diagrama: **La pirámide de pruebas del sistema de políticas.** Cinco pisos, de abajo hacia arriba, cada uno con lo que prueba, cuántas pruebas hay y cuánto tarda en correr. Abajo, las pruebas de unidad de `planes.py` y `estados.py` (cientos, en segundos). Encima, las pruebas del servidor con un cliente RADIUS simulado (decenas, en segundos). Luego, las de punta a punta con el BNG simulado y el servicio de órdenes (unas pocas, en un minuto). Después, las de contrato, una batería por cada marca de BNG. Arriba, la prueba de carga, que corre una vez por semana o antes de cada cambio grande. A la derecha, una flecha: hacia arriba crecen el realismo y el costo; hacia abajo, la velocidad y la cantidad. Fuera de la pirámide, arriba, la red de verdad: el último lugar donde se prueba.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/15-probar-sin-clientes.html#15-diagrama-1))

## Pedidos a mano con radclient y radtest

El primer ensayo es el más simple: mandarle al servidor un pedido escrito a mano y mirar qué contesta. Para eso, FreeRADIUS trae dos herramientas de línea de comandos que se usan con cualquier servidor RADIUS, no solo con el suyo.

**`radclient`** (cliente RADIUS) lee los atributos de un archivo o de la entrada estándar, arma el paquete, lo firma con el secreto y lo manda. Sabe mandar los cinco tipos de pedido que importan aquí: `auth` (un Access-Request), `acct` (un registro de contabilidad), `status` (el Status-Server del capítulo [Cuando vuelve la luz](https://aaramirez.github.io/automatizacion-del-bng/13-cuando-vuelve-la-luz.html)), `coa` y `disconnect` (el CoA y la desconexión, apuntando a un BNG o a un simulador). Con sus opciones se puede repetir cada pedido varias veces, mandar varios en paralelo o fijar cuántos por segundo, y desde las versiones posteriores a Blast-RADIUS tiene la opción `-b`, que exige `Message-Authenticator` como primer atributo de cada respuesta. Así se puede comprobar, de paso, que el servidor firma como pide el capítulo [Seguridad](https://aaramirez.github.io/automatizacion-del-bng/14-seguridad.html).

**`radtest`** es un atajo de `radclient` para el caso más común: un usuario y una clave. Se le pasan el usuario, la clave, el servidor, un número de puerto y el secreto, y arma por su cuenta el Access-Request. Sirve para un pedido PPPoE; para uno IPoE, donde no hay usuario sino la línea del cliente, hace falta `radclient` con los atributos de la línea.

Así se vería, con `radclient`, el pedido de sesión IPoE de Elena que manda `BNG-NORTE-1`:

```
NAS-Identifier = "BNG-NORTE-1"
User-Name = "OLT-NORTE-1 xpon 0/5/3:1"
NAS-Port-Id = "OLT-NORTE-1 xpon 0/5/3:1"
Message-Authenticator = 0x00
```

El archivo dice quién pregunta, quién dice ser el cliente y por dónde entró, como en el capítulo [Un servidor RADIUS para el BNG](https://aaramirez.github.io/automatizacion-del-bng/03-radius-en-bytes.html). La línea `Message-Authenticator = 0x00` le pide a `radclient` que calcule la firma. Se manda con una línea como `radclient -x -f pedido.txt 127.0.0.1 auth secreto-norte-1`, donde `-x` muestra los paquetes completos.

El problema práctico es que FreeRADIUS, y con él sus herramientas, se instala fácil en Linux y en macOS, pero no en Windows. Por eso el código de ejemplo del curso trae su propio `radclient` escrito en Python, `herramientas/radclient.py`, que funciona igual en los tres sistemas y conoce los diccionarios del proyecto.

### Práctica (en la terminal): Pregúntale al servidor por tres casas

Vas a mandarle al servidor RADIUS del código de ejemplo tres pedidos de sesión con el `radclient` del proyecto: Elena, Carmen y una línea que no existe. Todo corre en `127.0.0.1`. Necesitas el proyecto `politicas-bng-ejemplo` instalado con su entorno virtual y el servidor corriendo en otra terminal.

```
# Windows (PowerShell)
python -m radius_servidor --auth 1812 --acct 1813
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/3:1" --secreto secreto-norte-1
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/3:5" --secreto secreto-norte-1
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/9:1" --secreto secreto-norte-1

# macOS y Linux
python -m radius_servidor --auth 1812 --acct 1813
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/3:1" --secreto secreto-norte-1
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/3:5" --secreto secreto-norte-1
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/9:1" --secreto secreto-norte-1
```

1. Deja el servidor corriendo en la primera terminal y manda los tres pedidos desde la segunda.
2. Para Elena (`0/5/3:1`) y Carmen (`0/5/3:5`), anota el código de la respuesta y los atributos: el pool o la IP, el perfil del plan y el intervalo de contabilidad.
3. Para la línea `0/5/9:1`, mira qué contesta. La tarjeta 5 de la `OLT-NORTE-1` tiene los puertos 0 a 7: el 9 no existe.
4. Si tienes FreeRADIUS instalado en Linux o macOS, repite el pedido de Elena con el `radclient` original, con el archivo de esta sección, y compara.

**Qué observar:** Elena y Carmen reciben un Access-Accept con los atributos de su plan (`PLAN-500` para Carmen, que tiene Hogar 500 + Voz), traducidos a la marca de `BNG-NORTE-1`. La línea inexistente recibe un Access-Reject, porque el servidor la reconoce como un pedido bien firmado de un cliente desconocido. Compara con la práctica del capítulo [Seguridad](https://aaramirez.github.io/automatizacion-del-bng/14-seguridad.html), donde un secreto equivocado no recibía ninguna respuesta: un rechazo y un silencio dicen cosas distintas.

## Pruebas automáticas en Python con pytest

Un pedido a mano prueba un caso. Para probar todos cada vez que alguien cambia una línea, hacen falta **pruebas automáticas** (*automated tests*): programas que preparan una situación, ejecutan el código y comprueban el resultado. En Python, la herramienta más usada es **pytest**, que encuentra las funciones cuyo nombre empieza con `test_` y las ejecuta; cada `assert` es una comprobación.

Las pruebas del piso de abajo no necesitan red. La capa de traducción, `planes.py`, es una función que recibe un plan abstracto y una marca y devuelve atributos; la máquina de estados, `estados.py`, recibe un estado y un evento y devuelve el estado nuevo. Se prueban llamándolas:

```
from radius_servidor.planes import PlanAbstracto, traducir
from radius_servidor.estados import siguiente

def test_plan_500_en_marca_y_no_usa_atributos_de_la_marca_x():
    plan = PlanAbstracto("PLAN-500", 500_000, 250_000)
    nombres = [nombre for nombre, valor in traducir(plan, "Y")]
    assert not any(n.startswith("X-") for n in nombres)

def test_pagar_saca_al_cliente_de_la_suspension():
    assert siguiente("suspendido", "pago") == "activo"
```

Las funciones son las del proyecto (`traducir` en `planes.py` y `siguiente` en `estados.py`), y la idea también: una prueba por cada regla que el negocio considera importante, escrita con el nombre de la regla. El día que alguien rompa la regla, pytest dice cuál.

El piso siguiente sí habla RADIUS. La prueba levanta el servidor en un puerto libre de `127.0.0.1`, con una base de suscriptores de prueba, y le habla con un **cliente RADIUS simulado** escrito con la misma biblioteca que usa el servidor, `pyrad`. Comprueba lo que comprobó la práctica anterior, pero sin una persona mirando la pantalla: que la línea de Elena reciba un Access-Accept, que una línea suspendida reciba la política `SUSPENDIDO`, que un pedido repetido con el mismo identificador reciba la misma respuesta y que uno sin firma se descarte. Para preparar la situación, pytest tiene **fixtures** (accesorios de prueba): funciones que arman lo que la prueba necesita, como el servidor corriendo o la base cargada, y lo desarman al terminar.

## Un BNG simulado: abre sesiones, manda contabilidad y responde CoA

Para probar el servicio de órdenes hace falta alguien que reciba los CoA, y para probar la contabilidad, alguien que la mande. En producción, ese alguien es el BNG. En las pruebas es `bng_simulado`, un programa del código de ejemplo que se comporta como un BNG desde el punto de vista del software, sin mover un solo paquete de clientes:

- **Abre sesiones** de las casas de Las Acacias, PPPoE o IPoE, y por cada una manda un Access-Request al servidor RADIUS, como lo haría `BNG-NORTE-1`.
- **Manda la contabilidad**: el registro de inicio al abrir, avisos intermedios cada tanto (más seguido que los 900 segundos reales, para que las pruebas no tarden) y el de fin al cerrar.
- **Escucha CoA y Disconnect en el puerto 3799**, busca la sesión, le cambia la política o la cierra, y contesta ACK o NAK con su `Error-Cause`, como en el capítulo [CoA y Disconnect desde el código](https://aaramirez.github.io/automatizacion-del-bng/07-coa-desde-el-codigo.html).
- **Habla NETCONF** para la parte de configuración, con candidato y commit confirmado, como en el capítulo [Hablarle al BNG](https://aaramirez.github.io/automatizacion-del-bng/11-hablarle-al-bng.html).

Y tiene algo que un BNG real no tiene: **se puede descomponer a propósito.** Se le puede pedir que tarde en contestar, que pierda un porcentaje de paquetes, que conteste NAK a ciertos CoA o que se reinicie en medio de una prueba. Así se prueba lo que en la red de verdad pasa una vez al mes y no se puede provocar.

*Diagrama: **Una prueba de punta a punta: el corte de Elena.** Cinco participantes: la prueba (pytest), el servicio de órdenes, la base de suscriptores, el servidor RADIUS y el BNG simulado; el tiempo corre hacia abajo. Preparación: ① el BNG simulado abre la sesión de Elena Paredes (casa 14 de Los Sauces) con `PLAN-200`, pasando por el servidor RADIUS. Acción: ② la prueba manda `POST /ordenes` con «cortar» y una clave de idempotencia; ③ el servicio cambia el estado en la base y ④ manda el CoA con `SUSPENDIDO` al BNG simulado, que ⑤ contesta CoA-ACK. Comprobación: ⑥ la prueba le pregunta al BNG simulado por la sesión de Elena y comprueba que tiene `SUSPENDIDO`, y a la base, que su estado es suspendido. A la derecha, el tiempo de cada fase: menos de un segundo en total.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/15-probar-sin-clientes.html#15-diagrama-2))

La prueba de la figura no mira solo que el servicio de órdenes conteste «202, orden aceptada»: mira el efecto en el BNG. Esa es la diferencia entre probar un programa y probar un sistema.

### Práctica (en la terminal): Corre la batería de pruebas del proyecto

Vas a correr con pytest las pruebas del código de ejemplo: las de unidad, las del servidor con el cliente simulado, las de punta a punta con el BNG simulado y las de contrato de cada marca. Las propias pruebas levantan lo que necesitan en `127.0.0.1` y lo apagan al terminar. Necesitas el proyecto instalado con su entorno virtual activado; no hace falta dejar nada corriendo.

```
python -m pytest tests -q
python -m pytest tests/test_contrato_marcas.py -v
python -m pytest tests -q --durations=5
```

1. Corre la batería completa y anota cuántas pruebas pasan y cuánto tarda.
2. Corre solo las de contrato con el detalle de cada una (`-v`): cada prueba aparece una vez por marca y por plan, con la marca entre corchetes.
3. Con `--durations=5`, mira cuáles son las cinco pruebas más lentas y en qué piso de la pirámide están.
4. Abre `radius_servidor/planes.py`, cambia a propósito el nombre de un atributo de la marca Y en la tabla de traducción, guarda y vuelve a correr las pruebas de contrato. Mira qué pruebas fallan y qué dice el mensaje. Después deshaz el cambio.

**Qué observar:** que las pruebas de unidad corren en una fracción de segundo y las de punta a punta tardan bastante más, porque levantan el servidor y el BNG simulado; por eso hay muchas de las primeras y pocas de las segundas. Que el error que metiste en la tabla lo detectan las pruebas de contrato de la marca Y, y no las de la marca X: cada batería prueba solo lo que su marca acepta. Y que el mensaje de pytest dice qué atributo falla y por qué (`Y-... no está en ningún diccionario`, o `la marca Y no entiende ...`), que es lo que necesitas para corregir sin abrir un depurador.

## Pruebas de contrato por fabricante: los atributos que cada marca acepta

Una **prueba de contrato** (*contract test*) comprueba que dos sistemas se entienden según un acuerdo escrito, sin probar todo lo demás. Aquí el acuerdo es entre la capa de traducción de Fibra Ejemplo y cada marca de BNG: qué atributos acepta, con qué nombre y tipo, cómo identifica una sesión en un CoA y qué contesta cuando algo no le gusta.

El capítulo [Diccionarios y atributos de fabricante](https://aaramirez.github.io/automatizacion-del-bng/04-diccionarios-y-vsa.html) cuenta por qué ese acuerdo cambia de una marca a otra y hasta de una versión de software a otra. Las pruebas de contrato lo escriben en código: por cada marca, y si hace falta por cada versión, un conjunto de casos con la respuesta esperada. Por ejemplo, para la marca X:

- Un Access-Accept con `PLAN-500` usa el atributo de perfil de la marca X, de su diccionario con el número de empresa 32473.
- Un CoA identifica la sesión por `Acct-Session-Id`; si llega con un identificador que no existe, el BNG contesta NAK con `Error-Cause` 503 (*Session Context Not Found*, la sesión no existe).
- Un CoA con un atributo que la marca no conoce recibe NAK con `Error-Cause` 401 (*Unsupported Attribute*, atributo no soportado).

¿Contra qué se corren? Contra el BNG simulado, configurado para comportarse como cada marca. Eso solo es útil si el simulador se parece al equipo real, y por eso las pruebas de contrato tienen una segunda vida: cuando llega una versión nueva de software de un BNG, Noelia la instala en un BNG de laboratorio, el del capítulo [Validar y desplegar sin cortar a nadie](https://aaramirez.github.io/automatizacion-del-bng/12-desplegar-sin-cortar.html), y corre la misma batería contra el equipo de verdad. Si el equipo contesta distinto que el simulador, se corrige el simulador y se agrega la diferencia al contrato. Así, el simulador aprende lo que hacen los equipos, y las pruebas de todos los días siguen siendo rápidas.

*Diagrama: **La matriz de contrato.** Una tabla con seis filas, cada una una regla del contrato (el perfil del plan como atributo de fabricante, `Framed-IP-Address` para la IP fija, `Delegated-IPv6-Prefix`, `Session-Timeout` para el prepago, CoA por `Acct-Session-Id` y CoA por la línea del cliente), y cuatro columnas: la marca X con su versión actual, la marca X con la versión nueva que se está probando, la marca Y y la marca Z. Cada celda dice si la marca lo acepta (marca de visto), lo acepta con otro nombre o formato (triángulo, con la nota) o no lo acepta (cruz). La columna de la versión nueva de la marca X tiene una celda que cambió: el CoA por línea dejó de aceptarse, y esa es la fila que el despliegue tiene que resolver antes de actualizar.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/15-probar-sin-clientes.html#15-diagrama-3))

Escribe tú las pruebas. El servidor de la página tiene errores escondidos; el objetivo es encontrarlos con la menor cantidad de casos bien escritos.

> **Laboratorio interactivo: Escribe la prueba**
>
> Elige qué casos agregar a la batería (corte, reconexión, cambio de plan en dos marcas, una orden repetida y una sesión que no existe) y, para cada uno, qué resultado esperas según el contrato. Corre pytest contra el servidor de la página y lee el resultado: mira cuáles fallan, si falla el servidor o falla tu prueba, y cuántos de los errores escondidos encontraste.
>
> El contrato: cortar deja la política `SUSPENDIDO`; reconectar devuelve al cliente al plan que tenía; cambiar de plan aplica el nuevo en cualquier marca; la misma orden repetida (misma clave de idempotencia) manda un solo CoA; si la sesión no existe, la orden queda en la base y la aplica la reconciliación. Marcos tenía `PLAN-500` antes del corte.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/15-probar-sin-clientes.html#15-lab-1

## Pruebas de carga y de tormenta antes de que pasen de verdad

Las pruebas anteriores dicen si el sistema hace lo correcto. Una **prueba de carga** (*load test*) dice si lo sigue haciendo cuando le llegan muchos pedidos a la vez. Y una **prueba de tormenta** (*stress test*, también prueba de estrés) busca lo que pasa más allá: el punto en que se quiebra y cómo se recupera.

La herramienta del código de ejemplo es `herramientas/cargar.py`: toma las líneas de las casas de Las Acacias, manda Access-Request al ritmo que se le pide (o todos a la vez, como en una tormenta) y, al terminar, resume cuántos se mandaron, cuántos se aceptaron, cuántos se rechazaron, cuántos quedaron sin respuesta y la latencia en percentiles. Solo manda autenticaciones: para la mezcla real de la tercera regla, el BNG simulado agrega la contabilidad. Para cargas mayores, o para repartir la carga entre varias máquinas, hay herramientas del mercado como Locust, que se programa en Python, y el propio `radclient` con sus opciones de paralelismo.

Una prueba de carga bien hecha sigue cuatro reglas:

1. **Subir de a poco.** Se empieza con pocos pedidos por segundo y se sube por escalones, de un minuto cada uno. Lo que se busca es el **codo** (*knee*) de la curva: el punto en que la latencia, plana hasta ahí, empieza a subir de golpe. La capacidad útil del servidor está un poco antes del codo, no en el punto en que empieza a perder pedidos.
2. **Medir del lado del cliente.** La latencia que importa es la que ve el BNG, contada desde que sale el pedido hasta que llega la respuesta, en percentiles: el p95 y el p99 dicen más que el promedio.
3. **Reproducir la mezcla real.** En la tormenta del capítulo [Cuando vuelve la luz](https://aaramirez.github.io/automatizacion-del-bng/13-cuando-vuelve-la-luz.html), por cada autenticación llega un registro de inicio, y siguen llegando los avisos intermedios de toda la red. Una prueba solo con autenticaciones da una capacidad mentirosa.
4. **Probar la recuperación.** Pasar el codo a propósito, sostener la sobrecarga un minuto y bajar: el servidor debería volver solo a su latencia normal. Si se queda lento después de que la carga bajó, tiene una fila que no se vacía o un recurso que no libera.

*Diagrama: **La curva de una prueba de carga.** En el eje horizontal, los pedidos por segundo que manda el simulador, de 0 a 3.000; en el vertical, la latencia p95, en escala logarítmica. La curva es casi plana, en unos pocos milisegundos, hasta unos 1.600 pedidos por segundo; ahí está el codo, y desde ahí sube casi vertical. Una línea punteada horizontal marca los 3 segundos que espera el BNG: donde la curva la cruza, empiezan los pedidos perdidos. Una franja sombreada antes del codo marca la capacidad útil, y una flecha muestra el margen que hace falta para la tormenta de la zona norte. Números de ejemplo.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/15-probar-sin-clientes.html#15-diagrama-4))

### Práctica (en la terminal): Busca el codo de tu servidor

Vas a correr la búsqueda automática del punto de quiebre que trae el proyecto: sube los pedidos por segundo por escalones contra tu servidor RADIUS hasta que la latencia p95 pasa de 100 milisegundos o se pierde más del 1 %. Todo corre en `127.0.0.1`. Necesitas el servidor del proyecto corriendo en otra terminal, como en la práctica anterior.

```
python -m radius_servidor --auth 1812 --acct 1813
python -m soluciones.cap15.buscar_quiebre --desde 50 --p95 100
python -m soluciones.cap15.buscar_quiebre --desde 50 --p95 20
```

1. Con el servidor corriendo, lanza la búsqueda y anota cada escalón: pedidos por segundo, latencia p95 y pedidos perdidos.
2. Anota en qué escalón se detuvo. Ese es el codo de tu servidor en tu computadora.
3. Repite con un límite más exigente, 20 milisegundos, y compara dónde se detiene.

**Qué observar:** que la latencia casi no cambia en los primeros escalones y de pronto se multiplica: la forma de la curva de la figura de arriba. Con un límite más exigente, la búsqueda se detiene antes, y eso es lo que define la capacidad útil: no lo que el servidor alcanza a contestar, sino lo que contesta a tiempo. El número depende de tu máquina; en una de prueba ronda unos cientos de pedidos por segundo, con SQLite y un solo proceso.

> **Laboratorio interactivo: Prueba de carga**
>
> Sube los pedidos por segundo del simulador y mira, en la curva, la latencia p50 y p95 del servidor y los pedidos sin respuesta. Cambia la configuración del servidor (con o sin caché, uno o cuatro procesos) y aprieta «Rampa» para que la prueba suba sola por escalones hasta encontrar el codo.
>
> Modelo de colas simplificado con números de ejemplo: cada proceso atiende unos 150 pedidos por segundo sin caché y unos 450 con caché; cada escalón dura un minuto.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/15-probar-sin-clientes.html#15-lab-2

Una prueba de carga contra el servidor de producción, con clientes reales, no se hace nunca. Se hace contra una copia: el mismo programa, una base del mismo tamaño y una máquina parecida. Y se hace antes de que la tormenta llegue, no después.

## Datos de prueba: las 512 casas de Las Acacias como población simulada

Todas estas pruebas necesitan clientes, y no pueden ser los de verdad: una base copiada de producción tiene nombres, direcciones y hábitos de navegación de personas reales, y el capítulo [Seguridad](https://aaramirez.github.io/automatizacion-del-bng/14-seguridad.html) explica por qué esos datos no salen de donde están. Por eso el código de ejemplo genera su propia población: `python -m radius_servidor init` crea `suscriptores.db` con las casas de Las Acacias: el barrio tiene 512, y las 202 que tienen servicio están en la base, cada una con su línea, su plan y su estado.

Una buena población de prueba se parece a la real en lo que importa y no copia nada de ella:

- **Las mismas formas.** Ocho puertos de la tarjeta 5 de la `OLT-NORTE-1`, 64 casas por puerto y la línea de cada una con el formato que usa el BNG (`OLT-NORTE-1 xpon 0/5/P:N`), las S-VLAN y C-VLAN que corresponden, y las direcciones del pool `100.64.12.0/22` y de las IP fijas de `198.51.100.0/25`.
- **Los mismos estados y en proporciones parecidas.** Mayoría de clientes activos con `PLAN-200` o `PLAN-500`, unos pocos suspendidos, algunos en prueba, algunos dados de baja y algunas casas sin servicio, porque el barrio no tiene el cien por ciento contratado.
- **Los casos raros, a propósito.** Una casa con IP fija, una que cambió de equipo, una línea que aparece dos veces por un error de carga, un cliente con un plan que ya no se vende. Son los que rompen el código.
- **Los personajes conocidos, en su lugar.** Elena en `0/5/3:1` con `100.64.12.37`, Carmen en `0/5/3:5` con `100.64.12.142` y Hogar 500 + Voz, Marcos suspendido por una factura vencida. Así, una prueba que falla dice «la reconexión de Marcos no llegó al BNG», y cualquiera del equipo sabe de qué se habla.
- **Reproducible.** El generador usa una **semilla** (*seed*) fija para su azar: cada vez que se corre, crea exactamente la misma población. Una prueba que falla hoy falla igual mañana, y se puede investigar.

> **Un caso real.** Un operador FTTH de la región probaba su servidor RADIUS con una docena de clientes de prueba, todos activos y con el mismo plan. Pasaba todas las pruebas. En producción, el primer fin de mes con cortes masivos dejó a cientos de clientes suspendidos con un plan que ya no existía en los BNG, porque el código de reconexión buscaba el plan del cliente en una tabla que solo tenía los planes vigentes. Ninguno de los clientes de prueba tenía un plan viejo. El equipo reemplazó sus doce clientes por una población generada con la forma de un barrio completo, con todos los estados y los casos raros que había visto en producción, y agregó una regla: cada error que llega de producción se convierte primero en un caso de la población de prueba y en una prueba que falla, y después se corrige.

Volvamos al cambio de Ramiro. El jueves a las cinco, la batería completa pasa, incluidas las pruebas de contrato de la marca Y que antes fallaban a propósito. La prueba de carga de esa semana da el mismo codo que la anterior. El viernes, el cambio pasa al BNG de laboratorio, y el lunes, a `BNG-SUR-1`, el primer BNG de la marca Y en producción. Ningún cliente fue parte de las pruebas.

La regla con la que cierra este capítulo: **todo lo que hace el sistema se puede ensayar con clientes y BNG simulados; la red de verdad es el último lugar donde se prueba.**

### Pruébate

- **¿Qué diferencia hay entre `radtest` y `radclient`?**
  Respuesta: `radtest` es un atajo para mandar un Access-Request con usuario y clave; `radclient` manda cualquier pedido (autenticación, contabilidad, Status-Server, CoA o desconexión) con los atributos que se le den, por ejemplo la línea de un cliente IPoE.
- **¿Por qué la pirámide de pruebas tiene muchas pruebas de unidad y pocas de punta a punta?**
  Respuesta: Porque las de unidad son rápidas y baratas y señalan exactamente qué regla se rompió, mientras que las de punta a punta son lentas y caras aunque prueban el sistema completo; se usan pocas para lo que solo ellas pueden probar.
- **¿Qué puede hacer un BNG simulado que un BNG real no permite en una prueba?**
  Respuesta: Descomponerse a propósito: tardar en contestar, perder paquetes, contestar NAK a ciertos CoA o reiniciarse en medio de una prueba.
- **¿Contra qué se corren las pruebas de contrato y por qué también contra un BNG de laboratorio?**
  Respuesta: Todos los días contra el BNG simulado configurado como cada marca; con cada versión nueva de software, contra un BNG real de laboratorio, para comprobar que el simulador se sigue pareciendo al equipo y corregirlo si no.
- **¿Qué es el codo de una prueba de carga y dónde está la capacidad útil?**
  Respuesta: El punto en que la latencia, plana hasta ahí, empieza a subir de golpe. La capacidad útil está un poco antes del codo, no en el punto en que empiezan a perderse pedidos.
- **¿Por qué la población de prueba usa una semilla fija?**
  Respuesta: Para que cada vez se genere exactamente la misma población, y una prueba que falla hoy falle igual mañana y se pueda investigar.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es la integración continua y cómo decide una tubería si un cambio puede pasar a la etapa siguiente?
   Pista: busca «continuous integration pipeline quality gate».
2. ¿Qué son las pruebas basadas en propiedades y cómo encuentran casos raros que nadie escribió a mano?
   Pista: busca «property-based testing Hypothesis Python».
3. ¿Qué son los dobles de prueba (*mocks*, *stubs*, *fakes*) y en cuál de esas categorías cae un BNG simulado?
   Pista: busca «test doubles Martin Fowler mocks aren't stubs».
4. ¿Qué es la ingeniería del caos y cómo prueban algunas empresas sus sistemas apagando piezas en producción?
   Pista: busca «chaos engineering principles».
5. ¿Qué es la omisión coordinada (*coordinated omission*) y por qué hace que algunas herramientas de carga muestren latencias más bajas que las reales?
   Pista: busca «coordinated omission latency measurement».

### Para saber más

- [radclient, página de manual de FreeRADIUS (inglés)](https://freeradius.org/radiusd/man/radclient.html) · referencia
- [radtest, página de manual de FreeRADIUS (inglés)](https://freeradius.org/radiusd/man/radtest.html) · referencia
- [Documentación de pytest (inglés)](https://docs.pytest.org/en/stable/) · referencia
- [pyrad en PyPI (inglés)](https://pypi.org/project/pyrad/) · biblioteca
- [Locust, herramienta de pruebas de carga en Python (inglés)](https://locust.io/) · herramienta
- [Escala y operación, del curso Gestores de OLT](https://aaramirez.github.io/gestores-de-olt/16-escala-y-operacion.html) · lectura (la pirámide de pruebas y la matriz de compatibilidad del gestor)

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
