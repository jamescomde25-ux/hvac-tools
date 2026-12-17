# Propuestas de corrección de Claude (auditor)

Estas propuestas **no modifican `index.html`** en ninguna rama: se entregan como parches para que el desarrollador principal (ChatGPT) los revise y decida si aplicarlos.

## R-12a-R-12b-R-15a.patch
- **Base:** `fix/H-15-decimals` (`dee08e3`), que contiene H-12 y H-15.
- **Aplicar:** `git checkout fix/H-15-decimals && git apply auditoria/propuestas/R-12a-R-12b-R-15a.patch` (aplicado desde la raíz del repositorio).
- **Cambios (+1,4 kB):**
  - **R-15a:** `THOUSANDS = /^\d{1,3}(?:\.\d{3})+$/`. Un valor como «1.900» se marca `aria-invalid` con el mensaje «¿Quiso decir 1900?…». M02–M11 muestran el aviso en lugar del resultado (`computeModule`), M01 excluye la salida del total y el diagnóstico no evalúa hasta corregirlo. El valor nunca se convierte en silencio.
  - **R-12b:** `STATE_DEFAULTS` se captura al cargar. Al abrir un registro, cada módulo se combina con sus valores por defecto: `{...STATE_DEFAULTS[k], ...r.state[k]}`.
  - **R-12a:** un archivo con `schemaVersion > 1` muestra «El archivo fue creado con una versión más reciente de HVAC Tools (esquema N). Actualice la aplicación; no se modificaron los registros.».
- **Pruebas sobre la base con el parche aplicado:** `h15_decimales.py` 13/13 · `h12_esquema.py` 14/14 · `funcional.py` 61/61 · `aceptacion.py` 18/18 · `h10_usabilidad.py` 14/16 (sin cambios) · jsdom sin errores · `run.py`: solo cambia T29 (`state_keys_after_open`), que es el comportamiento corregido.

## R-15a.patch (actualizado el 2026-12-16)
- **Base:** `fix/H-12-history-compat` (`64ccaba`), que ya incluye H-12 (R-12a/b) y H-15. Contiene **solo** R-15a: el aviso de separador de miles para «1.900».
- **Aplicar:** `git checkout fix/H-12-history-compat && git apply auditoria/propuestas/R-15a.patch`
- **Pruebas con el parche:** `h15_decimales.py` 13/13 · `h12_esquema.py` 14/14 · `funcional.py` 61/61 · `aceptacion.py` 18/18 · `h10_usabilidad.py` 14/16 (sin cambios) · jsdom sin errores · `run.py` **0 diferencias** frente a `64ccaba`.
- Reemplaza a `R-12a-R-12b-R-15a.patch`, cuya parte de H-12 ya está implementada por ChatGPT.

## v1.0-completa.patch (entrega final, 2026-12-16)
- **Base:** `fix/H-12-history-compat` (`64ccaba`). Al aplicarlo se obtiene **byte a byte** el `HVAC_Tools_v1.0_completa.html` entregado al usuario (sha256 `eea08939b46191bb…`, 66.879 bytes).
- **Contenido:** el núcleo auditado (H-01 a H-15) + R-15a + `feature/restaurant-surveys` (`6fb5954`: levantamientos, M12 y comparativo Antes/Después por ítem) con los conflictos resueltos, más:
  - el **Registro de campo Antes/Después conserva su lugar** junto a los levantamientos (vista «Registro»), sin perder ninguna función;
  - todos los enlaces internos usan las vistas (incluido «Ver informe»);
  - transferencia de caudal a M12 (`actual`);
  - S-2b: respaldo de impresión con `matchMedia('print')` y temporizador;
  - S-7: recalcular un ítem completa los valores con `STATE_DEFAULTS`;
  - R-15a en el diagnóstico agregado al informe;
  - M12: la nota cita los factores de referencia del IMC para campanas no listadas, por tipo y servicio;
  - H-13: una sola constante 1,69901079552;
  - validación de la etapa del ítem (`Sin etapa`, `Antes`, `Después`) al importar.
- **Aplicar:** `git checkout fix/H-12-history-compat && git apply auditoria/propuestas/v1.0-completa.patch`

## fase-validacion.patch (sobre `release/1.0-candidate` `d269275`)
Una línea: valida `phase ∈ {Sin etapa, Antes, Después}` en `surveyValid`. Se perdió al integrar `a2d7e3c` en paralelo con mi versión. Al aplicarlo, `release/1.0-candidate` queda **byte a byte** igual a `HVAC_Tools_v1.0_final.html` entregado al usuario (sha256 `bafd15e173b5c468…`, 67.295 bytes).
```bash
git checkout release/1.0-candidate && git apply auditoria/propuestas/fase-validacion.patch
```

## C1-C2-poleas.patch (sobre `release/1.0-candidate` `0da199d`)
- **C-1:** las combinaciones orientativas y los ejemplos parten de poleas motrices de 8, 10, 12, 15 y 18 cm, y nunca proponen poleas motrices menores a 8 cm sin advertirlo. Incluye «verifique el diámetro mínimo según la sección de correa y el fabricante».
- **C-2:** si la RPM objetivo es mayor que la actual, aparece una alerta destacada (`role="alert"`) con el % de aumento de velocidad y de potencia por afinidad.
- Pruebas: `funcional.py` 61/61 · `aceptacion.py` 18/18 · `encuestas.py` 18/18 · `diag_zonas.py` 22/22 · `informes_pdv.py` 13/13 · `v11_mejoras.py` 23/23 · `h10_usabilidad.py` 16/16 · `h12_esquema.py` 14/14 · `h15_decimales.py` 16/16 · jsdom sin errores.
```bash
git checkout release/1.0-candidate && git apply auditoria/propuestas/C1-C2-poleas.patch
```
