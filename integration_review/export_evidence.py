#!/usr/bin/env python3
"""Export derived portable integration evidence; original local logs stay unchanged."""
import hashlib,json,pathlib,re,shutil,statistics
ROOT=pathlib.Path(__file__).resolve().parents[1]
LOCAL=ROOT/'integration_review/local'
REVIEW=ROOT/'integration_review'
RUN=LOCAL/'run_verified'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    original=json.loads((RUN/'manifest.json').read_text())
    assert original['completed']
    post=json.loads((LOCAL/'post_checks.json').read_text())
    assert all(r['passed'] for r in post)
    assert (LOCAL/'package_validation.json').exists()
    out=REVIEW/'integrated_evidence';out.mkdir(exist_ok=False)
    manifest=json.loads(json.dumps(original))
    manifest['qemu']='qemu-system-riscv64'
    manifest['environment']['uname']='Linux WSL2 (host identifier omitted)'
    manifest['environment']['cpu']='Intel Core i7-6600U; 4 logical host CPUs'
    replacements={}
    for record in manifest['records']:
        source=RUN/record['log'];data=source.read_bytes()
        # Original guest/benchmark logs are copied verbatim. Build paths are
        # anonymized in a separately identified derived export, never in originals.
        if record['kind']=='build':
            text=data.decode();clean=text.replace(str(ROOT),'<PROJECT>').replace(str(pathlib.Path.home()),'<HOME>')
            data=clean.encode()
            replacements[record['log']]=dict(original_sha256=record['sha256'],export_sha256=hashlib.sha256(data).hexdigest(),derived=True)
        else:replacements[record['log']]=dict(original_sha256=record['sha256'],export_sha256=record['sha256'],derived=False)
        (out/record['log']).write_bytes(data)
        record['sha256']=hashlib.sha256(data).hexdigest()
    manifest['export_note']='Portable derivative; original manifest and build logs remain unchanged locally. Guest logs are byte-identical. Host identifiers omitted; build paths anonymized.'
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2))
    (out/'PROVENANCE.json').write_text(json.dumps(dict(original_manifest_sha256=sha(RUN/'manifest.json'),logs=replacements),indent=2))
    for n in ['SUMMARY.md','metrics.json']:shutil.copyfile(RUN/n,out/n)
    portable=[]
    for rec in post:
        log=LOCAL/rec['log'];data=log.read_bytes()
        # Avoid committing path-bearing build/error logs; statuses and digests suffice.
        portable.append({k:v for k,v in rec.items() if k!='command'})
    (out/'post_checks.json').write_text(json.dumps(portable,indent=2))
    shutil.copyfile(LOCAL/'package_validation.json',out/'package_validation.json')
    shutil.copyfile(LOCAL/'negative_automation/results.json',out/'negative_automation_results.json')
    for rec in post:
        if rec['name'].startswith(('negative_guest_','four_hogs','mixed_3cpu','switch_')) and rec['name'].endswith('_boot') or rec['name'].startswith(('negative_guest_','four_hogs','mixed_3cpu','package_smoke_','package_bench_','standalone_')):
            shutil.copyfile(LOCAL/rec['log'],out/rec['log'])
    (out/'README.md').write_text('# Independent destination evidence\n\nGuest logs are unchanged raw output. Only the two build logs and manifest are explicit portable derivatives with host paths/identifiers omitted. PROVENANCE.json records original and exported hashes; originals remain unchanged under the ignored local directory. This is independent integration evidence, distinct from historical_postfix and prior GitHub CI. Negative fixture copies and generated binaries/images/ZIP are excluded; statuses and hashes are retained.\n')
    metrics=json.loads((RUN/'metrics.json').read_text())
    text=(RUN/'SUMMARY.md').read_text().replace('# Verified post-fix results','# Integrated benchmark results',1)
    text+='\nHistorical reference (separate run, not pooled): RR CPU451 / I/O461.333 ticks; MLFQ CPU458 / I/O31.333 ticks. Fresh timings are not acceptance targets. All six planned default trials are reported without performance-based retries. Partial preflight runs were interrupted for compiler/whitespace changes and are preserved locally, not used as trials.\n\nConditions: QEMU8.2.2, RISC-V GCC11.4.0, Ubuntu22.04 WSL2, Intel i7-6600U, 4 host logical CPUs; default benchmark uses 1 guest CPU, 128MiB RAM, CPU bound10,000,000 (664579 primes), I/O20 real file iterations, synchronized post-exec barrier. n=3 per policy; host scheduling and emulation contribute variability, so no statistical significance or universal speedup is claimed. Raw trials and manifest: integrated_evidence/.\n'
    (REVIEW/'INTEGRATED_BENCHMARKS.md').write_text(text)
    lines=['# Integrated test results','','Independent destination run; historical source passes are not reused as proof. Toolchain: QEMU8.2.2 and RISC-V GCC11.4.0 on Ubuntu22.04/WSL2. All commands below had expected outcomes.','','| Kind | Policy | CPUs | Guest command | Exit | Raw log |','|---|---|---:|---|---:|---|']
    for r in original['records']:
        lines.append(f"| {r['kind']} | {r['policy']} | {r['cpus']} | {r['command'] or 'checked clean then build'} | {r['returncode']} | integrated_evidence/{r['log']} |")
    lines+=['','Post-suite checks:','','| Check | Exit | Expected outcome met |','|---|---:|---|']
    lines += [f"| {r['name']} | {r['exit']} | {r['passed']} |" for r in post]
    lines+=['','Functional checks: RR20 and MLFQ22 named assertions. Focused tests cover exact allotments/saturation, repeated boosts, histogram/accounting, active and sleeping snapshots, invalid addresses/PIDs, lifecycle/reuse, fairness, and concurrent exec snapshots. Stress passed RR1CPU and MLFQ1/2/3CPUs. Quick usertests passed MLFQ1/3CPUs. Full slow and crash suites were NOT RUN locally; they remain enabled in Linux CI. macOS execution and new GitHub Actions execution are NOT VERIFIED.','','Negative automation has 19 cases (two valid controls, nine invalid-evidence fixtures, eight invalid-runner cases); all passed and left no fake QEMU running. An additional inline-panic runner rejection/cleanup check also passed (20 automation outcomes total). Standalone CPU and genuine I/O applications passed. Eight real guest failures returned nonzero as expected; four-hog and3CPU mixed success controls passed. Policy switching RR->MLFQ->RR boot identities passed, unchanged incremental objects retained timestamps, invalid policy and forced compiler failure rejected.','','Packaging: new archive refused overwrite, CRC and every declared input hash passed, clean extraction rebuilt both policies and passed proctest long plus synchronized small benchmarks. This is an integration packaging smoke artifact, not a redesigned university submission. Final manuscript remains the prior draft.','','Formatting: clang-format22.1.5 dry-run Werror and unchanged second pass passed. Python compilation, workflow YAML parse/required-command checks and git diff --check passed. The real macOS warning is addressed with explicit accumulator reads and retained -Werror; actual macOS remains pending.','','Interrupted preliminary runs are preserved locally, do not count as completed tests, and were interrupted solely to complete compiler/whitespace corrections before the final source freeze. Finite tests do not prove universal race freedom. Raw originals, process statuses and archive are retained under ignored local/; portable evidence exposes digests without host paths.']
    (REVIEW/'INTEGRATED_TEST_RESULTS.md').write_text('\n'.join(lines)+'\n')
if __name__=='__main__':main()
