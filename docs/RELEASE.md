# Release process

1. Update `VERSION` (semver).  
2. Update `CHANGELOG.md`.  
3. Update `config/models.manifest.json` → `platform_version` if needed.  
4. Commit; tag `git tag vX.Y.Z`.  
5. Deploy: `./deploy/deploy.sh all` (branch `main`).