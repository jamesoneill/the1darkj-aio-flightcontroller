#!/usr/bin/env python3
"""Recovered B0 offline engineering regression. Not native ERC/DRC or firmware qualification."""
from pathlib import Path
import sys, subprocess, tempfile
R=Path(__file__).resolve().parents[1]
def run(*args):
 print('$',' '.join(str(x) for x in args),flush=True)
 subprocess.run(args,cwd=R,check=True)
py=sys.executable
run(py,'validation/run_a8.py')
run(py,'validation/run_b0_ai.py')
run(py,'rf/test_elrs_sheet.py')
run(py,'integrated/revb0/test_elrs_supply.py')
run(py,'integrated/revb0/compose_elrs_power_review.py')
run(py,'integrated/revb0/test_elrs_power_composition.py')
with tempfile.TemporaryDirectory() as td:
 exe=str(Path(td)/'sequence')
 run('cc','-std=c11','-Wall','-Wextra','-Werror','-pedantic','-fsanitize=undefined','firmware/ai_sequence.c','firmware/test_ai_sequence.c','-o',exe)
 run(exe)
run(py,'integrated/revb0/auxdischarge032/generate_aux_discharge.py')
run(py,'integrated/revb0/control033/generate_control.py')
run(py,'hardware/assemble_rev_b0.py')
run(py,'hardware/place_rev_b0_study.py')
run(py,'integrated/revb0/primary011/test_ai_main_supply.py')
run(py,'integrated/revb0/holdup018/test_holdup.py')
run(py,'integrated/revb0/holdup018/test_input_budget.py')
run(py,'integrated/revb0/brownout019/test_brownout.py')
run(py,'integrated/revb0/aon013/test_aon.py')
run(py,'validation/test_ai_input_composition.py')
run(py,'validation/test_aon_integration.py')
run(py,'integrated/revb0/test_ai_smps_supply.py')
run(py,'validation/test_smps_integration.py')
run(py,'validation/test_aux_rail_integration.py')
run(py,'validation/test_aux33_integration.py')
run(py,'integrated/revb0/discharge014/test_discharge.py')
run(py,'integrated/revb0/valid015/test_valid.py')
run(py,'validation/test_sequence_feedback_integration.py')
run(py,'validation/test_startup_permission.py')
run(py,'validation/test_aux_discharge032.py')
run(py,'validation/test_control033.py')
run(py,'-m','unittest','discover','-s','validation/tests','-p','test_pre_fab_gate.py','-v')
run(py,'-m','unittest','discover','-s','validation','-p','test_release_gate.py','-v')
run(py,'scripts/release_gate.py','--phase','integration')
print('OFFLINE DRAFT REGRESSION PASS; NO NATIVE HARDWARE VALIDATION')
