/-
Reformas sucesivas del artículo 4 de la Ley 22.317 (crédito fiscal para capacitación).
Cada constructor de `Parrafo` nombra un texto oficial. Las fuentes figuran en hallazgos.json.
El modelo aplica las reformas en orden y deja sin efecto la operación vetada.
Los teoremas comparan el texto que resulta del veto con el texto que publica ARCA.
-/

namespace Auditoria.Reformas

inductive Parrafo where
  -- Ley 22.317, BO 7/11/1980, art. 4, primer párrafo: asignación por el CONET y tope del art. 2.
  | asignacionCONET
  -- Ley 22.317, BO 7/11/1980, art. 4, segundo párrafo: entrega en 30 días y anticipos.
  | entregaTreintaDias
  -- Ley 24.938, art. 35: párrafo agregado sobre el cupo de la Secretaría PyME.
  | cupoSEPyME
  -- Ley 25.064, art. 38, cuarto párrafo: texto sustituto de 1998 y 1999.
  | sepyme1998y1999
  -- Ley 25.300, art. 43: párrafo agregado con el tope mipyme del 8 %.
  | topeMipyme8
  -- Ley 27.264, art. 36: texto del tope mipyme del 30 %.
  | topeMipyme30
  deriving DecidableEq, Repr

inductive Operacion where
  | agregar (p : Parrafo)
  | sustituirArticulo (ps : List Parrafo)
  -- El número de párrafo empieza en 1, como en las normas.
  | sustituirParrafo (n : Nat) (p : Parrafo)
  deriving Repr

structure Reforma where
  norma : String
  operacion : Operacion
  vetada : Bool := false
  deriving Repr

def reemplazar : List Parrafo → Nat → Parrafo → List Parrafo
  | [], _, _ => []
  | x :: resto, n, p =>
    if n == 1 then p :: resto
    else if n == 0 then x :: resto
    else x :: reemplazar resto (n - 1) p

def aplicar (texto : List Parrafo) (r : Reforma) : List Parrafo :=
  if r.vetada then texto
  else match r.operacion with
    | .agregar p => texto ++ [p]
    | .sustituirArticulo ps => ps
    | .sustituirParrafo n p => reemplazar texto n p

def original : List Parrafo := [.asignacionCONET, .entregaTreintaDias]

-- `respetarVeto` decide si se aplica el art. 5 del Decreto 1507/98.
def hasta2000 (respetarVeto : Bool) : List Reforma := [
  { norma := "Ley 24.938, art. 35", operacion := .agregar .cupoSEPyME },
  { norma := "Ley 25.064, art. 38, cuarto párrafo",
    operacion := .sustituirArticulo [.sepyme1998y1999], vetada := respetarVeto },
  { norma := "Ley 25.300, art. 43", operacion := .agregar .topeMipyme8 }]

def ley27264 : Reforma :=
  { norma := "Ley 27.264, art. 36", operacion := .sustituirParrafo 2 .topeMipyme30 }

def texto2000 (respetarVeto : Bool) : List Parrafo :=
  (hasta2000 respetarVeto).foldl aplicar original

def texto2016 (respetarVeto : Bool) : List Parrafo :=
  aplicar (texto2000 respetarVeto) ley27264

-- Texto del art. 4 que publica la Biblioteca de ARCA al corte.
def publicadoPorARCA : List Parrafo := [.sepyme1998y1999, .topeMipyme30]

-- El art. 2 (Ley 25.300, art. 42) llama excepción mipyme al segundo párrafo del art. 4.
def segundoParrafo (texto : List Parrafo) : Option Parrafo := texto.get? 1

-- Con el veto, el segundo párrafo de 2000 es la regla de entrega, no el tope mipyme.
theorem conVetoElSegundoParrafoEsLaEntrega :
    segundoParrafo (texto2000 true) = some .entregaTreintaDias := by decide

-- Sin el veto, el segundo párrafo de 2000 sí es el tope mipyme que nombra el art. 2.
theorem sinVetoElSegundoParrafoEsElTopeMipyme :
    segundoParrafo (texto2000 false) = some .topeMipyme8 := by decide

-- Con el veto, la Ley 27.264 reemplaza la entrega y deja los dos topes mipyme.
theorem conVetoQuedanDosTopesYSePierdeLaEntrega :
    texto2016 true = [.asignacionCONET, .topeMipyme30, .cupoSEPyME, .topeMipyme8] := by decide

-- El texto de ARCA coincide con el resultado que ignora el veto.
theorem arcaIgnoraElVeto : texto2016 false = publicadoPorARCA := by decide

-- El texto de ARCA difiere del resultado que respeta el veto.
theorem arcaDifiereDelTextoConVeto : texto2016 true ≠ publicadoPorARCA := by decide

end Auditoria.Reformas
