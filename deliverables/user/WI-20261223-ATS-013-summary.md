# WI-20261223-ATS-013 | Historical package reproduction

The local 12c1 rehearsal now reproduces the original WI046 ZIP byte for byte. The packer uses the verified historical helper from that ZIP. The current sales migration remains separate and unchanged. The archive provides no evidence of current migration readiness.

Git clean filters preserved all six selected inputs, including the two SQL files with significant line endings. Thirty offline tests passed. No new checkout, database projection, deployment or commercial action was performed.

See [verification and limitations](../agent/WI-20261223-ATS-013-evidence-pack.md).
