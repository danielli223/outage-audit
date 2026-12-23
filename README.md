# What can aggregate outage reports certify about long interruptions?

Given an outage count every 15 minutes, can an auditor tell how much interruption time fell beyond eight hours per episode? This archive includes the data used in the calculations, bounds on the answer, and examples where the same counts support opposite decisions.

Read [the methods guide](METHODS.md) for the derivations, a map from questions to evidence, and the assumptions behind the decision and cost comparisons. Section 3 explains why the same readings can support different conclusions when the precise start and end times are unknown.

## Additional checks in version 1.2

The new analyses compare each standard age count with the pair, apply earlier correction values to later records and test how interruptions crossing the year boundary affect the first few hours. These are exploratory analyses of the archived records. The original [version 1.1](https://github.com/danielli223/outage-audit/releases/tag/v1.1) remains available.

## Reproduce the results

[Download the verification archive](https://github.com/danielli223/outage-audit/releases/latest/download/outage-audit.zip) and extract it. In the extracted `outage-audit` folder, use Python 3.11 on macOS or Linux with more than 12 GiB of free disk space.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 -B run_checks.py
```

After installation, the checks run offline. Keep Python assertions enabled. The program checks the file fingerprints, replays the sampled and continuous-time results, and verifies the supplied assignments and counterexamples. It also checks the transfer results and sensitivity to changes in the input records. [AUDIT.md](AUDIT.md) describes the scope of each check and how to trace results to the underlying files.

## Run just the sampled check

With Python 3.9 or later, these commands need no additional packages.

```sh
cd outage-verifier
python3 -B verify.py
```

The script checks the upper and lower bounds for 236 histories on two sampling grids, reconstructs both decisions for each of the 52 unresolved cases on the primary grid, and tests the age-count counterexamples. Compare the output with [expected.txt](outage-verifier/expected.txt). Its final line should read `All checks passed.`

## Data and limits

The derived database uses interruption and emergency records published by Agência Nacional de Energia Elétrica (ANEEL), Brazil, under the Open Database License 1.0. [Data sources, attribution and license](DATA.md) describe what the archive contains. These checks use pseudonymized data. They cannot validate a live utility feed or establish individual customer histories.
