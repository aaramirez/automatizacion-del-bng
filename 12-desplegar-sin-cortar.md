---
titulo: "Validar y desplegar sin cortar a nadie"
curso: "Automatizar el BNG: RADIUS, políticas y configuración como código"
posicion: "Capítulo 12 de 16"
url: https://aaramirez.github.io/automatizacion-del-bng/12-desplegar-sin-cortar.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
---

# Validar y desplegar sin cortar a nadie

*Un cambio de configuración aprobado todavía puede dejar a miles de casas sin Internet. Este capítulo recorre el camino que lo separa de producción: pruebas de los datos y de las plantillas, un laboratorio con BNG virtuales, una tubería que se detiene en el primer error, el despliegue por etapas que empieza por el gemelo de respaldo, la verificación con números, la vigilancia de lo que alguien cambió a mano y la vuelta atrás a un comando.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/automatizacion-del-bng/12-desplegar-sin-cortar.html.

El cambio de la segunda etapa de Las Acacias ya pasó por todo lo de los capítulos anteriores. Los datos están en el repositorio, la plantilla generó cinco líneas por BNG, la revisión las aprobó y el programa de despliegue sabe hablar **NETCONF** (*Network Configuration Protocol*, protocolo de configuración de red) con commit confirmado. Falta decidir **cómo** llega a los dos **BNG** (*Broadband Network Gateway*, puerta de enlace de banda ancha) de la central Norte, que juntos atienden a unos cien mil clientes, sin que ninguno de ellos se entere.

La respuesta no es una herramienta sino un camino con controles, como el de los medicamentos: primero el laboratorio, después unos pocos pacientes, después todos, y en cada paso alguien mide. Noelia, la ingeniera de red dueña de la configuración de los BNG, y Ramiro, el desarrollador líder del servidor RADIUS, lo armaron juntos, porque un error en la configuración del BNG se ve primero como un problema de **RADIUS** (*Remote Authentication Dial-In User Service*, servicio de autenticación remota de usuarios): sesiones que no abren, rechazos que suben, **CoA** (*Change of Authorization*, cambio de autorización) que fallan.

> **Imagínalo así.** Piensa en una aerolínea que cambia el software de navegación de sus aviones. Nadie lo instala de una vez en toda la flota. Primero se prueba en el simulador; después en un avión que vuela sin pasajeros; después en un solo avión con pasajeros, mientras su gemelo sigue con el software viejo y listo para salir; y recién entonces en el resto, de a uno por noche. En cada paso, alguien mira los instrumentos con una lista escrita de lo que tiene que dar bien. Y en cualquier momento se puede volver al software anterior, porque está guardado y probado.

## Pruebas de las plantillas y de los datos: que un pool no pise a otro

