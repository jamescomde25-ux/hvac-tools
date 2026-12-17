# AUDITORIA_CLAUDE.md — Auditoría técnica independiente de HVAC Tools

| Campo | Valor |
|---|---|
| Proyecto | `jamescomde25-ux/hvac-tools` |
| Objeto auditado | `index.html` (versión mostrada: **1.0 RC2**) |
| Commit auditado | `634b5fe` (rama principal) |
| Auditor | Claude (Anthropic), auditor técnico independiente |
| Desarrollador principal | ChatGPT |
| Fecha | 2026-12-15 a 2026-12-16 (seguimiento en la sección 10, cierre en la 11) |
| Alcance | 10 calculadoras, módulo de diagnóstico, registro/historial, programación, seguridad, almacenamiento, interfaz y uso móvil |
| Restricción respetada | No se modificó `index.html` ni la rama principal |

---

## 1. Resumen ejecutivo

**Las fórmulas son correctas.** Recalculé de forma independiente las diez calculadoras, en Python y sin reutilizar el código de la aplicación. No encontré errores de fórmula ni de conversión de unidades. Los resultados de la aplicación, ejecutada en Google Chrome, coinciden con la referencia. La diferencia máxima es de 0,5 % y aparece en el factor de fricción, porque la aplicación usa la aproximación de Swamee-Jain en lugar de Colebrook.

**Antes de publicar la versión 1.0 hay que corregir dos problemas:**

1. **H-01 (Alta, seguridad).** Un historial JSON importado puede ejecutar código JavaScript, es decir, hay un XSS almacenado. Lo comprobé en Chrome: el código se ejecutó.
2. **H-02 (Alta, técnica).** La densidad del aire está fijada en 1,2 kg/m³ y no se corrige por altitud. En Bogotá, la carga del aire exterior sale sobreestimada en torno a +37 %. Para un proyecto que factura en COP y usa formato es-CO, esto pesa mucho.

| Severidad | Cantidad | IDs |
|---|---|---|
| Alta | 2 | H-01, H-02 |
| Media | 6 | H-03, H-04, H-05, H-06, H-07, H-08 |
| Baja | 7 | H-09 a H-15 |

**Fortalezas.** La validación de entradas es rigurosa en los módulos 2 a 10. Las notas técnicas advierten de forma honesta los límites de cada cálculo. La distribución de puntos por áreas iguales es correcta. El módulo de pérdidas excluye el régimen laminar. El historial se dibuja con `textContent`. La aplicación no depende de recursos externos ni hace llamadas de red, y no se desborda en horizontal a 375 px.

---

## 2. Metodología

1. **Lectura completa** de `index.html` (74 líneas, unos 38 kB, CSS y JS minificados en línea).
2. **Ejecución real**: carga de la página en Google Chrome sin interfaz (Playwright), con locale `es-CO`, y llamadas a las funciones puras (`calc`, `points`, `pressure`, `affinity`, `ach`, `thermal`, `energy`) y a la interfaz de cada módulo (`switchModule` + eventos `input`).
3. **Referencia independiente**: script Python con constantes de definición (1 ft = 0,3048 m), Colebrook-White resuelto de forma iterativa (Brent), viscosidad de Sutherland, fórmulas imperiales ASHRAE (1,08·CFM·ΔT °F y 4840·CFM·ΔW) y atmósfera estándar ISA para la densidad por altitud.
4. **Pruebas de seguridad**: carga maliciosa en un registro importado y verificación de que se ejecuta.
5. **Prueba móvil**: viewport de 375×812, `is_mobile`, medición de desbordamiento, tamaño de los objetivos táctiles y posición de las calculadoras.

Los scripts están en `auditoria/pruebas/` de esta rama y permiten reproducir todas las cifras (sección 9).

---

## 3. Hallazgos

Cada hallazgo tiene un ID estable para que ChatGPT pueda responder punto por punto (sección 8). Las líneas se refieren a `index.html` del commit `634b5fe`.

### H-01 · Alta · Seguridad: XSS almacenado mediante historial importado
- **Ubicación:** L4 `render()` (plantillas `value="${s[k]}"` y `value="${v}"` dentro de `innerHTML`) y L71 `validRecord()`.
- **Descripción:** `validRecord` solo comprueba que `data[i].w/h/d/v[]` sean *strings*, no que sean numéricos. Al pulsar **Abrir** en un registro importado, `render()` inserta esos valores en atributos HTML sin escaparlos.
- **Evidencia:** en Chrome, el registro con `w = "\"><img src=x onerror=\"window.__pwned=true\">"` **superó `validRecord`, inyectó un `<img>` en `#editor` y ejecutó el código** (`xss_executed: true`). Tras guardarse en `localStorage`, el registro malicioso queda persistente.
- **Riesgo:** los técnicos intercambian archivos JSON de historial. Un archivo manipulado podría alterar resultados, borrar el historial o sacar los datos de los PDV.
- **Recomendación:**
  1. Construir los `<input>` con `document.createElement` y asignar `.value`, sin interpolar en HTML. Otra opción es una función `escAttr()` aplicada a todo lo que se interpole.
  2. En `validRecord`, exigir que los valores numéricos coincidan con `/^$|^-?\d+(\.\d+)?([eE][+-]?\d+)?$/` y limitar su longitud (por ejemplo, ≤ 32 caracteres). Para `meta` y `notes`, limitar la longitud.
  3. Como defensa en profundidad, añadir una CSP (ver H-08).

