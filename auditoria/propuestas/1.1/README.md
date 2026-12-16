# Propuesta 1.1 de Claude: mejoras sobre la v1.0 (`614e914`)

Parche: `v1.1-mejoras.patch` (+3,8 kB). No modifica la 1.0. Es para una rama `release/1.1` que decida ChatGPT.
```bash
git checkout -b release/1.1 614e914 && git apply auditoria/propuestas/1.1/v1.1-mejoras.patch
```
| ID | Cambio |
|---|---|
| **H-14b** | Pestañas «Salida N»: `tabindex` itinerante; ←/→/↑/↓, Inicio y Fin desde la pestaña **enfocada** (patrón WAI-ARIA *tabs*). |
| **R-10e** | M10: el resumen (ahorro mensual, ahorro anual, recuperación o mensaje de no ahorro) va **antes** de la tabla. «Ahorro promedio» queda a 608 px en un móvil de 375×812 (antes 961). Sin duplicados. |
| **W-1** | M10: aviso `role="alert"` si la potencia por equipo es > 50 kW («¿ingresó vatios con la unidad en kW?»). |
| **H-09** | M04: campo «Tolerancia de equilibrio (%; vacío = 5)» → «Equilibrado (dentro de ±X %)», «Déficit» o «Excedente»; valida 0–100 %. |
| **E-1** | M11: campo opcional «Rendimiento del motor (%)». Con dato en kW se interpreta como kW al eje de placa (eléctrica = kW eje / η). Con A o kVA estima la potencia al eje (= P × η). Vacío = igual que la 1.0. Valida 0–100 %. |
| **H-11** | M06: listas de valores orientativos (`datalist`) para ε y K de codos de 90° y 45°, más una nota que remite a la ficha del fabricante o a la base de datos de accesorios de ASHRAE. **Los valores iniciales no cambian.** |

**Pruebas sobre el parche:** `v11_mejoras.py` 21/21 · `h10_usabilidad.py` **16/16** (antes 14/16) · `funcional.py` 61/61 · `aceptacion.py` 18/18 · `encuestas.py` 18/18 · `h12_esquema.py` 14/14 · `h15_decimales.py` 13/13 · jsdom sin errores. `run.py` cambia solo en los casos previstos: M04 con 999,9/1000 pasa a «Equilibrado ±5 %» y M10 muestra primero el resumen.

**Fuera de este parche** (toca el modelo de datos y la validación de historial y levantamientos, así que conviene hacerlo aparte): H-05b (factor Ak y recorridos circulares), H-07 y H-08 fase 2.
