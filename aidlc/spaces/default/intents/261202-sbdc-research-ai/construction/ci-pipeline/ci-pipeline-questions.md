# CI Pipeline Questions — AI-SBDC

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/ci-pipeline/`

## Q1. [DevOps/Release] Which CI tool should run the pipeline?

The repo already lives on GitHub and has `.github/workflows` (live-proof, live-smoke). The packages are npm workspaces (u1-shell, u2-research-api, u3-contracts) with Vercel deploy-on-merge noted in build-and-test.

A. GitHub Actions (recommended — repo is already on GitHub; matches existing workflows)
B. AWS CodePipeline / CodeBuild
C. Jenkins
D. Other (please specify)

[Answer]: A

## Q2. [DevOps/Release] What branch strategy and merge gate?

Team practice (team.md): work lands through pull requests; trunk-based otherwise (short-lived work, squash-merged into main).

A. Trunk-based on `main` with short-lived feature branches and PR review before merge (recommended)
B. GitFlow (develop/main with release branches)
C. Direct push to `main` (no PR)
D. Other (please specify)

[Answer]: A

## Q3. [DevOps/Release] Which quality gates must pass before merge?

Build-and-test recorded: u3 tsc clean; u1 tsc + vitest + bundle budget ≤150 KB gz; u2 tsc + vitest + next build; coverage floors u3 100%, u1 83.04%, u2 95.04% (unit floors 80%).

A. All of: tsc (all packages), vitest (all packages), bundle budget, coverage ≥80% lines, next build — blocking (recommended)
B. Tests only (tsc + vitest), coverage advisory
C. Minimal: build only
D. Other (please specify)

[Answer]: A

## Q4. [DevOps/Release] What artifact repositories / registries are in use?

u1 deploys to Vercel (Git deploy-on-merge); u2 deploys to Vercel; u3 is a local file: dependency consumed by u1/u2. No container registry is configured for MVP.

A. None for MVP beyond Vercel Git deploy-on-merge + npm (local file: dependency); no container registry (recommended)
B. Add ECR / container registry for u2
C. Add npm registry (CodeArtifact) for u3
D. Other (please specify)

[Answer]: A