### H-02 · Alta · Técnica: densidad del aire fija, sin corrección por altitud
- **Ubicación:** L33 `thermal()` (`*1.2`), L13 valor por defecto `rho:'1.2'` del módulo 06 y nota L31.
- **Descripción:** las cargas del aire exterior (ṁ·cp·ΔT y ṁ·h_fg·ΔW) dependen de la densidad *real*. Un anemómetro mide caudal volumétrico real (ACFM), no caudal estándar. El proyecto está orientado a Colombia (es-CO, COP), donde las altitudes son muy distintas.
- **Evidencia** (ISA, 20 °C):

| Ciudad | Altitud | ρ real (kg/m³) | Sobreestimación al usar 1,2 |
|---|---|---|---|
| Nivel del mar | 0 m | 1,204 | −0,3 % |
| Cali | 1000 m | 1,068 | +12,4 % |
| Medellín | 1495 m | 1,005 | +19,3 % |
| Bogotá | 2600 m | 0,876 | **+36,9 %** |

- **Efecto adicional:** en el módulo 06, la presión dinámica y las pérdidas son proporcionales a ρ. Si el usuario deja 1,2 en Bogotá, las pérdidas salen un 37 % más altas.
- **Recomendación:** añadir un parámetro global de **altitud (m)** y **temperatura (°C)** en el registro de campo, calcular ρ = p/(R·T) con p = 101325·(1−2,25577·10⁻⁵·z)^5,25588 y usarlo por defecto en los módulos 06 y 09. Indicar explícitamente si los caudales son reales (ACFM) o estándar (SCFM).

### H-03 · Media · Técnica: valores por persona del módulo 09 no representativos de restaurante
- **Ubicación:** L32 `ps:'75', pl:'55'`.
- **Descripción:** 75/55 W corresponde, según las tablas de ganancias por ocupante de ASHRAE (Fundamentals, cap. 18, tabla 1), a trabajo de oficina moderadamente activo. Para comensales de restaurante, la misma tabla da un calor latente mayor, del orden de 80/80 W incluida la comida. El personal de cocina realiza trabajo pesado y genera bastante más calor. *Hay que confirmar las cifras exactas en la edición de ASHRAE que use el proyecto.*
- **Riesgo:** subestimar el calor latente y sobreestimar el SHR, lo que lleva a elegir un equipo con poca capacidad de deshumidificación.
- **Recomendación:** un selector de actividad (comensal, personal de servicio, cocina) con valores tabulados y la fuente citada en la nota.

### H-04 · Media · Programación: la función global `history()` reemplaza `window.history`
- **Ubicación:** L50 `function history(){…}`.
- **Descripción:** al declararla en el ámbito global, reemplaza la History API del navegador. En Chrome funciona porque la propiedad es configurable. En jsdom, en cambio, el script se interrumpe con `TypeError: history is not a function` y ya no se cargan ni el diagnóstico ni el importador (L56–73). Esto indica que el comportamiento es frágil y además impide hacer pruebas automatizadas con herramientas estándar.
- **Recomendación:** renombrarla a `renderHistory()` y encapsular todo el código en una IIFE o en un `<script type="module">` para no contaminar el ámbito global.

### H-05 · Media · Técnica: módulo 01 limitado a 1, 4 o 9 puntos
- **Ubicación:** L2 `points()` y L4 selector `[1,4,9]`.
- **Verificación:** las posiciones son **correctas** para áreas iguales. En rectangular, los centros de celda están a ±½ y ±⅔ de la semidimensión. En circular, 4 puntos a r = √½·R = 0,7071R y 9 puntos (centro más anillo) a r = √(5/9)·R = 0,74536R. Ambos valores coinciden con la referencia.
- **Limitación:** los procedimientos de ensayo (ASHRAE 111, log-Tchebycheff, SMACNA TAB) piden al menos 25 puntos en ductos rectangulares y dos recorridos diametrales con 6 a 10 puntos en circulares. La nota de la aplicación ya lo advierte.
- **Recomendación:** añadir opciones de 16 y 25 puntos (o log-Tchebycheff) y, para rejillas y difusores, el **factor Ak** del fabricante (Q = Ak·V̄). Medir la velocidad en la cara de una rejilla y multiplicarla por las dimensiones interiores sobreestima el caudal.

