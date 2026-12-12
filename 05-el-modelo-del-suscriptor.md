---
titulo: "El modelo de datos del suscriptor: identidad, plan y estado"
curso: "Automatizar el BNG: RADIUS, políticas y configuración como código"
posicion: "Capítulo 05 de 16"
url: https://aaramirez.github.io/automatizacion-del-bng/05-el-modelo-del-suscriptor.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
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
