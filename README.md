# ALFAxNBA Auto Editor — Skills Pack v1.0

Reusable Claude Code skills for a cinematic NBA documentary editing workflow.

## Included skills
- documentary-director
- script-writer
- voiceover-generator
- cinematic-motion-graphics
- player-cutouts
- evidence-board
- maps-and-timelines
- sound-design
- subtitle-sync
- final-render

## Install into a Claude Code project
Copy the `.claude/skills/` directory into the root of your repository.

Expected layout:
```text
your-project/
  .claude/
    skills/
      documentary-director/SKILL.md
      script-writer/SKILL.md
      ...
```

Claude Code discovers project skills from `.claude/skills/`. Start Claude Code in the repository and ask it to use a skill, for example:
`Use the documentary-director and cinematic-motion-graphics skills to plan a 55-second NBA Short.`

## Important compatibility note
These are Claude Code project skills (instruction files), not executable software and not a way to unlock Claude Code inside the Claude Free Android app. The Android app can use a compatible remote MCP connector if separately deployed, but cannot run these local project skills by itself.

## Zero-cost policy
This pack is designed around local/open-source software and free-tier cloud services. It does not make unlimited free cloud rendering possible. Free runner quotas, CPU time, storage, model runtime and service terms apply.

## Safety and factual standards
- Do not invent NBA facts, quotes, dates, statistics or sources.
- Use only user-provided, public-domain, or properly licensed images, music and footage.
- Keep API keys and credentials out of source files; use repository secrets.
- Verify generated files before reporting success.