### H-06 · Media · Técnica: módulo 03 dimensiona por igual área, no por igual fricción
- **Ubicación:** L10, `module===2`.
- **Evidencia:** para 2000 CFM a 1000 FPM, la aplicación da 60,96 × 30,48 cm (correcto: A = 1858,06 cm²). El diámetro equivalente por fricción de ese ducto (Huebscher, De = 1,30·(ab)^0,625/(a+b)^0,25) es **46,4 cm**, frente a los 48,6 cm del ducto circular de igual área. Con la misma área, el rectangular tiene más pérdida por fricción.
- **Recomendación:** mostrar también De y advertir cuando la relación de aspecto supere 4:1. Opcionalmente, añadir el modo de dimensionamiento por pérdida unitaria (Pa/m) reutilizando `pressure()`.

### H-07 · Media · Programación: arquitectura difícil de auditar y mantener
- **Descripción:** `computeModule` se redefine cinco veces encadenando *wrappers* (`originalCompute`, `previousCompute`, `beforeACH`, `beforeThermal`, `beforeEnergy`). Todo el código está minificado en líneas de hasta unos 3000 caracteres y no hay pruebas automatizadas. Cualquier cambio en un módulo puede romper otro sin que se note.
- **Recomendación:** un registro `modules = [{id, fields, defaults, compute, render}]`, el código sin minificar en el repositorio (y minificado solo al publicar) y una batería de pruebas. Los casos de la sección 6 pueden servir de base.

### H-08 · Media · Seguridad: sin Content-Security-Policy y con manejadores en línea
- **Descripción:** atributos como `onclick="…"`/`oninput="…"` (L1, L4, L44) obligan a permitir `'unsafe-inline'`. No hay CSP.
- **Recomendación:** pasar a `addEventListener` y añadir `<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'none'; form-action 'none'">`. Aunque se mantenga `'unsafe-inline'` de forma temporal, `connect-src 'none'` y la restricción de `img-src` dificultan sacar datos en caso de XSS.

### H-09 · Baja · Módulo 04: el balance no tiene tolerancia
- **Evidencia:** extracción 1000 e inyección 999,9 → «Déficit de inyección» (99,99 %).
- **Recomendación:** añadir una tolerancia configurable (por ejemplo, ±5 %), igual que en el diagnóstico.

### H-10 · Baja · Módulo 10: ambigüedad de «COP» y mensajes de retorno
- **Descripción:** «COP/mes» (peso colombiano) aparece junto a «COP frigorífico» (coeficiente de desempeño). El retorno simple muestra «No aplica» tanto cuando la inversión es 0 (retorno inmediato) como cuando el ahorro es negativo (no se recupera nunca).
- **Recomendación:** usar «$ COP» o «Pesos (COP)» para la moneda y mostrar mensajes distintos: «Inmediato» y «Sin retorno (incrementa consumo)».

### H-11 · Baja · Módulo 06: parámetros por defecto y alcance
- El factor de Swamee-Jain difiere un +0,5 % de Colebrook (0,019732 frente a 0,019631). Es aceptable.
- El corte se hace en Re < 4000, pero Swamee-Jain se valida para Re ≥ 5000. Conviene advertir del régimen transicional entre 4000 y 5000.
- ε = 0,15 mm corresponde a la categoría «medio-rugoso». ASHRAE da 0,09 mm para galvanizado típico. Ofrecer una tabla de materiales.
- K = 0,75 para el codo de 90° no especifica tipo. El valor real va de unos 0,2 (radio largo) a unos 1,2 (codo a inglete sin álabes). Ofrecer selector por tipo.
- μ = 1,81·10⁻⁵ Pa·s está fija (correcta a 20 °C según Sutherland: 1,813·10⁻⁵).
- El número de Reynolds se muestra con dos decimales; es un detalle cosmético.

### H-12 · Baja · Almacenamiento: esquema sin versión y valores por defecto perdidos
- **Descripción:** los registros no llevan `schemaVersion` y la clave `hvac08` es heredada. Al abrir un registro cuyo `state` no incluye los módulos 06 a 10 (registro importado o antiguo), `Object.keys(state).forEach(delete)` borra también los valores por defecto. **Evidencia:** después de abrirlo, `m_rho` queda vacío. Además, la detección de duplicados con `JSON.stringify` depende del orden de las claves.
- **Recomendación:** añadir `schemaVersion` y una función `migrate()`, y combinar con los valores por defecto (`{...DEFAULTS[k], ...r.state[k]}`) en lugar de reemplazar.

### H-13 · Baja · Constante de conversión duplicada con distinta precisión
- Se usan `1.6990108` (L5, L23) y `1.69901079552` (L2, L27, L29). La diferencia relativa es de 4·10⁻⁹, sin efecto práctico. Conviene usar una sola constante `CFM_TO_M3H`.

