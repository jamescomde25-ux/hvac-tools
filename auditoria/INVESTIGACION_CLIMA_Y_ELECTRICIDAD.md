# Clima seco frente a clima húmedo y capacidad eléctrica para aire acondicionado: criterios validados

**Autor:** Claude (auditor) · **Fecha:** 18-dic-2026
**Para:** la extensión que ChatGPT anunció en el PR #2 (comentario 7852250238)
**Verificación numérica:** `auditoria/pruebas/ref_clima_electrico.py` (referencia independiente)

> **Alcance.** Esto es un predimensionamiento y un filtro de idoneidad. **No** reemplaza el diseño de un ingeniero con matrícula ni la revisión eléctrica que exige el RETIE. Cada criterio indica su fuente, y los valores de clima **los ingresa el usuario** a partir de datos de diseño (ASHRAE, ACAIRE o IDEAM): no se incluyen valores universales.

## 1. Cómo se decide si un clima es seco o húmedo: con datos, no con el nombre de la ciudad

| Criterio | Fuente | Uso en la app |
|---|---|---|
| Para **enfriamiento**, la condición de diseño es el bulbo seco exterior más alto con su bulbo húmedo coincidente. Para **deshumidificación**, es la mayor razón de humedad con su bulbo seco coincidente. | ACAIRE / Fabio Clavijo (presidente del capítulo ASHRAE Colombia), *Design climate conditions for Colombia*; ASHRAE Fundamentals, cap. 14 | Pedir dos condiciones: **BS/BH coincidente** (enfriamiento) y **punto de rocío o razón de humedad de diseño** (deshumidificación). |
| Nivel de excedencia: 2 % (175 h/año) en centros comerciales, 1 % (88 h) en oficinas y 0,4 % (35 h) en espacios críticos. | Mismo artículo de ACAIRE | Mostrar el % elegido en el informe. |
| Un clima es **húmedo** cuando la carga latente del aire exterior iguala o supera su carga sensible. | WBDG (*Whole Building Design Guide*), *Mold and Moisture Dynamics* | Clasificación calculada: comparar latente y sensible del aire exterior frente a la condición interior. |
| Las etiquetas de la UPME (Bogotá frío, Barranquilla cálido húmedo, Cali cálido seco, Medellín templado) **no coinciden** con ASHRAE 169: Barranquilla **0A**, Bogotá **3A**, Cali **1A**, es decir, Cali es húmeda según ASHRAE. | UPME, Anexos 3 y 4; ASHRAE 169 (tabla publicada en onebuilding.org) | **No** decidir por la etiqueta de la ciudad: decidir con los datos de humedad. |

### Psicrometría (validada)
- Presión: p = 101325·(1 − 2,25577·10⁻⁵·z)^5,2559 Pa (ISA, ASHRAE Fundamentals cap. 1).
- W = 0,621945·p_w/(p − p_w). Desde el bulbo húmedo: ASHRAE Fundamentals, ec. 33. p_ws con Magnus o Hyland-Wexler.
- **Control:** con la referencia, W = 0,012 a nivel del mar da un punto de rocío de 16,87 °C, que coincide con el límite de 16,8 °C de ASHRAE 55 ✔.
- **Hallazgo importante para Bogotá:** a 2600 m, W = 0,012 equivale a un rocío de **~12,0 °C**, no de 16,8 °C. El límite de ASHRAE 55 se expresa en **razón de humedad**. Si la app compara el rocío contra 16,8 °C en altura, **se equivoca**. Hay que comparar W, o calcular el rocío con la presión local.
- Carga del aire exterior por cada 1000 CFM, con interior a 24 °C y 50 % HR. Estos casos son de prueba; **Barranquilla 34/28 °C es un supuesto, no un dato de diseño**:
  - Barranquilla 34 °C BS / 28 °C BH: sensible 5,5 kW, latente **16,9 kW**, SHR del aire exterior 0,25. Clima **húmedo**.
  - Bogotá 0,4 % 21,1 °C BS / 13,9 °C BH (NOAA, Eldorado): el aire exterior **enfría y seca** frente a 24 °C/50 %. La carga se debe sobre todo a ganancias internas: cocina, personas, sol.

