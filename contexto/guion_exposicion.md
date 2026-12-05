# Guion de exposición — Comunicación semántica y NSR-10 (T-SAR)

> Guía para exponer, por secciones. Las frases en **negrita** son las ideas que no debes olvidar.
> Donde dice *(señalar...)* apuntas a la imagen. ⏩ = sección opcional si vas corto de tiempo.
> Dura unos 8 a 10 minutos.

---

## Sección 0 — Apertura (30 s)

"Buenos días. Mi parte del proyecto es la **comunicación semántica** y la relación con la norma **NSR-10**.
Mis compañeros hicieron el radar y la máquina que mueve las antenas; **yo trabajo lo que pasa después de que ya tenemos la imagen del interior del concreto.**"

---

## Sección 1 — El problema (1 min)

"Después de un sismo hay que decidir rápido qué edificios se pueden seguir usando. Hoy eso se hace mirando a ojo, pero por fuera casi no se ven las grietas porque el pañete las tapa.

El radar sí ve dentro del concreto. El problema es que genera **muchísimos datos: unos 65 megas por cada metro cuadrado.** Y después de un sismo las redes quedan caídas o lentísimas. A esa velocidad, mandar ese metro cuadrado tardaría **unos seis días.**"

**Idea clave:** *"Tenemos un radar que ve mucho, pero un canal por el que casi no cabe nada."*

---

## Sección 2 — La idea central (1 min) ⭐ la más importante

"La pregunta de mi parte es: **¿qué es lo mínimo que hay que enviar para que, del otro lado, tomen la misma decisión que con todos los datos?**

La respuesta: no hace falta mandar la imagen, sino **lo que significa.**

Lo comparo con un médico: no manda la radiografía entera, dice *'fractura de tibia, hay que operar'*. Eso es comunicación semántica: **enviar el significado, no los datos crudos.**"

⏩ *Si el profe es de telecomunicaciones:* "Esto es el nivel B de Weaver. Shannon logró que los bits llegaran bien; aquí lo que importa es que llegue el significado."

---

## Sección 3 — La arquitectura (1 min)

*(señalar la FIGURA 3: el diagrama de bloques con flechas)*

**Qué se ve en la imagen:**
Una cadena de cajas conectadas con flechas, en dos grupos.
- A la izquierda, "**Procesamiento en sitio**": el radar forma la imagen, clasifica la grieta y saca su descripción.
- Una flecha baja por "**Canal post-sismo**", que es la red mala.
- A la derecha, "**Centro de coordinación**": se interpreta el mensaje y el **motor de decisión NSR-10** da el color.

**Qué decir:**
"Todo el trabajo pesado se hace en el sitio, junto a la columna. **Por el canal malo solo cruzan 60 bits.** Fíjense en las flechas: entra un bloque de 65 megas y, después del codificador, salen solo 60 bits. Del otro lado se interpretan y se decide."

**Dato para señalar:** las dos cajas punteadas de arriba y abajo son la **base de conocimiento**: el diccionario que tienen igual los dos lados.

---

## Sección 4 — La trama de 60 bits (1,5 min)

*(señalar la TABLA de la trama semántica)*

**Qué se ve en la imagen:**
Una tabla con los campos del mensaje y cuántos bits ocupa cada uno: piso, elemento, tipo de grieta, ángulo, humedad, ancho, profundidad, si llega al núcleo, porcentaje de sección, decisión y un CRC. Abajo dice **"Total: 60 bits"**.

**Qué decir:**
"En esos 60 bits va todo lo que el ingeniero necesita. Para que digan tanto, los dos lados comparten un **diccionario de 10 tipos de grieta, de F1 a F10.** Es como los códigos de radio de la policía: digo 'F1' y el otro entiende 'grieta por cortante en X'."

**El número que impresiona:**
"Con esto paso de 65 megas a 8 bytes: comprimo unas **8 millones de veces.** El envío baja de seis días a seis centésimas de segundo. Funciona porque no reconstruyo la imagen, solo mando el significado."

