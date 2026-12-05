# Conversione delle coordinate Blender → Assetto Corsa

Implementazione: `src/ac_track_exporter/core/coords.py`. Test: `tests/unit/test_coords.py`.
Decisione: [ADR 0007](decisions/0007-coordinate-conversion.md).

## 1. Sistemi di riferimento

| | Blender | KN5 / Assetto Corsa |
|---|---|---|
| Unità | 1 BU (con `unit_settings.scale_length = 1` e sistema metrico, 1 BU = 1 m) | metri |
| Alto | +Z | +Y |
| Mano | destrorso | destrorso (SEM: volumi con segno positivo su mesh chiuse) |
| Convenzione matrici | column-vector, `p' = M·p`, traslazione nell'ultima colonna | row-vector DirectX, `p' = p·M`, traslazione in `M41..M43` |
| Origine UV | in basso a sinistra | in alto a sinistra |

## 2. Punti e direzioni

```
C: (bx, by, bz) → (bx, bz, −by)
```

Equivale a una rotazione di −90° attorno a X. È una rotazione propria (det = +1), quindi:

- la mano si conserva (test `test_basis_change_preserves_handedness`);
- l'ordine dei vertici dei triangoli non va invertito;
- le normali si convertono con la stessa formula.

Le tre implementazioni esaminate (MOP, KIN e, nella direzione opposta, SEM) usano questa
stessa conversione o la sua inversa. Certezza: **C** sulla formula, **P** sul risultato in
gioco (manca solo la verifica visiva).

Le normali passano prima per l'inversa trasposta della 3×3 di `matrix_world`
(corretta con scala non uniforme), poi per `C`, e vengono rinormalizzate. Le
tangenti usano la 3×3 diretta.

**Scala negativa** (specchiatura): `det(M) < 0` inverte l'orientamento dei triangoli.
`bake_mesh` inverte l'ordine dei vertici ed emette l'avviso `GEO_MIRRORED`
(test `test_mirrored_transform_reverses_winding`).

## 3. Matrici

Data `M` (Blender, 4×4 column-vector):

```
A = C · M · C⁻¹                 (stessa trasformazione, assi AC, column-vector)
KN5 bytes = Aᵀ scritta riga per riga = [A00 A10 A20 0, A01 A11 A21 0, A02 A12 A22 0, tx ty tz 1]
```

La traslazione finisce agli indici 12, 13, 14, come in ACT (`M41..M43`) e MOP
(`matrix[col][row]`). Matrici non affini o con valori non finiti vengono rifiutate.

Il test `test_matrix_consistent_with_vector_conversion` verifica che, per una matrice arbitraria,
`convert(M·p) == convert(p) · KN5(M)`.

## 4. UV

```
(u, v) → (u, 1 − v)
```

MOP usa `(u, −v)`, KIN usa `(u, 1 − v)`; SEM ricorda che DirectX e glTF condividono
l'origine in alto a sinistra. Con indirizzamento WRAP le due forme sono identiche.
Scegliamo `1 − v` perché mantiene le UV in [0,1] anche con CLAMP. Certezza: **P**;
la verifica visiva (texture non capovolta) è il passo 7 della checklist manuale.

## 5. Helper (AC_START, AC_PIT, AC_TIME, …)

Gli helper diventano nodi dummy con la matrice convertita. Resta da chiarire **quale asse locale
il gioco considera "avanti"**:

- Convenzione adottata **H-ORIENT** (ipotesi): in Blender, l'asse **+Y locale**
  dell'empty punta nel senso di marcia e **+Z locale** verso l'alto. Dopo la conversione
  in AC diventano −Z e +Y locali.
- Evidenza: KIN costruisce gli helper con `rotation_euler.z = atan2(−dx, dy)`,
  cioè +Y lungo il senso di marcia, e dichiara il circuito funzionante. Le guide
  comunitarie lette indirettamente sono coerenti, ma non sono state verificate di prima mano.
- Evidenza contraria possibile: SEM misura che i modelli **auto** hanno il davanti su +Z
  in AC. Se il gioco allineasse direttamente il frame dell'auto a quello dell'helper,
  l'auto partirebbe al contrario.
- Il validatore emette sempre il suggerimento `HELPER_ORIENTATION`.
- **Test decisivo**: passo 6 della checklist in gioco. Se l'auto appare girata di 180°,
  si cambia la convenzione in un solo punto (documentazione + scena demo) e si
  registra l'esito in un nuovo ADR.

Per l'MVP gli helper restano figli diretti della radice, quindi la trasformazione locale
coincide con quella di mondo. Una scala diversa da 1 genera l'avviso `HELPER_SCALED`.

## 6. Gerarchia

L'MVP **appiattisce**: ogni mesh viene trasformata in spazio mondo AC e collegata
alla radice con matrice identità. Così il risultato non dipende dall'interpretazione delle matrici
dei nodi intermedi, che per le mesh è ancora P. La preservazione della gerarchia è in [roadmap](roadmap.md).