### Límites de humedad interior
- ASHRAE 55: los sistemas que controlan humedad deben mantener **W ≤ 0,012** (rocío de 16,8 °C a nivel del mar). No hay un límite inferior de confort. (ASHRAE Technical FAQ 92 y 12)
- ASHRAE 62.1-2022, sección 5.12: **rocío interior ≤ 15 °C (60 °F)**, tanto en horario ocupado como desocupado. Antes el límite era 65 % HR. (Addendum e, 62.1-2022)

## 2. Equipos recomendados según el clima (con fuentes)

| Situación | Estrategia | Fuente |
|---|---|---|
| **Húmedo** (por ejemplo, Caribe, 0A/1A) | SHR del equipo **≤ SHR requerido**. Si un equipo convencional no alcanza la carga latente, usar unidad dedicada de aire exterior (DOAS) que deshumidifique el aire exterior, recalentamiento (*hot-gas reheat*) o deshumidificador. **Caudal de 300–350 CFM/TR** (400 nominal). Velocidad variable/inverter con ventilador que baje el caudal en modo de deshumidificación. **No sobredimensionar**: un equipo grande que arranca y para no deshumidifica. | ASHRAE Handbook (HVAC Systems and Equipment, cap. 25, deshumidificadores); Morris, ASHRAE Journal 2003 (DOAS); Green Building Advisor / Energy Vanguard (CFM/TR); Fluke (modo de deshumidificación); NREL/FSEC sobre carga parcial |
| **Seco** | **Enfriamiento evaporativo**, viable si la **depresión de bulbo húmedo** es suficiente. Suministro directo: T_s = BS − ε·(BS − BH), con ε ≈ 0,7–0,9 según el medio filtrante. Agrega humedad, así que **verificar W y el rocío interior** frente a ASHRAE 55/62.1. **450–550 CFM/TR** con equipo de expansión directa (DX). | ASHRAE HVAC Applications, cap. 53; ASHRAE HVAC Systems and Equipment, cap. 41; PNNL BASC; Green Building Advisor |
| **Clima templado de altura** (Bogotá, 3A) | A menudo basta con ventilar en el comedor. En la cocina, la carga es interna. El evaporativo directo con BS 21,1 °C y BH 13,9 °C, con ε = 0,85, daría ~15 °C de suministro, pero hay que comprobar la humedad interior que resulta. | ASHRAE cap. 53: el evaporativo directo es económico para enfriamiento localizado en cocinas |
| **Cocina** | Las cargas latentes de lavaplatos y cocción son importantes. El aire de reposición sin tratar **agrega carga** si no lo extrae la campana. La reposición se lleva **lejos de la zona de captura** de la campana. | ASHRAE Applications cap. 34 (Kitchen Ventilation); ASHRAE RP-1825 y 2019-TRP; Halton y CaptiveAire |
| **Comedor** | Confort según ASHRAE 55: control de humedad con W ≤ 0,012 y rocío ≤ 15 °C (62.1). El aire exterior según ventilación por ocupante. | ASHRAE 55 y 62.1 |
| **Altura** (Bogotá 2600 m) | Densidad ≈ **0,73** de la de nivel del mar (referencia: 0,728; fórmula de CaptiveAire (1 − 6,87·10⁻⁶·ft)^5,256). La capacidad **sensible** del equipo baja y se necesitan **más CFM por TR**: 450 CFM/TR a 3000 ft según Contracting Business. **Aplicar el factor de corrección del fabricante**, no uno genérico. | ACCA Manual J, tabla 10A, y Manual S (ACHR News); tablas de LG, Bard y York; Contracting Business |

## 3. Capacidad eléctrica: criterios (sin dimensionar el breaker por estimación)

**Marco en Colombia:** RETIE vigente: **Resolución 40284 del 23-jun-2026**, que compila y modifica la 40117 de 2024 (esta derogó la 90708 de 2013) y NTC 2050, de origen NFPA 70/NEC. La app solo debe dar **advertencias preliminares**. La conformidad la valida un profesional competente según el RETIE.