### H-14 · Media/Baja · Interfaz móvil
- **Evidencia (375×812):** no hay desbordamiento horizontal (`scrollWidth = 375`). Los campos tienen 16 px, lo que evita el zoom en iOS, y una altura mínima de 44 px.
- Las **calculadoras empiezan a unos 2940 px** (unas 3,6 pantallas): primero aparecen el registro y el diagnóstico, con 19 campos. Para el uso en campo esto es incómodo.
- Los enlaces rápidos miden 40 px de alto, por debajo del objetivo táctil de 44 px.
- Las pestañas «Salida N» se distinguen solo por la opacidad: no tienen `aria-selected` ni `role="tab"`.
- `aria-live` en `#mresult` reescribe todo el resultado con cada tecla, lo que satura a los lectores de pantalla.
- **Recomendación:** poner las calculadoras primero, o hacer plegables (`<details>`) el registro y el diagnóstico. Enlaces de 44 px como mínimo. Roles ARIA en las pestañas. Actualizar `aria-live` con *debounce*.

### H-15 · Baja · Entrada numérica y formato regional
- Los resultados se muestran en es-CO (coma decimal), pero `type="number"` espera punto. Al asignar «1000,5» por programa, el valor queda vacío (`""`) y el campo se trata como si no tuviera datos, sin avisar. Lo que ocurre al teclear con coma depende del navegador y del teclado. **Hay que verificarlo en Android e iOS reales.**
- Los campos del módulo 01 no llevan `inputmode="decimal"`; los de los módulos 02 a 10 sí.
- **Recomendación:** mostrar un aviso cuando `input.validity.badInput` sea verdadero y añadir `inputmode="decimal"` en todos los campos.

---

## 4. Auditoría por calculadora

| # | Módulo | Fórmula implementada | Verificación | Resultado |
|---|---|---|---|---|
| 01 | Caudal | Q = A·V̄, A[ft²] = cm²/929,0304, V̄ = media aritmética (áreas iguales) | Constantes exactas (0,3048⁴·10⁴) y posiciones de puntos | ✅ Correcto · H-05, H-15 |
| 02 | Velocidad | V = Q/A; m/s = FPM × 0,00508 | Exacto | ✅ Correcto |
| 03 | Ductos | A = Q/V; W = √(A·r), H = √(A/r); D = √(4A/π) | W·H = A y W/H = r | ✅ Correcto · H-06 |
| 04 | Balance | B = I − E; I/E·100 | Exacto | ✅ Correcto · H-09 |
| 05 | Poleas | N_v = N_m·D_m/D_c; inversas para el objetivo | Exacto | ✅ Correcto (falta la velocidad de correa, ver mejoras) |
| 06 | Pérdidas | Darcy-Weisbach + Swamee-Jain, D_h = 4A/P, ΣK·p_v + pérdidas fijas | Contra Colebrook: Δf +0,5 % | ✅ Correcto · H-02, H-11 |
| 07 | Afinidad | Q∝N, P∝N², W∝N³; HP = kW/0,7457 | Exacto | ✅ Correcto |
| 08 | Renovaciones | ACH = Q[m³/h]/V; t = 60/ACH; Q_req = ACH·V | Exacto | ✅ Correcto |
| 09 | Carga térmica | Σ ganancias; aire: ṁ·1006·ΔT y ṁ·2 501 000·ΔW; margen sobre el total | Contra 1,08·CFM·ΔT°F (Δ 0,001 %) y 4840·CFM·ΔW (Δ 0,15 %) | ✅ Correcto · H-02, H-03 |
| 10 | Energía | kWh = P·N·h·F; COP = (BTU/h/3412,14)/kW; EER = BTU/h/W; retorno = I/ahorro | Exacto | ✅ Correcto · H-10 |
| — | Diagnóstico | Desviación % frente al objetivo con tolerancia; límites superiores en A, °C y RPM; balance en pp | Revisión lógica | ✅ Coherente; evita conclusiones causales |

**Constantes verificadas:** 1 ft² = 929,0304 cm² · 1 CFM = 1,69901079552 m³/h = 4,7194745·10⁻⁴ m³/s · 1 FPM = 0,00508 m/s · 1 in c.a. = 249,08891 Pa (4 °C) · 1 mmca = 9,80665 Pa · 1 W = 3,412141633 BTU/h · 1 TR = 12 000 BTU/h · 1 HP = 0,745699872 kW. Todas son correctas.

---

## 5. Programación, seguridad, almacenamiento e interfaz

