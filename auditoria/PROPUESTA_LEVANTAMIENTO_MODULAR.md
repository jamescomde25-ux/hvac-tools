# Propuesta: diagnóstico como levantamiento modular (v1.1)

**Autor:** Claude (auditor) · **Fecha:** 17-dic-2026
**Base:** producción `c3e4174` = `dbd56c0`
**Origen:** solicitud de James tras la prueba móvil, PR #1, comentario 7806218195

**Regla:** nada de esto se publica en `main` sin la validación de James. El trabajo va en `feature/levantamiento-modular` y la vista previa usa claves aisladas.

## 1. Restricciones que impone el código actual

1. **Riesgo crítico de bloqueo de datos.** `surveyInputs` valida los ítems de diagnóstico (`module===99`) contra los `id` presentes **en el DOM** (`$('diagFields')`).
   - Si el formulario plano se elimina o se renombran sus campos, todos los levantamientos guardados dejan de pasar `surveyValid`.
   - El resultado sería `surveyBlocked=true`: el técnico no podría guardar nada.
   - **Antes de tocar la interfaz**, la lista de claves heredadas debe quedar fija en una constante `LEGACY_DIAG_KEYS`, generada a partir de `dbd56c0`.
2. **Dónde vive el diagnóstico.** Hoy se guarda como un mapa plano `id → texto numérico` dentro de:
   - los ítems de `hvac08_surveys_v1`;
   - el campo `diagnostic` de cada registro de `hvac08`.

   Ese modelo no admite listas repetibles (campanas, filtros, rejillas, zonas). El nuevo módulo necesita un objeto estructurado con su propio esquema.
3. **Versiones viejas en los celulares.** `surveyValid` exige `schemaVersion===1`.
   - Si el contenedor pasa a la versión 2, una copia vieja de la app (en caché o en otro celular) bloquea el guardado en lugar de corromper los datos. Ese comportamiento es correcto y hay que mantenerlo.
   - Hay que avisarlo en las notas de la versión.

## 2. Modelo de datos propuesto

Los ítems heredados (`module 99`) se conservan tal como están: se pueden leer, editar con el formulario heredado y ver en el PDF. El nuevo tipo es `module: 100`:

```text
inputs = {
  v: 1,
  extraccion: {
    campanas: [{ nombre, largo, ancho, alto,
      filtros: [{ tipo, ancho, alto, ak, lecturasFPM: [..] }],   // repetibles
      boca:    { ancho, alto, lecturasFPM: [..] } }],
    salidas:   [{ ubicacion, distribucion, forma, a, b, d, lecturasFPM: [..] }],
    ductos:    [{ tramo, forma, a, b, d, largo, accesorios: [{ tipo, cantidad, k }] }],
    equipo:    { marca, modelo, serie, placa: { hp, kw, rpm, v, a, fases, hz }, dims: { a, b, c } },
    transmision: { tipo: 'directa'|'correa', rpmMotor, rpmVent, dMotor, dVent, correa },
    electrico: ELEC,
    fuenteCaudal: 'ducto'|'filtros'|'boca'|'salidas'      // plano de referencia: evita el doble conteo
  },
  inyeccion: {
    ductos: [...], equipo: {...}, transmision: {...}, electrico: ELEC,
    rejillas: [{ tipo: 'fija'|'regulable'|'4vias', ancho, alto, ak,
                 vias: [{ lecturasFPM: [..] }] }],     // 1 vía (fija/regulable) o 4 vías
    fuenteCaudal: 'ducto'|'rejillas'
  },
  zonas: [{ nombre, tempC, hr, hora, notas }],          // independientes, repetibles
  conclusiones: { hallazgos, recomendaciones }
}
ELEC = { fases: 1|3, V: [..], A: [..], nominal: { v, a, hp, kw, fp } }   // uno por equipo
```

El balance **no se guarda**: se calcula cada vez a partir de los datos, para que nunca quede desactualizado.

Límites de validación:
- Arreglos con tope (por ejemplo, ≤20 campanas, ≤30 filtros por campana, ≤50 lecturas).
- Textos ≤2.000 caracteres.
- Números con el mismo `surveyNumeric` de hoy (incluida la coma decimal R-15).
- Todo se muestra con `textContent`.

## 3. Criterios de cálculo

