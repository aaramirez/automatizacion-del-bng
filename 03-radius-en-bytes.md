---
titulo: "Un servidor RADIUS para el BNG en Python"
curso: "Automatizar el BNG: RADIUS, políticas y configuración como código"
posicion: "Capítulo 03 de 16"
url: https://aaramirez.github.io/automatizacion-del-bng/03-radius-en-bytes.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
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
