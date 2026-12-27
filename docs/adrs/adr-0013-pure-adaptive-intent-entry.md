# ADR0013: Pure adaptive intent entry

Status: Implemented for Task89; CI/release qualification pending. Parent
Story2665 / Feature2606 / Epic2602. Inherit
`harmony.actor.services.enabled`, evaluated by the host and default-disabled.

Portable actor consumers need the existing typed intent contracts, strict parsers
and pure assessment helpers without loading server provider or UI modules. The
legacy root barrel reexports provider implementations containing Node imports;
browser bundling fails before unused exports can be discarded.

Expose `@plasius/ai/adaptive-intent` directly from the existing adaptive-intent
barrel. Match its built ESM, CommonJS and declaration paths. Preserve the root,
focused text client and every existing API. Reuse the same implementation and
wire versions; do not copy validators, alias Node builtins, relax types or stub
providers in consumers. No runtime dependency or provider call is added.

The requirements-first strict focused type consumers also reveal an indirect
Buffer dependency: the adaptive rollout type imports the foundation barrel,
which imports provider capability types. Move the existing rollout evaluator and
fallback constants/types and `AIRolloutControl` unchanged into a pure leaf.
Reexport them from foundation to preserve the root API; import the leaf type from
the adaptive contract. This removes that declaration dependency without adding
dummy Node/UI declarations, `skipLibCheck` or duplicate policy types.

Qualification uses actual package self-references in fresh ESM/CJS processes,
rejects provider/UI/Node-only runtime imports, compiles strict focused consumers
without UI types and verifies packed entry files. Run all existing tests and
coverage, lint/types/build and public-package checks. Approved exact-main CI/CD
and registry readback precede downstream consumption. Keep confidence, original
deadline, raw accuracy and independent evidence gates unchanged. Publication does
not activate services or grant any world permission.
