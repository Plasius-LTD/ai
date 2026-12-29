# MLX random-state compatibility correction

Task ai#93 / Feature site#2606 / Story site#2614 / TDR0018. All actor flags off;
90%confidence/full250ms/all accuracy and strict resource guards unchanged.

Source01c6754 passed[CI52293862967](https://github.com/Plasius-LTD/ai/actions/runs/52293862967)
and all CodeQL/integrity checks before the first real compatibility attempt.
Its original50-update control completed with one observed forward per update,
full checkpoint and successful strict source/owned cleanup. Part25 built its
model, then failed the new loop's `type(random.state) is list` assumption before
any training update. It did not reach restoration. The compatibility campaign
stopped without retries; no candidate, interpretation evaluation or promotion.

CPU-only introspection of installed mlx0.33.0 reports an iterable `_RandomState`,
length1, uint32[2], with no item assignment. The pinned upstream
[sentinel implementation](https://github.com/ml-explore/mlx/blob/v0.33.0/python/src/random.cpp)
confirms that representation. This is an adapter error, not evidence of faulty
MLX maths or an explanation for the144semantic errors.

The corrected adapter reads the actual current training-thread key by iteration.
It validates one uint32[2] key and two bounded integer words. Public
`random.seed((high<<32)|low)` restores these exact current-key bits:
[upstream key construction](https://github.com/ml-explore/mlx/blob/v0.33.0/mlx/random.cpp)
splits the integer back into the same two words. Verify the resulting actual key
before proceeding. Never use initial seed17, approximate state, slice assignment,
private setters, module attribute shadowing or altered training arithmetic.

Requirements-first CPU regression reproduces the nonmutable-sentinel failure,
then verifies zero/high/max words, invalid words/dtypes/structure and rejected
failed restoration, plus the existing MLX bridge and cleanup tests. This remains
a CPU contract test; real original50-versus25+restore+25 parity must run fresh
under a new complete source identity after full source/coverage/CI validation.
All50losses/batches, final weights, moments and perturbed-then-restored PRNG must
match. Prior failed source and every artifact stay immutable.

Preserved first-attempt evidence root: semantic-intent-ai/output/semantic-durable-rate-v1.
- Outer study SHA:44467733fa68e6a76e46f9dc53a2b4fc920bd60df9bb06a6fb65206001aa1a7a
- Original50weights SHA:b9bcaaa6b046eff03ed70c4feec05f608d444b97db8f8c9a06530c5586c406ff
- Original snapshot manifest SHA:81494569dc7197e0e5e8414ec3b051a6d7093c8279438e538a5ced7d9cd8df15
- Failed-attempt evidence SHA:ae2003748a26118b92a29dc13e0cd63608de1b9b0e82cb7951522b62a1ae4d01(33files)

No exact compatibility or semantic-quality success is claimed for this attempt.

Corrected source validation:229TypeScript+127semantic+7resource CPU tests pass;
lint, public/research types, dual build, package policy and runtime dependency
audit pass. Actual combinedLCOV:3,812/4,012lines(95.01%),2,051/2,447branches
(83.82%),547/579functions(94.47%). Every changed executable is present. Exact
post-push CI and fresh real parity remain mandatory before candidate use.
