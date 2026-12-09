import Lean

namespace Auditoria

/-- Ruta canónica dentro de un texto: zona, artículo y, si se indexaron, subdivisiones. -/
abbrev Coordenada := List String

structure Fuente where
  localizador : String
  version : String
  sha256 : String
  deriving Repr, Lean.FromJson, Lean.ToJson

structure Ubicacion where
  ruta : Coordenada
  marcaDerogacion : Bool
  parrafos : Array (Nat × String)
  deriving Repr, Lean.FromJson, Lean.ToJson

structure Documento where
  id : String
  alias : List String
  fuente : Option Fuente
  ubicaciones : Array Ubicacion
  deriving Repr, Lean.FromJson, Lean.ToJson

inductive Identificador where
  | id : String → Identificador
  | alias : String → Identificador
  deriving Repr, Lean.FromJson, Lean.ToJson

structure Referencia where
  idOrigen : String
  posicionOrigen : Nat
  parrafoOrigen : Nat
  inicio : Nat
  fragmento : String
  identificador : Identificador
  destino : Coordenada
  deriving Repr, Lean.FromJson, Lean.ToJson

structure Instantanea where
  formato : Nat
  corte : String
  fuentes : Array Fuente
  documentos : Array Documento
  referencias : Array Referencia
  deriving Lean.FromJson

def leerInstantanea (texto : String) : Except String Instantanea :=
  Lean.Json.parse texto >>= Lean.fromJson?

inductive Estado where
  | fueraDelCorpus
  | documentoAmbiguo
  | textoNoIndexado
  | ubicacionNoIndexada
  | ubicacionAmbigua
  | marcaDeDerogacion
  | autorreferencia
  | destinoIndexado
  deriving BEq, DecidableEq, Repr

def Estado.etiqueta : Estado → String
  | .fueraDelCorpus => "documento fuera del catálogo"
  | .documentoAmbiguo => "identificador de documento ambiguo"
  | .textoNoIndexado => "documento catalogado sin texto indexado"
  | .ubicacionNoIndexada => "coordenada no indexada en el texto"
  | .ubicacionAmbigua => "coordenada ambigua en el texto"
  | .marcaDeDerogacion => "destino con marca de derogación"
  | .autorreferencia => "autorreferencia"
  | .destinoIndexado => "destino indexado"

structure DocumentoIndexado where
  documento : Documento
  rutas : Lean.HashMap Coordenada (List Ubicacion)

structure Indice where
  porId : Lean.HashMap String (List DocumentoIndexado)
  porAlias : Lean.HashMap String (List DocumentoIndexado)

private def agregar [BEq α] [Hashable α] (mapa : Lean.HashMap α (List β))
    (clave : α) (valor : β) : Lean.HashMap α (List β) :=
  mapa.insert clave (valor :: mapa.findD clave [])

def crearIndice (documentos : Array Documento) : Indice :=
  documentos.foldl (init := ⟨{}, {}⟩) fun indice documento =>
    let rutas := documento.ubicaciones.foldl (init := {}) fun mapa ubicacion =>
      agregar mapa ubicacion.ruta ubicacion
    let entrada : DocumentoIndexado := ⟨documento, rutas⟩
    ⟨agregar indice.porId documento.id entrada,
      documento.alias.foldl (fun mapa clave => agregar mapa clave entrada) indice.porAlias⟩

def candidatos (indice : Indice) : Identificador → List DocumentoIndexado
  | .id id => indice.porId.findD id []
  | .alias alias => indice.porAlias.findD alias []

def origen? (indice : Indice) (r : Referencia) : Option (Fuente × Ubicacion) := do
  let [entrada] := candidatos indice (.id r.idOrigen) | none
  let fuente ← entrada.documento.fuente
  let ubicacion ← entrada.documento.ubicaciones[r.posicionOrigen]?
  some (fuente, ubicacion)

