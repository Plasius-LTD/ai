# TDR0005: Pure intent entry qualification

1. Record the upstream packaging gap under Story2665 / Feature2606 and assign the
   active Task in the Project before source changes.
2. Derive a failing manifest/self-reference test for the absent focused entry.
3. Add the export map for the already built adaptive-intent module. Extract its
   existing rollout type/constants into a pure leaf and preserve the foundation
   reexports, fixing the independently failing strict browser type consumers.
   No new parser, recogniser, action executor, provider, key or model policy.
4. Build both module formats. Exercise actual focused ESM and CJS imports in fresh
   processes with UI/provider/Node-only imports prohibited. Compile strict focused
   ESM/CJS consumers without React types; inspect the actual pack file list.
5. Run existing tests with >=80% coverage in every metric, lint, types, public
   package isolation, build, package checks and dependency audit. Any changed
   executable must appear in LCOV. Keep all old package exports and tests.
6. Freeze/review/push and verify exact-head CI. Merge through normal branch
   protection; verify exact-main CI, then approved main `cd.yml` production/OIDC
   release and registry contents. Never publish from a local machine.
7. The consuming actor Task pins the released version, keeps its browser bundle
   regression intact and independently qualifies typed world admission. This
   packaging change proves no model quality, 30K throughput or250ms network SLO.

The inherited remote service flag remains disabled. This entry has no feature
evaluator or network activity; the owning host prevents new admission while
disabled and reconciles already-issued outcomes under existing authority.
