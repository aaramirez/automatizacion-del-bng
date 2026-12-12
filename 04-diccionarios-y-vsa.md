---
titulo: "Diccionarios y atributos de fabricante (VSA)"
curso: "Automatizar el BNG: RADIUS, políticas y configuración como código"
posicion: "Capítulo 04 de 16"
url: https://aaramirez.github.io/automatizacion-del-bng/04-diccionarios-y-vsa.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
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
