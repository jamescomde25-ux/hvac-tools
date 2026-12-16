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