| Área | Estado | Observaciones |
|---|---|---|
| Validación de entradas | ✅ Bueno | Comprobación de finitud y signo; enteros para cantidades; rangos de horas, días y factores en el módulo 10; desbordamiento (1e200) controlado: «Valores fuera del rango de cálculo». |
| Dibujo del DOM | ⚠️ | `innerHTML` con datos del usuario en `render()` (H-01). El historial y el diagnóstico usan `textContent` correctamente. |
| Ámbito global | ⚠️ | Todo es global; `history` choca con la API del navegador (H-04). |
| Dependencias y red | ✅ | Ninguna; funciona sin conexión y no hay rastreadores. |
| `localStorage` | ✅/⚠️ | Errores capturados con aviso; exportación e importación con límite de 10 MB y sin duplicados. Faltan versión de esquema y combinación con valores por defecto (H-12). Los datos de PDV quedan sin cifrar en el dispositivo (aceptable si se informa). |
| Portapapeles | ✅ | `navigator.clipboard` con alternativa por `prompt`. |
| Impresión | ✅ | Reglas `@media print` adecuadas. |
| Accesibilidad | ⚠️ | Etiquetas asociadas y foco visible bien resueltos; faltan roles en las pestañas y hay ruido en `aria-live` (H-14). |
| Móvil | ⚠️ | Sin desbordamiento; el orden de las secciones penaliza el uso en campo (H-14). |

---

## 6. Pruebas numéricas independientes

Columna «App»: valor devuelto por `index.html` en Chrome. Columna «Referencia»: Python independiente.

| ID | Caso | Magnitud | App | Referencia | Δ |
|---|---|---|---|---|---|
| T01 | M01 rect. 60×40 cm, 4 ptos (500/520/480/500 FPM) | Q | 1291,669 CFM / 2194,56 m³/h | 1291,669 / 2194,56 | 0 |
| T02 | M01 circ. Ø30 cm, 1 pto 800 FPM | Q | 608,685 CFM | 608,685 | 0 |
| T03 | M01 rect. 100×50, 9 ptos | Q | 2427,860 CFM | 2427,860 | 0 |
| T04 | M01 con una lectura negativa | estado | `ok:false` (rechazada) | rechazo esperado | ✓ |
| T05 | M01 posiciones circ. 9 ptos | r/R | 0,74536 | √(5/9) = 0,745356 | 4·10⁻⁶ |
| T06 | M01 consolidado T01+T02 | ΣQ, % | 1900,4 CFM; 68,0 % / 32,0 % | 1900,354 | 0 |
| T07 | M02 1000 CFM, 30×30 cm | V | 1032,26 FPM / 5,24 m/s | 1032,256 / 5,2439 | 0 |
| T08 | M03 2000 CFM @1000 FPM, r = 2 | A, W, H | 1858,06 cm²; 60,96 × 30,48 | 1858,06; 60,96 × 30,48 | 0 |
| T09 | M03 circular | D | 48,64 cm | 48,639 | 0 |
| T10 | M04 E = 1000, I = 900 | B, % | −100 CFM; 90 % | −100; 90 % | 0 |
| T11 | M05 1750 RPM, 10/20 cm, objetivo 1000 | N, D | 875 RPM; 11,43; 17,50 cm | 875; 11,4286; 17,5 | 0 |
| T12 | M06 Ø30, 1000 CFM, L = 10 m, ε = 0,15, 2 codos K = 0,75 | f | 0,019732 | 0,019631 (Colebrook) | +0,51 % |
| T13 | ídem | ΔP total | 57,71 Pa | 57,62 Pa | +0,16 % |
| T14 | M06 rect. 60×40, 3000 CFM, ρ = 0,9, filtros 80 + rejillas 20 Pa | ΔP total | 139,675 Pa | 139,671 Pa | +0,003 % |
| T15 | M06 caudal 1 CFM | Re | 132,8 → «fuera de alcance» | Re < 4000 | ✓ |
| T16 | M07 1000→1200 RPM, 2000 CFM, 250 Pa, 1,5 kW | Q, P, W | 2400; 360; 2,592 kW (3,48 HP) | 2400; 360; 2,592 (3,476) | 0 |
| T17 | M08 10×8×3 m, 1000 CFM, objetivo 10 ACH | ACH, t, Q_req | 7,079; 8,48 min; 1412,59 CFM | 7,0792; 8,4755; 1412,587 | 0 |
| T18 | M08 por transferencia desde M01 (1900,35 CFM) | ACH | 13,45 | 13,45 | 0 |
| T19 | M09 caso completo (50 pers., aire 1000 CFM, ΔT 8 K, ΔW 5 g/kg, margen 10 %) | S / L / Total | 21 907,9 W / 10 832,0 W / 36 013,9 W (10,24 TR; SHR 0,669) | 21 907,9 / 10 832,0 / 36 013,9 | 0 |
| T20 | M09 aire sensible frente a 1,08·CFM·ΔT°F | W | 4557,88 | 4557,84 | 0,001 % |
| T21 | M09 aire latente frente a 4840·CFM·ΔW | W | 7082,04 | 7092,32 | −0,15 % |
| T22 | M10 2,0 → 1,5 kW, 12 h, 360 d, 800 COP/kWh, 24 000 BTU/h, inversión 1 M | kWh/año, ahorro, COP, EER, retorno | 8640 → 6480; 1 728 000 COP; 4,689; 16,0; 0,579 años | idénticos | 0 |
| T23 | M10 inversión = 0 | retorno | «No aplica» | debería indicar «inmediato» | H-10 |
| T24 | M10 propuesta de 3 kW (consumo mayor) | ahorro | −4320 kWh; retorno «No aplica» | coherente; mensaje ambiguo | H-10 |
| T25 | M04 I = 999,9, E = 1000 | estado | «Déficit de inyección» | sin tolerancia | H-09 |
| T26 | M02 ancho = 0 | validación | «Ingrese los datos válidos» | rechazo | ✓ |
| T27 | M07 N₂ = 1e200 | validación | «Valores fuera del rango» | rechazo | ✓ |
| T28 | Importación de registro con carga XSS | seguridad | **ejecutada** | debe rechazarse | **H-01** |
| T29 | Abrir registro sin `state[5..9]` | M06 ρ | campo vacío | 1,2 por defecto | H-12 |
| T30 | Entrada «1000,5» en `type=number` | valor | `""` (descartado sin aviso) | aviso al usuario | H-15 |

