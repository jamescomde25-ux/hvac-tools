# Recomendaciones de mejora — HVAC Tools (Claude, auditor)

**Base:** versión en producción 1.0.1 (`main` `70cc861` = `bd2757e`) y candidata `release/1.0-candidate`.
**Estado de entrega:** ver la sección 0, que se actualiza en la entrega final.

## 0. Estado de la entrega
_(se completa en la entrega final)_

## 1. Antes de usar en campo (prioridad inmediata)
| # | Recomendación | Por qué | Responsable |
|---|---|---|---|
| 1.1 | Hacer la **prueba de campo** con 3 técnicos según `auditoria/PRUEBA_DE_CAMPO_v1.0.md`, incluida la impresión en un **iPhone real** | Valida la usabilidad real y el único punto que no puedo probar aquí (impresión en iOS) | James |
| 1.2 | **Validación por un ingeniero mecánico con matrícula** de fórmulas y valores iniciales (ASHRAE, IMC, densidad, ε, K, ocupantes) | Las referencias se verificaron contra fuentes, pero la responsabilidad técnica requiere firma profesional | James |
| 1.3 | Aplicar **C-1 / C-2** (polea motriz mínima y alerta de potencia por afinidad) antes de publicar la siguiente versión | Evita recomendar poleas inviables y cambios de RPM que sobrecarguen el motor | ChatGPT |
| 1.4 | Indicar a los técnicos que **exporten el respaldo JSON** al final de cada jornada | Los datos viven solo en el navegador de cada celular; borrar el navegador los elimina | James |

## 2. Mejoras técnicas (cálculo)
| # | Recomendación | Detalle |
|---|---|---|
| 2.1 | **Factor Ak** en rejillas y difusores (H-05b) | Q = Ak × V̄ con el área efectiva del fabricante. Medir en la cara de una rejilla con área bruta sobreestima el caudal |
| 2.2 | **Recorrido circular** de 2 diámetros × 5 puntos (o log-Tchebycheff) | Hoy los ductos circulares admiten hasta 9 puntos en anillo único |
| 2.3 | **M05: velocidad de correa y deslizamiento** | v = π·D·N/60 frente al límite del fabricante; deslizamiento típico del 1 al 3 % en la RPM teórica |
| 2.4 | **M07 con densidad** | Presión y potencia ∝ ρ; usar la misma densidad por altitud de M06/M09 |
| 2.5 | **M09: advertir el método** | U·A·ΔT no considera la inercia térmica (CLTD/RTS); mostrar las capacidades sensible y latente separadas para comparar con la ficha del equipo |
| 2.6 | **M12: selector de tipo de campana y servicio** | Hoy las referencias del IMC están en la nota; un selector (pared, isla simple o doble; liviano a extrapesado) llenaría el factor y evitaría errores. Las campanas listadas (UL 710) usan el caudal del fabricante |
| 2.7 | **Transmisión directa con objetivo distinto** | Indicar que cambiar la RPM requiere un variador de frecuencia o cambiar el motor |
| 2.8 | **Unificar unidades de poleas** | mm en el diagnóstico y cm en M05; elegir una o mostrar ambas |

## 3. Producto y uso en campo
| # | Recomendación | Beneficio |
|---|---|---|
| 3.1 | **Aplicación instalable (PWA)**: `manifest.json` y *service worker* | Ícono en el celular, arranque sin conexión garantizado y actualizaciones controladas |
| 3.2 | **Exportar el informe del PDV a PDF y CSV** directamente | Entregable al cliente sin pasar por la impresión del navegador; análisis en hojas de cálculo |
| 3.3 | **Identificador de versión visible** (por ejemplo, «v1.0.1 · bd2757e») en el pie de página | Saber qué versión usa cada técnico al reportar un problema |
| 3.4 | **Recordatorio de respaldo** cuando haya más de N visitas sin exportar | Reduce el riesgo de pérdida de datos |
| 3.5 | **Datos del instrumento** (modelo, número de serie, fecha de calibración) en cada levantamiento | Trazabilidad de las mediciones ante el cliente |
| 3.6 | **Límite de almacenamiento**: avisar al acercarse a la cuota del navegador (unos 5 MB) | `localStorage` tiene capacidad limitada si se acumulan muchas visitas |

## 4. Ingeniería de software y proceso
| # | Recomendación | Detalle |
|---|---|---|
| 4.1 | **Proteger `main`**: cambios solo por *pull request* con aprobación de James | Esta vez se publicó en `main` sin que la autorización quedara registrada en el hilo |
| 4.2 | **Etiquetas de versión** (`v1.0.0`, `v1.0.1`…) y un `CHANGELOG.md` | Trazabilidad y posibilidad de volver atrás |
| 4.3 | **Integración continua** (GitHub Actions) con las pruebas de `auditoria/pruebas/` | Cada commit queda verificado automáticamente; hoy se ejecutaron a mano más de 200 pruebas por versión |
| 4.4 | **Una sola rama de trabajo** por versión, sin ramas paralelas que editen las mismas líneas | Evita los conflictos y divergencias que hubo entre `fix/*` y `feature/*` |
| 4.5 | **H-07 fase 2:** código fuente sin minificar y modular (un archivo por calculadora), con minificado solo al publicar | Hoy hay líneas de miles de caracteres; revisar y mantener es costoso |
| 4.6 | **H-08 fase 2:** quitar los manejadores en línea y `'unsafe-inline'` de la CSP | La CSP actual bloquea la salida de datos, pero no impide un script inyectado |
| 4.7 | **Congelar las funciones** antes de cada publicación | Durante la auditoría se agregaron funciones grandes (M11, M12, levantamientos) sin pausa; cada una exigió reauditar |

## 5. Pendientes menores conocidos
- Ver la tabla de abiertos de `AUDITORIA_CLAUDE.md` (secciones 10.3 y 11) y los comentarios del PR #1.
