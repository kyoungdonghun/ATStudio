"""Build the unarmed WI036 worker from the exact, preserved WI031 ZIP."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import stat
from zipfile import ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
BUILD = HERE.parents[3] / "build"
SOURCE = BUILD / "WI-20261212-ATS-031/b2-daily.zip"
ORIGINAL = "4e85baae1a2bb4514bae14b449ce04f913b3986e8440e51611f5469004be472b"
ORIGINAL_CUSTODY = "280c5c0e14b523f6ad3a140b0d5467339ff3a6374479a22b2c1bea25a4e33eb1"
OUTPUT = BUILD / "WI-20261212-ATS-036/b2-daily.zip"


def sha(data: bytes) -> str:
    return sha256(data).hexdigest()


def checked(path: Path, directory: bool = False) -> None:
    info = path.lstat()
    if (getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or not (stat.S_ISDIR(info.st_mode) if directory else
                    stat.S_ISREG(info.st_mode) and info.st_nlink == 1)):
        raise ValueError("UNSAFE_PATH")


def once(text: str, old: str, new: str) -> str:
    if text.count(old) != 1:
        raise ValueError("WI031_DRIFT")
    return text.replace(old, new)


def replace_block(text: str, begin: str, end: str, new: str) -> str:
    start = text.index(begin)
    stop = text.index(end, start) if end else len(text)
    return once(text, text[start:stop], new)


def transform(files: dict[str, str]) -> None:
    """Change the four admission paths. Keep the original dispatcher and native hooks."""
    files["b1_cutover.py"] = (HERE / "b1_cutover.py").read_text(encoding="utf-8")
    job = once(files["b2_job.py"], "import b2_checks as checks",
               "import b1_cutover as cutover\nimport b2_checks as checks")
    job = replace_block(job, '    original = baseline["original_snapshots"]',
                        '    require(config["release_root"]',
                        '    require(digest(encoded(baseline)) == refs["storage-baseline.json"],'
                        ' "B1_BASELINE_BYTES")\n'
                        '    cutover.approved(baseline, a, config["repository_id"])\n')
    job = once(job, "    last = rt.read_json(prior)", "    last = receipt._obj(prior)")
    job = once(job, "        _, observation = observe(config, folder, baseline, held)",
               '''        listing, observation = observe(config, folder, baseline, held)
    completed = baseline["completed_snapshots"]
    require(cutover.inventory(config["b2_baseline"], baseline, listing["snapshots"])
            == observation["recovery_snapshot_id"], "B2_RECOVERY_TIP")
    cutover.retained(config, folder, observation["evidence"], completed, receipt._obj)''')
    job = once(job, "    checks.check_witness(c)\n    try:",
               '''    checks.check_witness(c)
    require(receipt.guard(config, policy, day) == completed, "B2_PREDECESSOR_CHANGED")
    try:''')
    files["b2_job.py"] = job
    files["b2_observe.py"] = replace_block(
        files["b2_observe.py"], "def inventory(", "def mode_properties(",
        "from b1_cutover import inventory\n\n\n")
    checks = once(files["b2_checks.py"], '"predecessor_sha256", "trial_ledger", "egress"}',
                  '''"predecessor_sha256", "trial_ledger", "egress",
                       "historical_observed_at", "historical_sha256", "b1_result_sha256"}''')
    checks = once(checks, '"openssl_sha256", "predecessor_sha256"):',
                  '''"openssl_sha256", "predecessor_sha256",
                "historical_sha256", "b1_result_sha256"):''')
    checks = once(checks, '6 if match[1] == "20261212"', '8 if match[1] == "20261212"')
    checks = once(checks, '31 if match[3] == "20261212"', '39 if match[3] == "20261212"')
    files["b2_checks.py"] = replace_block(
        checks, '    prior = target(config)["prior_snapshots"]', "",
        "    from b1_cutover import check_attempt\n"
        "    check_attempt(config, target(config), snapshot)\n")
    receipt = once(files["b2_receipt.py"], "import hmac", "import b1_cutover as cutover\nimport hmac")
    receipt = once(receipt, '    baseline = saved["b2_baseline"]',
                   '''    cutover.retained(saved, folder, {k: v["source_evidence_sha256"]
                                    for k, v in proofs.items()}, completed, _obj)
    baseline = saved["b2_baseline"]''')
    receipt = replace_block(
        receipt, '    baseline = config["b2_baseline"]["original_snapshots"]',
        '    root = Path(config["state_dir"])',
        '''    seen = set(cutover.approved(config["b2_baseline"], config["b2_authority"],
                               config["repository_id"]))
''')
    files["b2_receipt.py"] = once(
        receipt, "    if not publish and previous:\n"
        '        require(digest(_read(outer.state_path(config))) == previous["state_sha256"], "TIP_CHANGED")',
        '''    if not publish:
        expected = previous["state_sha256"] if previous else config["b2_authority"]["predecessor_sha256"]
        require(digest(_read(outer.state_path(config))) == expected, "TIP_CHANGED")''')


def package() -> bytes:
    for directory in (BUILD, SOURCE.parent):
        checked(directory, directory=True)
    checked(SOURCE)
    raw = SOURCE.read_bytes()
    if sha(raw) != ORIGINAL:
        raise ValueError("WI031_ARCHIVE")
    with ZipFile(BytesIO(raw)) as source:
        custody = source.read("custody.json")
        pins = json.loads(custody)
        if (sha(custody) != ORIGINAL_CUSTODY or source.testzip() is not None
                or source.namelist() != sorted([*pins, "custody.json"])
                or pins != {name: sha(source.read(name)) for name in pins}):
            raise ValueError("WI031_CUSTODY")
        files = {name: source.read(name).decode() for name in pins}
    transform(files)
    for name, body in files.items():
        compile(body, name, "exec")
    files["custody.json"] = json.dumps({k: sha(v.encode()) for k, v in files.items()}, sort_keys=True)
    stream = BytesIO()
    with ZipFile(stream, "w") as archive:
        for name, body in sorted(files.items()):
            info = ZipInfo(name, (2026, 12, 12, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (0o100755 if name == "online_capture.py" else 0o100644) << 16
            archive.writestr(info, body.encode())
    return stream.getvalue()


def main() -> None:
    blob = package()
    OUTPUT.parent.mkdir(exist_ok=True)
    checked(OUTPUT.parent, directory=True)
    if not OUTPUT.exists():
        with OUTPUT.open("xb") as output:
            output.write(blob)
    checked(OUTPUT)
    if OUTPUT.read_bytes() != blob:
        raise ValueError("OUTPUT_COLLISION")
    with ZipFile(BytesIO(blob)) as archive:
        print("archive", sha(blob), "custody", sha(archive.read("custody.json")))


if __name__ == "__main__":
    main()