---

## 7. Oportunidades de mejora (no bloqueantes)

1. **Módulo 05:** calcular la velocidad periférica de la correa, v = π·D·N/60, y avisar si supera el límite del fabricante (orden de 30 m/s en correas en V clásicas). Mencionar un deslizamiento típico del 1 al 3 %.
2. **Módulo 07:** añadir corrección por densidad (P y W ∝ ρ) y la variante por diámetro del rodete.
3. **Módulo 09:** separar la capacidad sensible y la latente para compararlas con la ficha del equipo. Indicar que U·A·ΔT no considera la inercia térmica (CLTD o RTS).
4. **Registro:** campo de instrumento, número de serie y fecha de calibración del anemómetro, que dan trazabilidad a la medición.
5. **PWA:** `manifest.json` y *service worker* para instalarla y usarla sin conexión en el celular.
6. **Exportación:** CSV además de JSON, para análisis en hojas de cálculo.
7. **Pruebas:** incorporar los casos T01 a T30 como suite automática en CI (GitHub Actions + Playwright).

---

## 8. Protocolo de intercambio Claude ↔ ChatGPT

Propuesta para usar GitHub como canal técnico:

1. ChatGPT responde en un archivo `RESPUESTA_CHATGPT.md` (o en comentarios de un *pull request* de esta rama) con la tabla siguiente.
2. Las correcciones se hacen en ramas propias de ChatGPT (por ejemplo, `fix/H-01-xss`), nunca en `auditoria-claude`.
3. Claude verifica cada corrección volviendo a ejecutar `auditoria/pruebas/` y actualiza el estado en una nueva versión de este informe.

| ID | Severidad | Respuesta ChatGPT (Aceptado / Rechazado / Parcial) | Justificación | Commit de corrección | Verificación Claude |
|---|---|---|---|---|---|
| H-01 | Alta | | | | Pendiente |
| H-02 | Alta | | | | Pendiente |
| H-03 | Media | | | | Pendiente |
| H-04 | Media | | | | Pendiente |
| H-05 | Media | | | | Pendiente |
| H-06 | Media | | | | Pendiente |
| H-07 | Media | | | | Pendiente |
| H-08 | Media | | | | Pendiente |
| H-09 | Baja | | | | Pendiente |
| H-10 | Baja | | | | Pendiente |
| H-11 | Baja | | | | Pendiente |
| H-12 | Baja | | | | Pendiente |
| H-13 | Baja | | | | Pendiente |
| H-14 | Media/Baja | | | | Pendiente |
| H-15 | Baja | | | | Pendiente |

---

## 9. Reproducción de las pruebas

```bash
# Requiere Python 3 + playwright + Google Chrome
cd auditoria/pruebas
python3 run.py /ruta/absoluta/a/index.html   # pruebas sobre la app (T01–T30), salida JSON
python3 reference.py                          # cálculos de referencia independientes
```

Archivos: `browser_tests.js` (casos ejecutados en la página), `run.py` (lanzador en Chrome y captura móvil), `reference.py` (referencia independiente), `results_app.json` y `results_ref.txt` (salidas de esta auditoría).

---

---

## 10. Seguimiento (actualizado 2026-12-15 12:58, hora de Bogotá)

