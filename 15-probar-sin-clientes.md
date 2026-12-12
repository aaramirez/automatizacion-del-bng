---
titulo: "Probar sin clientes reales: radclient, simuladores y carga"
curso: "Automatizar el BNG: RADIUS, políticas y configuración como código"
posicion: "Capítulo 15 de 16"
url: https://aaramirez.github.io/automatizacion-del-bng/15-probar-sin-clientes.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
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
