---
titulo: "El servicio de órdenes: del BSS a RADIUS y CoA"
curso: "Automatizar el BNG: RADIUS, políticas y configuración como código"
posicion: "Capítulo 08 de 16"
url: https://aaramirez.github.io/automatizacion-del-bng/08-el-servicio-de-ordenes.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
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