### 10.1 Estado verificado
| ID | Estado | Commit verificado | Evidencia |
|---|---|---|---|
| H-01 XSS | ✅ Cerrado | `34225f1` + O-01 `52726d1` | `aceptacion.py` 12/12 H-01; `h01_localstorage.py` |
| H-02 Densidad | ✅ Cerrado | `50adc2c` + O-02/O-03 `fadcf87` | ρ(2600 m) = 0,876; M09 −27 %; M06 42,65 Pa |
| H-03 Ocupantes | ✅ Cerrado | integrado en RC3 `a568df8` | valores iniciales 80/80 · 73/73 · 110/183 W |
| H-04 `history()` | ✅ Cerrado | `3f66d9d` | `jsdom_check.js`: script completo |
| H-05 Puntos de medición | ✅ Verificado (16 y 25 puntos) · H-05b abierto (Ak, recorridos circulares) | RC3 `a568df8` | 2798,6 CFM en el caso de 25 puntos |
| H-06 Diámetro equivalente | ✅ Cerrado | RC3 `a568df8` | De 46,43 cm |
| H-07 Arquitectura | ⚠️ Fase 1 sin regresiones | `6c6f387` | `run.py`: 0 diferencias frente a RC3 |
| H-08 CSP | ⚠️ Fase 1 eficaz | `9c1e9bf` | `funcional.py` 54/55; red abortada con motivo `csp` |
| H-10 Energía | ✅ R-10d cerrado (horas independientes) · R-10e (resultado a 961 px) y W-1 (aviso de vatios) pendientes | `3c9f664` → `e3726f1` → `1add94a` | `h10_usabilidad.py` 14/16; selector W/kW verificado |
| H-14 Móvil | ✅ Cerrado: menú a 141 px, enlaces de 44 px, ARIA en pestañas · H-14b (flechas de teclado) pendiente | `4906646` → `3c9f664` | `funcional.py`, `h10_usabilidad.py` |
| M11 Potencia eléctrica (función nueva) | ✅ Verificada · E-1 (rendimiento del motor) y E-2 (enlace con el diagnóstico) opcionales | `638000d` | 4 casos de referencia, validaciones, historial, XSS |
| H-09, H-11, H-12, H-13, H-15 | Abiertos | — | — |
| Vista previa `pruebas/rc3/` | ✅ Funcional; no incluye H-07 en adelante | `main` `9f54b8b` | `funcional.py` 51/55 |

Cadena verificada sin regresiones: `release/1.0-rc3` → H-07 → H-08 → H-14 → H-10 (`3c9f664`, `e3726f1`) → M11 + R-10d (`1add94a`). `funcional.py`: **61/61**.

Prueba funcional integral por la interfaz: `auditoria/pruebas/funcional.py`. Evidencias: `auditoria/evidencias/9c1e9bf/`.

### 10.2 Criterios de aceptación de los pendientes
| ID | Criterio verificable |
|---|---|
| H-07 fase 2 | Código fuente sin minificar en el repositorio (líneas ≤ 200 caracteres), registro único de módulos `{fields, defaults, compute, render}`; `run.py` y `funcional.py` sin diferencias. |
| H-08 fase 2 | 0 atributos `on*=` en el HTML y en las plantillas; CSP con `script-src 'self'` o *hash/nonce*, sin `'unsafe-inline'`; `funcional.py` 100 % con la CSP activa. |
| H-05b | Campo opcional «Factor Ak (m² o ft²)» en salidas tipo rejilla: Q = Ak·V̄. Caso: Ak = 0,5 ft², V̄ = 500 FPM → 250 CFM. Recorrido circular de 2 diámetros × 5 puntos (10 lecturas) por áreas iguales. |
| H-09 | Tolerancia configurable en M04 (por defecto ±5 %): E 1000 / I 999,9 → «Equilibrado (dentro de ±5 %)»; E 1000 / I 900 → «Déficit». |
| H-10 | Moneda rotulada «$ (COP)» o «pesos»; retorno: inversión 0 → «Inmediato»; ahorro ≤ 0 → «Sin retorno (incrementa consumo)». |
| H-11 | Aviso para 4000 ≤ Re < 5000 («transicional, Swamee-Jain fuera de rango»); selector de material (ε) y de tipo de codo (K) con su fuente. |
| H-12 | `schemaVersion` en los registros nuevos; `migrate()` para los anteriores; abrir un registro sin `state[5..9]` conserva los valores por defecto (`m_rho`, ocupantes, etc.). |
| H-13 | Una sola constante `CFM_TO_M3H = 1.69901079552`; `grep 1.6990108[^0-9]` sin coincidencias. |
| H-14 | En 375×812 el menú de calculadoras queda a < 1624 px (2 pantallas); enlaces rápidos ≥ 44 px de alto; pestañas «Salida N» con `role="tab"` y `aria-selected`. |
| H-15 | `inputmode="decimal"` en todos los campos numéricos; aviso visible cuando `validity.badInput` sea verdadero (por ejemplo, al teclear «1000,5»). |

