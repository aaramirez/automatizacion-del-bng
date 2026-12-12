---
titulo: "CoA y Disconnect desde el código"
curso: "Automatizar el BNG: RADIUS, políticas y configuración como código"
posicion: "Capítulo 07 de 16"
url: https://aaramirez.github.io/automatizacion-del-bng/07-coa-desde-el-codigo.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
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
