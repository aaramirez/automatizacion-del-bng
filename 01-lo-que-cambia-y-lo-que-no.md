---
titulo: "Lo que cambia cada día y lo que cambia cada año"
curso: "Automatizar el BNG: RADIUS, políticas y configuración como código"
posicion: "Capítulo 01 de 16"
url: https://aaramirez.github.io/automatizacion-del-bng/01-lo-que-cambia-y-lo-que-no.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
---

# Lo que cambia cada día y lo que cambia cada año

*En la OLT, dar de alta a un cliente es cambiar la configuración del equipo. En el BNG, no: su configuración se toca unas pocas veces al año, mientras que los cortes, las reconexiones y los cambios de plan pasan cientos de veces al día en otro lugar. Este capítulo separa esos dos ritmos y presenta el software que se encarga de cada uno.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/automatizacion-del-bng/01-lo-que-cambia-y-lo-que-no.html.

Primer lunes de diciembre en Fibra Ejemplo. Noelia, la ingeniera de red que es dueña de la configuración de los BNG, abre el historial de `BNG-NORTE-1` para preparar el informe del año. Lo cuenta dos veces porque no lo cree: en doce meses, la configuración del equipo cambió once veces. Un pool nuevo, dos ajustes de los perfiles de velocidad, la renovación de un secreto, una versión de software y poco más.

En la mesa de al lado, Ramiro, el desarrollador que lleva el servicio de órdenes y el servidor RADIUS, mira sus propios registros del mismo año y se ríe. Solo en la región Norte, su servidor contestó millones de pedidos de sesión y su servicio mandó decenas de miles de órdenes a sesiones abiertas: suspensiones por falta de pago, reconexiones, subidas de plan. «Tú tocas el edificio», le dice a Noelia, «yo programo las llaves».

Los dos trabajan sobre el mismo equipo, pero a ritmos que no se parecen en nada. Este curso trata de los dos programas que hacen ese trabajo: el que decide sobre cada sesión, cientos de veces al día, y el que guarda la configuración del BNG como código y la cambia, con mucho cuidado, unas pocas veces al año. Antes de construir nada, este primer capítulo separa con precisión qué cambia en cada ritmo.

*Diagrama: **Dónde estamos.** Tres franjas. A la izquierda, los sistemas del negocio: el BSS, que vende, factura y cobra, y el OSS, que lleva el inventario. En el centro, resaltado, el software de este curso, en dos bloques: arriba, el de las sesiones (servicio de órdenes, base de suscriptores y servidores RADIUS), que se mueve todos los días; abajo, el de la configuración (repositorio, plantillas y despliegue), que se mueve pocas veces al año. A la derecha, la red: `BNG-NORTE-1` y `BNG-NORTE-2`, en espejo. En gris, lo que es de otros cursos: la OLT con su gestor y el ACS que configura el equipo de la casa.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/01-lo-que-cambia-y-lo-que-no.html#01-diagrama-1))

## El BNG en una línea

El **BNG** (*Broadband Network Gateway*, pasarela de red de banda ancha) es el equipo por el que cada casa entra a Internet. Cuando una casa se conecta, el BNG hace cuatro cosas, siempre en el mismo orden: **abre la sesión**, ya sea **PPPoE** (*Point-to-Point Protocol over Ethernet*, protocolo punto a punto sobre Ethernet), con usuario y clave, o **IPoE** (*IP over Ethernet*, IP sobre Ethernet), sin clave y reconociendo la línea; **pregunta a RADIUS** (*Remote Authentication Dial-In User Service*, servicio de autenticación remota de usuarios) si esa casa es clienta y qué compró; **da la dirección**, sacada de un **pool** (conjunto de direcciones) o fija; y **aplica la política**, el perfil de velocidad del plan.

