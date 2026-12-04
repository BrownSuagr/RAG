# Release process

1. Update `VERSION` (semver).  
2. Update `CHANGELOG.md` and `docs/MIGRATION_vX.Y.Z.md` if operators must act.  
3. Update `config/models.manifest.json` → `platform_version` when models or download flow changes.  
4. Commit; tag `git tag vX.Y.Z` on that commit.  
5. Deploy: `./deploy/deploy.sh all` (branch `main`).

## Tags shipped in this roadmap

| Tag | Notes |
|-----|--------|
| v2.5.1 | FAQ-only `domain/faq`, `rag_kb_v1`, four `VALID_SOURCES` |
| v2.6.0 | `domain/rag`, no `rag_qa` package |
| v2.6.1 | No `base/`, `pyproject.toml` |
| v2.7.0 | Generic loader/splitter names |
| v2.8.0 | `model_paths`, `chat_stream`, explicit legacy models |
| v2.8.1 | M4 React chat UI refactor |

If tags are missing locally, create them on the commits that bumped each `VERSION` (see `git log -- VERSION`).