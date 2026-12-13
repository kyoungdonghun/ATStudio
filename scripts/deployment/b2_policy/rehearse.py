"""Run synthetic text/label binding against the original, verified local WI029 fixture."""
from __future__ import annotations

import hashlib
from pathlib import Path
import runpy
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bind
from test_bind import fixture

ROOT = Path(__file__).resolve().parents[3]
ORIGINAL = ROOT / "build/WI-20261213-ATS-029"
FOCUS = ROOT / "build/WI-20261213-ATS-039"


def patch(raw, old, new):
    if raw.count(old) != 1:
        raise RuntimeError("Source changed")
    return raw.replace(old, new)


def main():
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        raise RuntimeError("Use python -I -B -S")
    base = ORIGINAL / "run.py"
    if hashlib.sha256(base.read_bytes()).hexdigest() != "a1372f55f95ac07a236fdd3ba432d6e65161da72e948857cd969a874692708e2":
        raise RuntimeError("Unverified WI029")
    # This import checks original harness digests and both application releases.
    previous = runpy.run_path(str(base))
    if previous["ROOT"] != ROOT:
        raise RuntimeError("Wrong workspace")
    FOCUS.mkdir(exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="local-", dir=FOCUS))
    print(work.name, flush=True)
    x = fixture()
    m = bind.review(**x)
    env = bind.bind(**x, approved_digest=m["digest"])
    env.update({"EXPECT_" + k.upper(): v for k, v in m["versions"].items()})
    libs = work / "libsrc3"
    libs.mkdir()
    for name in ("SalesBrowserFixtureTest.java", "SyntheticAudioFixtures.java"):
        source = (ORIGINAL / "libsrc3" / name).read_text(encoding="utf-8")
        if name == "SalesBrowserFixtureTest.java":
            old = ''',"app.consent.policy.bind-at-signup=true",
    "app.consent.policy.terms-of-service-text=Local terms fixture","app.consent.policy.privacy-collection-and-use-text=Local privacy fixture",
    "app.consent.policy.marketing-text=Local marketing fixture"'''
            source = patch(source, old, "")
            source = patch(source, "prior.put(device,id);", """prior.put(device,id);
                    assertThat(jdbc.queryForObject("select count(*) from b2_trial_members where user_id=? and terms_version=? and privacy_version=?",
                        Long.class,id,System.getenv("EXPECT_TERMS"),System.getenv("EXPECT_PRIVACY"))).isOne();
                    if (device.equals("mobile")) {
                        assertThat(jdbc.queryForObject("select count(*) from user_consents where user_id=? and consent_type='MARKETING' and policy_version=?",
                            Long.class,id,System.getenv("EXPECT_MARKETING"))).isOne();
                    } else {
                        assertThat(jdbc.queryForObject("select count(*) from user_consents where user_id=? and consent_type='MARKETING'",Long.class,id)).isZero();
                    }""")
        (libs / name).write_text(source, encoding="utf-8", newline="\n")

    js = (ORIGINAL / "library3.cjs").read_text(encoding="utf-8")
    js = patch(js, '''      for (const [i, expected] of [
        "Local terms fixture",
        "Local privacy fixture",
        "Local marketing fixture",
      ].entries()) {''', '''      const caps = await page.evaluate(async () => (await (await fetch("/api/utils/public-capabilities")).json()).data.signupPolicies);
      const keys = ["terms","privacy","marketing"];
      for (const [i,key] of keys.entries()) {
        const expected = process.env["APP_CONSENT_POLICY_" + ["TERMS_OF_SERVICE","PRIVACY_COLLECTION_AND_USE","MARKETING"][i] + "_TEXT"];
        assert.ok(caps[key].text === expected);
        assert.equal(caps[key].version,process.env["EXPECT_" + key.toUpperCase()]);''')
    js = patch(js, '''assert.equal(await details.locator("p").innerText(), expected);''',
               '''assert.ok(await details.locator("p").textContent() === expected);
        assert.ok((await details.locator("summary").innerText()).includes(caps[key].version.split("@")[0]));''')
    js = patch(js, '''assert.equal(data.marketingAgreed, mobile);''',
               '''assert.equal(data.marketingAgreed, mobile);
        assert.equal(data.termsVersion, caps.terms.version);
        assert.equal(data.privacyVersion, caps.privacy.version);
        assert.equal(data.marketingVersion, mobile ? caps.marketing.version : undefined);''')
    js = patch(js, '''assert.equal(approval.request().postDataJSON().marketingAgreed,false);''',
               '''assert.equal(approval.request().postDataJSON().marketingAgreed,false);
      assert.equal(approval.request().postDataJSON().termsVersion,process.env.EXPECT_TERMS);
      assert.equal(approval.request().postDataJSON().privacyVersion,process.env.EXPECT_PRIVACY);''')
    (work / "library3.cjs").write_text(js, encoding="utf-8", newline="\n")

    # Use the already authenticated test execution function, preserving all its assertions.
    code = base.read_text(encoding="utf-8")
    code = code[code.index("def execute(mode):"):code.index("assert sha(HERE/'SHA256SUMS')")]
    code = patch(code, "build/WI-20261213-ATS-029/libsrc3", libs.relative_to(ROOT).as_posix())
    code = patch(code, "    if mode=='swapped':", "    env.update(policy_env)\n    if mode=='swapped':")
    ns = dict(previous, HERE=work, policy_env=env)
    exec(compile(code, "synthetic_policy_journey", "exec"), ns)
    ns["execute"]("normal")


if __name__ == "__main__":
    main()