*(opcional, señalar la FIGURA 4: las barras horizontales)*
"Esta gráfica lo resume: la barra de arriba es el dato crudo, enorme; la de abajo es mi trama, mínima. La escala es logarítmica, por eso la diferencia es tan grande."

---

## Sección 5 — Qué grietas ve bien el radar (1 min) ⏩

*(señalar la FIGURA 2: la curva que baja, el "lóbulo")*

**Qué se ve en la imagen:**
Una curva que empieza alta y cae rápido con una línea roja punteada marcada en "primer nulo ≈ 9,8°".

**Qué decir:**
"El radar no ve todas las grietas igual. Una grieta funciona como un espejo: si está **paralela** a la cara, devuelve un eco fuerte y se detecta fácil. Si está **inclinada**, el eco se va para otro lado; en la curva se ve cómo cae. Esas se detectan de forma indirecta, porque **cortan las varillas**, que en la imagen se ven como curvas; si una curva aparece cortada, hay una grieta ahí."

---

## Sección 6 — Los tipos de grieta (30 s) ⏩

*(señalar la FIGURA 1: los diez dibujitos de columnas con grietas rojas)*

**Qué se ve en la imagen:**
Diez esquemas de columnas, vigas y muros con las grietas dibujadas en rojo, cada uno con su código F1 a F10.

**Qué decir:**
"Este es el diccionario completo. Cada dibujo es un tipo de grieta con su código. Las más graves son **F1 (cortante en X), F3 (aplastamiento), F4 (columna corta) y F5 (falla del nodo)**. La F10, la del muro de ladrillo, es la menos grave para la estructura."

---

## Sección 7 — La modulación (1 min)

*(todavía sin imagen; preparas las dos figuras siguientes)*

"El equipo está **dentro del edificio**, así que la señal tiene que atravesar muros de concreto, que se comen muchísima señal. Por eso elegí **BPSK**, la forma de modulación más resistente al ruido, aunque sea la más lenta. Como solo mando 60 bits, no me importa que sea lenta; me importa que lleguen bien. Lo demostré con dos simulaciones en GNU Radio."

---

## Sección 8 — Simulación 1: la trama con ruido (1 min)

*(señalar la FIGURA 5: tres cuadros con nubes de puntos azules)*

**Qué se ve en la imagen:**
Tres paneles, cada uno con nubes de puntos azules y unas cruces rojas (la posición ideal). De izquierda a derecha hay cada vez **más ruido**.
- Panel izquierdo (poco ruido): dos grupos chiquitos y bien separados.
- Panel del medio: las nubes crecen y se acercan al centro.
- Panel derecho (mucho ruido): las nubes se juntan en el medio.

**Qué decir:**
"Aquí mando la trama real con tres niveles de ruido. **Con poco ruido** *(señalar izquierda)* **los puntos se ven en dos grupos separados y casi no hay errores. Con mucho ruido** *(señalar derecha)* **los grupos se mezclan y empiezan los errores.** Cada panel muestra abajo la tasa de error medida."

---

## Sección 9 — Simulación 2: comparar modulaciones (1 min)

*(señalar la FIGURA 6: tres cuadros con 2, 4 y 8 grupos de puntos)*

**Qué se ve en la imagen:**
Tres paneles con **el mismo ruido**, pero cada uno con más puntos.
- Izquierda (BPSK): 2 grupos, bien separados y limpios.
- Centro (QPSK): 4 grupos, más apretados.
- Derecha (8-PSK): 8 grupos, tan juntos que se pisan.

**Qué decir:**
"Aquí comparo BPSK con dos modulaciones más rápidas, todas con el mismo ruido. **A la izquierda, BPSK, los dos grupos están limpios. A la derecha, con 8 puntos, están tan juntos que se confunden** y los errores suben muchísimo. Eso confirma que para atravesar concreto, con poca señal, **BPSK es la correcta.**"

---

## Sección 10 — La parte de la NSR-10 (1,5 min)

*(señalar la TABLA de la NSR-10 y el ejemplo de la columna)*

