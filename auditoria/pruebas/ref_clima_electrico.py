"""Referencia independiente (Claude) para idoneidad de A/C por clima y capacidad eléctrica.
Fórmulas: ASHRAE Fundamentals (psicrometría), ISA para presión, NEC 440/220.87, AHRI 110."""
import math
def p_atm(z):  # Pa, ISA (ASHRAE Fundamentals cap. 1)
    return 101325 * (1 - 2.25577e-5 * z) ** 5.2559
def pws(t):  # Pa, Magnus-Tetens (sobre agua, -45..60 °C), error < 0,4 %
    return 610.94 * math.exp(17.625 * t / (t + 243.04))
def W_from_dp(td, z): pw = pws(td); return 0.621945 * pw / (p_atm(z) - pw)
def W_from_rh(t, rh, z): pw = rh / 100 * pws(t); return 0.621945 * pw / (p_atm(z) - pw)
def W_from_wb(t, twb, z):  # ASHRAE Fundamentals ec. 33 (SI)
    p = p_atm(z); Ws = 0.621945 * pws(twb) / (p - pws(twb))
    return ((2501 - 2.326 * twb) * Ws - 1.006 * (t - twb)) / (2501 + 1.86 * t - 4.186 * twb)
def dp_from_W(W, z):
    pw = W * p_atm(z) / (0.621945 + W); a = math.log(pw / 610.94); return 243.04 * a / (17.625 - a)
def rho(t, W, z): return p_atm(z) / (287.042 * (t + 273.15) * (1 + 1.607858 * W))
def oa_loads(cfm, t_out, W_out, t_in, W_in, z):
    q = cfm * 0.00047194745; r = rho(t_in, W_in, z)
    S = r * q * 1006 * (t_out - t_in); L = r * q * 2501e3 * (W_out - W_in); return S, L
def density_factor_ft(ft): return (1 - 6.87e-6 * ft) ** 5.256
def unbalance(vals): a = sum(vals) / len(vals); return 100 * max(abs(v - a) for v in vals) / a
def service_ok(max_demand_A, new_A, service_A): return 1.25 * max_demand_A + new_A, 1.25 * max_demand_A + new_A <= service_A
if __name__ == '__main__':
    import json
    out = {}
    # Interior objetivo 24 °C / 50 % HR
    for city, z, tdb, twb in (('Barranquilla (supuesto de prueba)', 30, 34.0, 28.0), ('Bogotá NOAA 0,4 % DB 70°F/MCWB 57°F', 2546, 21.1, 13.9)):
        Wo = W_from_wb(tdb, twb, z); Wi = W_from_rh(24, 50, z)
        S, L = oa_loads(1000, tdb, Wo, 24, Wi, z)
        out[city] = {'p_kPa': round(p_atm(z) / 1000, 2), 'W_out': round(Wo, 5), 'dp_out_C': round(dp_from_W(Wo, z), 2), 'W_in_24_50': round(Wi, 5),
                     'OA_1000cfm_sens_W': round(S), 'OA_1000cfm_lat_W': round(L), 'OA_SHR': round(S / (S + L), 3) if S + L > 0 else None,
                     'humedo_WBDG_lat>=sens': L >= S, 'dp_in_24_50_C': round(dp_from_W(Wi, z), 2)}
    out['ASHRAE55_W_max'] = 0.012; out['dp_W0.012_sea_level_C'] = round(dp_from_W(0.012, 0), 2); out['dp_W0.012_2600m_C'] = round(dp_from_W(0.012, 2600), 2)
    out['densidad_8530ft'] = round(density_factor_ft(8530), 4); out['densidad_2600m_ISA_ratio'] = round(p_atm(2600) / p_atm(0), 4)
    out['evap_directa_Bogota_eps0.85'] = round(21.1 - 0.85 * (21.1 - 13.9), 2)
    out['evap_directa_Baq_eps0.85'] = round(34 - 0.85 * (34 - 28), 2)
    out['unbalance_220_218_226'] = round(unbalance([220, 218, 226]), 3)
    out['servicio_99A_max_+50A_en_200A'] = service_ok(99, 50, 200)
    out['tension_230V_rango_±10%'] = (207, 253)
    print(json.dumps(out, ensure_ascii=False, indent=1))
