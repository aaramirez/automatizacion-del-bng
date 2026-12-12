---
titulo: "Cuando vuelve la luz: escala y alta disponibilidad de RADIUS"
curso: "Automatizar el BNG: RADIUS, políticas y configuración como código"
posicion: "Capítulo 13 de 16"
url: https://aaramirez.github.io/automatizacion-del-bng/13-cuando-vuelve-la-luz.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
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