def esOrigenValido (indice : Indice) (r : Referencia) : Bool :=
  match origen? indice r with
  | none => false
  | some (_, u) =>
    match u.parrafos.find? (fun p => p.1 == r.parrafoOrigen) with
    | none => false
    | some (_, texto) =>
      !r.fragmento.isEmpty &&
      (texto.drop r.inicio).take r.fragmento.length == r.fragmento &&
      !r.destino.isEmpty && r.destino.all (fun parte => !parte.isEmpty)

def sha256Valido (valor : String) : Bool :=
  valor.length == 64 && valor.toList.all (fun c =>
    c.isDigit || ('a' ≤ c && c ≤ 'f'))

def fuenteValida (f : Fuente) : Bool :=
  !f.localizador.isEmpty && !f.version.isEmpty && sha256Valido f.sha256

private def clavesUnicas [BEq α] [Hashable α] (claves : List α) : Bool :=
  let vistos := claves.foldl (fun mapa clave => mapa.insert clave true) (Lean.mkHashMap)
  vistos.size == claves.length

def documentoValido (d : Documento) : Bool :=
  !d.id.isEmpty && clavesUnicas d.alias && d.alias.all (fun a => !a.isEmpty) &&
  match d.fuente with
  | none => d.ubicaciones.isEmpty
  | some f => fuenteValida f && d.ubicaciones.all (fun u =>
    !u.ruta.isEmpty && u.ruta.all (fun parte => !parte.isEmpty) &&
    clavesUnicas (u.parrafos.toList.map Prod.fst))

def documentosValidos (documentos : Array Documento) : Bool :=
  clavesUnicas (documentos.toList.map Documento.id) && documentos.all documentoValido

def clasificarUbicacion (mismaRuta : Bool) : List Ubicacion → Estado
  | [] => .ubicacionNoIndexada
  | [u] =>
    if u.marcaDerogacion then .marcaDeDerogacion
    else if mismaRuta then .autorreferencia
    else .destinoIndexado
  | _ => .ubicacionAmbigua

def clasificarCandidatos (indice : Indice) (r : Referencia) :
    List DocumentoIndexado → Estado
  | [] => .fueraDelCorpus
  | [entrada] =>
    match entrada.documento.fuente with
    | none => .textoNoIndexado
    | some _ =>
      let mismaRuta := match origen? indice r with
        | some (_, u) => entrada.documento.id == r.idOrigen && u.ruta == r.destino
        | none => false
      clasificarUbicacion mismaRuta (entrada.rutas.findD r.destino [])
  | _ => .documentoAmbiguo

def clasificar (indice : Indice) (r : Referencia) : Estado :=
  clasificarCandidatos indice r (candidatos indice r.identificador)

/-- Comprueba la evidencia exigida para el resultado de cada remisión. -/
def estadoJustificado (indice : Indice) (r : Referencia) (estado : Estado) : Bool :=
  let documentos := candidatos indice r.identificador
  let ubicaciones := documentos.bind (fun d => d.rutas.findD r.destino [])
  let fuentes := documentos.filter (fun d => d.documento.fuente.isSome)
  let hayMarca := ubicaciones.any Ubicacion.marcaDerogacion
  let coincideOrigen := documentos.any (fun d => d.documento.id == r.idOrigen) &&
    (origen? indice r).any (fun (_, u) => u.ruta == r.destino)
  match estado with
  | .fueraDelCorpus => documentos.isEmpty
  | .documentoAmbiguo => documentos.length > 1
  | .textoNoIndexado => documentos.length == 1 && fuentes.isEmpty
  | .ubicacionNoIndexada => documentos.length == 1 && fuentes.length == 1 && ubicaciones.isEmpty
  | .ubicacionAmbigua => documentos.length == 1 && fuentes.length == 1 && ubicaciones.length > 1
  | .marcaDeDerogacion => documentos.length == 1 && fuentes.length == 1 &&
      ubicaciones.length == 1 && hayMarca
  | .autorreferencia => documentos.length == 1 && fuentes.length == 1 &&
      ubicaciones.length == 1 && !hayMarca && coincideOrigen
  | .destinoIndexado => documentos.length == 1 && fuentes.length == 1 &&
      ubicaciones.length == 1 && !hayMarca && !coincideOrigen