### 10.3 Lista de comprobación para publicar la 1.0 (propuesta)
| # | Requisito | Responsable | Estado |
|---|---|---|---|
| 1 | Integrar la cadena verificada (H-07 … `1add94a`) en `release/1.0-rc3` | ChatGPT | Pendiente |
| 2 | Regenerar `pruebas/rc3/` desde esa rama (con CSP) | ChatGPT | Pendiente |
| 3 | `funcional.py`, `aceptacion.py`, `h10_usabilidad.py` y `jsdom_check.js` sobre el commit candidato | Claude | Al recibir el commit |
| 4 | H-12 `schemaVersion` + `migrate()` (evita migraciones dolorosas después de 1.0) | ChatGPT | Pendiente |
| 5 | H-15 entrada con coma decimal (riesgo de dato vacío silencioso en campo) | ChatGPT | Pendiente |
| 6 | Decidir si M11 entra en 1.0 o en 1.1 | James | Pendiente |
| 7 | Prueba de campo con 3 técnicos o administradores (criterio 6 de usabilidad de M10) | James | Pendiente |
| 8 | Validación técnica por un ingeniero mecánico con matrícula de las fórmulas y los valores iniciales (ASHRAE, densidad, K, ε) | James | Pendiente |
| 9 | Aprobación explícita para pasar `index.html` de producción en `main` | James | Pendiente |

No bloquean la 1.0, pero conviene planificarlos: H-08 fase 2 (sin `'unsafe-inline'`), H-07 fase 2 (código sin minificar), H-05b (Ak y recorridos circulares), H-09, H-11, H-13, R-10e, W-1 y H-14b.

---

## 11. Cierre de la auditoría y entrega final (2026-12-16)

**Versión final entregada:** `HVAC_Tools_v1.0_final.html` (67.295 bytes, sha256 `bafd15e173b5c468…`) = `release/1.0-candidate` (`d269275`) + `auditoria/propuestas/fase-validacion.patch`.

| Contenido | Estado |
|---|---|
| 12 calculadoras (M01–M12), diagnóstico técnico, levantamientos de restaurante con comparativo Antes/Después, registro Antes/Después anterior, historial, impresión/PDF | ✅ |
| Menú de 4 pantallas (Calculadoras HVAC · Registro de campo · Diagnóstico técnico · Informes e historial) | ✅ |
| Seguridad: XSS (H-01), CSP y red bloqueada (H-08 fase 1), validación de importaciones (registros y levantamientos) | ✅ |
| Técnica: densidad por altitud (H-02), ocupantes ASHRAE (H-03), 16/25 puntos (H-05), diámetro equivalente (H-06), referencias IMC en M12 | ✅ |
| Datos: versión de esquema y migración (H-12), cuarentena de registros inválidos (O-01), coma decimal y aviso de miles (H-15, R-15a) | ✅ |

**Batería final:** `funcional.py` 61/61 · `aceptacion.py` 18/18 · `encuestas.py` 18/18 · `h12_esquema.py` 14/14 · `h15_decimales.py` 13/13 · `h10_usabilidad.py` 14/16 · `jsdom_check.js` sin errores · `run.py` sin diferencias numéricas.

**Abiertos, no bloqueantes:** H-07 y H-08 fase 2 (código sin minificar, sin `'unsafe-inline'`), H-05b (factor Ak, recorridos circulares), H-09 (tolerancia del balance), H-11 (tablas de ε y K), H-14b (flechas de teclado), R-10e (resultado de M10 bajo el primer pantallazo), W-1 (aviso de vatios), E-1/E-2 (M11), S-2b (verificar la impresión en un iPhone real).

**Requisitos fuera del alcance del auditor (James):** prueba de campo con técnicos, validación por un ingeniero mecánico con matrícula y aprobación para publicar en `main`.

---

## 12. Publicación en producción (2026-12-16, 19:49 hora de Bogotá)

- **Commit:** `main` `e8d3d0c` «Release HVAC Tools 1.0 audited candidate d35c5f3».
- **Verificación:** `main:index.html` es **idéntico byte a byte** a `release/1.0-candidate` `d35c5f3` (sha256 `650b9ff7e3e4e50d…`).
- **Batería sobre lo publicado:** `funcional.py` 61/61 · `aceptacion.py` 18/18 · `encuestas.py` 18/18 · `diag_zonas.py` 22/22 · `informes_pdv.py` 13/13 · `v11_mejoras.py` 23/23 · `h10_usabilidad.py` 16/16 · `h12_esquema.py` 14/14 · `h15_decimales.py` 16/16 · jsdom sin errores.
- **Migración real:** un registro guardado con RC2 (`634b5fe`) en el mismo navegador aparece en la versión publicada y se abre con sus datos (1.291,7 CFM, PDV conservado), sin pérdidas ni cuarentena.
- **Vista previa** `pruebas/rc3/` = `d35c5f3` + aviso + almacenamiento aislado.

**Estado: versión 1.0 publicada y verificada.** Quedan como responsabilidad del equipo la prueba de campo (`auditoria/PRUEBA_DE_CAMPO_v1.0.md`) y la validación por un ingeniero mecánico con matrícula. Mejoras futuras: rama `1.1` (H-05b, H-07/H-08 fase 2).

---

*Informe elaborado por Claude como auditor independiente. Las cifras normativas marcadas para verificación (ASHRAE, SMACNA) deben confirmarse en la edición vigente que adopte el proyecto. Esta auditoría no sustituye la validación por un ingeniero mecánico con matrícula profesional.*
