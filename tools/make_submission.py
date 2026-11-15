#!/usr/bin/env python3
"""Package verified source/data/report without cleaning or overwriting anything."""
import argparse
import hashlib
import json
import pathlib
import zipfile
from evidence import validate_run

ROOT=pathlib.Path(__file__).resolve().parents[1]


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=pathlib.Path,required=True);ap.add_argument('--results',type=pathlib.Path,required=True);a=ap.parse_args()
    out=a.output.resolve();run=a.results.resolve()
    if ROOT not in out.parents or ROOT not in run.parents:ap.error('output/results must be inside the project')
    if out.exists():ap.error('refusing to overwrite an existing archive')
    meta,_=validate_run(run)
    if not meta.get('stability'):ap.error('1/3-CPU quick-suite evidence required')
    report=ROOT/'submission/CEA_FINAL_REPORT.md'
    if not report.is_file():ap.error('final report manuscript missing')
    for n,h in meta['source_hashes'].items():
        if n.startswith(('kernel/','user/')) or n=='Makefile':
            if hashlib.sha256((ROOT/n).read_bytes()).hexdigest()!=h:ap.error('runtime source changed after verification: '+n)
    required=['Makefile','kernel/proc.c','kernel/procinfo.h','user/bench.c','user/runstatus.c','tools/run_all.sh','tools/run_suite.py','tools/evidence.py','tools/summarize.py']
    for n in required:
        if not (ROOT/n).is_file():ap.error('required input missing: '+n)
    files=set()
    for d in ['kernel','user','mkfs','tools','.github','submission']:
        for p in (ROOT/d).rglob('*'):
            if p.is_file() and not p.is_symlink() and '__pycache__' not in p.parts:
                if p.suffix in ['.c','.h','.S','.ld','.py','.sh','.pl','.yml','.md','.pdf'] and p.name!='usys.S':files.add(p)
    for n in ['Makefile','README','README_START_HERE.md','REPORT_TEMPLATE.md','GUIDE_FROM_ZERO_TO_VIVA.md','LICENSE','.gdbinit.tmpl-riscv','.clang-format','.editorconfig','.gitignore','test-xv6.py']:
        p=ROOT/n
        if p.is_file():files.add(p)
    # Historical data is explicitly separated from verified post-fix evidence.
    for p in (ROOT/'results').glob('*'):
        if p.is_file() and p.suffix in ['.md','.txt','.log']:files.add(p)
    for p in run.rglob('*'):
        if p.is_file() and p.suffix in ['.md','.json','.log','.txt']:files.add(p)
    evidence=ROOT/'verification_after_fixes'
    for n in ['FIXES_IMPLEMENTED.md','FINAL_TEST_RESULTS.md','BENCHMARK_COMPARISON.md','FINAL_CEA_REQUIREMENTS.md','FINAL_RUBRIC_ASSESSMENT.md','FINAL_CODE_REVIEW.md','GITHUB_ACTIONS_COMPATIBILITY.md','BASELINE_STATE.md','upstream_provenance.json','upstream_integrity.json','upstream_smoke.log','upstream_build.log','upstream_original.tar.gz','slow_bigdir_3cpu.log','additional_slow_test.json','build_switch_results.json','invalid_policy_checked.log','package_candidate_validation.json','runtime_source_freeze.json','final_source_hashes.json','preservation_after_fixes.json','extra_negative_results.json','final_format_check.log','final_python_check.log']:
        p=evidence/n
        if p.is_file():files.add(p)
    negatives=evidence/'negative_automation'
    for n in ['results.json']:
        if (negatives/n).exists():files.add(negatives/n)
    # Include portable integration evidence, excluding private logs and test copies.
    review=ROOT/'integration_review'
    for p in review.rglob('*'):
        if p.is_file() and 'local' not in p.relative_to(review).parts and p.suffix in ['.md','.json','.log','.txt','.py']:
            files.add(p)
    digest={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)}
    out.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(files):z.write(p,'xv6-mlfq-submission/'+str(p.relative_to(ROOT)))
        z.writestr('xv6-mlfq-submission/submission/PACKAGE_MANIFEST.json',json.dumps(digest,indent=2))
    with zipfile.ZipFile(out) as z:
        if z.testzip() is not None:raise RuntimeError('archive CRC failed')
    print(f'Created {out} ({out.stat().st_size} bytes, {len(files)} files plus manifest)')
    print('Source/data/report packaged. Extraction/rebuild testing is a separate required step.')


if __name__=='__main__':main()
