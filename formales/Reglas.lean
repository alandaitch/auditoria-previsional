import Lean

/-
Comparaciones finitas de reglas transcritas. El objeto, la unidad y el grupo
son datos de interpretación revisables, al igual que las fechas de efecto.
-/

namespace Auditoria.Reglas

inductive Operador where
  | menor | aLoSumo | desde | mayor
  deriving Repr, BEq, Lean.FromJson

structure ReglaUmbral where
  fuente : String
  objeto : String
  grupo : String
  unidad : String
  desdeFecha : Nat
  hastaExclusiva : Option Nat
  operador : Operador
  valor : Nat
  deriving Repr, Lean.FromJson

def reglaAplicable (regla : ReglaUmbral) (fecha : Nat) : Bool :=
  regla.desdeFecha ≤ fecha && (regla.hastaExclusiva.all fun hasta => fecha < hasta)

def cumple (regla : ReglaUmbral) (valor : Nat) : Bool :=
  match regla.operador with
  | .menor => valor < regla.valor
  | .aLoSumo => valor ≤ regla.valor
  | .desde => regla.valor ≤ valor
  | .mayor => regla.valor < valor

/-- Devuelve un caso distinto únicamente para el mismo objeto, grupo, unidad y fecha. -/
def discrepan (a b : ReglaUmbral) (fecha valor : Nat) : Bool :=
  a.objeto == b.objeto && a.grupo == b.grupo && a.unidad == b.unidad &&
  reglaAplicable a fecha && reglaAplicable b fecha && cumple a valor != cumple b valor

def testigos (a b : ReglaUmbral) (fecha : Nat) : List Nat :=
  ([a.valor, a.valor + 1, b.valor, b.valor + 1].eraseDups).filter (discrepan a b fecha)

/-- Prueba independiente de un sector: un grupo distinto queda fuera de comparación. -/
theorem noComparaGruposDistintos (a b : ReglaUmbral) (fecha valor : Nat)
    (h : (a.grupo == b.grupo) = false) : discrepan a b fecha valor = false := by
  unfold discrepan
  rw [h]
  simp

structure Comparacion where
  id : String
  fecha : Nat
  norma : ReglaUmbral
  guia : ReglaUmbral
  ejemplos : List Nat
  alcance : String
  deriving Lean.FromJson

def comparaciones : Except String (List Comparacion) :=
  Lean.Json.parse (include_str "reglas.json") >>= Lean.fromJson?

/-- Comprueba que todos los ejemplos producen las respuestas opuestas declaradas. -/
def comparacionValida (caso : Comparacion) : Bool :=
  !caso.id.isEmpty && !caso.alcance.isEmpty && !caso.norma.fuente.isEmpty && !caso.guia.fuente.isEmpty &&
  caso.norma.fuente != caso.guia.fuente && !caso.ejemplos.isEmpty &&
  caso.ejemplos.all (discrepan caso.norma caso.guia caso.fecha)

theorem losEjemplosIngresadosDiscrepan :
    (match comparaciones with
      | .error _ => false
      | .ok casos =>
        let ids := casos.map Comparacion.id
        !ids.isEmpty && ids.eraseDups == ids && casos.all comparacionValida) = true := by native_decide

#eval comparaciones.map (fun casos => casos.map (fun c => (c.id, c.ejemplos)))

end Auditoria.Reglas