| Verificación | Regla | Fuente |
|---|---|---|
| Conductor del circuito | Ampacidad ≥ **MCA de placa**. El MCA ya incluye el 125 % del compresor. | NEC 440.4(B) y 440.33 (ECM, Mike Holt, IAEI) |
| Protección | Breaker ≤ **MOCP o «Max Fuse/Breaker» de placa**, tipo HACR si la placa lo indica. **No** se calcula desde el amperaje estimado. | NEC 440.22 (ECM, ACHR News) |
| Sin placa | La app **no** recomienda breaker ni calibre: pide la ficha (MCA, MOCP, V, fases, Hz). | Criterio de seguridad de esta auditoría |
| Tensión | Dentro del rango de utilización ≈ **±10 % de la tensión de placa**. Ejemplos (AHRI 110-2024, rango B): 208 V → 180–228 V; 230 V → 208–254 V; 460 V → 416–508 V. | ANSI/AHRI 110-2024; Trane Engineers Newsletter |
| Desbalance | Tensión **≤ 2 %** entre fases y corriente **≤ 10 %**, según los fabricantes. Por encima del 2 %, riesgo de sobrecalentamiento del compresor. | Instalación de Carrier y Bryant; ACHR News |
| Capacidad del servicio | Existente = **125 % de la demanda máxima medida** (1 año, o 30 días con registro cada 15 min en la fase más cargada) + carga nueva ≤ capacidad del servicio o del alimentador. Ejemplo de la fuente: 99 A × 1,25 + 50 A = 173,75 A ≤ 200 A ✔. | NEC 220.87 (EC&M Code Q&A; EC Mag). **Validar** su equivalencia en la NTC 2050 vigente. |
| Fases y frecuencia | Equipo de 60 Hz; número de fases de la placa = fases disponibles. | Placa del equipo |

## 4. Propuesta de flujo para la extensión de ChatGPT (sin ampliar más el alcance)

1. **Clima:** altitud; BS y BH de enfriamiento; rocío o W de deshumidificación; % de excedencia y fuente del dato.
2. **Interior objetivo:** BS y HR (o W). Se verifica W ≤ 0,012 y rocío ≤ 15 °C.
3. **Cargas:** sensible y latente internas (desde M09 o M13) más el aire exterior (CFM) → SHR requerido y clasificación húmeda o seca según WBDG.
4. **Estrategia sugerida** (textos de la sección 2) y, si aplica, cálculo del evaporativo directo con su humedad resultante.
5. **Equipo candidato (ficha):** capacidad total y sensible en condiciones de diseño, factor de altura del fabricante, V, fases, Hz, MCA y MOCP.
6. **Eléctrico:** tensión medida por fase (desbalance), conductor y breaker existentes, demanda máxima medida y capacidad del servicio → **«apto / revisar / no apto»**, cada uno con su razón. **Nunca** se propone el breaker por estimación.

## 5. Casos de prueba de referencia (para que ChatGPT los incluya en sus pruebas)

| Caso | Entradas | Esperado (referencia) |
|---|---|---|
| C1 límite de ASHRAE 55 | W = 0,012 a z = 0 / z = 2600 m | Rocío 16,87 °C / 11,96 °C |
| C2 aire exterior húmedo | 1000 CFM; 34/28 °C; interior 24 °C/50 %; z = 30 m | S ≈ 5537 W; L ≈ 16878 W; SHR del aire exterior 0,247; húmedo = sí |
| C3 Bogotá | 1000 CFM; 21,1/13,9 °C; interior 24/50; z = 2546 m | S < 0 y L < 0 (el aire exterior enfría y seca); húmedo = no |
| C4 evaporativo | BS 21,1, BH 13,9, ε 0,85 / BS 34, BH 28 | Suministro 14,98 °C / 28,9 °C (inútil en clima húmedo) |
| C5 altura | 2600 m | Relación de densidad ISA 0,728 |
| C6 desbalance | 220, 218, 226 V | 2,11 % → revisar (> 2 %) |
| C7 servicio | Demanda 99 A, carga nueva 50 A, servicio 200 A | 173,75 A ≤ 200 → apto |
| C8 sin placa | MCA y MOCP vacíos | No recomienda breaker ni conductor; pide la ficha |

