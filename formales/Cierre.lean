import Instantanea

open Auditoria

namespace Cierre

/-- Una cita pendiente en la corrida de partida que la etapa de cierre declara resuelta. -/
structure CitaCerrada where
  clave : String
  idOrigen : String
  posicionOrigen : Nat
  parrafoOrigen : Nat
  inicio : Nat
  fragmento : String
  destino : Coordenada
  documento : String
  -- Ficha donde se verifica la ruta cuando la norma citada remite el artículo a otro texto.
  documentoTexto : Option String := none
  rutaVerificada : Coordenada
  estado : String
  -- Verdadero si el cierre prueba que el artículo citado no existe en el texto oficial consultado.
  ausente : Bool
  deriving Lean.FromJson

def cierre : Except String (Array CitaCerrada) :=
  Lean.Json.parse (include_str "cierre.json") >>= Lean.fromJson?

/-- La cita conserva su origen, llega a la ficha declarada con el estado declarado
y la ruta verificada aparece una sola vez en un texto indexado. En una remisión,
la ruta se verifica en la ficha del texto al que remite la norma citada. -/
def citaCerrada (d : Instantanea) (indice : Indice) (c : CitaCerrada) : Bool :=
  d.referencias.any (fun r =>
    r.idOrigen == c.idOrigen && r.posicionOrigen == c.posicionOrigen &&
    r.parrafoOrigen == c.parrafoOrigen && r.inicio == c.inicio &&
    r.fragmento == c.fragmento && r.destino == c.destino &&
    esOrigenValido indice r &&
    (candidatos indice r.identificador).map (fun e => e.documento.id) == [c.documento] &&
    (clasificar indice r).etiqueta == c.estado) &&
  match candidatos indice (.id (c.documentoTexto.getD c.documento)) with
  | [e] => e.documento.fuente.isSome &&
      (if c.ausente then (e.rutas.findD c.destino []).isEmpty
       else (e.rutas.findD c.rutaVerificada []).length == 1)
  | _ => false

/-- Todas las citas declaradas cerradas cumplen la condición sobre la misma instantánea. -/
theorem citasCerradasVerificadas :
    (match VerificacionInstantanea.datos, cierre with
      | .ok d, .ok citas =>
        let indice := crearIndice d.documentos
        !citas.isEmpty && citas.all (citaCerrada d indice)
      | _, _ => false) = true := by
  native_decide

end Cierre
