# ADR0018: Learned literal-evidence features for an isolated scorer

- Status: Accepted for prospective research, not model acceptance.
- Date: 28 December 2026.
- Work: ai#72 / ai-game#154 and ai#93; Feature site#2606 / Story site#2614.
- Related: ADR0014/0015 research and state boundaries; TDR0035.
- Inherited harmony.actor.services.enabled; all four actor flags remain off.

## Context

Best complete public development remains literal mentions6,000:2,903exact/97wrongACT,
no withheld/late/errors. Wrong-action field errors overlap:32strength,36forbidden,
25resource and8target. Whole-token evidence already distinguishes1from10andlight
fromlightning, but a token-only scorer still confuses them. Field-head capacity
controls end at2,770exact/195wrongACT/35withheld and remain rejected. Literal metadata
in the prompt has not established reliable copying or role binding.

## Decision

Permit one explicitly declared model-input experiment that supplies untrusted,
deterministic literal-evidence features to the learned shared MLP, alongside each
original query representation. Derive them only from the original request and
character-visible vocabulary/supplied choices. Fixed host field-type metadata
limits this feature channel to resource,forbidden,strength,target; all other queries
receive zero features and still receive their ordinary learned scores. Every choice
is retained and scored. Features never mask/select/repair an answer or grant authority.

Features describe whole-literal presence/count/positions/length/specificity and the
fraction of literal identifier word parts present. Word-part overlap is not an
alias, recognised intent, identity confirmation or permission. Semantic scope,
negation, action selection and nonliteral interpretation remain model decisions
from the complete original context. No player phrase, bell or outcome-specific rule.
No gold, expected intent, partition, IDs, outcomes, scores or confidence may inform
feature derivation. No-match candidates retain ordinary neural scoring.

Widen the fresh original head input by seven zero columns, preserving its existing
896input columns, biases/final layer and all backbone/LoRA initialisation. No failed
weights are reused and no extra random draw is introduced by widening. This is an
explicit architecture/input intervention; no fixed-width numerical equivalence is
claimed. Keep one backbone call, grouped loss, all optimizer settings and every
original packet/gold/choice. All feature construction/validation/hashing and scoring
stay inside the original request timer.

Bind feature policy/eligible field IDs/order/dtype, input903/head128geometry,
initialisation and60parameter/120moment/181state contract to source/config/profile.
Reject malformed, altered, nonfinite, out-of-range or misbound metadata before
inference. Recompute runtime evidence from the digest-bound original packet.
Training uses the same extractor and binds feature inputs into encoding identities.

## Consequences and gates

Feature presence is untrusted model input, never recognition promotion or game
knowledge. Independent action authority, available-action/character-knowledge bounds,
90%complete-binding confidence/full250ms/all accuracy gates remain unchanged.
Require tests first, actual combinedLCOV/every changed executable, exact sourceCI,
full CPU token/feature audits and a separate real continuation proof before training.
Old profiles/factories/source trees/artifacts remain unchanged. No package API change,
provider/voice/world action, private-bank prediction, confidence fitting, model
promotion, merge, publication or rollout.