**Qué se ve en la imagen:**
Una tabla grande: cada fila es un tipo de grieta (F1 a F10), con la verificación de la norma y cuándo es **rojo** o **amarillo/verde**. Debajo, un ejemplo con números de una columna.

**Qué decir:**
"La última parte convierte el mensaje en una decisión según la NSR-10: **verde** (se puede usar), **amarillo** (uso restringido) o **rojo** (no habitar). Para cada grieta reviso su fila en esta tabla y calculo si la columna aún aguanta.

En el ejemplo, una columna que de diseño aguanta cierta carga. Si el radar reporta una grieta grave que corta los estribos y llega al núcleo, le aplico los factores de la norma y su resistencia real **baja a menos de la mitad.** Si lo que debe aguantar es más que eso, **no cumple y hay que intervenir.**"

**Aclaración obligatoria:** "El sistema **solo recomienda. La decisión final siempre la toma el ingeniero.**"

---

## Sección 11 — Marco experimental (45 s) ⏩

*(señalar la TABLA de parámetros o la FIGURA 7 de las curvas)*

**Qué se ve (Figura 7):** dos curvas que bajan y unos puntos; muestran cuántas tramas llegan dañadas según el ruido.

**Qué decir:**
"Para validar todo esto propongo tres escenarios: **simulación** por computador, **probetas** de concreto reales con la máquina del grupo, y la **prueba del canal** con ruido. La tabla resume qué se mide y cuál es la meta, por ejemplo acertar el tipo de grieta en más del 90 % de los casos."

---

## Sección 12 — Cierre (30 s)

"En resumen: en vez de pelear por mandar una imagen enorme por una red caída, mando **un mensaje corto con el significado**, 60 bits por grieta, que comprime 8 millones de veces. Ese mensaje se cruza con la NSR-10 para recomendar verde, amarillo o rojo, y demostré que BPSK es la modulación adecuada para atravesar los muros. Gracias, quedo atento a las preguntas."

---

## Resumen de 30 segundos (por si te cortan el tiempo)

"El radar ve grietas dentro del concreto, pero genera 65 megas por metro cuadrado y después de un sismo la red casi no funciona. Mi propuesta: no mandar la imagen sino el significado, 60 bits por grieta con un diccionario compartido de 10 tipos; comprime 8 millones de veces. Ese mensaje se interpreta con la NSR-10 para decir si el edificio es verde, amarillo o rojo. Para el envío elegí BPSK porque es la que mejor aguanta los muros de concreto."

---

## Preguntas probables y su respuesta corta

- **¿Por qué no mandar la imagen comprimida normal?**
  Aun comprimida es enorme para una red caída, y quien decide no necesita la imagen, necesita el diagnóstico.
- **¿Por qué BPSK si es la más lenta?**
  Porque solo son 60 bits. No importa la velocidad, importa que lleguen bien a través del concreto.
- **¿Qué pasa si el mensaje llega dañado?**
  Lleva un código de verificación (CRC). Si detecta daño, se descarta y se pide otra vez: llega más tarde, pero no se decide mal.
- **¿Cuál es tu aporte frente al de tus compañeros?**
  El radar y la máquina son de ellos. Lo mío es todo lo que pasa después de la imagen: comprimir el significado y relacionarlo con la norma.
- **¿Los números de la norma son exactos?**
  Son indicativos y hay que confirmarlos en el texto vigente. El ejemplo de la columna usa valores supuestos para ilustrar.

---

## Orden rápido de las imágenes (chuleta)

1. Figura 3 — diagrama de bloques (la cadena completa).
2. Tabla de la trama — los 60 bits.
3. Figura 4 — barras del tamaño de datos. ⏩
4. Figura 2 — curva del lóbulo (qué grietas se ven). ⏩
5. Figura 1 — los diez tipos de grieta. ⏩
6. Figura 5 — trama con tres niveles de ruido.
7. Figura 6 — comparar BPSK / QPSK / 8-PSK.
8. Tabla NSR-10 + ejemplo de la columna.
9. Figura 7 / tabla de parámetros — validación. ⏩
