import Instantanea

open Auditoria
open VerificacionInstantanea

namespace CasosDesempleo

private def apuntaADerogacion (documento articulo fragmento destino : String) : Bool :=
  remisionVerificada documento articulo fragmento documento destino .marcaDeDerogacion

/-- Art. 119(d), Ley 24.013, apunta al art. 12 de esa ley, marcado derogado. -/
theorem desempleo119ApuntaAl12Derogado :
    apuntaADerogacion "412" "119" "artículo 12 de esta ley" "12" = true := by native_decide

/-- Art. 191 de la LCT: una cita singular y una cita con dos destinos derogados. -/
theorem articulo191ApuntaADerogaciones :
    (apuntaADerogacion "25552" "191" "artículo 174 de esta ley" "174" &&
      apuntaADerogacion "25552" "191" "artículos 175 y 176 de esta ley" "175" &&
      apuntaADerogacion "25552" "191" "artículos 175 y 176 de esta ley" "176") = true := by native_decide

/-- Los arts. 85, 97 y 108 conservan citas a varias disposiciones derogadas en 1998. -/
theorem modalidadesDeEmpleoApuntanADerogaciones :
    (apuntaADerogacion "412" "85" "artículo 46 de esta ley" "46" &&
      apuntaADerogacion "412" "97" "artículo 34 de la presente ley" "34" &&
      ["43", "44", "45", "46"].all
        (apuntaADerogacion "412" "108" "artículos 43 a 46 de esta ley")) = true := by native_decide

end CasosDesempleo
