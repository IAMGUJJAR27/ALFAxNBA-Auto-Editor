# ALFAxNBA Upload Studio

Mobile-first upload page for scripts, images and optional music. A Cloudflare Worker stores the upload in R2 and starts the GitHub Actions renderer.

## One-time deployment (free-tier services; quotas apply)

### 1. Create the R2 bucket
In Cloudflare Dashboard → R2 Object Storage → Create bucket → name it exactly `alfaxnba-jobs`.

### 2. Deploy the Worker
In Workers & Pages → Create → Worker. Name it `alfaxnba-upload`, then replace its starter code with `cloudflare/worker.js` from this repository and deploy it.

Open Worker Settings → Bindings → Add R2 bucket:
- Variable name: `JOBS`
- Bucket: `alfaxnba-jobs`

The `cloudflare/wrangler.toml` file contains the non-secret GitHub variables. If using the Dashboard editor, add these Worker variables manually:
- `GITHUB_REPO` = `IAMGUJJAR27/ALFAxNBA-Auto-Editor`
- `GITHUB_WORKFLOW` = `build-documentary.yml`

Add Worker secrets (never paste these into source files):
- `GITHUB_TOKEN`: a GitHub fine-grained personal access token scoped only to this repository, with Actions: Read and write.
- `UPLOAD_GATE_TOKEN`: a long random secret you generate (used by GitHub Actions to download job assets).\n- `STUDIO_UPLOAD_KEY`: a separate long random secret that you enter in the Studio page to authorize uploads.

### 3. Add GitHub repository settings
Repository → Settings → Secrets and variables → Actions:
- Add repository secret `UPLOAD_GATE_TOKEN` with the exact same value as the Worker secret.
- Add repository variable `UPLOAD_WORKER_URL` with your deployed Worker URL, e.g. `https://alfaxnba-upload.YOUR-SUBDOMAIN.workers.dev` (no trailing slash).

### 4. Deploy the phone upload page
Cloudflare Dashboard → Workers & Pages → Create → Pages → Connect to Git.
Select this repository and configure:
- Production branch: `feature/stage-1-smoke-render`
- Root directory: `studio`
- Build command: leave empty
- Build output directory: `.`

Deploy. Open the Pages URL on your phone. Paste the Worker URL into the Upload server URL field and enter the `STUDIO_UPLOAD_KEY` once.

## Use it
1. Paste a script. Separate scenes with blank lines.
2. Upload JPG, PNG or WEBP images and optionally an MP3/WAV music bed.
3. Optional: tap **Prepare Claude Editing Brief**, paste it into Claude Free, then paste Claude's JSON response into the editing-plan field.
4. Tap **Create My Video**.
5. In GitHub → Actions → ALFAxNBA Documentary Build, wait for the run to finish and download the `alfaxnba-documentary-build` artifact. The MP4 is inside the ZIP.

## Current limits and honest status
- Maximum 16 assets, 3 MB per asset and 7 MB total per upload.
- Script + still images + optional music are supported. Uploaded video clips and automatic background removal/player cutout generation are not implemented yet.
- Claude Free is manual: it prepares the editing plan, but there is no unofficial Claude-account bot or API call.
- Narration is generated locally in the workflow with Kokoro; transition SFX are synthesized locally; FFmpeg mixes voice, SFX and optional music.
- GitHub Actions, Cloudflare R2 and Pages free-tier quotas/limits apply. A fully deployed public website still requires the one-time Cloudflare setup above.
- The renderer targets 1080×1920 at 30fps. Matching the supplied reference exactly requires visual QA and iteration with the actual uploaded assets; no template can guarantee identical results for every script.
