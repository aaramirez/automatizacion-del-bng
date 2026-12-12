---
titulo: "Seguridad: secretos, red de gestión y auditoría"
curso: "Automatizar el BNG: RADIUS, políticas y configuración como código"
posicion: "Capítulo 14 de 16"
url: https://aaramirez.github.io/automatizacion-del-bng/14-seguridad.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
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