Todo eso está explicado a fondo, para cualquier lector, en el curso [BNG: la puerta de banda ancha](https://aaramirez.github.io/bng/temario.html). Aquí se da por sabido y se mira desde otro lado: el del software que alimenta esas cuatro decisiones.

*Diagrama: **Una sesión IPoE que abre, en cuatro pasos.** Cuatro participantes: la casa 14 (con la OLT en el medio, que agrega la identificación de la línea), `BNG-NORTE-1`, `radius-1` y la base de suscriptores; el tiempo corre hacia abajo. ① La casa pide dirección (DHCP Discover). ② El BNG retiene el pedido y pregunta a RADIUS con un Access-Request que lleva la línea `OLT-NORTE-1 xpon 0/5/3:1`. ③ RADIUS busca la línea en la base. ④ RADIUS contesta Access-Accept con el pool y el perfil `PLAN-200`. ⑤ El BNG ofrece la dirección `100.64.12.37` y aplica la política. A la derecha, en dos colores, qué parte del recorrido depende de la configuración del BNG (el pool y el perfil ya existen en el equipo) y qué parte depende de los datos (qué perfil le toca a esta casa).* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/01-lo-que-cambia-y-lo-que-no.html#01-diagrama-2))

Fíjate en el paso ④ del diagrama. RADIUS no le manda al BNG «200 Mbps de bajada y 100 de subida»: le manda el **nombre** de un perfil, `PLAN-200`, que el BNG ya tiene definido en su configuración. Tampoco le manda una dirección: le dice de qué pool sacarla. Esa división del trabajo es la idea de todo el capítulo. El equipo sabe **cómo** se hace cada cosa; RADIUS le dice **a quién** le toca cada una.

## La analogía del hotel

> **Imagínalo así.** Piensa en un hotel grande. Una vez al año, en temporada baja, los arquitectos remodelan: abren un ala nueva, cambian las cerraduras de un piso, agregan un ascensor. Son obras planificadas, con planos, permisos y un ingeniero que firma, porque un error deja sin agua a cuatrocientas habitaciones. Pero cada día, en la recepción, alguien programa llaves: la tarjeta del huésped que llega, la que se anula al que se fue sin pagar, la que se cambia al que pasó a una suite. Nadie llama a un arquitecto para programar una llave, y nadie remodela el ala oeste porque llegó un huésped.

En la red, el edificio es la **configuración del BNG**: sus interfaces, sus pools, sus perfiles de velocidad, el **CGNAT** (*Carrier-Grade NAT*, traducción de direcciones a escala de operador) y la redundancia con su gemelo. La recepción es **RADIUS con su base de suscriptores**, y cada llave es la respuesta que recibe una sesión: este cliente, este perfil, este pool. La tarjeta que se anula sin echar al huésped del hotel es el perfil `SUSPENDIDO`: el cliente que no pagó sigue adentro, pero su llave solo abre la puerta del portal de pago.

*Diagrama: **El edificio y la recepción.** A la izquierda, el hotel: el edificio con sus alas y cerraduras, que se remodela una vez al año, y la recepción, donde se programan llaves todos los días. A la derecha, el BNG con las mismas dos partes: abajo, la configuración (interfaces, pools, perfiles, CGNAT, redundancia), que cambia pocas veces y con revisión; arriba, las sesiones, que reciben su «llave» de RADIUS cada vez que abren o cuando llega una orden. Entre las dos columnas, flechas que unen cada pieza del hotel con su par en la red: la llave del huésped con la respuesta de RADIUS, la tarjeta anulada con el perfil `SUSPENDIDO`, el ala nueva con el pool nuevo.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/01-lo-que-cambia-y-lo-que-no.html#01-diagrama-3))

La analogía tiene un límite que conviene ver ya. En un hotel, la llave del huésped se programa una vez, cuando llega. En el BNG, la «llave» también se puede cambiar con el huésped adentro: una orden llamada **CoA** (*Change of Authorization*, cambio de autorización) cambia el perfil de una sesión abierta sin cortarla. Eso es lo que permite suspender a un moroso, reconectarlo cuando paga o subirle el plan en segundos. El capítulo [CoA y Disconnect desde el código](https://aaramirez.github.io/automatizacion-del-bng/07-coa-desde-el-codigo.html) lo construye.

## Lo que cambia poco

La configuración del BNG describe la capacidad que el equipo ofrece a todos los clientes. Son seis familias de cosas, y cada una está explicada en el curso [BNG](https://aaramirez.github.io/bng/temario.html):

| Qué | Ejemplo en `BNG-NORTE-1` | Cuándo cambia |
|---|---|---|
| **Interfaces** (*interfaces*) y VLAN de acceso | La S-VLAN 2010, «todo Las Acacias», que llega desde la `OLT-NORTE-1` | Cuando se conecta un barrio nuevo o una OLT nueva |
| **Pools** de direcciones | `100.64.12.0/22` para Las Acacias, con CGNAT, y `198.51.100.0/25` para las IP fijas | Cuando un barrio crece y el pool se queda chico |
| **Perfiles de velocidad** (*rate profiles*) | `PLAN-200` (200/100 Mbps), `PLAN-500` (500/250 Mbps) y `SUSPENDIDO` (1 Mbps y portal cautivo) | Cuando el área de producto lanza un plan o ajusta uno |
| **CGNAT** | Cuántos puertos públicos le tocan a cada casa y dónde se guardan los registros | Pocas veces: es delicado y tiene obligaciones legales |
| **Servidores RADIUS** y secretos | `radius-1` y `radius-2`, con el secreto propio de este BNG | Al rotar secretos o al mover los servidores |
| **Redundancia** (*redundancy*) | El espejo de sesiones con `BNG-NORTE-2` | Casi nunca, salvo al cambiar el diseño |

Hay tres cosas que estas filas tienen en común. **Afectan a muchos clientes a la vez**: un error en el perfil `PLAN-500` deja mal a todas las casas de 500 Mbps de la región. **Las decide un ingeniero de red**, en Fibra Ejemplo Noelia, con un motivo escrito y una revisión. Y **se aplican con calma**, en una ventana de mantenimiento, primero en el BNG de respaldo y después en el principal.

Por eso el programa que maneja esta configuración no tiene que ser rápido: tiene que ser **seguro**. Lo que importa es saber exactamente qué va a cambiar antes de cambiarlo, poder deshacerlo y detectar si alguien tocó algo a mano. La parte 4 del curso, desde [Plantillas y fuente de verdad](https://aaramirez.github.io/automatizacion-del-bng/10-plantillas-y-fuente-de-verdad.html), construye ese programa.

## Lo que cambia todos los días

Del otro lado están los cambios que tocan a **un** cliente:

- **Altas** (*activations*): una casa nueva de Las Acacias empieza a navegar.
- **Cortes** por falta de pago: el cliente pasa al perfil `SUSPENDIDO`, que lo deja entrar solo al **portal cautivo** (*captive portal*), la página donde puede ver su deuda y pagar.
- **Reconexiones** (*reconnections*): el cliente pagó y vuelve a su plan.
- **Cambios de plan**: Elena sube de 200 a 500 Mbps.
- **Bajas** (*terminations*): la línea deja de pertenecer a alguien.
- **Prepago** (*prepaid*): la sesión vence sola a una hora fija y se renueva con cada recarga.

Ninguno de estos cambios toca la configuración del BNG. El perfil `PLAN-500` ya existe; lo único que cambia es **a quién** se le aplica. Y eso se escribe en una fila de una base de datos, no en el equipo:

```
# Configuración del BNG (cambia pocas veces al año): el perfil existe una vez
perfil PLAN-500   bajada 500M   subida 250M

# Base de suscriptores (cambia cientos de veces al día): una fila por línea
OLT-NORTE-1 xpon 0/5/3:1    Elena Paredes   PLAN-200   activo
OLT-NORTE-1 xpon 0/5/3:5    Carmen Díaz     PLAN-500   activo
OLT-NORTE-1 xpon 0/5/0:27   Marcos Ibáñez   PLAN-500   suspendido
```

Cuando una de esas filas cambia, el cambio llega a la sesión por uno de dos caminos. Si la casa todavía no tiene sesión, la recibe la próxima vez que se conecta, en la respuesta de RADIUS. Si ya está conectada, un CoA le cambia el perfil en caliente. En los dos casos, el equipo sigue con la misma configuración que tenía por la mañana.

Estos cambios tienen las características opuestas a los anteriores. **Afectan a un solo cliente**, así que un error molesta a una casa y no a una región. **Los decide el negocio**, no la red: el sistema de cobranza decide suspender, el cliente decide subir de plan. Y **tienen que llegar en segundos**: quien paga a medianoche quiere navegar a medianoche. El programa que los maneja tiene que ser rápido, aguantar muchos pedidos a la vez y no perder ni duplicar ninguna orden.

Pon a prueba la diferencia con un mes real.

> **Laboratorio interactivo: ¿Equipo o sesión?**
>
> Llegan veinte cambios de un mes de Fibra Ejemplo, de abrir un pool a cortar a un moroso. Decide para cada uno si se hace en la configuración del BNG o en RADIUS y la sesión. Después aprieta «Revisar» y mira qué sistema lo ejecuta en verdad y cuántas veces al mes ocurre cada cambio.
>
> Las frecuencias son de ejemplo para toda la red de Fibra Ejemplo, con unos cien mil clientes y ocho pares de BNG.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/01-lo-que-cambia-y-lo-que-no.html#01-lab-1

### Práctica (en la terminal): Mira dónde guarda un servidor RADIUS los datos de cada cliente

FreeRADIUS, el servidor RADIUS de código abierto más usado, publica el esquema de su base de datos en GitHub. Vas a descargarlo y listar sus tablas. Solo lees un archivo público: no te conectas a ningún equipo.

```
# Windows (PowerShell)
curl.exe -s https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/raddb/mods-config/sql/main/sqlite/schema.sql | Select-String 'CREATE TABLE'
curl.exe -s https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/raddb/mods-config/sql/main/sqlite/schema.sql | Select-String -Context 0,6 'EXISTS radreply'

# macOS y Linux
curl -s https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/raddb/mods-config/sql/main/sqlite/schema.sql | grep 'CREATE TABLE'
curl -s https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/raddb/mods-config/sql/main/sqlite/schema.sql | grep -A 6 'EXISTS radreply'
```

1. En la primera salida, anota el nombre de cada tabla.
2. En la segunda, mira las columnas de `radreply`: `username`, `attribute`, `op` y `value`.

**Qué observar:** casi todas las tablas guardan cosas de clientes o de sesiones: `radcheck` y `radreply` (qué se comprueba y qué se responde a cada usuario), `radgroupcheck`, `radgroupreply` y `radusergroup` (los planes como grupos), `radacct` (la contabilidad de cada sesión) y `radpostauth` (cada respuesta dada). Solo dos hablan de equipos: `nas`, la lista de BNG que pueden preguntar, y `nasreload`, que anota cuándo se reinició cada uno. Las filas de clientes cambian todo el día; la tabla `nas` cambia cuando se agrega un BNG o se rota su secreto. Es la misma división de este capítulo, escrita en tablas. El capítulo [FreeRADIUS por dentro](https://aaramirez.github.io/automatizacion-del-bng/06-freeradius-por-dentro.html) las usa una por una.

## El contraste con la OLT

Para quien viene del lado de la fibra, esto es raro. En la **OLT** (*Optical Line Terminal*, terminal de línea óptica), el equipo de la central que atiende las fibras del barrio, dar de alta a un cliente **es** cambiar la configuración: hay que escribirle al equipo que la ONT con tal número de serie, en tal puerto, existe y tiene tal perfil. Cada alta, cada baja y cada cambio de equipo es un comando en la consola de la OLT, y cada marca de OLT tiene sus propios comandos. Por eso existen los gestores de OLT, programas que hablan con cada marca y llevan el inventario de lo que debería estar configurado en cada equipo; el curso [Gestores de OLT](https://aaramirez.github.io/gestores-de-olt/temario.html) construye uno.

En el BNG, el trabajo diario está en otro lado. El equipo no necesita saber quién es Elena antes de que Elena se conecte: lo pregunta en ese momento. No hay una «lista de clientes» en la configuración del BNG que haya que mantener al día, y por eso no hace falta un programa que le escriba al equipo cada vez que alguien paga.

*Diagrama: **Dónde cae el cambio diario: OLT contra BNG.** Dos columnas, cada una con el mismo cambio de arriba abajo: el alta de una casa. A la izquierda, la OLT: el alta baja desde el OSS al gestor de OLT, que escribe un comando en la configuración del equipo; la configuración crece una línea por cliente. A la derecha, el BNG: el alta baja desde el servicio de órdenes a una fila de la base de suscriptores; la configuración del BNG no cambia, y la sesión recibe su perfil de RADIUS cuando la casa se conecta. Debajo, una barra por columna con cuántas veces al año se escribe en el equipo: una por cada alta, baja o cambio en la OLT; un puñado por año en el BNG.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/01-lo-que-cambia-y-lo-que-no.html#01-diagrama-4))

Hay un caso en que el mismo cambio toca los dos equipos, y conviene tenerlo claro desde ya: el cambio de plan. Cuando Elena sube a 500 Mbps, el servicio de órdenes cambia su fila en la base y manda un CoA al BNG, que aplica la velocidad nueva. Pero también le pide al gestor de OLT que cambie el perfil de la línea, de `LINEA-200` a `LINEA-500`, para que el techo de la casa en la fibra compartida sea un poco más alto que su plan. Son dos órdenes a dos sistemas distintos, con dos ritmos y dos dueños. El capítulo [El servicio de órdenes](https://aaramirez.github.io/automatizacion-del-bng/08-el-servicio-de-ordenes.html) las coordina.

## Fibra Ejemplo y el barrio Las Acacias

El ejemplo del curso es el mismo de los cursos de BNG, OLT y ONT. **Fibra Ejemplo** es un operador ficticio con unos cien mil clientes de fibra en tres ciudades, con ocho centrales. La central Norte atiende, entre otros, al barrio **Las Acacias**: 512 casas en 32 manzanas de 16 casas. El primer año se conecta el 40 %, unas 205 casas, y al tercero se espera llegar al 60 %, unas 307.

Lo que necesitas saber del barrio para este curso es poco y está siempre en el mismo lugar:

- **La línea de cada casa.** Las casas llegan por la `OLT-NORTE-1`, tarjeta 5, y hablan **IPoE**. No tienen usuario ni clave: el BNG las reconoce por la línea, y en RADIUS la cuenta de cada casa es su identificador de línea, `OLT-NORTE-1 xpon 0/5/3:N`, donde `0/5/3` es el puerto y `N` el número de la ONT. Hacia el BNG, todo el barrio viaja en la S-VLAN 2010 y cada casa en su C-VLAN, 1300 más el número de su ONT.
- **Dos BNG en espejo.** `BNG-NORTE-1` es el principal y `BNG-NORTE-2` el respaldo; el segundo tiene copiadas las sesiones del primero y las toma si el primero cae.
- **Dos servidores RADIUS.** `radius-1` y `radius-2`, con la misma base de suscriptores. Cada BNG tiene su propio secreto compartido con ellos, nunca el mismo.
- **Las direcciones.** Las casas reciben una dirección del pool `100.64.12.0/22`, que es privada y sale a Internet por CGNAT; las que contratan IP fija la reciben de `198.51.100.0/25`.
- **Dos planes.** El catálogo de Fibra Ejemplo tiene Hogar 200, Hogar 500 y Hogar 1000, pero en Las Acacias se venden los dos primeros, con los perfiles `PLAN-200` y `PLAN-500`. El tercer perfil del BNG es `SUSPENDIDO`.

Y cuatro clientes que vas a ver una y otra vez:

| Cliente | Casa y línea | Qué le pasa en el curso |
|---|---|---|
| Elena Paredes | Casa 14, `OLT-NORTE-1 xpon 0/5/3:1`, dirección `100.64.12.37` | Sube de 200 a 500 Mbps con un CoA (orden `OS-80455`) |
| Carmen Díaz | Casa 214, `OLT-NORTE-1 xpon 0/5/3:5`, dirección `100.64.12.142` | Tiene Hogar 500 + Voz: el ejemplo de cliente al día |
| Ana Torres | Casa 52, vecina de Elena | También sube de plan con un CoA |
| Marcos Ibáñez | Casa 37, `OLT-NORTE-1 xpon 0/5/0:27` | Queda suspendido por una factura vencida y vuelve al pagar |

El equipo que construye el software también es pequeño. **Ramiro** es el desarrollador líder del servicio de órdenes y del servidor RADIUS. **Noelia** es la ingeniera de red dueña de la configuración de los BNG. A veces aparecen **Valentina**, la líder técnica del gestor de OLT, cuando una orden necesita a los dos sistemas, e **Irene**, de seguridad, que pregunta quién puede mandar un CoA. Y **Rodrigo**, el ingeniero de guardia del NOC, es el que recibe la llamada cuando algo de esto falla de madrugada.

Ahora mira qué pasa con los dos ritmos cuando el operador crece.

> **Laboratorio interactivo: El reloj de cambios**
>
> Mueve el número de clientes, de las 205 casas de Las Acacias a los cien mil de Fibra Ejemplo, y el porcentaje que cae en mora cada mes. Mira cómo crecen los cambios por sesión frente a los cambios de configuración del BNG, por mes y por día.
>
> Modelo de ejemplo: altas 1,2 %, bajas 0,8 % y cambios de plan 1,5 % de los clientes por mes; vuelve a pagar el 92 % de los que caen en mora. La configuración suma unos 12 cambios al año por cada par de BNG (uno cada 25 000 clientes) y uno por cada 5 000 clientes nuevos (pools y barrios).
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/01-lo-que-cambia-y-lo-que-no.html#01-lab-2

Lo que muestra el reloj es la razón de ser del curso. Los cambios de configuración crecen **por escalones**: un barrio nuevo, un pool nuevo, un BNG nuevo. Los cambios por sesión crecen **en línea recta con los clientes**. Con 205 casas, alguien podría cortar y reconectar a mano. Con cien mil, son miles de órdenes al mes, y a mano no hay forma.

## Lo que se construye en este curso: dos programas con ritmos distintos

El curso construye, en Python, dos programas que comparten poco más que el equipo al que le hablan.

**El programa de las sesiones** decide, cada vez que una casa se conecta, qué le toca, y empuja cada orden del negocio a la sesión abierta. Tiene tres piezas: el **servidor RADIUS** con su base de suscriptores, que contesta a los BNG; la **capa de traducción**, que convierte un plan abstracto («Hogar 500») en los atributos que entiende cada marca de BNG; y el **servicio de órdenes**, que recibe «cortar», «reconectar» o «cambiar de plan» del BSS, actualiza la base y manda el CoA. Es rápido, siempre está encendido y su peor día es la noche en que vuelve la luz y todas las casas se conectan a la vez. Lo construyen las partes 2 y 3 del curso.

**El programa de la configuración** describe cada BNG en archivos de datos, genera su configuración con plantillas, muestra qué va a cambiar antes de cambiarlo, la lleva al equipo con un protocolo que se puede deshacer y avisa si alguien cambió algo a mano. Es lento a propósito, se usa unas pocas veces al año y su peor día es el de un cambio mal revisado. Lo construye la parte 4.

|  | Programa de las sesiones | Programa de la configuración |
|---|---|---|
| Qué cambia | A quién se le aplica cada perfil | Qué perfiles, pools e interfaces existen |
| Cuántas veces | Cientos por día | Unas pocas por año |
| Quién decide | El negocio: cobranza, ventas, el cliente | La red: Noelia, con revisión |
| Qué tiene que ser | Rápido, disponible, sin perder ni duplicar órdenes | Seguro, revisado, reversible |
| Cómo llega al BNG | RADIUS al abrir la sesión y CoA con la sesión abierta | Un despliegue por etapas con NETCONF |
| En el código de ejemplo | `radius_servidor/`, `servicio_ordenes/` | `config_bng/` |

*Diagrama: **Dos ritmos en un mismo año.** Dos líneas de tiempo, de enero a diciembre, una encima de la otra. Arriba, la configuración de `BNG-NORTE-1`: once marcas sueltas, cada una con su etiqueta (pool nuevo, ajuste de perfil, rotación de secreto, versión de software). Abajo, las órdenes a sesiones de la región Norte, como una curva de órdenes por día que nunca baja a cero y sube en un pico al principio de cada mes, cuando vencen las facturas y llegan los cortes y las reconexiones. A la derecha de cada línea, el total del año y quién lo decide.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/01-lo-que-cambia-y-lo-que-no.html#01-diagrama-5))

Los dos programas se prueban sin tocar la red. El proyecto de ejemplo del curso trae un **BNG simulado** que abre las sesiones de las 205 casas con servicio de la central Norte (las de Las Acacias y unas cuentas PPPoE), pregunta a RADIUS, manda contabilidad, escucha CoA y acepta configuración por NETCONF. Todo corre en tu computadora, en `127.0.0.1`.

### Práctica (en la terminal): Descarga el proyecto de ejemplo y reconoce sus dos programas

Vas a bajar el proyecto que acompaña al curso y mirar sus carpetas. No hace falta instalar nada todavía: solo descomprimir y listar.

```
# Windows (PowerShell)
Invoke-WebRequest https://aaramirez.github.io/automatizacion-del-bng/politicas-bng-ejemplo.zip -OutFile politicas-bng-ejemplo.zip
Expand-Archive politicas-bng-ejemplo.zip -DestinationPath .
Get-ChildItem politicas-bng-ejemplo
Get-ChildItem politicas-bng-ejemplo\radius_servidor, politicas-bng-ejemplo\config_bng

# macOS y Linux
curl -LO https://aaramirez.github.io/automatizacion-del-bng/politicas-bng-ejemplo.zip
unzip politicas-bng-ejemplo.zip
ls politicas-bng-ejemplo
ls politicas-bng-ejemplo/radius_servidor politicas-bng-ejemplo/config_bng
```

1. En la lista de carpetas, separa las que pertenecen al programa de las sesiones (`radius_servidor`, `servicio_ordenes`) de las del programa de la configuración (`config_bng`).
2. Ubica las piezas de apoyo, que no son ninguno de los dos programas: `bng_simulado`, `herramientas`, `diccionarios` y `tests`.
3. Abre el `README.md`: tiene una sección por capítulo con su práctica.

**Qué observar:** en `radius_servidor` hay archivos como `base.py`, `planes.py` y `estados.py`, que hablan de clientes, planes y estados del servicio; en `config_bng` hay datos en YAML y plantillas por marca, que hablan del equipo. Ningún archivo de un lado necesita al otro: comparten el BNG simulado al que le hablan, nada más. Si el enlace no responde, el proyecto todavía se está publicando; vuelve a intentarlo más adelante.

> **Un caso real.** Un operador FTTH de la región, que había crecido rápido, manejaba los cortes por falta de pago con una lista de comandos que alguien del NOC pegaba en la consola de cada BNG al principio de cada mes: una línea por cliente, que lo cambiaba a un perfil restringido. Funcionaba con unos pocos miles de clientes. Con más, el trabajo tomaba días, la configuración de los equipos crecía con cada moroso, nadie se acordaba de sacar a los que ya habían pagado y una tarde, un comando pegado en el equipo equivocado dejó con el perfil restringido a un barrio entero que estaba al día. La salida fue mover la decisión a RADIUS: el estado de cada cliente pasó a una base de datos y los cambios a CoA, y la configuración de los BNG volvió a describir solo perfiles y pools. La lección: si la configuración de un equipo crece con la cantidad de clientes, algo que debería vivir en datos está viviendo en el equipo.

> **En la práctica.** Una pregunta ordena cualquier pedido nuevo que llegue al equipo de red o de sistemas: **¿esto cambia para un cliente o para todos?** Si es para uno, como «a este cliente súbanle el plan» o «este pagó, reconéctenlo», no se toca el BNG: se cambia su fila en la base y, si está conectado, se le manda un CoA. Si es para todos, como «el plan de 500 ahora tiene más ráfaga» o «hace falta un pool más grande en Las Acacias», es un cambio de configuración, con revisión y ventana. Mezclar las dos cosas, por ejemplo crear un perfil especial para un cliente en el equipo, es el primer paso hacia una configuración que nadie entiende.

La idea que se llevan Noelia y Ramiro de su conversación del lunes es la que ordena el resto del curso: **lo que cambia por cliente no se escribe en la configuración del equipo: se decide en RADIUS y se aplica a la sesión.**

### Pruébate

- **¿Por qué RADIUS le manda al BNG el nombre del perfil (`PLAN-200`) y no las velocidades?**
  Respuesta: Porque el perfil ya está definido en la configuración del BNG: si el producto cambia, se cambia una vez en el equipo y no en la ficha de cada cliente. RADIUS solo dice qué perfil le toca a cada sesión.
- **De estos cambios, ¿cuáles tocan la configuración del BNG: cortar a un moroso, agregar un pool para Las Acacias, subir a Elena a 500 Mbps, rotar el secreto RADIUS?**
  Respuesta: Agregar el pool y rotar el secreto. Cortar al moroso y subir a Elena cambian su fila en la base y su sesión, con un CoA si está conectada, sin tocar la configuración.
- **¿Por qué el programa de la configuración puede ser lento y el de las sesiones no?**
  Respuesta: Porque la configuración cambia pocas veces al año, afecta a muchos clientes y se aplica en una ventana, así que importa más que sea segura y reversible que rápida. Las órdenes a sesiones son cientos por día, de un cliente cada una, y tienen que llegar en segundos.
- **En la OLT, cada alta es un comando en el equipo; en el BNG, no. ¿Por qué?**
  Respuesta: Porque la OLT necesita tener configurada cada ONT para dejarla pasar, mientras que el BNG pregunta a RADIUS quién es cada casa en el momento en que se conecta. La lista de clientes vive en la base de suscriptores, no en el BNG.
- **Un cliente de Las Acacias se conecta por IPoE. ¿Qué usa RADIUS como su cuenta?**
  Respuesta: Su identificador de línea, del tipo `OLT-NORTE-1 xpon 0/5/3:N`, que la OLT agrega al pedido de la casa. No hay usuario ni clave.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es el espejo de sesiones entre dos BNG y qué información tiene que copiar uno al otro para que el cliente no note la falla?
   Pista: busca «BNG session redundancy stateful failover».
2. ¿Por qué el pool de Las Acacias usa direcciones de `100.64.0.0/10` y qué dice la norma que reservó ese bloque?
   Pista: busca «[RFC 6598](https://www.rfc-editor.org/rfc/rfc6598) shared address space».
3. ¿Qué es una ventana de mantenimiento y cómo deciden los operadores en qué horario hacerla?
   Pista: busca «maintenance window telecom change management».
4. ¿Qué diferencia hay entre «infraestructura como código» y «configuración como código», y de dónde vienen esas ideas?
   Pista: busca «infrastructure as code network automation».
5. ¿Qué obligaciones legales tiene un operador sobre los registros de CGNAT en tu país?
   Pista: busca «retención de datos CGNAT» y el nombre de tu regulador.

### Para saber más

- [BNG: la puerta de banda ancha, el curso que explica el equipo](https://aaramirez.github.io/bng/temario.html) · curso
- [Qué es un BNG, capítulo 1 del curso BNG](https://aaramirez.github.io/bng/01-que-es-un-bng.html) · lectura
- [Gestores de OLT: el software del otro lado de la fibra](https://aaramirez.github.io/gestores-de-olt/temario.html) · curso
- [AAA y RADIUS, capítulo 20 de Cómo funciona un telco](https://aaramirez.github.io/telco/20-aaa-y-radius.html) · lectura
- [RFC 2865: Remote Authentication Dial In User Service (inglés)](https://www.rfc-editor.org/rfc/rfc2865) · norma
