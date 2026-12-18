# F2/F3: levantamiento técnico modular (implementación de referencia de Claude)

- **Base:** `release/1.0-candidate` `e73c899`.
- **Parche:** `../F2-levantamiento-modular.patch` (`patch -p1`). Resultado sha256 `929e1642ac591dce…`.
- **Fuentes:** `lev_valid.js` (validador `module 100`, insertado antes de cargar los levantamientos), `levantamiento.js` (cálculo e interfaz, al final del script) y `build.py base.html salida.html`.
- **Ubicación en la app:** sección `#levantamiento` en la vista «Diagnóstico técnico», encima del diagnóstico anterior. El diagnóstico anterior se renombra «Diagnóstico rápido (formato anterior)» y sus datos quedan intactos.

## Contenido
1. **Extracción e Inyección:**
   - varios sistemas por PDV; caras repetibles (filtro, boca, rejilla fija o regulable, difusor de 4 vías, salida) con forma, dimensiones en cm, Ak y lecturas FPM repetibles;
   - caudal por recorrido en ducto (desde M01);
   - equipo (marca, modelo, serie), transmisión y RPM;
   - electricidad por equipo: trifásica V12/V23/V31 e I1/I2/I3, o monofásica V/I; FP y corriente de placa.
2. **Una sola fuente por sistema** (`fuente`: filtros/rejillas, boca o ducto). Las demás mediciones se muestran como verificación cruzada, con su diferencia en %, y **no se suman**.
3. **Ak vacío:** se calcula con el área bruta y se rotula «estimación con área bruta (sobrestima)». Si alguna fuente elegida es bruta, el balance dice «ESTIMADO… No es un balance verificado». Ak>1 se rechaza.
4. **Difusor de 4 vías:** promedio de todas las lecturas; las vías no se suman.
5. **Eléctrico:**
   - desbalance de tensión según NEMA MG 1 (>1 %: reducir carga; >5 %: no operar);
   - desbalance de corriente (>10 %: revisar);
   - P ≈ √3·V̄·Ī·FP;
   - % de la corriente de placa; «equipo detenido» si las tres corrientes valen 0.
6. **Zonas:** temperatura y HR opcional.
7. **Balance automático:** neto, % de reposición y aviso de presión positiva.
8. **Conclusiones:** hallazgos y recomendaciones.
9. **Informe y almacenamiento:**
   - se agrega al levantamiento abierto como ítem `module 100` (texto del informe más `inputs` estructurados);
   - se edita con «Editar medición y recalcular» y queda en el PDF del informe;
   - se valida al cargar, importar y guardar.

## Pruebas
- `auditoria/pruebas/f2_levantamiento.py`: 27/27.
- Regresión: 201/201, F0 21/21 + 20/20, M03 34/34, jsdom sin errores, `run.py` sin diferencias frente a `e73c899`.
- `h15_decimales.py` excluye ahora los campos de texto marcados `data-texto` (nombre, marca, modelo, serie, zona).

## Pendiente (F4/F5)
- Catálogo de identificación por dimensiones: no incluido; no se inventan modelos.
- Plegar el «Diagnóstico rápido (formato anterior)» en un `<details>`.
- Prueba de campo en el celular.