La primera barrera corre en segundos, en la computadora de quien hace el cambio y en la **integración continua** (*continuous integration*, CI), el servicio que corre las pruebas automáticamente con cada solicitud de cambio. No necesita ningún equipo: revisa los datos y las plantillas del [capítulo 10](https://aaramirez.github.io/automatizacion-del-bng/10-plantillas-y-fuente-de-verdad.html) con pruebas escritas en Python con **pytest**, la biblioteca de pruebas más usada del lenguaje.

Las pruebas de los datos son reglas del negocio y de la red que ningún modelo YANG conoce, porque miran **varios datos a la vez**:

- **Ningún pool se pisa con otro**, ni dentro de un BNG ni entre BNG distintos. Si dos pools comparten direcciones, tarde o temprano dos casas reciben la misma.
- **El bloque de las IP fijas no se pisa con ningún pool dinámico.** Las de Fibra Ejemplo salen de `198.51.100.0/25`; si un pool dinámico las incluye, el BNG terminará prestando la dirección fija de un cliente a otro.
- **Cada pool está dentro del bloque que su BNG anuncia al core**: `100.64.0.0/16` para `BNG-NORTE-1`. Si no, el tráfico de vuelta no encuentra el camino.
- **Los perfiles del contrato existen en todos los BNG.** `PLAN-200`, `PLAN-500` y `SUSPENDIDO` son los nombres que manda RADIUS; si falta uno en un solo equipo, las sesiones que caigan ahí quedan sin perfil.
- **Los dos BNG de un par atienden las mismas zonas**, con los mismos pools, porque uno tiene que poder tomar las sesiones del otro.
- **Cada S-VLAN** (*Service VLAN*, VLAN de servicio, la etiqueta de todo un barrio) **aparece una sola vez** por BNG.
- **Cada BNG exige la firma `Message-Authenticator`** en los pedidos RADIUS: un cambio que la quite no pasa ([capítulo 14](https://aaramirez.github.io/automatizacion-del-bng/14-seguridad.html)).
- **Cada BNG nombra un secreto que existe en la bóveda** y que no es el de otro equipo. La prueba conoce los nombres, nunca los valores.

Así se ven dos de ellas, escritas sobre el paquete `config_bng` del proyecto y el módulo `ipaddress` de la biblioteca estándar de Python. La primera revisa los pools de **todos** los BNG a la vez, algo que la validación de un solo equipo no ve:

```
import ipaddress
from itertools import combinations
from config_bng import datos

def test_ningun_pool_se_pisa_entre_bng():
    pools = [(nombre, p["nombre"], ipaddress.ip_network(p["prefijo"]))
             for nombre in datos.nombres() for p in datos.cargar(nombre)["pool"]]
    for (b1, p1, r1), (b2, p2, r2) in combinations(pools, 2):
        if p1 == p2 and r1 == r2:
            continue          # el mismo pool en los dos BNG de un par
        if r1.version == r2.version:
            assert not r1.overlaps(r2), f"{p1} en {b1} pisa a {p2} en {b2}"

def test_perfiles_del_contrato_en_todos():
    for nombre in datos.nombres():
        perfiles = {p["nombre"] for p in datos.cargar(nombre)["perfil"]}
        assert {"PLAN-200", "PLAN-500", "SUSPENDIDO"} <= perfiles, nombre
```

A las pruebas de los datos se suman dos más. La **validación contra el modelo YANG** (el lenguaje de modelos de datos del [capítulo 11](https://aaramirez.github.io/automatizacion-del-bng/11-hablarle-al-bng.html)) atrapa tipos y rangos. Y las **pruebas de archivo dorado** (*golden files* o *snapshot tests*) protegen las plantillas: se guarda en el repositorio la configuración generada esperada para cada BNG, y la prueba falla si una plantilla nueva produce otra cosa. Así, quien cambia una plantilla ve en la revisión exactamente qué líneas cambian en cada equipo, aunque no haya cambiado ningún dato.

### Práctica (en la terminal): Corre las pruebas de la configuración y rompe un pool a propósito

Vas a correr las pruebas del proyecto `politicas-bng-ejemplo`, validar los datos de los BNG y meter un error a propósito para ver cuál prueba lo atrapa. Necesitas el proyecto instalado como dice su `README.md`, con el entorno virtual activado. No hace falta tener nada corriendo.

```
python -m pytest tests -q
python -m config_bng validar
python -m config_bng render --bng BNG-NORTE-1
```

1. Corre los tres comandos y anota cuántas pruebas pasan.
2. Abre `config_bng/datos/BNG-NORTE-1.yaml` y agrega a la lista `pool` el de la segunda etapa con un bloque equivocado: `- {nombre: ACACIAS-2-CGN, tipo: cgnat, prefijo: 100.64.14.0/23}`.
3. Vuelve a correr `validar`.
4. Deshaz el cambio y prueba otro: borra el perfil `SUSPENDIDO` de `config_bng/datos/comun.yaml` y corre `validar` otra vez. Al terminar, deja los dos archivos como estaban.

**Qué observar:** con los datos originales todo pasa. El bloque `100.64.14.0/23` va de `100.64.14.0` a `100.64.15.255`, que es la mitad de arriba del pool de Las Acacias (`100.64.12.0/22`): `validar` lo rechaza con el nombre de los dos pools. Con `100.64.16.0/22`, el bloque correcto, pasa. Sin `SUSPENDIDO`, todos los BNG fallan con «falta: RADIUS manda este perfil por nombre», porque el perfil vivía en la capa común. Ninguno de estos errores llegó a un equipo: se detuvieron en tu computadora. Con los dos BNG simulados levantados (`BNG-NORTE-1` y `BNG-NORTE-2`), `python -m soluciones.cap12.tuberia --error pool` corre la tubería completa del proyecto con un error a propósito, y sin `--error` la recorre entera: valida, prueba las plantillas, mira la deriva y aplica primero en el respaldo y después en el principal.

## Un laboratorio con BNG virtuales para probar antes de producción

Las pruebas sin equipos no ven lo que solo pasa en un equipo: que el BNG acepte la configuración de verdad, que el commit confirmado funcione, que las sesiones abran con el pool nuevo y que RADIUS siga contestando. Para eso existe el **laboratorio** (*lab* o *staging*): una copia pequeña de la red con equipos del mismo fabricante y la misma versión de software que producción.

Hace unos años, eso significaba un rack con BNG físicos que nadie podía pagar. Hoy, casi todos los fabricantes venden su BNG también como **máquina virtual** (*virtual machine*) o como contenedor, el mismo software sin el hardware, que corre en un servidor común. Herramientas públicas como **containerlab** arman con un archivo de texto una topología entera: dos BNG virtuales, un router de agregación, un servidor RADIUS de laboratorio y clientes simulados que abren sesiones. Se crea en minutos, se rompe sin miedo y se destruye al terminar.

El laboratorio de Fibra Ejemplo copia la central Norte en pequeño: `LAB-BNG-NORTE-1` y `LAB-BNG-NORTE-2`, de la marca X, en espejo; un servidor RADIUS de laboratorio con la misma base de suscriptores (las 512 casas de Las Acacias, con datos inventados); y el simulador de clientes que abre unas cuantas sesiones PPPoE e IPoE. En el proyecto del curso, el BNG simulado (`bng_simulado`) hace un papel parecido, mucho más simple: entiende NETCONF con borrador y commit confirmado, abre sesiones de Las Acacias contra el servidor RADIUS de prueba y responde CoA.

Dos reglas mantienen útil el laboratorio. **Mismos datos, mismo camino**: la configuración del laboratorio sale del mismo repositorio y la misma tubería que la de producción, con su propia capa de datos (`LAB-BNG-NORTE-1.yaml`) y sus propios secretos. Y **misma versión**: si producción actualiza el software del BNG, el laboratorio se actualiza primero, porque es justamente ahí donde se descubre que el fabricante cambió una hoja de su modelo YANG.

## La tubería de integración continua: revisar, probar, aprobar y desplegar

Todo lo anterior se encadena en una **tubería** (*pipeline*): una secuencia de etapas que corre sola con cada cambio y que **se detiene en la primera que falla**. Cómo se construyen y se operan las tuberías en general es tema del [curso DevOps](https://aaramirez.github.io/devops/temario.html); la de la configuración de los BNG tiene estas etapas:

1. **Revisar el formato.** Archivos **YAML** (*YAML Ain't Markup Language*, el formato de texto de los datos del capítulo 10) bien escritos y plantillas que compilan.
2. **Probar los datos.** Las reglas de la primera sección.
3. **Generar** la configuración de todos los BNG y compararla con los archivos dorados.
4. **Validar contra el modelo YANG** de cada marca.
5. **Publicar el diff** en la solicitud de cambio.
6. **Aprobar.** Una persona, que no es quien hizo el cambio.
7. **Laboratorio.** Aplicar a los BNG virtuales con commit confirmado, abrir sesiones de prueba y verificar.
8. **Respaldo.** Aplicar al gemelo en espera, en la ventana de mantenimiento, y verificar.
9. **Principal.** Aplicar al otro BNG del par y verificar.

Las etapas 1 a 5 corren en minutos con cada solicitud. La 6 es humana. Las 7 a 9 corren cuando alguien aprueba el despliegue y, las dos últimas, solo dentro de una ventana de mantenimiento.

*Diagrama: **La tubería de un cambio de configuración.** Nueve etapas de izquierda a derecha, agrupadas en tres tramos. En el primero, sin equipos y en minutos: formato, pruebas de los datos, generar con archivos dorados, validar contra YANG y publicar el diff. En el segundo, la aprobación de otra persona. En el tercero, con equipos: laboratorio, gemelo de respaldo y principal, cada uno con su verificación. Debajo de cada etapa, un ejemplo del error que atrapa: un tabulador en el YAML; un pool que pisa a otro; una plantilla que cambió sin querer las líneas de otro BNG; una bajada fuera de rango; un cambio inesperado en `BNG-SUR-1`; un cambio sin motivo; un secreto equivocado que impide abrir sesiones; una caída de sesiones en el gemelo; una diferencia que solo aparece con tráfico real. Cuanto más a la derecha se atrapa un error, más caro es.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/12-desplegar-sin-cortar.html#12-diagrama-1))

Fíjate en la última línea de la figura. El mismo error, un secreto RADIUS mal nombrado en los datos de un BNG, cuesta muy distinto según dónde se atrape: en la etapa 2, si hay una prueba que compara los nombres con la bóveda, es un mensaje rojo en la solicitud de cambio; en la etapa 7, una sesión de laboratorio que no abre; en la etapa 9, miles de casas que no pueden volver a conectarse. Por eso, cada vez que un error se escapa hasta una etapa tardía, la corrección incluye una prueba nueva en una etapa temprana.

Pruébalo metiendo errores en la tubería.

> **Laboratorio interactivo: La tubería**
>
> Elige un error para meter en el cambio de la segunda etapa de Las Acacias (un pool que se pisa, un perfil con otro nombre, una bajada fuera de rango, una plantilla que toca otro BNG, un secreto equivocado en la bóveda o un error que solo aparece con sesiones de verdad) y aprieta «Correr la tubería». Mira en qué etapa se detiene cada uno y qué habría pasado si esa etapa no existiera: apaga etapas y vuelve a correr.
>
> Las etapas con casilla se pueden apagar para ver qué pasa sin ellas. La 1, la 5 y la 9 siempre corren. «Verificar» decide si después de aplicar a cada BNG se miran sesiones, rechazos, CoA y una sesión de prueba en estado suspendido.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/12-desplegar-sin-cortar.html#12-lab-1

## Primero el BNG de respaldo, después el principal

Las etapas 8 y 9 son el corazón del despliegue sin cortes, y se apoyan en algo que Fibra Ejemplo ya tiene: los dos BNG de la central Norte están en espejo, como cuenta el capítulo [«Escala y alta disponibilidad» del curso BNG](https://aaramirez.github.io/bng/10-escala-y-alta-disponibilidad.html). Para las sesiones de Las Acacias, `BNG-NORTE-1` es el activo y `BNG-NORTE-2` está en espera, con una copia de cada sesión.

El orden sale solo:

1. **Primero el gemelo en espera.** Se aplica el cambio a `BNG-NORTE-2`, con commit confirmado. Si la configuración nueva tiene un problema, las casas de Las Acacias no lo ven, porque sus sesiones las atiende `BNG-NORTE-1`. Se verifica que el equipo aceptó todo, que sigue copiando las sesiones del activo y que sus propias zonas, las que atiende como activo, siguen sanas.
2. **Un tiempo de observación.** Treinta minutos con el gemelo cambiado y el activo intacto. Muchos problemas no aparecen en el primer minuto: una alarma de memoria, un proceso que se reinicia, una sincronización de sesiones que se atrasa.
3. **Después el activo.** Se aplica a `BNG-NORTE-1`. Para los cambios más delicados, primero se drena: se pasan sus zonas al gemelo ya actualizado, como en una actualización de software, se cambia `BNG-NORTE-1` sin clientes y se le devuelven.
4. **Un par por noche, una región por vez.** Nunca los dos BNG de un par en la misma ventana, para que siempre quede uno con la configuración conocida. Y `BNG-SUR-1`, de la marca Y, otro día, porque su plantilla es otra y su riesgo también.

*Diagrama: **El despliegue por etapas en la central Norte.** Una línea de tiempo de una ventana de mantenimiento, de 2:00 a 4:00. Arriba, `BNG-NORTE-2` (en espera para Las Acacias): a las 2:05 recibe el cambio con commit confirmado, a las 2:07 se confirma tras la verificación rápida, y queda en observación hasta las 2:40. Abajo, `BNG-NORTE-1` (activo): sigue intacto hasta las 2:40, cuando recibe el cambio, se confirma a las 2:42 y se verifica con números hasta las 3:00. En cada punto de decisión, un rombo: si la verificación falla, la flecha naranja lleva a «volver atrás» y la tubería se detiene; el otro BNG nunca se toca. A la derecha, en gris, `BNG-SUR-1`: otra noche.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/12-desplegar-sin-cortar.html#12-diagrama-2))

## Verificar después: sesiones, rechazos y tráfico antes y después

«El equipo aceptó la configuración» no quiere decir «los clientes están bien». La verificación compara **números de antes y de después** del cambio, con umbrales escritos de antemano, para que la decisión de seguir o volver atrás no dependa del humor de nadie a las tres de la mañana.

Hay dos ritmos de verificación, y cada uno encaja con una herramienta del capítulo 11:

- **La verificación rápida** cabe en el plazo del commit confirmado (120 segundos en Fibra Ejemplo): el programa sigue pudiendo conectarse, el BNG anuncia lo que tiene que anunciar, el gemelo sigue sincronizado y las sesiones activas no cayeron. Si algo falla, `cancel-commit` y el equipo vuelve atrás solo.
- **La verificación con números** necesita más tiempo, unos quince minutos, porque compara tasas: cuántas autenticaciones por minuto, qué proporción de rechazos, cuántos CoA con éxito. Si falla, ya no hay commit confirmado pendiente; se vuelve atrás aplicando la versión anterior (última sección).

| Indicador | De dónde sale | Umbral de Fibra Ejemplo |
|---|---|---|
| Sesiones activas en el BNG | contadores del equipo, por **gNMI** (*gRPC Network Management Interface*, capítulo 11) | no bajan más de un 1 % |
| Access-Reject por minuto, por motivo | registros del servidor RADIUS | no más del doble que antes |
| Tiempo de respuesta de RADIUS | servidor RADIUS | sin cambios notables |
| CoA con ACK | servicio de órdenes | al menos el 99 % |
| Uso de cada pool | contadores del equipo | el pool nuevo aparece y empieza vacío |
| Tráfico por zona | contadores del equipo | dentro del rango de esa hora de la semana |

Fíjate en que la mitad de esos números no vienen del BNG sino del software de este curso: el servidor RADIUS y el servicio de órdenes. Por eso Ramiro está en la ventana con Noelia. Un perfil `PLAN-500` mal escrito no se ve en el BNG, que acepta la configuración sin protestar; se ve en RADIUS, en los rechazos y en las sesiones que abren sin perfil. La telemetría del propio software es el tema del [capítulo 16](https://aaramirez.github.io/automatizacion-del-bng/16-operar-y-elegir.html); la de la red, del [curso NMS](https://aaramirez.github.io/nms/temario.html).

## La deriva: lo que alguien cambió a mano

Un sábado a las 3:10, Rodrigo, el ingeniero de guardia del **NOC** (*Network Operations Center*, centro de operaciones de la red), atiende una tormenta de sesiones y baja a mano, por consola, el límite de sesiones nuevas por segundo de `BNG-NORTE-1`. Funciona: la tormenta se calma. El lunes, nadie se acuerda. La configuración del equipo ya no es la del repositorio. A esa diferencia se le llama **deriva** (*configuration drift*), y es inevitable: siempre habrá emergencias, pruebas olvidadas y cambios hechos por alguien que no conocía el repositorio.

Lo que no puede pasar es que la deriva sea invisible. Cada noche, un proceso pide a cada BNG su configuración viva (`get-config` sobre `running`, como en el capítulo 11), la compara con la que generaría el repositorio y publica las diferencias. El oficio está en clasificarlas, y hay tres clases:

1. **Ruido.** Diferencias que no son cambios: el equipo agrega valores por defecto que la plantilla no escribe, ordena las líneas a su manera o guarda una fecha de modificación. Se **normalizan** antes de comparar (ordenar, quitar lo que el equipo agrega solo) para que no tapen lo importante. El [curso Gestores de OLT](https://aaramirez.github.io/gestores-de-olt/11-reconciliacion-y-deriva.html) dedica un capítulo a esa normalización con las OLT.
2. **Un cambio que debe quedar.** El de Rodrigo era bueno: la tormenta mostró que el límite estaba alto. Se **incorpora**: alguien abre una solicitud de cambio que lleva el valor nuevo a los datos del repositorio, para los dos BNG del par, y la tubería lo procesa como cualquier otro.
3. **Un cambio que no debe quedar.** Una prueba que alguien olvidó deshacer, un valor equivocado, un cambio sin dueño. Se **corrige**: se vuelve a aplicar la configuración del repositorio, con la misma tubería y el mismo commit confirmado.

La decisión entre incorporar y corregir no es técnica: depende de quién hizo el cambio, por qué y si hay un registro (un ticket del incidente, una nota de guardia). Por eso el detector de deriva no corrige solo; muestra la diferencia con el contexto que tenga y deja la decisión a una persona. Lo que sí hace solo es **insistir**: una deriva sin decidir aparece en el reporte de cada noche hasta que alguien la resuelve.

> **Laboratorio interactivo: Detector de deriva**
>
> Compara la configuración viva de `BNG-NORTE-1` y `BNG-NORTE-2` con la del repositorio. Para cada diferencia, lee el contexto (quién, cuándo, si hay ticket) y decide: incorporar al repositorio, corregir en el equipo o ignorar como ruido. Al final, mira cómo quedan los dos equipos y el repositorio, y qué consecuencias tuvo cada decisión.
>
> Es el reporte de deriva del lunes a las 6:00. «Incorporar» abre una solicitud de cambio que lleva el valor vivo al repositorio; «corregir» vuelve a aplicar la configuración del repositorio por la tubería; «ignorar» agrega una regla de normalización para que la diferencia no vuelva a aparecer.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/12-desplegar-sin-cortar.html#12-lab-2

### Práctica (en la terminal): Provoca una deriva en el BNG simulado y encuéntrala

Vas a cambiar a mano la configuración del BNG simulado, como lo haría alguien de guardia por consola, y a pedirle al proyecto que la compare con el repositorio. Necesitas el proyecto `politicas-bng-ejemplo` instalado como dice su `README.md`, con su entorno virtual activado.

```
# Terminal 1: el BNG simulado (queda corriendo)
python -m bng_simulado --nombre BNG-NORTE-1 --marca X --secreto secreto-norte-1 --coa 3799 --netconf 8302
# Terminal 2: aplica el repositorio, cambia algo a mano y compara
python -m config_bng aplicar --bng BNG-NORTE-1
python -m bng_simulado.control a-mano perfil/PLAN-500/bajada-kbps 600000
python -m config_bng deriva --bng BNG-NORTE-1
python -m config_bng diff --bng BNG-NORTE-1
# Terminal 2: corrige el equipo y vuelve a comparar
python -m config_bng aplicar --bng BNG-NORTE-1
python -m config_bng deriva --bng BNG-NORTE-1
```

1. Después del primer `aplicar`, el BNG simulado tiene exactamente la configuración del repositorio, aplicada con commit confirmado.
2. `a-mano` sube la bajada de `PLAN-500` a 600 000 kbps sin pasar por el repositorio: es el cambio «de guardia».
3. Lee el reporte de `deriva` (qué hoja cambió, cuánto vale en el repositorio y cuánto en el equipo) y el de `diff`, que muestra la misma diferencia como líneas de configuración.
4. Corrige con el segundo `aplicar` y compara otra vez. Para practicar el otro camino, repite el cambio a mano y, en lugar de corregir, sube la bajada en `config_bng/datos/comun.yaml`: la deriva también desaparece (después, deja el archivo como estaba).

**Qué observar:** la deriva aparece como una sola diferencia, `/perfil[PLAN-500]/bajada-kbps: repositorio 500000, BNG 600000`, y desaparece por cualquiera de los dos caminos: corrigiendo el equipo o incorporando el valor al repositorio. Fíjate en que incorporarlo en `comun.yaml` sube el plan en todos los BNG, no solo en uno: esa es una decisión de negocio, no de guardia. Lo que no debería pasar es dejar la deriva ahí: un `PLAN-500` de 600 Mbps en un solo BNG del par hace que el plan de Elena cambie de velocidad el día que su sesión pase al gemelo. Hay más ejemplos en `soluciones/cap12/`.

## Volver atrás: la versión anterior siempre a un comando

Todo el camino anterior reduce la probabilidad de un error, pero no la lleva a cero. Lo que falta es que volver atrás sea **aburrido**: rápido, probado y sin decisiones a mano. Hay cuatro maneras, de la más rápida a la más lenta:

1. **Dentro del plazo del commit confirmado**, `cancel-commit`, o simplemente dejar que el plazo venza. Es instantáneo y lo hace el equipo.
2. **Aplicar la versión anterior del repositorio.** Como cada configuración generada sale de un commit de **Git**, el sistema de control de versiones del repositorio, la versión de ayer está siempre disponible: se vuelven los datos a esa versión, el programa de despliegue la genera de nuevo y la aplica, con commit confirmado, por el mismo camino que cualquier cambio. En el proyecto del curso, son dos comandos: `git checkout` de la versión anterior de `config_bng/datos/` y `python -m config_bng aplicar`. Después, en el repositorio, un `git revert` del cambio deja la historia en orden: queda registrado que el cambio entró y que se deshizo, y por qué.
3. **La vuelta atrás del propio equipo.** Muchos BNG guardan sus últimas configuraciones y tienen un comando para volver a una de ellas. Sirve cuando el programa de despliegue no puede llegar al equipo, pero se sale del repositorio: después hay que reconciliar.
4. **Ir a la central** con un cable de consola. Es lo que todo lo anterior existe para evitar.

*Diagrama: **Cuatro maneras de volver atrás.** Cuatro filas, de la más rápida a la más lenta: `cancel-commit` o dejar vencer el plazo (segundos, la hace el equipo, solo dentro del plazo); aplicar la versión anterior del repositorio (un par de minutos, por la tubería, siempre disponible si el equipo responde); la vuelta atrás del propio equipo (minutos, por consola, deja el repositorio desalineado); e ir a la central con un cable de consola (horas, una persona en la central, el último recurso). Para cada una, tres columnas: cuánto tarda, quién la hace y qué deja pendiente. Las dos primeras en verde, la tercera en blanco y la cuarta en naranja.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/12-desplegar-sin-cortar.html#12-diagrama-3))

La regla de oro es practicarlo. Un camino de vuelta que nunca se usó no es un camino: es una esperanza. Fibra Ejemplo hace un ensayo de vuelta atrás en el laboratorio cada vez que cambia la versión del programa de despliegue, y uno en producción, con un cambio inofensivo, una vez por trimestre.

> **Un caso real.** Un operador FTTH de la región desplegaba los cambios de configuración en sus BNG con un programa que aplicaba a todos los equipos a la vez, de noche, para terminar rápido. Un cambio en los perfiles de velocidad tenía un error que solo aparecía con sesiones reales: el perfil de portal de pago quedaba sin la lista de destinos permitidos. Esa noche, todos los clientes suspendidos de todas las centrales quedaron sin poder entrar ni siquiera al portal para pagar, y a la mañana siguiente las llamadas a atención se multiplicaron. El operador cambió dos cosas: el despliegue pasó a ser por etapas, empezando por el gemelo de respaldo de una sola central, y la verificación posterior agregó una prueba concreta, una sesión simulada en estado suspendido que tiene que poder abrir el portal.

> **En la práctica.** Para el resto del operador, este camino se ve como un calendario predecible: los cambios de configuración de los BNG salen en ventanas conocidas, de madrugada, un par de equipos por noche, y cada uno queda registrado con su solicitud, su aprobación y sus números de antes y después. Si atención recibe a la mañana siguiente una ola de llamadas de una zona, el NOC puede ver en un minuto si hubo un cambio esa noche, en qué equipo y quién lo aprobó, y volver atrás con un comando mientras se investiga. Y cuando un cambio sale mal, la pregunta del día siguiente no es «¿quién fue?», sino «¿qué prueba temprana agregamos para que no vuelva a pasar?».

La segunda etapa de Las Acacias entró en los dos BNG en dos noches distintas, sin que ningún cliente lo notara. La idea con la que cierra este capítulo, y la parte 4 del curso, es esta: **ningún cambio llega a producción sin pasar por pruebas, un equipo de respaldo y una verificación con números.**

### Pruébate

- **¿Qué tipo de error atrapan las pruebas de los datos que no puede atrapar un modelo YANG?**
  Respuesta: Las reglas que miran varios datos a la vez: que dos pools no se pisen, que las IP fijas queden fuera de los pools, que los perfiles del contrato existan en todos los BNG o que los dos BNG de un par tengan las mismas zonas.
- **¿Para qué sirven las pruebas de archivo dorado?**
  Respuesta: Para proteger las plantillas: guardan la configuración esperada de cada BNG y fallan si una plantilla cambiada produce otra cosa, de modo que la revisión muestra el efecto exacto del cambio en cada equipo.
- **¿Por qué el despliegue empieza por el BNG que está en espera y no por el activo?**
  Respuesta: Porque si la configuración nueva tiene un problema, las sesiones de esa zona las sigue atendiendo el activo con la configuración conocida, y nadie lo nota. Recién después de verificar y observar el gemelo se toca el activo.
- **¿Por qué no se cambian los dos BNG de un par en la misma ventana de mantenimiento?**
  Respuesta: Para que siempre quede un equipo con la configuración conocida, que pueda tomar las sesiones si el cambio resulta malo.
- **Una verificación con números falla a los diez minutos de confirmar el cambio. ¿Sirve `cancel-commit`? ¿Qué se hace?**
  Respuesta: No: el commit ya se confirmó y no hay nada pendiente. Se aplica la versión anterior del repositorio por la tubería, con commit confirmado, y después se registra la vuelta atrás con un `git revert`.
- **¿Cuáles son las tres clases de deriva y qué se hace con cada una?**
  Respuesta: El ruido (valores por defecto, orden, fechas), que se normaliza e ignora; el cambio que debe quedar, que se incorpora al repositorio con una solicitud de cambio; y el cambio que no debe quedar, que se corrige volviendo a aplicar la configuración del repositorio.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es un despliegue «canario» y de dónde viene el nombre?
   Pista: busca «canary deployment origen».
2. ¿Qué diferencia hay entre integración continua, entrega continua y despliegue continuo?
   Pista: busca «continuous integration delivery deployment diferencias».
3. ¿Qué es Batfish y cómo puede analizar una configuración de red sin aplicarla a ningún equipo?
   Pista: busca «Batfish network configuration analysis».
4. ¿Qué es un análisis posterior sin culpables (*blameless postmortem*) y por qué lo usan los equipos de operación?
   Pista: busca «blameless postmortem SRE».
5. ¿Cómo se define una topología en containerlab y qué sistemas de red virtuales soporta?
   Pista: busca «containerlab topology file kinds».

### Para saber más

- [containerlab, laboratorios de red con contenedores (inglés)](https://containerlab.dev/) · herramienta
- [Escala y alta disponibilidad, capítulo del curso BNG](https://aaramirez.github.io/bng/10-escala-y-alta-disponibilidad.html) · lectura
- [Reconciliación y deriva, capítulo del curso Gestores de OLT](https://aaramirez.github.io/gestores-de-olt/11-reconciliacion-y-deriva.html) · lectura
- [El NOC, capítulo 31 de Cómo funciona un telco](https://aaramirez.github.io/telco/31-el-noc.html) · lectura
- [RFC 6241: NETCONF, con el commit confirmado (inglés)](https://www.rfc-editor.org/rfc/rfc6241) · norma
