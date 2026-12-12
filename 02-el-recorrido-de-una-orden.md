---
titulo: "El recorrido de una orden: del BSS a la sesión del cliente"
curso: "Automatizar el BNG: RADIUS, políticas y configuración como código"
posicion: "Capítulo 02 de 16"
url: https://aaramirez.github.io/automatizacion-del-bng/02-el-recorrido-de-una-orden.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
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
