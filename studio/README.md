# ALFAxNBA Upload Studio

This is the phone-friendly upload page. It sends a script plus image/audio assets to a Cloudflare Worker. The Worker stores the project in R2 and dispatches the GitHub Actions render workflow.

## One-time setup required
1. Create a Cloudflare R2 bucket named `alfaxnba-jobs`.
2. Deploy `cloudflare/worker.js` with the R2 binding `JOBS`.
3. Set Worker secrets: `GITHUB_TOKEN` (fine-grained token with Actions:write on this repo), `UPLOAD_GATE_TOKEN` (long random secret), and vars `GITHUB_REPO=IAMGUJJAR27/ALFAxNBA-Auto-Editor`, `GITHUB_WORKFLOW=build-documentary.yml`.
4. Set Worker var `WORKER_BASE_URL` to its deployed URL.
5. Add the same `UPLOAD_GATE_TOKEN` as a GitHub Actions repository secret.
6. Open `studio/index.html` in a deployed Cloudflare Pages site. Store the Worker URL once in the browser console: `localStorage.setItem('ALFAXNBA_UPLOAD_ENDPOINT','https://YOUR-WORKER.workers.dev')`.

## Current input support
Scripts, images (JPG/PNG/WEBP) and audio (MP3/WAV). Uploaded images are mapped to scene assets. Video-clip ingestion and fully automatic player cutout selection are follow-on work. The render workflow is CPU-based and may take several minutes. GitHub Actions free quotas apply.

## Claude note
Claude Free does not expose a public API for this website to call. The current upload flow uses deterministic scene templates and open-source rendering. An Anthropic API key can later be added as an optional script-to-scene planner; it is not required for basic rendering.
