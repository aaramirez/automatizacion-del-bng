---
titulo: "Contabilidad y registros: cada sesión, cada byte"
curso: "Automatizar el BNG: RADIUS, políticas y configuración como código"
posicion: "Capítulo 09 de 16"
url: https://aaramirez.github.io/automatizacion-del-bng/09-contabilidad-y-registros.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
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
