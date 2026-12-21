"""Verify the protected pre-finalisation E4 snapshot, without servers or writes."""
import hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def check():
    changed=[];count=0
    for line in (ROOT/'docs/experiment4-integrity.sha256').read_text().splitlines():
        expected,name=line.split('  ',1);count+=1;path=ROOT/name
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=expected:changed.append(name)
    if changed:raise SystemExit('Protected files differ: '+', '.join(changed))
    print(f'{count} protected files unchanged (SHA-256): original inputs, E1–E4 kernels, archived results, public snapshot')

if __name__=='__main__':check()