theorem candidatoAusenteQuedaFueraDelCorpus (indice : Indice) (r : Referencia) :
    clasificarCandidatos indice r [] = .fueraDelCorpus := rfl

theorem identificadorAmbiguoConservaCandidatos (indice : Indice) (r : Referencia)
    (d e : DocumentoIndexado) (resto : List DocumentoIndexado) :
    clasificarCandidatos indice r (d :: e :: resto) = .documentoAmbiguo := rfl

theorem duplicadosSeConservan (iguales : Bool) (u v : Ubicacion) (resto : List Ubicacion) :
    clasificarUbicacion iguales (u :: v :: resto) = .ubicacionAmbigua := rfl

theorem marcaTienePrioridad (iguales : Bool) (u : Ubicacion)
    (marca : u.marcaDerogacion = true) :
    clasificarUbicacion iguales [u] = .marcaDeDerogacion := by
  simp [clasificarUbicacion, marca]

theorem destinoIndexadoExigeUbicacionUnica (iguales : Bool) (ubicaciones : List Ubicacion)
    (estado : clasificarUbicacion iguales ubicaciones = .destinoIndexado) :
    ∃ u, ubicaciones = [u] ∧ u.marcaDerogacion = false ∧ iguales = false := by
  cases ubicaciones with
  | nil => cases estado
  | cons u resto =>
    cases resto with
    | nil =>
      cases h : u.marcaDerogacion <;> cases iguales <;>
        simp [clasificarUbicacion, h] at estado ⊢
    | cons v resto => cases estado

private def delimitar (campo : String) : String :=
  "\"" ++ campo.replace "\"" "\"\"" ++ "\""

private def filaCsv (campos : List String) : String :=
  String.intercalate "," (campos.map delimitar) ++ "\n"

def informar (ruta : System.FilePath) (indice : Indice) (referencias : Array Referencia) :
    IO Unit := do
  IO.FS.withFile ruta .write fun archivo => do
    archivo.putStr (filaCsv ["estado", "documento_origen", "ruta_origen", "fuente_origen",
      "version_origen", "posicion_origen", "parrafo_origen", "inicio", "fragmento", "ruta_destino",
      "identificador_destino", "documentos_candidatos", "fuente_destino", "version_destino"])
    let mut conteos : Lean.HashMap String Nat := {}
    for r in referencias do
      let posibles := candidatos indice r.identificador
      let estado := (clasificarCandidatos indice r posibles).etiqueta
      let (fuenteOrigen, ubicacion) ← match origen? indice r with
        | some datos => pure datos
        | none => throw (IO.userError ("origen inválido en " ++ r.idOrigen))
      let fuenteDestino := match posibles with
        | [d] => d.documento.fuente
        | _ => none
      let clave := match r.identificador with
        | .id id => id
        | .alias alias => alias
      archivo.putStr (filaCsv [estado, r.idOrigen, String.intercalate " / " ubicacion.ruta,
        fuenteOrigen.localizador, fuenteOrigen.version, toString r.posicionOrigen,
        toString r.parrafoOrigen, toString r.inicio, r.fragmento,
        String.intercalate " / " r.destino, clave,
        String.intercalate " | " (posibles.reverse.map (fun d => d.documento.id)),
        (fuenteDestino.map Fuente.localizador).getD "", (fuenteDestino.map Fuente.version).getD ""])
      conteos := conteos.insert estado (conteos.findD estado 0 + 1)
    for estado in [Estado.fueraDelCorpus, .documentoAmbiguo, .textoNoIndexado,
        .ubicacionNoIndexada, .ubicacionAmbigua, .marcaDeDerogacion, .autorreferencia,
        .destinoIndexado] do
      IO.println (estado.etiqueta ++ ": " ++ toString (conteos.findD estado.etiqueta 0))

end Auditoria
