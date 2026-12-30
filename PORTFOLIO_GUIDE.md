# CalibProof — portfolio and interview guide

## Before publishing

1. Preserve your existing `CalibProof_Final` folder and its `my_final_validation` data. Extract this portfolio into a separate folder.
2. Open the folder containing README.md, calibproof, tests and docs in VS Code.
3. Run the test and verification commands in README.md. If your earlier results folder is available, copy it here and run `python -m calibproof.final_verify my_final_validation`.
4. If that replay succeeds, use `python tools/build_demo.py my_final_validation` to show the locally reproduced evidence. Keep reference and student-generated outputs clearly labeled; do not replace reference metrics in README without recalculating them.
5. Double-click `docs/index.html` and practice the demo.
6. Review the contents for your name, author attribution, AI-assisted development disclosure, and licensing. There is deliberately no automatic license or public upload. Choose a license only after you have confirmed the rights and any university or collaborator requirements.
7. Create a GitHub repository named `CalibProof` under your account. A private repository is a safe review option; make it public only when ready. Then use one of the following workflows.

## Upload using Git

Initialize in the portfolio root. Replace the remote URL with the exact URL of your new repository. Create an empty repository first (no auto-created README). If you are new to Git, check `git --version` and install Git for Windows from its official website if needed.

```powershell
git init
git add .
git status
git commit -m "Add reproducible CalibProof research prototype and evidence explorer"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/CalibProof.git
git push -u origin main
```

If Git requests an identity, configure your preferred name and GitHub-provided no-reply email. Credentials must be entered through your own secure authentication flow, never added to repository files.

To host the static demonstration, use the GitHub Pages feature if supported by your repository's account/visibility settings. Configure publishing from the main branch's `/docs` directory, if available. The explorer does not need a backend. Public repository hosting and CI generally have free options, but review the account's current terms and permissions before enabling services. No deployment has been performed by this package. The supplied workflow has not yet run on GitHub. The JavaScript lower-bound and simulated DOM interaction tests passed locally; full browser layout inspection must be performed on your machine.

## Résumé entry (adapt to your actual contributions)

**CalibProof — Certificate-Based Calibration Test-Suite Optimization**  
Python, fixed-point arithmetic, ADC simulation, formal verification, SMT, combinatorial optimization

- Developed and evaluated a proof-carrying minimum finite calibration stimulus-suite prototype under bounded software-offset and ADC uncertainty, with 34 certified optima and 65 regression tests in the reference run.
- Evaluated lazy necessary-clause generation against exact explicit hitting-set and greedy baselines; reference matched cases used 67.4% fewer clauses and 47.9% smaller selected-suite proof artifacts, with all 31 conclusive exact baseline comparisons agreeing.
- Replayed certificate artifacts and explored a datasheet-informed 12-bit ADC simulation; independently cross-checked 412 pair-decision outcomes using SMT in the reference environment.

Use “developed”, “implemented”, or “evaluated” only where you can substantiate your own work. Mention AI assistance as appropriate to the employer's or institution's policy. Do not claim agency deployment, measured hardware data, granted patents, or published research.

## Suggested one-minute demonstration

1. Open the evidence explorer. Explain the problem: how can an engineer reduce redundant test voltages without losing the ability to discriminate specific fixed-point software faults?
2. Select the default `MCP_C16_O12_N0_offset_only` case: 25 candidates; 12 of 15 model pairs separable under the chosen model; two certified stimuli instead of the greedy heuristic's three.
3. Clear the selected stimuli. Demonstrate missed necessary clauses. Restore the certified two-stimulus suite.
4. Replay the lower bound; the browser excludes all smaller subsets from the stored necessity masks. Explain that full mathematical verification is in Python, not the browser.
5. Inspect an ambiguous pair and show the shared output witness. Compare with a separable pair.
6. Discuss the limitation: the ADC error profile is an analytical simulation informed by a public datasheet, not measured MCP3201 performance.

## Technical questions to master

- Why do 6 hypotheses yield 15 pairs? The unordered pair count is C(6,2) = 15.
- What is a constant nuisance offset? It stays fixed for all observations of one modeled hypothesis during the suite, unlike bounded ADC input perturbations that may vary independently between stimuli.
- What do SAT/UNSAT mean? SAT means an allowed common observation vector exists (ambiguity); UNSAT means no such vector exists under the declared model (separability).
- Why is a necessary-mask clause sound? Fix an admissible pair of offsets from an ambiguity witness. Any separating suite must include at least one voltage whose achievable output sets are disjoint at that offset pair.
- How is optimality proved? The suite separates all full-pool targets; independently every smaller subset misses a sound necessary clause. Feasibility establishes the upper bound, and the clause replay establishes the lower bound.
- Why compare greedy, explicit and lazy? Greedy is feasible but not necessarily globally minimum; explicit finds all distinct necessary masks within its budget; lazy finds only some needed to prove the optimum.
- What does a budget skip mean? That baseline was not evaluated for the configuration. It gives no correctness or runtime comparison.
- What are the limits? Fixed hypothetical model family, finite stimuli, synthetic ADC uncertainty simplifying physical correlations, no physical measurements, no guarantee of novel global contribution.
- What is your personal contribution? Explain what you did, which features you can modify yourself, and how you verified the results. Avoid answering with a claim you cannot demonstrate.

## Paper status

The included manuscript is a working draft, not a published/accepted article. Before submission, independently reproduce the data, read the cited full papers, analyze the closest overlapping approaches, confirm authorship and AI policy with your institution, and get faculty review of the mathematical proof and research claim.
