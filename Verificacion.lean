/-
Pruebas locales sobre datos transcritos y verificados en las fuentes del informe.
La extracción y la interpretación jurídica son premisas externas al verificador.
-/

namespace Previsional

/-- Una incorporación conserva las otras designaciones. -/
def designacionesRepetidas (vigentes incorporadas : List String) : List String :=
  incorporadas.filter (fun etiqueta => vigentes.contains etiqueta)

def incisosArticulo17 : List String := ["a", "b", "c", "d", "e", "f"]

def colisionProyectoOriginal : List String :=
  designacionesRepetidas incisosArticulo17 ["f"]

def colisionProyectoCorregido : List String :=
  designacionesRepetidas incisosArticulo17 ["g"]

/-- Proyecto 0746-D-2025, art. 1. El inciso f ya designa a la PEA. -/
theorem proyectoOriginalRepiteInciso : colisionProyectoOriginal = ["f"] := by decide

/-- Corrección local del identificador, manteniendo la PEA. -/
theorem proyectoCorregidoLiberaLaColision : colisionProyectoCorregido = [] := by decide

/-- El 30 bis sigue identificado así en Infoleg, aunque perdió su objeto principal. -/
theorem proyectoOriginalReutilizaNumeroHistorico :
    designacionesRepetidas ["30", "30 bis", "31"] ["30 bis", "30 ter", "30 quater",
      "30 quinquies", "30 sexies", "30 septies"] = ["30 bis"] := by decide

/-- D. 2091/1993, art. 1: se observaron estos párrafos del art. 27. -/
def textoObservadoArticulo27 : List Nat := [1, 2, 3, 4]

/-- Ley 24.241, arts. 29, 28(c) y 98(3), por número de párrafo de su origen. -/
def parrafosReferidos : List Nat := [1, 2, 2]

theorem remisionesDelArticulo27ApuntanATextoObservado :
    parrafosReferidos.filter (fun n => textoObservadoArticulo27.contains n) =
      parrafosReferidos := by decide

/-- Ley 24.476, art. 1 y art. 5. El art. 30 de la Ley 21.581 carece de incisos. -/
def incisosArticulo30Fonavi : List String := []

def incisosArticulo3FonaviOriginal : List String := ["a", "b", "c", "d", "e"]

theorem remisionFonaviOriginalYCorregida :
    incisosArticulo30Fonavi.contains "c" = false ∧
      incisosArticulo3FonaviOriginal.contains "c" = true := by decide

/-- Ley 24.241 art. 48(a) frente al texto de la ficha, con el mismo porcentaje. -/
theorem umbralInvalidezDifiereEnCasoLimite : (66 : Nat) ≥ 66 ∧ ¬ ((66 : Nat) > 66) := by decide

/-- Si se lee 80 % del monto de la PUAM, 80 % de 80 % da 64 % de la mínima. -/
theorem pisoPpvBajoLecturaEncadenada : 80 * 80 = 64 * 100 := by decide

#eval colisionProyectoOriginal
#eval colisionProyectoCorregido

end Previsional
