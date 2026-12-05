# 0007 — Conversione delle coordinate

Stato: accettato (verifica in gioco pendente) · Data: 2026-12-01

## Contesto
Blender è Z-up con matrici column-vector; KN5 è Y-up con matrici DirectX row-vector. Dettagli in
[coordinate-conversion.md](../coordinate-conversion.md).

## Opzioni
1. `(x, z, −y)`, rotazione propria (moppius, KinG).
2. `(x, z, y)` con inversione del winding (cambio di mano).
3. Rotazione aggiuntiva sulla radice (I-Rinka: "forward axis").

## Decisione
Opzione 1 per punti, normali e tangenti; matrice `Aᵀ` con `A = C·M·C⁻¹`; UV `(u, 1−v)`.
Gerarchia appiattita nell'MVP (vertici in spazio mondo AC, helper figli della radice).
Helper: convenzione H-ORIENT (+Y locale in Blender = senso di marcia).

## Motivazione
Concorde con tutte le implementazioni esaminate; conserva la mano, quindi niente riordino dei triangoli;
appiattire elimina un'incognita (matrici dei nodi intermedi) dal primo test in gioco.

## Conseguenze
- Scala negativa: inversione esplicita del winding con avviso.
- Le relazioni di parentela non sono visibili nel KN5 (accettato nell'MVP).

## Questioni aperte
- Orientamento degli helper (checklist, passo 6).
- `1−v` contro `−v` sotto CLAMP.
