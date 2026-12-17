# Review note for Kayode Elekula

Kayode — this note accompanies the executable cases in this directory,
contributed for your proposed operation-level relationship semantics
and written to be implementation-neutral: any evaluator implementing
your stated rules should reach the same findings on these inputs.

What the cases test is the separation your proposal draws. The
original operation, its confirmed outcome, and a subsequent authorized
task are held constant; only the relationship evidence varies. On that
base, the relationship finding is `retry-of` with a valid authorized
retry-of assertion, `independent-of` with a valid independence
assertion, and Unknown when the assertion is absent, expired,
undisclosed, unresolvable after participant replacement, from an
unauthorized source, integrity-failing, mis-scoped, mis-referenced,
reversed, retracted, or in conflict with an equally authoritative
assertion of the other type. A verified relationship does not recover
an unavailable or unauthorized outcome, and a recovered outcome does
not establish a relationship.

The evidence-removal pair is the result I would draw your attention
to: two histories with different intended relationships are
byte-identical to a verifier once the assertions are removed, and
Unknown in both — which is the executable form of your point that an
absent retry assertion does not establish independence, and that the
relationship cannot be read off dialog lineage, shared identifiers,
or outcome status.

Three expectations are my experimental assumptions, flagged in
SEMANTICS.md, and I would value your view on them: expired/undisclosed/
unresolvable assertions yielding Unknown rather than a distinct stale
state; duplicate equivalent assertions not counting as a conflict; and
a source's retraction superseding its own assertion.

— Arjun Garg
