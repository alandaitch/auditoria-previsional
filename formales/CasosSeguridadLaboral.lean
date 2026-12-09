import Instantanea

open Auditoria VerificacionInstantanea

namespace CasosSeguridadLaboral

/-- Los dos decretos apuntan al artículo 18 de la Ley 26.727, marcado derogado. -/
theorem asignacionesRuralesRemitenACategoriaDerogada :
    (remisionVerificada "40271" "6" "artículo 18 de la Ley N° 26.727" "192152" "18" .marcaDeDerogacion &&
     remisionVerificada "353032" "1" "artículos 17 y 18 de la Ley Nº 26.727" "192152" "18"
       .marcaDeDerogacion) = true := by native_decide

/-- La cita al Decreto 1694/06 coincide con su texto histórico. El art. 22
del Decreto 407/2026 acredita por separado la derogación del decreto completo. -/
theorem asignacionesEventualesApuntanAUnDecretoHistorico :
    remisionVerificada "40271" "6" "artículo 5° inciso a) del Decreto N° 1694/06"
      "122396" "5" .destinoIndexado = true := by native_decide

/-- La lista del pronto pago concursal conserva cinco citas a artículos derogados. -/
theorem prontoPagoConservaRemisionesDerogadas :
    (["8", "9", "10", "11", "15"].all fun articulo =>
      remisionVerificada "25379" "16" "artículos 8º, 9º, 10, 11 y 15 de la ley 24.013"
        "412" articulo .marcaDeDerogacion) = true := by native_decide

end CasosSeguridadLaboral
