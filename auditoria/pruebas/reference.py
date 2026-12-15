# Cálculos de referencia independientes (Python, sin reutilizar código de la app)
import math
from scipy.optimize import brentq
FT2_CM2=30.48**2; CFM_M3S=0.3048**3/60; CFM_M3H=CFM_M3S*3600; FPM_MS=0.3048/60
print("1 ft2 = %.4f cm2 | 1 CFM = %.11f m3/h | 1 FPM = %.5f m/s | 1 inH2O(4°C)=249.08891 Pa ref 249.0889"%(FT2_CM2,CFM_M3H,FPM_MS))
# M1
A=0.60*0.40/0.3048**2; print("M1 rect 60x40 @500 FPM:",A*500,"CFM",A*500*CFM_M3H,"m3/h")
A=math.pi*0.15**2/0.3048**2; print("M1 circ D30 @800:",A*800)
v=[400,450,500,420,480,510,390,440,470]; A=1.0*0.5/0.3048**2; print("M1 9pt:",A*sum(v)/9)
print("Radio equal-area 9 ptos (centro + anillo):",math.sqrt(5/9),"| 4 ptos:",math.sqrt(0.5))
# M2
A=0.3*0.3/0.3048**2; print("M2 V=",1000/A,"FPM",1000/A*FPM_MS,"m/s")
# M3
A=2000/1000*FT2_CM2; print("M3 A=",A,"W=",math.sqrt(2*A),"H=",math.sqrt(A/2),"D=",math.sqrt(4*A/math.pi))
a,b=math.sqrt(2*A),math.sqrt(A/2); De=1.30*(a*b)**0.625/(a+b)**0.25
print("   Diámetro equivalente por fricción (Huebscher) del ducto 60,96x30,48:",De,"cm vs D igual área",math.sqrt(4*A/math.pi))
# M5
print("M5:",1750*10/20, 1000*20/1750, 1750*10/1000)
# M6 Colebrook iterativo
def colebrook(Re,eD):
    g=lambda f: 1/math.sqrt(f)+2*math.log10(eD/3.7+2.51/(Re*math.sqrt(f)))
    return brentq(g,1e-4,0.2)
def m6(q,shape,d=None,w=None,h=None,L=0,eps=0.15e-3,rho=1.2,K=0,fixed=0,mu=1.81e-5):
    Q=q*CFM_M3S
    if shape=='c': A=math.pi*d*d/4; D=d
    else: A=w*h; D=2*w*h/(w+h)
    V=Q/A; Re=rho*V*D/mu; f=colebrook(Re,eps/D); pv=rho*V*V/2
    lin=f*L/D*pv; loc=K*pv; return dict(V=V,Re=Re,f=f,pv=pv,lin=lin,loc=loc,total=lin+loc+fixed)
r=m6(1000,'c',d=0.30,L=10,K=1.5); print("M6 circ:",r)
r2=m6(3000,'r',w=0.6,h=0.4,L=25,eps=0.09e-3,rho=0.9,K=3*0.3+0.2+0.5,fixed=100); print("M6 rect:",r2)
# Viscosidad Sutherland a 20°C
T=293.15; mu=1.716e-5*(T/273.15)**1.5*(273.15+110.4)/(T+110.4); print("mu aire 20°C (Sutherland):",mu)
# M7
print("M7:",2000*1.2,250*1.44,1.5*1.728,1.5*1.728/0.745699872,"HP")
# M8
V=240; print("M8 ACH:",1000*CFM_M3H/V,"t=",60/(1000*CFM_M3H/V),"req",10*V/CFM_M3H)
# M9 independiente (unidades imperiales para aire exterior: 1.08 y 0.68/4840 ASHRAE)
cfm=1000; dT=8; dW=5
sens_air_imp=1.08*cfm*dT*1.8/3.412141633   # W
lat_air_imp=4840*cfm*dW/1000/3.412141633     # W (4840 Btu/h·cfm por lb/lb)
m=cfm*CFM_M3S*1.2; print("M9 aire sens app-method:",m*1006*dT," vs 1.08·CFM·ΔF:",sens_air_imp)
print("M9 aire lat app-method:",m*2501000*dW/1000," vs 4840·CFM·ΔW:",lat_air_imp)
S=50*75+2000+2500+3000+(100*2*8+200*1*15)+1500+m*1006*dT; L=50*55+1000+m*2501000*dW/1000
T=(S+L)*1.1; print("M9 S,L,T:",S,L,T,"BTU/h",T*3.412141633,"TR",T*3.412141633/12000,"SHR",S/(S+L))
# Densidad del aire por altitud (atmósfera estándar ISA) y efecto en M9
for city,z in [("Nivel del mar",0),("Cali",1000),("Medellín",1495),("Bogotá",2600)]:
    p=101325*(1-2.25577e-5*z)**5.25588
    for t in (20,):
        rho=p/(287.05*(273.15+t)); print(f"  {city:13s} z={z:5d} m  p={p/1000:6.2f} kPa  rho(20°C)={rho:.3f} kg/m3  error si se usa 1,2: {100*(1.2/rho-1):+.1f} %")
# M10
dA=2*12; dB=1.5*12; print("M10:",dA,dB,dA*360,dB*360,(dA-dB)*360*800, 24000/3412.141633/1.5, 24000/1500, 1e6/((dA-dB)*360*800))