| Tema | Criterio |
|---|---|
| Caudal de un filtro o una rejilla | Q = Ak × A × FPM̄. El área es `ancho×alto` y Ak la da el fabricante. Si no hay Ak, se calcula con el área bruta y se muestra el aviso «sobrestima». |
| Rejilla de 4 vías | FPM̄ = promedio de **todas** las lecturas de todas las vías; Q = Ak × A × FPM̄. Las vías no se suman como si fueran rejillas distintas. |
| Doble conteo | Cada sistema toma **una sola** fuente de caudal (`fuenteCaudal`). Las otras mediciones se muestran solo como verificación cruzada, con su diferencia en %. |
| Balance | Q_inyección − Q_extracción y relación de reposición (%). Si la cocina queda con presión positiva (reposición > 100 %), aparece un aviso. |
| Trifásico | V̄ y Ī. El desbalance es la desviación máxima respecto del promedio, dividida por el promedio (NEMA MG 1). Avisos: >1 % reducir carga, >5 % no operar. P ≈ √3·V̄·Ī·FP. % de carga = Ī / A de placa. |
| Monofásico | P ≈ V·I·FP; % de carga frente a la placa. |
| Varios equipos | Cada equipo tiene su propio bloque eléctrico. No se suman tensiones ni corrientes entre equipos. |
| Identificación por dimensiones | Solo se sugieren candidatos de un **catálogo interno con fuente** (fabricante, documento, fecha). Mientras el catálogo esté vacío, la app muestra «sin identificación»; nunca inventa un modelo. |

## 4. Interfaz

Cinco tarjetas desplegables independientes: **Extracción**, **Inyección**, **Temperaturas por zona**, **Balance** (solo lectura) y **Conclusiones**.

- Cada tarjeta muestra su estado: vacía, parcial o completa.
- Las listas repetibles se manejan con «Agregar» y «Quitar».
- Se guarda un borrador automático.
- El balance se recalcula en vivo.
- El PDF tiene una sección por tarjeta y omite las que estén vacías.

## 5. Fases (cada una termina con mi verificación en el PR)

| Fase | Contenido | Criterio para pasar a la siguiente |
|---|---|---|
| **F0 (preparación, sin cambios visibles)** | 1) Constante `LEGACY_DIAG_KEYS` y validación que deja de depender del DOM. 2) Contenedor de levantamientos v2 y `migrate` v1→v2. 3) Respaldo automático en `hvac08_surveys_v1_respaldo` antes del primer guardado en v2. | Las 201 pruebas actuales pasan, más pruebas nuevas de migración: datos v1 reales, datos con ítems 99 y datos inválidos (van a cuarentena, sin bloquear el resto). |
| **F1 (lógica de cálculo, sin interfaz)** | Funciones puras para filtros, rejillas, balance y la parte eléctrica, más el validador `module 100`. | Comparación con una referencia independiente en Python. Casos límite: sin Ak, una sola lectura, desbalance del 0 %, 1 % y 5 %. |
| **F2** | Tarjetas de Extracción e Inyección con listas repetibles. | Pruebas funcionales en el navegador con un perfil móvil de 375 px. |
| **F3** | Zonas, parte eléctrica por equipo, balance automático y conclusiones. | Comprobar que no haya doble conteo con varias fuentes cargadas a la vez. |
| **F4** | Edición y reapertura, PDF, JSON y la estructura del catálogo (vacío, con campos de fuente). | Ida y vuelta guardar → abrir → editar → PDF; seguridad (XSS) en los textos nuevos. |
| **F5** | Vista previa en `pruebas/` con claves aisladas y prueba de campo con James en el celular. | Aprobación escrita de James en el PR → publicación en `main`. |

## 6. Preguntas para James (no bloquean F0 ni F1)

1. **Unidades de dimensiones:** ¿cm para todo (campanas, filtros y rejillas)? ¿Las lecturas siempre en FPM?
2. **Reposición objetivo** para avisar en el balance: ¿80–90 % de la extracción, o un valor que el técnico ingrese?
3. **Catálogo de extractores:** ¿hay fichas de fabricantes que usen habitualmente? Sin ellas la identificación por dimensiones queda desactivada.
4. **Varios extractores o inyectores por PDV:** ¿un levantamiento por sistema o varios sistemas en un mismo levantamiento? El modelo admite ambos si `extraccion` e `inyeccion` pasan a ser listas; conviene decidirlo en F0.
