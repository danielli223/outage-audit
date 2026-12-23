# What can aggregate outage reports certify about long interruptions?

This repository contains reproducible checks for the paper’s analysis of aggregate outage reports. It includes a small standalone verifier for the original sampled results. It needs only Python 3.9 or later and uses no network services.

## Run the sampled check

[Download the ZIP](https://github.com/danielli223/outage-audit/archive/refs/heads/main.zip), extract it, open the extracted folder in a terminal and run

```sh
cd outage-verifier
python3 -B verify.py
```

The script checks the upper and lower bounds for 236 histories on two sampling grids, reconstructs both possible decisions for each of the 52 unresolved cases at the primary grid, and tests the age-count counterexamples. The final line should read `All checks passed.` Compare the complete output with [expected.txt](outage-verifier/expected.txt).

- [Data definitions and limits](outage-verifier/README.md)
- [Protocol excerpts](outage-verifier/protocol.txt)
- [File fingerprints](outage-verifier/SHA256SUMS)

These checks use archived, derived inputs. They do not validate a live utility feed or the accuracy of individual source records.

## Data attribution

The derived database uses the [interruption records](https://dadosabertos.aneel.gov.br/dataset/interrupcoes-de-energia-eletrica-nas-redes-de-distribuicao) published by Agência Nacional de Energia Elétrica (ANEEL), Brazil. The source and derived databases are available under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The research code and accompanying explanatory text are separate from the database.