## Fuentes
- ASHRAE, Technical FAQ 92 (TC 2.1) y FAQ 12 (TC 4.3): https://www.ashrae.org/file%20library/technical%20resources/technical%20faqs/tc-02.01-faq-92.docx
- ASHRAE 62.1-2022, Addendum e (rocío ≤ 15 °C): https://www.ashrae.org/file%20library/technical%20resources/standards%20and%20guidelines/standards%20addenda/62_1_2022_e_20220930.pdf
- ASHRAE Handbook, Evaporative Cooling (Applications, cap. 53): https://handbook.ashrae.org/Handbooks/A19/IP/a19_ch53/a19_ch53_ip.aspx
- ASHRAE Handbook, Evaporative Air-Cooling Equipment (Systems and Equipment, cap. 41): https://handbook.ashrae.org/Handbooks/S16/IP/S16_Ch41/s16_ch41_ip.aspx
- ASHRAE Handbook, Mechanical Dehumidifiers (Systems and Equipment, cap. 25): https://handbook.ashrae.org/Handbooks/S20/IP/s20_ch25/s20_ch25_ip.aspx
- WBDG, definición de clima húmedo: https://wbdg.org/node/271
- Morris, ASHRAE Journal 2003 (DOAS): https://www.trane.com/content/dam/Trane/Commercial/global/products-systems/education-training/industry-articles/Morris%20(ASHRAE%20Journal,%20May%202003).pdf
- Green Building Advisor (CFM/TR según el clima): https://greenbuildingadvisor.com/article/getting-the-right-airflow-for-an-air-conditioner
- ACAIRE / Clavijo, condiciones de diseño para Colombia: https://www.acrlatinoamerica.com/en/2020112817478/articles/air-conditioning-and-ventilation-1/design-climate-conditions-for-colombia.html
- NOAA Engineering Weather Data, Bogotá Eldorado: https://www.ncei.noaa.gov/pub/data/EngineeringWeatherData_CDROM/engwx/bogota_co.pdf
- Zonas ASHRAE 169 de ciudades colombianas (onebuilding): https://onebuilding.org/archive/energyplus-support/msg28219.html
- UPME, línea base (climas por ciudad): https://docs.upme.gov.co/DemandayEficiencia/Documents/Anexo_4_Informe_linea_base.pdf
- Altura: ACHR News https://www.achrnews.com/articles/110408-selecting-heating-cooling-units-for-high-altitude-homes ; CaptiveAire https://toolbox.captiveaire.com/cooling/cooling-density-factor ; Contracting Business https://www.contractingbusiness.com/archive/how-correct-air-density
- NEC 440 (MCA y MOCP): https://www.ecmweb.com/national-electrical-code/code-basics/article/21139531/a-c-and-refrigeration-equipment ; https://iaeimagazine.org/1999/99july/air-conditioning-heat-pump-equipment/
- NEC 220.87: https://www.ecmweb.com/national-electrical-code/qa/article/20899437/code-qa-calculating-feeder-or-service-loads
- AHRI 110-2024 (rangos de tensión): https://trane.com/content/dam/Trane/Commercial/global/learning-center/engineers-newsletters/ADM-APN94-EN.pdf
- Desbalance del 2 % (Carrier): https://www.manualslib.com/manual/25678/Carrier-48mpd.html?page=15 ; ACHR News https://www.achrnews.com/articles/93649-three-phase-motor-voltage-unbalance
- RETIE, Resolución 40117 de 2024: https://www.alcaldiabogota.gov.co/sisjur/normas/Norma1.jsp?i=154095 ; Minenergía https://minenergia.gov.co/es/misional/energia-electrica-2/reglamentos-tecnicos/reglamento-t%C3%A9cnico-de-instalaciones-el%C3%A9ctricas-retie/
- Cocina y reposición: ASHRAE RP-1825 https://www.ashrae.org/file%20library/technical%20resources/research/research%20project%20bidding/1825-trp.pdf ; CaptiveAire https://www.captiveaire.com/Resources/Articles/ES-12-2015_Horton_Part_1.pdf
